"""Shared helpers for the hermetic configuration tests.

Everything here uses the standard library only: no Xcode, no network, no CocoaPods.
The helpers are deliberately small so tests can also prove they notice a broken
copy of a config file staged under ``tmp_path``.
"""

from __future__ import annotations

import plistlib
import re
import shutil
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

PLIST_FILES = (
    "GPSLogger/Info.plist",
    "GPSLogger/Settings.bundle/Root.plist",
    "Overland.entitlements",
    "GPSLogger/GPSLogger.entitlements",
)

STAGED_FILES = PLIST_FILES + (
    "Podfile",
    "Podfile.lock",
    "ci_scripts/ci_post_clone.sh",
    "Overland.xcodeproj/project.pbxproj",
)


@pytest.fixture
def staged(tmp_path: Path) -> Path:
    """A private copy of the config files so tests can mutate them safely."""
    for relative in STAGED_FILES:
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / relative, destination)
    shutil.copytree(REPO_ROOT / "Fonts", tmp_path / "Fonts")
    return tmp_path


def load_plist(path: Path) -> dict:
    with path.open("rb") as handle:
        return plistlib.load(handle)


def lock_field(text: str, name: str) -> str:
    """Read a single ``NAME: value`` field from Podfile.lock."""
    match = re.search(rf"^{re.escape(name)}:\s*(\S+)\s*$", text, re.MULTILINE)
    if not match:
        raise AssertionError(f"Podfile.lock is missing the {name} field")
    return match.group(1)


def section(text: str, header: str) -> str:
    """Return the indented body of a named Podfile.lock section."""
    lines = text.splitlines()
    try:
        start = lines.index(f"{header}:")
    except ValueError:
        raise AssertionError(f"Podfile.lock is missing the {header} section") from None
    for end in range(start + 1, len(lines)):
        if lines[end] and not lines[end][0].isspace():
            return "\n".join(lines[start + 1 : end])
    return "\n".join(lines[start + 1 :])


def podfile_pods(text: str) -> dict[str, str]:
    """Pinned ``pod 'Name', 'version'`` declarations in a Podfile."""
    pods: dict[str, str] = {}
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        match = re.match(r"""\s*pod\s+['"]([^'"]+)['"]\s*,\s*['"]([^'"]+)['"]""", line)
        if match:
            pods[match.group(1)] = match.group(2)
    return pods


def lock_dependencies(text: str) -> dict[str, str]:
    """Pinned entries in the DEPENDENCIES section of Podfile.lock."""
    dependencies: dict[str, str] = {}
    for line in section(text, "DEPENDENCIES").splitlines():
        match = re.match(r"\s*-\s+(\S+)\s+\(=\s*([^)]+)\)", line)
        if match:
            dependencies[match.group(1)] = match.group(2)
    return dependencies


def lock_checksums(text: str) -> dict[str, str]:
    checksums: dict[str, str] = {}
    for line in section(text, "SPEC CHECKSUMS").splitlines():
        match = re.match(r"\s*(?:-\s+)?(\S+):\s+([0-9a-fA-F]+)\s*$", line)
        if match:
            checksums[match.group(1)] = match.group(2)
    return checksums


def missing_fonts(info: dict, root: Path) -> list[str]:
    return [name for name in info.get("UIAppFonts", []) if not (root / "Fonts" / name).is_file()]


def missing_storyboards(info: dict, root: Path) -> list[str]:
    names = [info["UIMainStoryboardFile"], info["UILaunchStoryboardName"]]
    for configuration in info.get("UIApplicationSceneManifest", {}).get(
        "UISceneConfigurations", {}
    ).values():
        for item in configuration:
            if item.get("UISceneStoryboardFile"):
                names.append(item["UISceneStoryboardFile"])
    return [name for name in names if not (root / "GPSLogger" / "Base.lproj" / f"{name}.storyboard").is_file()]


def signing_entitlements(pbxproj: Path) -> list[str]:
    return re.findall(r"CODE_SIGN_ENTITLEMENTS\s*=\s*([^;\s]+)", pbxproj.read_text())
