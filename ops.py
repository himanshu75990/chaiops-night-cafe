"""A small release check, plus two reversible local incidents."""

import argparse
import json
import os
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen


ROOT = Path(__file__).parent
PORT = int(os.getenv("PORT", "8080"))
EXPECTED = {"cups": 2, "total_inr": 50}  # The approved example, not read from the API.


def probe(path):
    """Read one local endpoint. A 503 is a response, unlike a timeout."""
    url = f"http://127.0.0.1:{PORT}{path}"
    try:
        with urlopen(url, timeout=2) as response:
            data = json.load(response)
            return response.status, data, response.headers.get("X-Request-ID", "-")
    except HTTPError as error:
        with error:
            return error.code, None, error.headers.get("X-Request-ID", "-")
    except (OSError, HTTPException, ValueError):
        return 0, None, "-"


def check():
    """Collect evidence before deciding whether this release can continue."""
    live, live_body, _ = probe("/live")
    ready, ready_body, _ = probe("/ready")
    quote, bill, request_id = probe("/quote?cups=2")

    decision = "HOLD"  # Fail closed until every check passes.
    if 0 in (live, ready, quote):
        note = "No usable response. Check process, port, timeout and JSON."
    elif live != 200 or live_body != {"status": "live"}:
        note = "Liveness failed. Inspect the process and its logs."
    elif ready != 200 or ready_body != {"status": "ready"}:
        note = "Not ready. Check the price config before restarting anything."
    elif quote != 200 or bill != EXPECTED:
        note = "Quote contract failed. Check the approved price and recent changes."
    else:
        decision = "PASS"
        note = "All three checks passed."

    now = datetime.now(timezone.utc)
    total = bill.get("total_inr") if isinstance(bill, dict) else None
    amount = total if type(total) is int else "N/A"
    report = [
        f"# ChaiOps release check: {decision}",
        "",
        f"- UTC: {now.isoformat(timespec='seconds')}",
        f"- Target: 127.0.0.1:{PORT}",
        f"- /live: {live or 'NO DATA'}",
        f"- /ready: {ready or 'NO DATA'}",
        f"- /quote?cups=2: {quote or 'NO DATA'}",
        f"- Expected: INR 50 | Actual: INR {amount}",
        f"- Quote request ID: {request_id}",
        f"- Finding: {note}",
    ]
    folder = ROOT / "reports"
    folder.mkdir(exist_ok=True)
    filename = folder / f"{now:%Y%m%d-%H%M%S-%f}-{decision}.md"
    content = "\n".join(report) + "\n"
    filename.write_text(content, encoding="utf-8")
    print(content, f"Saved: {filename}", sep="\n")
    return 0 if decision == "PASS" else 1


def drill(mode):
    """Change only the local override. No HTTP endpoint can write configuration."""
    override = ROOT / "config" / "drill.json"
    if mode == "reset":
        override.unlink(missing_ok=True)
        print("Drill removed. Base price is active.")
        return

    price = {"bad": "25", "drift": 250}[mode]
    temporary = override.with_suffix(".tmp")
    temporary.write_text(json.dumps({"price_inr": price}), encoding="utf-8")
    temporary.replace(override)
    print(f"{mode} drill active. Run: python ops.py check")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "bad", "drift", "reset"])
    action = parser.parse_args().action
    if action == "check":
        raise SystemExit(check())
    drill(action)
