"""dataroot.py: innot's folders beside an installation outside Program Files (the tester's D:\\innot, planning.md 0.3).

The tester's C: is reset at every boot and only D: lasts, so innot is installed to D:\\innot and keeps everything it
writes in D:\\innot-data: home (the profile), runs (the requests), facility (labt's policy, usage, certificate).
Until 2026.12.18.2 innot-start.cmd set INNOT_HOME, INNOT_OUT and INNOT_FACILITY for that; since 2026.12.18.3 every
innot process sets them itself on import (package __init__), so the shortcut "innot session" in D:\\innot (and the
setup's own) open the session with the same folders, and so does an administrator's admin page.

An installation is portable here when its Python is <install>\\python with <install>\\bin beside it (the setup's
layout) and <install> is not under Program Files. A variable already set wins (a test, a person's choice).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

VARS = (("INNOT_HOME", "home"), ("INNOT_OUT", "runs"), ("INNOT_FACILITY", "facility"))


def installation(prefix: str | None = None) -> Path | None:
    """The setup's install folder this Python runs from (<install>\\python), or None (a pip install, a venv)."""
    py = Path(prefix or sys.prefix)
    inst = py.parent
    if py.name.lower() == "python" and (inst / "bin").is_dir():
        return inst
    return None


def _program_files() -> list[str]:
    out = []
    for var in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432"):
        v = os.environ.get(var)
        if v:
            out.append(os.path.normcase(os.path.abspath(v)))
    return out or [os.path.normcase(r"C:\Program Files")]


def portable(prefix: str | None = None) -> Path | None:
    """The install folder when it is outside Program Files (D:\\innot), else None."""
    inst = installation(prefix)
    if inst is None:
        return None
    here = os.path.normcase(os.path.abspath(str(inst)))
    if any(here == pf or here.startswith(pf + os.sep) for pf in _program_files()):
        return None
    return inst


def data_folder(inst: Path) -> Path:
    """D:\\innot -> D:\\innot-data."""
    return inst.with_name(inst.name + "-data")


def apply(prefix: str | None = None, environ=None) -> dict:
    """Set innot's folder variables for a portable installation (each one not already set), then make the folders
    (not the facility's), each by itself. Returns what it set ({} elsewhere). Never fails."""
    env = os.environ if environ is None else environ
    try:
        inst = portable(prefix)
        if inst is None:
            return {}
        data = data_folder(inst)
    except Exception:  # noqa: BLE001
        return {}
    done = {}
    for var, sub in VARS:                                   # every variable first: a folder that cannot be made
        if not (env.get(var) or "").strip():                # leaves the others set (CI, 2026-12-18)
            env[var] = str(data / sub)
            done[var] = env[var]
    for var, _ in VARS:
        if var == "INNOT_FACILITY":                         # made by `innot admin init`
            continue
        try:
            Path(env[var]).mkdir(parents=True, exist_ok=True)
        except OSError:
            pass                                            # innot says so where it writes
    return done
