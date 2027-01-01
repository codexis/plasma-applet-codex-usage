#!/usr/bin/env python3
"""Read Codex quota windows and emit one sanitized JSON object for Plasma."""

import json
import os
import re
import signal
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path


WINDOWS = {300: "five_hour", 10080: "seven_day"}
TIMEOUT = 15


class UsageError(Exception):
    """Only fixed error codes may cross the boundary to QML."""


def rpc_error(error):
    # Some CLI versions include the upstream HTTP status only in the message.
    text = str(error).lower()
    if re.search(r"\b429\b|too many requests|rate limited", text):
        return "http_429"
    if re.search(r"\b401\b|unauthorized|authentication|log in|sign in|login required|chatgpt account", text):
        return "auth"
    if re.search(r"connection|network|sending request|timed? out|timeout|dns", text):
        return "network"
    return "codex_error"


def request(server, method, request_id, params):
    message = {"method": method, "params": params}
    if request_id is not None:
        message["id"] = request_id
    print(json.dumps(message), file=server.stdin, flush=True)
    if request_id is None:
        return

    for line in server.stdout:
        reply = json.loads(line)
        if not isinstance(reply, dict):
            raise UsageError("parse error")
        if "method" in reply or reply.get("id") != request_id:
            continue  # Notifications and server requests are not replies.
        if "error" in reply:
            raise UsageError(rpc_error(reply["error"]))
        if not isinstance(reply.get("result"), dict):
            raise UsageError("parse error")
        return reply["result"]
    raise UsageError("codex_error")


def read_limits():
    def on_timeout(signum, frame):
        raise UsageError("network")

    with subprocess.Popen(
        ["codex", "app-server", "--listen", "stdio://"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, encoding="utf-8",
    ) as server:
        # A stalled server must not block subsequent refreshes.
        previous = signal.signal(signal.SIGALRM, on_timeout)
        signal.alarm(TIMEOUT)
        try:
            request(server, "initialize", 1, {
                "clientInfo": {"name": "codex_usage", "title": "Codex Usage", "version": "1.0.0-beta.1"}
            })
            request(server, "initialized", None, {})
            return request(server, "account/rateLimits/read", 2, {"excludeResetCreditDetails": True})
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, previous)
            try:
                server.stdin.close()
                server.wait(timeout=1)
            except (BrokenPipeError, subprocess.TimeoutExpired):
                server.kill()


def normalize(result):
    buckets = result.get("rateLimitsByLimitId")
    if buckets is not None and not isinstance(buckets, dict):
        raise UsageError("parse error")
    if buckets:
        limits = buckets.get("codex")
        if limits is None:
            return {}
    else:
        limits = result.get("rateLimits")
    if not isinstance(limits, dict):
        raise UsageError("parse error")
    if limits.get("limitId") not in (None, "codex"):
        return {}

    data = {}
    for key in ("primary", "secondary"):
        window = limits.get(key)
        if window is None:
            continue
        if not isinstance(window, dict):
            raise UsageError("parse error")
        minutes = window.get("windowDurationMins")
        if type(minutes) is not int or minutes not in WINDOWS:
            continue
        used = window.get("usedPercent")
        if type(used) is not int or not 0 <= used <= 100:
            raise UsageError("parse error")
        reading = {"utilization": used}
        reset = window.get("resetsAt")
        if type(reset) is int and reset > 0:
            try:
                reading["resets_at"] = datetime.fromtimestamp(reset, timezone.utc).isoformat()
            except (OverflowError, OSError, ValueError):
                pass  # The percentage is still usable without a reset.
        data[WINDOWS[minutes]] = reading
    return data


def mock_usage(now):
    def next_reset(hours):
        seconds = hours * 3600
        boundary = (int(now.timestamp()) // seconds + 1) * seconds
        return datetime.fromtimestamp(boundary, timezone.utc).isoformat()

    return {
        "five_hour": {"utilization": 47, "resets_at": next_reset(5)},
        "seven_day": {"utilization": 82, "resets_at": next_reset(7 * 24)},
    }


def fetch_usage():
    scenario = os.getenv("CODEX_USAGE_MOCK")
    # Only the source tree has package/ next to the project's package.json.
    package = Path(__file__).parent.parent.parent
    if not scenario or package.name != "package" or not (package.parent / "package.json").is_file():
        return normalize(read_limits())
    if scenario == "empty":
        return {}
    if scenario == "rate_limit":
        return {"error": "http_429"}
    if scenario == "loading":
        time.sleep(5)
    if scenario in ("success", "loading"):
        return mock_usage(datetime.now(timezone.utc))
    return {"error": "mock_error"}


def main():
    try:
        data = fetch_usage()
    except UsageError as error:
        data = {"error": str(error)}
    except FileNotFoundError:
        data = {"error": "missing_cli"}
    except OSError:
        data = {"error": "codex_error"}
    except ValueError:
        data = {"error": "parse error"}
    print(json.dumps(data))


if __name__ == "__main__":
    main()
