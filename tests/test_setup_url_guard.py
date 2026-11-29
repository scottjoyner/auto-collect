"""Hermetic regression tests for the overland://setup URL handler.

These only read source files from the checkout: no Xcode, simulator, network,
or CocoaPods is needed.
"""

from __future__ import annotations

import re
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "GPSLogger" / "SceneDelegate.m"


def setup_handler() -> str:
    source = SOURCE.read_text(encoding="utf-8")
    match = re.search(
        r"- \(void\)scene:\(UIScene \*\)scene openURLContexts:.*?^\}",
        source,
        re.MULTILINE | re.DOTALL,
    )
    assert match, "openURLContexts handler not found in SceneDelegate.m"
    return match.group(0)


def test_setup_handler_does_not_log_the_access_token() -> None:
    handler = setup_handler()
    calls = re.findall(r"NSLog\([^;]*;", handler)
    assert calls, "expected at least one log statement in the setup handler"
    for call in calls:
        assert not re.search(r"\btoken\b", call, re.IGNORECASE), (
            f"access token may be logged: {call}"
        )


def test_setup_handler_rejects_incomplete_urls_before_saving() -> None:
    handler = setup_handler()
    guard = re.search(
        r"if \(endpoint\.length == 0 \|\| token\.length == 0 \|\| "
        r"deviceId\.length == 0\) \{.*?return;",
        handler,
        re.DOTALL,
    )
    assert guard, "setup handler must require url, token and device_id"
    assert handler.index(guard.group(0)) < handler.index("saveNewAPIEndpoint")
