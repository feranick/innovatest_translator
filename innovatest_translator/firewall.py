"""firewall.py: the session's port opened at the session's start, on a PC whose C: forgets it at every boot.

On the tester (planning.md 0.3) a firewall rule lasts until the next reboot. The setup adds labt's rule (since labt
2026.12.18.2: every network category, tied to this setup's pythonw.exe and python.exe, earlier rules for them removed
first); after a reboot it is gone. So `innot session`, on a portable installation (dataroot.portable: D:\\innot) with a
facility, asks for the same rules when labt finds the port not open to other computers (no rule, a rule not covering
this PC's network, or a block rule winning): one UAC prompt, at most once per boot (a marker in the temporary folder,
itself reset at the boot). The session goes on whatever the answer: without the rule it runs for this PC only.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from lab_translator import tls

RULE = "innot session"
MARKER = "innot-firewall-asked"


def port() -> int:
    from .facility import INSTRUMENT
    return int(INSTRUMENT.port)


def commands(programs, p: int | None = None) -> list[str]:
    """labt's commands, the same the setup runs: earlier inbound rules for the programs, then the rule for each."""
    return tls.firewall_commands(RULE, p or port(), programs)


def problem(programs, p: int | None = None) -> str | None:
    """What stops other computers, in labt's words ("": nothing; None: cannot tell)."""
    st = tls.firewall_status(p or port(), (RULE,), programs)
    if st is None:
        ok = tls.firewall_rule_present(p or port(), (RULE,), programs)
        return None if ok is None else ("" if ok else "no firewall rule allows the port")
    return tls.firewall_problem(st)


def marker() -> Path:
    return Path(tempfile.gettempdir()) / MARKER


def ensure() -> dict:
    """At the session's start: ask for the rule when it is needed (portable installation, facility, Windows).
    Returns what happened, for the log; never raises."""
    try:
        from . import config, dataroot
        if os.name != "nt" or dataroot.portable() is None:
            return {"asked": False, "why": "not a portable installation on Windows"}
        if not config.facility_active():
            return {"asked": False, "why": "no facility: the session is for this PC only"}
        programs = tls.setup_programs()
        why = problem(programs)
        if why == "":
            return {"asked": False, "why": "the port is open to other computers"}
        m = marker()
        if m.exists():
            return {"asked": False, "why": f"asked once since this boot ({why or 'cannot tell'})"}
        m.write_text("asked\n", encoding="utf-8")
        args = '/c "' + " & ".join(commands(programs)) + '"'
        import ctypes
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", args, None, 0)   # 0: no window
        return {"asked": True, "because": why or "cannot tell", "accepted": rc > 32, "code": rc}
    except Exception as ex:  # noqa: BLE001
        return {"asked": False, "why": f"{type(ex).__name__}: {ex}"}
