"""
Deployment-safe path resolution.

Works in three modes:
- Running from source (python main.py)
- PyInstaller onedir build
- PyInstaller onefile build (resources unpack to a temp dir; user data
  must live next to the executable, never in the temp dir)
"""

from __future__ import annotations

import os
import sys

_FROZEN = getattr(sys, "frozen", False)


def _project_dir() -> str:
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(relative: str) -> str:
    """Path for read-only bundled resources (config files, templates)."""
    if _FROZEN:
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = _project_dir()
    return os.path.join(base, relative)


def data_path(relative: str) -> str:
    """Path for writable user data (users.json, databases, prefs, models).

    When frozen, files live next to the executable so they persist
    between runs and across app updates.
    """
    if _FROZEN:
        base = os.path.dirname(sys.executable)
    else:
        base = _project_dir()
    path = os.path.join(base, relative)
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    return path
