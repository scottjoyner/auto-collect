"""Configuration invariants for the Overland iOS app (no Xcode required)."""

from __future__ import annotations

import os

import plistlib
import pytest
from xml.parsers.expat import ExpatError

from conftest import (
    PLIST_FILES,
    REPO_ROOT,
    load_plist,
    missing_fonts,
    missing_storyboards,
    signing_entitlements,
)


@pytest.mark.parametrize("relative", PLIST_FILES)
def test_plist_parses(relative: str) -> None:
    assert isinstance(load_plist(REPO_ROOT / relative), dict)


def test_plist_errors_are_detected(staged) -> None:
    """A malformed copy must fail, so a passing parse test means something."""
    broken = staged / "GPSLogger" / "Info.plist"
    broken.write_bytes(b"<plist><dict><key>broken</key>")  # truncated XML
    with pytest.raises((plistlib.InvalidFileException, ExpatError, ValueError)):
        load_plist(broken)


def test_info_plist_required_keys() -> None:
    info = load_plist(REPO_ROOT / "GPSLogger" / "Info.plist")
    assert info["CFBundlePackageType"] == "APPL"
    assert info["CFBundleDisplayName"] == "Overland"
    assert info["CFBundleInfoDictionaryVersion"] == "6.0"
    assert info["CFBundleShortVersionString"]
    assert info["CFBundleVersion"].isdigit()
    assert "location" in info["UIBackgroundModes"]
    assert "overland" in info["CFBundleURLTypes"][0]["CFBundleURLSchemes"]
    descriptions = [
        "NSLocationAlwaysAndWhenInUseUsageDescription",
        "NSLocationWhenInUseUsageDescription",
        "NSMotionUsageDescription",
    ]
    assert all(isinstance(info[key], str) and info[key] for key in descriptions)


def test_info_plist_assets_exist() -> None:
    info = load_plist(REPO_ROOT / "GPSLogger" / "Info.plist")
    assert info["UIAppFonts"], "no fonts declared"
    assert missing_fonts(info, REPO_ROOT) == []
    assert missing_storyboards(info, REPO_ROOT) == []


def test_missing_asset_is_detected(staged) -> None:
    info = load_plist(staged / "GPSLogger" / "Info.plist")
    (staged / "Fonts" / info["UIAppFonts"][0]).unlink()
    assert missing_fonts(info, staged) == [info["UIAppFonts"][0]]


def test_entitlements_are_expected_set() -> None:
    production = load_plist(REPO_ROOT / "Overland.entitlements")
    assert production == {
        "com.apple.developer.networking.wifi-info": True,
        "com.apple.developer.siri": True,
    }
    assert load_plist(REPO_ROOT / "GPSLogger" / "GPSLogger.entitlements") == {}


def test_signing_entitlements_reference_real_files() -> None:
    referenced = signing_entitlements(REPO_ROOT / "Overland.xcodeproj" / "project.pbxproj")
    assert referenced, "project has no CODE_SIGN_ENTITLEMENTS setting"
    for relative in referenced:
        path = REPO_ROOT / relative
        assert path.is_file(), f"missing entitlements file: {relative}"
        assert isinstance(load_plist(path), dict)


def test_ci_script_exists_and_matches_documented_setup() -> None:
    script = REPO_ROOT / "ci_scripts" / "ci_post_clone.sh"
    assert script.is_file()
    assert os.access(script, os.X_OK), "CI script must be executable"
    contents = script.read_text()
    assert "cocoapods" in contents and "pod install" in contents
    assert "`pod install`" in (REPO_ROOT / "README.md").read_text()
