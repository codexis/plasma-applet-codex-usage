import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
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

    @patch("fetch_usage.read_limits")
    def test_default(self, read):
        read.return_value = {"rateLimitsByLimitId": {"codex": {
            "primary": {"windowDurationMins": 10080, "usedPercent": 0},
            "secondary": {"windowDurationMins": 300, "usedPercent": 47, "resetsAt": 1730937600},
        }}}
        expected = {
            "seven_day": {"utilization": 0},
            "five_hour": {"utilization": 47, "resets_at": "2024-11-07T00:00:00+00:00"},
        }
        self.assertEqual(self.output(), json.dumps(expected) + "\n")
        read.assert_called_once_with()

    @patch("fetch_usage.read_limits")
    def test_empty_map_uses_single_snapshot(self, read):
        read.return_value = {
            "rateLimitsByLimitId": {},
            "rateLimits": {
                "limitId": "codex",
                "secondary": {"windowDurationMins": 10080, "usedPercent": 0},
            },
        }
        self.assertEqual(self.output(), '{"seven_day": {"utilization": 0}}\n')

    def test_installed_widget_ignores_mock(self):
        with tempfile.TemporaryDirectory() as home:
            package = Path(home) / "data/plasma/plasmoids/io.github.codexis.codexusage"
            script = package / "contents/code/fetch_usage.py"
            script.parent.mkdir(parents=True)
            shutil.copyfile(fetch_usage.__file__, script)
            env = {"HOME": home, "PATH": home, "CODEX_USAGE_MOCK": "success"}
            output = subprocess.check_output([sys.executable, script], env=env, text=True)
            self.assertEqual(output, '{"error": "missing_cli"}\n')

    @patch("fetch_usage.read_limits", side_effect=AssertionError("unexpected live call"))
    def test_mock(self, read):
        expected = {
            "five_hour": {"utilization": 47, "resets_at": "2026-12-20T17:00:00+00:00"},
            "seven_day": {"utilization": 82, "resets_at": "2026-12-24T00:00:00+00:00"},
        }
        self.assertEqual(self.output("success"), json.dumps(expected) + "\n")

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
        self.assertEqual(self.output("loading"), self.output("success"))
        sleep.assert_called_once_with(5)

    def test_error(self):
        self.assertEqual(self.output("error"), '{"error": "mock_error"}\n')

    def test_rate_limit(self):
        self.assertEqual(self.output("rate_limit"), '{"error": "http_429"}\n')

    def test_empty(self):
        self.assertEqual(self.output("empty"), '{}\n')

    @patch("fetch_usage.subprocess.Popen")
    def test_process_errors(self, popen):
        for exc, code in [(FileNotFoundError(), "missing_cli"), (BrokenPipeError(), "codex_error")]:
            with self.subTest(code=code):
                popen.side_effect = exc
                self.assertEqual(self.output(), json.dumps({"error": code}) + "\n")

    @patch("fetch_usage.subprocess.Popen")
    def test_rpc_exchange(self, popen):
        server = popen.return_value.__enter__.return_value
        server.stdout = iter([
            '{"id":1,"result":{}}',
            '{"method":"account/rateLimits/updated","params":{}}',
            '{"id":99,"result":{}}',
            '{"id":2,"result":{"rateLimits":{"primary":{"windowDurationMins":300,"usedPercent":61}}}}',
        ])
        self.assertEqual(self.output(), '{"five_hour": {"utilization": 61}}\n')
        sent = "".join(call.args[0] for call in server.stdin.write.call_args_list)
        messages = [json.loads(line) for line in sent.splitlines()]
        self.assertEqual([msg["method"] for msg in messages],
                         ["initialize", "initialized", "account/rateLimits/read"])
        self.assertNotIn("id", messages[1])
        self.assertEqual(messages[2]["params"], {"excludeResetCreditDetails": True})
        server.stdin.close.assert_called_once()

    @patch("fetch_usage.subprocess.Popen")
    def test_rpc_failure_output(self, popen):
        server = popen.return_value.__enter__.return_value
        for message, code in [
            ("codex account authentication required to read rate limits", "auth"),
            ("HTTP 401", "auth"),
            ("HTTP 429", "http_429"),
            ("error sending request", "network"),
            ("unexpected server failure", "codex_error"),
        ]:
            with self.subTest(message=message):
                server.stdout = iter(['{"id":1,"result":{}}',
                                      json.dumps({"id": 2, "error": {"message": message}})])
                self.assertEqual(self.output(), json.dumps({"error": code}) + "\n")

    @patch("fetch_usage.subprocess.Popen")
    def test_invalid_replies(self, popen):
        server = popen.return_value.__enter__.return_value
        for line in ["bad json", "[]", '{"id":1,"result":null}']:
            server.stdout = iter([line])
            self.assertEqual(self.output(), '{"error": "parse error"}\n')
        server.stdout = iter([])
        self.assertEqual(self.output(), '{"error": "codex_error"}\n')

    @patch("fetch_usage.subprocess.Popen")
    def test_timeout(self, popen):
        server = popen.return_value.__enter__.return_value
        server.stdin.write.side_effect = lambda _: signal.getsignal(signal.SIGALRM)(signal.SIGALRM, None)
        server.wait.side_effect = subprocess.TimeoutExpired("codex", 1)
        previous = signal.getsignal(signal.SIGALRM)
        self.assertEqual(self.output(), '{"error": "network"}\n')
        self.assertEqual(signal.getsignal(signal.SIGALRM), previous)
        server.stdin.close.assert_called_once()
        server.kill.assert_called_once()


class TestNormalize(unittest.TestCase):
    def test_codex_precedes_legacy_and_other_buckets(self):
        other = {"primary": {"windowDurationMins": 300, "usedPercent": 99}}
        codex = {"primary": None, "secondary": {"windowDurationMins": 10080, "usedPercent": 100}}
        result = {"rateLimits": other, "rateLimitsByLimitId": {"other": other, "codex": codex}}
        self.assertEqual(fetch_usage.normalize(result), {"seven_day": {"utilization": 100}})
        del result["rateLimitsByLimitId"]["codex"]
        self.assertEqual(fetch_usage.normalize(result), {})
        self.assertEqual(fetch_usage.normalize({"rateLimits": dict(other, limitId="other")}), {})

    def test_no_supported_windows(self):
        for window in (None, {}, {"windowDurationMins": 15, "usedPercent": 0}):
            self.assertEqual(fetch_usage.normalize({"rateLimits": {"primary": window}}), {})

    def test_missing_or_unusable_reset(self):
        for reset in (None, 0, "tomorrow", 10 ** 30):
            window = {"windowDurationMins": 300, "usedPercent": 22, "resetsAt": reset}
            self.assertEqual(fetch_usage.normalize({"rateLimits": {"primary": window}}),
                             {"five_hour": {"utilization": 22}})

    def test_invalid_response(self):
        for result in ({}, {"rateLimits": []}, {"rateLimitsByLimitId": 1}, {"rateLimits": {"primary": 1}}):
            with self.assertRaises(fetch_usage.UsageError):
                fetch_usage.normalize(result)

    def test_invalid_percent(self):
        for used in (None, True, "47", 1.5, -1, 101):
            with self.subTest(used=used), self.assertRaises(fetch_usage.UsageError):
                fetch_usage.normalize({"rateLimits": {"primary": {"windowDurationMins": 300, "usedPercent": used}}})
