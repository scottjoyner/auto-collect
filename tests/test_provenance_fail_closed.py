"""Offline provenance contract for the AutoCollect fork.

Fork vs upstream: ``origin`` (scottjoyner/auto-collect) is this fork;
``upstream`` (aaronpk/Overland-iOS) is the source project.  The README's
"Upstream Overland documentation" describes the original tracker, not
features necessarily implemented here, so provenance and the boundary
between upstream docs and local changes must stay explicit.

The predicate below takes injected text: it reads no network, imports no
collection code, and triggers no I/O.  The only disk access is the caller
reading the committed README and passing it in.  These tests fail closed:
if the provenance markers vanish or are weakened, they fail rather than
silently passing.
"""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
README_PATH = REPO_ROOT / "README.md"

# Provenance facts pinned by the fork-provenance commit (64ee0f7).
_REQUIRED_MARKERS = (
    "provenance",
    "fork",
    "https://github.com/aaronpk/Overland-iOS",
    "aaron parecki",
    "apache license 2.0",
)
_UPSTREAM_CAVEAT = "distinguish those upstream features"


def provenance_documented(readme_text: str) -> bool:
    """Pure predicate over injected text; no I/O and no network."""
    lowered = readme_text.lower()
    return all(marker.lower() in lowered for marker in _REQUIRED_MARKERS)


def upstream_boundary_documented(readme_text: str) -> bool:
    """Pure predicate: README must separate upstream docs from local changes."""
    return _UPSTREAM_CAVEAT in readme_text.lower()


def test_committed_readme_pins_fork_provenance():
    """Fail closed if the committed provenance note is missing or weakened."""
    text = README_PATH.read_text(encoding="utf-8")
    assert provenance_documented(text), (
        "README.md must state that this repo is a fork of "
        "aaronpk/Overland-iOS (Aaron Parecki, Apache 2.0) with a source link"
    )


def test_committed_readme_pins_upstream_boundary():
    """Fail closed if the upstream-vs-local caveat is removed."""
    text = README_PATH.read_text(encoding="utf-8")
    assert upstream_boundary_documented(text), (
        "README.md must warn readers to distinguish upstream Overland "
        "features from changes actually implemented in this repository"
    )


def test_predicates_fail_closed_on_injected_negative_cases():
    """Negative controls: generic or empty injected text must not pass."""
    generic = "AutoCollect is a standalone original project."
    assert provenance_documented(generic) is False
    assert provenance_documented("") is False
    assert upstream_boundary_documented(generic) is False
