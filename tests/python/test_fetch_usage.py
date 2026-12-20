import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "package/contents/code"))
import fetch_usage


NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)


class TestMain(unittest.TestCase):
    def output(self, scenario=None):
        env = {} if scenario is None else {"CODEX_USAGE_MOCK": scenario}
        with patch.dict(os.environ, env, clear=True), patch.object(fetch_usage, "datetime", wraps=datetime) as clock:
            clock.now.return_value = NOW
            with redirect_stdout(io.StringIO()) as stdout:
                fetch_usage.main()
            return stdout.getvalue()

    def test_default(self):
        expected = {
            "five_hour": {"utilization": 47, "utilization_precise": 46.5, "resets_at": "2026-12-20T17:00:00+00:00"},
            "seven_day": {"utilization": 82, "utilization_precise": 81.6, "resets_at": "2026-12-24T00:00:00+00:00"},
            "extra_usage": {
                "is_enabled": True, "monthly_limit": 1700, "used_credits": 877,
                "utilization": 877 / 1700 * 100, "currency": "EUR",
            },
        }
        self.assertEqual(self.output(), json.dumps(expected) + "\n")

    def test_resets_stay_fixed_until_boundary(self):
        for name, hours in (("five_hour", 5), ("seven_day", 168)):
            with self.subTest(window=name):
                def reset(now):
                    return datetime.fromisoformat(fetch_usage.mock_usage(now)[name]["resets_at"])

                boundary = reset(NOW)
                self.assertGreater(boundary, NOW)
                self.assertLessEqual(boundary - NOW, timedelta(hours=hours))
                self.assertEqual(reset(boundary - timedelta(seconds=1)), boundary)
                self.assertEqual(reset(boundary), boundary + timedelta(hours=hours))

    @patch("fetch_usage.time.sleep")
    def test_loading(self, sleep):
        self.assertEqual(self.output("loading"), self.output())
        sleep.assert_called_once_with(5)

    def test_error(self):
        self.assertEqual(self.output("error"), '{"error": "mock_error"}\n')

    def test_rate_limit(self):
        self.assertEqual(self.output("rate_limit"), '{"error": "http_429"}\n')

    def test_empty(self):
        self.assertEqual(self.output("empty"), '{}\n')
