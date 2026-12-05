"""Resource path resolution for both source runs and frozen PyInstaller bundles."""

from __future__ import annotations

import sys
from pathlib import Path


def is_frozen() -> bool:
    """Return True when running inside a PyInstaller frozen executable."""
    return bool(getattr(sys, "frozen", False)) and hasattr(sys, "_MEIPASS")


def get_bundle_root() -> Path:
    """Return the root directory containing bundled top-level assets (e.g. USER_GUIDE.md, assets/)."""
    if is_frozen():
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    # src/molsiv_designer/resources.py -> parents[2] is repository root
    return Path(__file__).resolve().parents[2]


def get_package_dir() -> Path:
    """Return the molsiv_designer package directory (works in both dev and frozen modes)."""
    if is_frozen():
        candidate = Path(sys._MEIPASS) / "molsiv_designer"  # type: ignore[attr-defined]
        if candidate.exists():
            return candidate
    return Path(__file__).resolve().parent


def get_data_dir() -> Path:
    """Return the directory containing components.json and sieves.json."""
    return get_package_dir() / "data"


def get_reports_dir() -> Path:
    """Return the directory containing template.html.j2."""
    return get_package_dir() / "reports"


def get_user_guide_path() -> Path:
    """Locate USER_GUIDE.md across frozen bundle, executable folder, and source tree."""
    candidates = [
        get_bundle_root() / "USER_GUIDE.md",
        Path(sys.executable).resolve().parent / "USER_GUIDE.md",
        Path(__file__).resolve().parents[2] / "USER_GUIDE.md",
    ]
    for path in candidates:
        if path.exists():
            return path
    return candidates[0]


def get_app_icon_path() -> Path:
    """Locate the application icon (.ico) across frozen bundle and source tree."""
    candidates = [
        get_bundle_root() / "assets" / "molsiv_designer.ico",
        Path(sys.executable).resolve().parent / "assets" / "molsiv_designer.ico",
        Path(__file__).resolve().parents[2] / "assets" / "molsiv_designer.ico",
    ]
    for path in candidates:
        if path.exists():
            return path
    return candidates[0]
