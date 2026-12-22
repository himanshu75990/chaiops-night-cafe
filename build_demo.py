"""Build a static GitHub Pages demo from the real Python handlers."""

import json
import shutil
import tempfile
from pathlib import Path

import app
import ops
import pricing


ROOT = Path(__file__).parent
WEB = ROOT / "web"
PAGES = ROOT / "pages"
OUTPUT = ROOT / "_site"
REPOSITORY = "https://github.com/himanshu75990/chaiops-night-cafe"


def samples():
    # Keep the demo configuration separate from any active local drill.
    scenarios = {"normal": "Normal", "bad": "Invalid config", "drift": "Price drift"}
    results = {}
    with tempfile.TemporaryDirectory() as folder:
        ops.ROOT = Path(folder)
        pricing.CONFIG = ops.ROOT / "config"
        pricing.CONFIG.mkdir()
        shutil.copy(WEB.parent / "config" / "price.json", pricing.CONFIG)

        for mode, label in scenarios.items():
            if mode != "normal":
                ops.drill(mode)
            results[mode] = {}
            for route in ["/live", "/ready", "/quote?cups=2"]:
                path, _, query = route.partition("?")
                status, body = app.api(path, query)
                results[mode][route] = {"status": status, "data": body, "id": label}
    return results


def write_site():
    examples = samples()
    assert examples["normal"]["/quote?cups=2"]["data"] == ops.EXPECTED
    assert examples["bad"]["/ready"]["status"] == 503
    assert examples["drift"]["/quote?cups=2"]["data"]["total_inr"] == 500

    # Use the existing dashboard. Only the hosted copy gets the scenario switcher.
    html = (WEB / "index.html").read_text(encoding="utf-8")
    controls = (PAGES / "scenarios.html").read_text(encoding="utf-8")
    html = html.replace("<!-- scenario bar -->", controls)
    html = html.replace("<!-- examples script -->", '<script src="samples.js" defer></script>')
    html = html.replace('href="/metrics"', f'href="{REPOSITORY}"')
    html = html.replace("Raw metrics", "Source code")
    html = html.replace('<!-- demo shortcut -->', '<a id="nextScenario" href="#drift">Try price drift →</a>')
    html = html.replace('<!-- demo footer -->', (PAGES / "footer.html").read_text(encoding="utf-8"))
    html = html.replace("Request ID", "Scenario")

    css = (WEB / "style.css").read_text(encoding="utf-8")
    css += (PAGES / "scenarios.css").read_text(encoding="utf-8")
    script = "window.chaiSamples = " + json.dumps(examples, indent=2) + ";\n"
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "index.html").write_text(html, encoding="utf-8")
    (OUTPUT / "style.css").write_text(css, encoding="utf-8")
    (OUTPUT / "samples.js").write_text(script, encoding="utf-8")
    for asset in ["night-cafe.svg", "dashboard.js"]:
        shutil.copy(WEB / asset, OUTPUT)


if __name__ == "__main__":
    write_site()
