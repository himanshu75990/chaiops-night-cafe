"""ChaiOps: a local practice server, not a public production server."""

import json
import os
import threading
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import pricing


WEB = Path(__file__).parent / "web"
PAGES = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/night-cafe.svg": ("night-cafe.svg", "image/svg+xml"),
    "/dashboard.js": ("dashboard.js", "text/javascript"),
}
counts = {200: 0, 400: 0, 503: 0}
lock = threading.Lock()


def metrics():
    """Prometheus pulls these text lines. A bad price is absent, not zero."""
    price = pricing.read_price()
    lines = ["# TYPE chaiops_ready gauge", f"chaiops_ready {int(price is not None)}"]
    if price is not None:
        lines.extend(["# TYPE chaiops_price_inr gauge", f"chaiops_price_inr {price}"])
    lines.append("# TYPE chaiops_quotes_total counter")
    with lock:
        for code, number in counts.items():
            lines.append(f'chaiops_quotes_total{{status="{code}"}} {number}')
    return "\n".join(lines) + "\n"


def api(path, query):
    if path == "/live":
        return 200, {"status": "live"}
    if path == "/ready":
        if pricing.read_price() is None:
            return 503, {"error": "Invalid price config"}
        return 200, {"status": "ready"}
    if path == "/quote":
        status, data = pricing.quote(query, pricing.read_price())
        with lock:
            counts[status] += 1
        return status, data
    return 404, {"error": "Unknown route"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path in PAGES:
            filename, mime = PAGES[url.path]
            self.reply(200, (WEB / filename).read_text(encoding="utf-8"), mime)
            return
        if url.path == "/metrics":
            self.reply(200, metrics(), "text/plain; version=0.0.4")
            return

        start = time.perf_counter()
        request_id = uuid.uuid4().hex[:12]
        status, data = api(url.path, url.query)
        elapsed = round((time.perf_counter() - start) * 1000, 2)
        # Log only known paths, not query strings or customer data.
        event = {
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "id": request_id,
            "path": url.path if status != 404 else "unknown",
            "status": status,
            "handler_ms": elapsed,
        }
        print(json.dumps(event), flush=True)
        self.reply(status, json.dumps(data), "application/json", request_id)

    def reply(self, status, body, mime, request_id=None):
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if request_id:
            self.send_header("X-Request-ID", request_id)
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format, *args):
        # Avoid logging the raw URL a second time.
        pass


if __name__ == "__main__":
    host = os.getenv("APP_HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8080"))
    with ThreadingHTTPServer((host, port), Handler) as server:
        print(f"ChaiOps is listening on http://{host}:{port}  |  Ctrl+C to stop", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("ChaiOps stopped.")
