"""Hermetic trip-mode -> template-image contract for auto-collect (R58).

``+[GLManager GLTripModes]`` is a pure helper: it returns the fixed ordered list
of trip-mode strings defined by the ``GLTripMode*`` constants in GLManager.h.
SceneDelegate.m feeds each such string to ``iconWithTemplateImageName:`` for
home-screen quick actions, so every mode must name an existing asset-catalog
imageset configured as a template image.

This pins that contract from committed text/JSON plus in-memory and tmp_path
fixtures only: no Xcode, simulator, network, credential or live-state access.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / "GPSLogger" / "GLManager.h"
IMPL = ROOT / "GPSLogger" / "GLManager.m"
SCENE = ROOT / "GPSLogger" / "SceneDelegate.m"
CATALOG = ROOT / "GPSLogger" / "Assets.xcassets"

CONST_RE = re.compile(r'GLTripMode(\w+)\s*=\s*@"([a-z]+)"\s*;')
ARRAY_RE = re.compile(r"_tripModes\s*=\s*@\[(.*?)\];", re.DOTALL)


def mode_constants(header_text: str) -> dict[str, str]:
    """Map each GLManager.h GLTripModeX constant to its lowercase value."""
    result = dict(CONST_RE.findall(header_text))
    assert result, "no GLTripMode value constants found in GLManager.h"
    return result


def gl_trip_modes(impl_text: str, constants: dict[str, str]) -> list[str]:
    """Resolve the pure +[GLManager GLTripModes] array to its string values."""
    match = ARRAY_RE.search(impl_text)
    assert match, "GLTripModes array literal not found in GLManager.m"
    tokens = [token.strip() for token in match.group(1).split(",") if token.strip()]
    assert tokens, "GLTripModes array is empty"
    modes: list[str] = []
    for token in tokens:
        assert token.startswith("GLTripMode"), f"unexpected token in GLTripModes: {token}"
        name = token[len("GLTripMode") :]
        assert name in constants, f"unresolved trip-mode constant: {token}"
        modes.append(constants[name])
    return modes


def template_imageset(catalog: Path, mode: str) -> Path:
    return catalog / f"{mode}.imageset" / "Contents.json"


def is_template_imageset(document: dict) -> bool:
    return document.get("properties", {}).get("template-rendering-intent") == "template"


def test_gl_trip_modes_resolve_to_distinct_known_constants() -> None:
    constants = mode_constants(HEADER.read_text())
    modes = gl_trip_modes(IMPL.read_text(), constants)
    assert len(modes) == 15, f"unexpected trip-mode count: {len(modes)}"
    assert len(set(modes)) == len(modes), "duplicate trip modes"
    assert set(modes).issubset(set(constants.values()))
    assert modes[0] == "walk" and modes[-1] == "scooter"


def test_quick_actions_use_mode_strings_as_template_image_names() -> None:
    assert "iconWithTemplateImageName:obj" in SCENE.read_text()


def test_each_trip_mode_has_a_template_imageset_with_image_files() -> None:
    constants = mode_constants(HEADER.read_text())
    modes = gl_trip_modes(IMPL.read_text(), constants)
    for mode in modes:
        path = template_imageset(CATALOG, mode)
        assert path.is_file(), f"no imageset for trip mode {mode!r}"
        document = json.loads(path.read_text())
        assert is_template_imageset(document), f"{mode} is not a template image"
        filenames = [item["filename"] for item in document["images"] if "filename" in item]
        assert filenames, f"{mode} imageset has no image files"


def test_unknown_mode_constant_fails_closed(tmp_path: Path) -> None:
    """A renamed constant in a private copy must be detected, not skipped."""
    constants = mode_constants(HEADER.read_text())
    mutated = tmp_path / "GLManager.m"
    mutated.write_text(IMPL.read_text().replace("GLTripModeWalk,", "GLTripModeFoot,"))
    with pytest.raises(AssertionError, match="unresolved trip-mode constant"):
        gl_trip_modes(mutated.read_text(), constants)
