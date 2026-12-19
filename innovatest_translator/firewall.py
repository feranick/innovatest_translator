"""firewall.py: the session's port opened at the session's start, on a PC whose C: forgets it at every boot.

On the tester (planning.md 0.3) a firewall rule lasts until the next reboot. The setup adds labt's rule (since labt
2026.12.18.2: every network category, tied to this setup's pythonw.exe and python.exe, earlier rules for them removed
first); after a reboot it is gone. So `innot session`, on a portable installation (dataroot.portable: D:\\innot) with a
facility, asks for the same rules when labt finds the port not open to other computers (no rule, a rule not covering
this PC's network, or a block rule winning): one UAC prompt, at most once per boot. The session goes on whatever the
answer: without the rule it runs for this PC only.

2026.12.18.7, from the tester's reboot at 14:14: the "asked this boot" marker was there after the reboot, so nothing was
asked and Windows' own question about pythonw.exe came instead. The marker now holds the PC's boot time (another boot:
ask again). And the ask waits for the administrator's part to finish (PowerShell's Start-Process -Verb RunAs -Wait, as
innot-start.cmd did on that PC), so the rule is in place before the session listens: Windows has nothing to ask.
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


def boot_id() -> str:
    """The PC's boot time, to the second ("": cannot tell)."""
    try:
        import psutil
        return str(int(psutil.boot_time()))
    except Exception:  # noqa: BLE001
        return ""


def asked_this_boot(m: Path | None = None, boot: str | None = None) -> bool:
    m = m or marker()
    boot = boot_id() if boot is None else boot
    try:
        return bool(boot) and m.read_text(encoding="utf-8").strip() == boot
    except OSError:
        return False


def powershell(cmds: list[str]) -> list[str]:
    """The administrator's part as PowerShell starts it, waiting for it (a Cancel on the UAC prompt: exit code 1)."""
    args = ('/c "' + " & ".join(cmds) + '"').replace("'", "''")
    return ["powershell", "-NoProfile", "-NonInteractive", "-Command",
            f"Start-Process -FilePath cmd.exe -ArgumentList '{args}' -Verb RunAs -Wait -WindowStyle Hidden"]


def ensure(timeout_s: float = 180) -> dict:
    """At the session's start: ask for the rule when it is needed (portable installation, facility, Windows), and
    wait for the answer, so the rule is there before the session listens. Returns what happened; never raises."""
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
        boot = boot_id()
        if asked_this_boot(boot=boot):
            return {"asked": False, "why": f"asked once since this boot ({why or 'cannot tell'})"}
        marker().write_text(boot + "\n", encoding="utf-8")
        import subprocess
        r = subprocess.run(powershell(commands(programs)), capture_output=True, text=True, timeout=timeout_s,
                           encoding="locale", errors="replace",            # PowerShell: the system's encoding
                           stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        after = problem(programs)
        return {"asked": True, "because": why or "cannot tell", "accepted": r.returncode == 0,
                "after": after if after is not None else "cannot tell"}
    except Exception as ex:  # noqa: BLE001
        return {"asked": False, "why": f"{type(ex).__name__}: {ex}"}
