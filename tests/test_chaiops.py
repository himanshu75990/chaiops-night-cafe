"""Run with: python -m unittest discover -s tests -v"""

import io
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.request import urlopen

import app
import ops
import pricing


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Let the OS choose a free port, even when the demo is already running.
        server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.port = server.server_port
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)

    def setUp(self):
        # Real HTTP, but a fresh directory. Never touch the learner's config.
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        config = self.root / "config"
        config.mkdir()
        self.base = config / "price.json"
        self.base.write_text('{"price_inr": 25}', encoding="utf-8")
        self.enterContext(patch.object(pricing, "CONFIG", config))
        self.enterContext(patch.object(ops, "ROOT", self.root))
        self.enterContext(patch.object(ops, "PORT", self.port))
        self.log = self.enterContext(redirect_stdout(io.StringIO()))

    def test_two_cups_and_request_id(self):
        status, body, request_id = ops.probe("/quote?cups=2")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"cups": 2, "total_inr": 50})
        self.assertEqual(len(request_id), 12)
        self.assertIn(request_id, self.log.getvalue())

    def test_allowed_cup_range(self):
        for cups in range(1, 6):
            status, data = pricing.quote(f"cups={cups}", 25)
            self.assertEqual(status, 200)
            self.assertEqual(data["total_inr"], cups * 25)

    def test_invalid_input_returns_400(self):
        for query in ["", "cups=0", "cups=6", "cups=two", "cups=2&cups=3"]:
            self.assertEqual(ops.probe("/quote?" + query)[0], 400)

    def test_missing_or_corrupt_config(self):
        self.base.unlink()
        self.assertIsNone(pricing.read_price())
        for value in ["{", "{}", '{"price_inr": true}', '{"price_inr": -1}']:
            self.base.write_text(value, encoding="utf-8")
            self.assertIsNone(pricing.read_price())

    def test_bad_keeps_process_alive(self):
        ops.drill("bad")
        self.assertEqual(ops.probe("/live")[0], 200)
        self.assertEqual(ops.probe("/ready")[0], 503)
        self.assertEqual(ops.probe("/quote?cups=2")[0], 503)
        self.assertEqual(ops.check(), 1)

    def test_drift_is_200_but_must_block(self):
        ops.drill("drift")
        self.assertEqual(ops.probe("/ready")[0], 200)
        code, bill, _ = ops.probe("/quote?cups=2")
        self.assertEqual((code, bill["total_inr"]), (200, 500))
        self.assertEqual(ops.check(), 1)
        report = next((self.root / "reports").glob("*-HOLD.md"))
        self.assertIn("Actual: INR 500", report.read_text(encoding="utf-8"))

    def test_reset_is_safe_to_repeat(self):
        ops.drill("bad")
        ops.drill("reset")
        ops.drill("reset")
        self.assertEqual(pricing.read_price(), 25)
        self.assertEqual(ops.check(), 0)
        self.assertTrue(list((self.root / "reports").glob("*-PASS.md")))

    def test_metrics_and_counter(self):
        before = app.counts[200]
        ops.probe("/quote?cups=1")
        with urlopen(f"http://127.0.0.1:{self.port}/metrics", timeout=2) as response:
            body = response.read().decode()
        self.assertIn("chaiops_ready 1", body)
        self.assertIn(f'chaiops_quotes_total{{status="200"}} {before + 1}', body)
        ops.drill("bad")
        self.assertIn("chaiops_ready 0", app.metrics())
        self.assertNotIn("chaiops_price_inr", app.metrics())

    def test_missing_response_must_block(self):
        with patch.object(ops, "probe", return_value=(0, None, "-")):
            self.assertEqual(ops.check(), 1)

    def test_unknown_routes_are_not_files(self):
        self.assertEqual(ops.probe("/config/price.json")[0], 404)

    def test_dashboard_assets_load(self):
        for path in ["/", "/style.css", "/dashboard.js", "/night-cafe.svg"]:
            with urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=2) as response:
                self.assertEqual(response.status, 200)
                self.assertGreater(len(response.read()), 100)
