"""Podfile / Podfile.lock consistency checks."""

from __future__ import annotations

import re

from conftest import (
    REPO_ROOT,
    lock_checksums,
    lock_dependencies,
    lock_field,
    podfile_pods,
)


def test_podfile_pins_match_lock_dependencies() -> None:
    podfile = (REPO_ROOT / "Podfile").read_text()
    lock = (REPO_ROOT / "Podfile.lock").read_text()
    declared = podfile_pods(podfile)
    locked = lock_dependencies(lock)
    assert declared, "Podfile has no pinned pods to check"
    assert declared == locked


def test_lock_has_checksums_and_tool_versions() -> None:
    lock = (REPO_ROOT / "Podfile.lock").read_text()
    declared = podfile_pods((REPO_ROOT / "Podfile").read_text())
    checksums = lock_checksums(lock)
    assert set(checksums) == set(declared)
    assert all(re.fullmatch(r"[0-9a-f]{40}", value) for value in checksums.values())
    assert re.fullmatch(r"[0-9a-f]{40}", lock_field(lock, "PODFILE CHECKSUM"))
    assert re.fullmatch(r"\d+\.\d+\.\d+", lock_field(lock, "COCOAPODS"))


def test_version_drift_is_detected(staged) -> None:
    """Changing a locked version in a private copy must break consistency."""
    lock_path = staged / "Podfile.lock"
    lock_path.write_text(lock_path.read_text().replace("FMDB (= 2.7.5)", "FMDB (= 9.9.9)"))
    declared = podfile_pods((staged / "Podfile").read_text())
    assert declared != lock_dependencies(lock_path.read_text())


def test_missing_lock_section_is_detected(staged) -> None:
    lock_path = staged / "Podfile.lock"
    lock_path.write_text(lock_path.read_text().replace("DEPENDENCIES:", "NO_DEPENDENCIES:"))
    try:
        lock_dependencies(lock_path.read_text())
    except AssertionError as error:
        assert "DEPENDENCIES" in str(error)
    else:
        raise AssertionError("missing DEPENDENCIES section was not detected")
