"""Offline contract over committed auto-collect files (R25).

Read-only, stdlib-only checks: the files named here must be tracked by git,
present, non-empty and parseable as property lists / asset-catalog JSON, with a
few identity and closed-shape values pinned. No network, credential, service,
database, model load or subprocess other than local ``git ls-files`` is used.
"""

from __future__ import annotations

import json
import os
import plistlib
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = "GPSLogger/Assets.xcassets"

REQUIRED_COMMITTED_FILES = (
    "GPSLogger/Info.plist",
    "GPSLogger/GPSLogger.entitlements",
    "Overland.entitlements",
    "GPSLogger/Settings.bundle/Root.plist",
    "GPSLogger/Tips.storekit",
    f"{ASSET_ROOT}/Contents.json",
    f"{ASSET_ROOT}/AppIcon.appiconset/Contents.json",
    "Podfile.lock",
    "ci_scripts/ci_post_clone.sh",
)

PINNED_APP_FONTS = frozenset({
    "OpenSans-Light.ttf",
    "OpenSansCondensed-Bold.ttf",
    "OpenSansCondensed-Light.ttf",
})
PINNED_OVERLAND_ENTITLEMENTS = frozenset({
    "com.apple.developer.networking.wifi-info",
    "com.apple.developer.siri",
})


def committed_paths() -> set[str]:
    """Return the tracked-path set using a local, read-only git command."""
    proc = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=REPO_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    return {p for p in proc.stdout.decode("utf-8").split("\0") if p}


def load_plist_dict(path: Path) -> dict:
    try:
        with path.open("rb") as handle:
            data = plistlib.load(handle)
    except Exception as exc:
        raise ValueError(f"not a readable property list: {path.name}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"property list root is not a dict: {path.name}")
    return data


def load_json_object(path: Path) -> dict:
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (ValueError, OSError) as exc:
        raise ValueError(f"not readable JSON: {path.name}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"JSON root is not an object: {path.name}")
    return data


def asset_catalog_sections(document: dict) -> tuple[list, ...]:
    """Validate the Xcode asset-catalog envelope without fetching anything.

    ``images``/``colors`` are arrays of entries; ``properties`` is an object.
    The catalog root legitimately contains only ``info``.
    """
    info = document.get("info")
    if not isinstance(info, dict):
        raise ValueError("asset catalog lacks an 'info' object")
    if info.get("author") != "xcode" or info.get("version") != 1:
        raise ValueError("asset catalog 'info' must be Xcode v1")
    known = set(document) - {"info"}
    if not known.issubset({"images", "colors", "properties"}):
        raise ValueError("asset catalog has an unrecognized section")
    for key in ("images", "colors"):
        if key in document and not isinstance(document[key], list):
            raise ValueError(f"asset catalog '{key}' is not a list")
    if "properties" in document and not isinstance(document["properties"], dict):
        raise ValueError("asset catalog 'properties' is not an object")
    return tuple(document[key] for key in ("images", "colors", "properties") if key in document)


class CommittedFilesOfflineContract(unittest.TestCase):
    def test_required_files_are_committed_and_nonempty(self) -> None:
        tracked = committed_paths()
        for relative in REQUIRED_COMMITTED_FILES:
            with self.subTest(path=relative):
                self.assertIn(relative, tracked)
                path = REPO_ROOT / relative
                self.assertTrue(path.is_file(), f"missing committed file: {relative}")
                self.assertGreater(path.stat().st_size, 0, f"empty committed file: {relative}")

    def test_all_committed_plists_parse_offline(self) -> None:
        plists = sorted(
            p for p in committed_paths()
            if p.endswith(".plist") or p.endswith(".entitlements")
        )
        self.assertGreaterEqual(len(plists), 4)
        for relative in plists:
            with self.subTest(path=relative):
                self.assertIsInstance(load_plist_dict(REPO_ROOT / relative), dict)

    def test_info_plist_identity_and_capabilities_are_pinned(self) -> None:
        info = load_plist_dict(REPO_ROOT / "GPSLogger/Info.plist")
        self.assertEqual(info["CFBundleDisplayName"], "Overland")
        self.assertEqual(info["CFBundleIdentifier"], "$(PRODUCT_BUNDLE_IDENTIFIER)")
        self.assertTrue(info["CFBundleShortVersionString"])
        self.assertIn("location", info["UIBackgroundModes"])
        self.assertEqual(frozenset(info["UIAppFonts"]), PINNED_APP_FONTS)
        url_types = info["CFBundleURLTypes"]
        self.assertEqual(len(url_types), 1)
        self.assertEqual(url_types[0]["CFBundleURLSchemes"], ["overland"])

    def test_entitlements_have_closed_shape(self) -> None:
        overland = load_plist_dict(REPO_ROOT / "Overland.entitlements")
        self.assertEqual(frozenset(overland), PINNED_OVERLAND_ENTITLEMENTS)
        self.assertTrue(all(value is True for value in overland.values()))
        app = load_plist_dict(REPO_ROOT / "GPSLogger/GPSLogger.entitlements")
        self.assertEqual(app, {})

    def test_committed_asset_catalogs_have_valid_envelope(self) -> None:
        catalogs = sorted(
            p for p in committed_paths()
            if p.startswith(ASSET_ROOT + "/") and p.endswith("/Contents.json")
        )
        self.assertGreaterEqual(len(catalogs), 5)
        for relative in catalogs:
            with self.subTest(path=relative):
                document = load_json_object(REPO_ROOT / relative)
                sections = asset_catalog_sections(document)
                if relative != f"{ASSET_ROOT}/Contents.json":
                    self.assertTrue(sections, f"leaf catalog without entries: {relative}")

    def test_negative_controls_reject_malformed_committed_shapes(self) -> None:
        tmp_root = os.environ.get("TMPDIR", "")
        self.assertTrue(
            tmp_root.startswith("/media/scott/SSD_4TB/opencode-scratch"),
            "TMPDIR must be the mandated SSD scratch tree",
        )
        with tempfile.TemporaryDirectory(prefix="r25-contract-", dir=tmp_root) as tmp:
            bad_plist = Path(tmp) / "bad.plist"
            bad_plist.write_bytes(b"not a property list")
            with self.assertRaises(ValueError):
                load_plist_dict(bad_plist)

            bad_json = Path(tmp) / "bad.json"
            bad_json.write_text("[1, 2, 3]", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_json_object(bad_json)

            with self.assertRaises(ValueError):
                asset_catalog_sections({"info": {"author": "other", "version": 2}})
            with self.assertRaises(ValueError):
                asset_catalog_sections({"images": []})
            with self.assertRaises(ValueError):
                asset_catalog_sections({"info": {"author": "xcode", "version": 1}, "properties": []})


if __name__ == "__main__":
    unittest.main()
