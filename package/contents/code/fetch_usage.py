#!/usr/bin/env python3
"""Emit one synthetic usage response for the Codex Usage plasmoid."""

import json
import os
import time
from datetime import datetime, timezone


def mock_usage(now):
    def next_reset(hours):
        seconds = hours * 3600
        boundary = (int(now.timestamp()) // seconds + 1) * seconds
        return datetime.fromtimestamp(boundary, timezone.utc).isoformat()

    return {
        "five_hour": {
            "utilization": 47,
            "utilization_precise": 46.5,
            "resets_at": next_reset(5),
        },
        "seven_day": {
            "utilization": 82,
            "utilization_precise": 81.6,
            "resets_at": next_reset(7 * 24),
        },
        "extra_usage": {
            "is_enabled": True,
            "monthly_limit": 1700,
            "used_credits": 877,
            "utilization": 877 / 1700 * 100,
            "currency": "EUR",
        },
    }


def main():
    scenario = os.getenv("CODEX_USAGE_MOCK", "success")
    if scenario == "error":
        data = {"error": "mock_error"}
    elif scenario == "rate_limit":
        data = {"error": "http_429"}
    elif scenario == "empty":
        data = {}
    else:
        if scenario == "loading":
            time.sleep(5)
        data = mock_usage(datetime.now(timezone.utc))
    print(json.dumps(data))


if __name__ == "__main__":
    main()
