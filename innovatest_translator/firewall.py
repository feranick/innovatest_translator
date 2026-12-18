"""firewall.py: the session's port opened at the session's start, on a PC whose C: forgets it at every boot.

On the tester (planning.md 0.3) a firewall rule lasts until the next reboot, and its network is "Public": the
setup's rule (domain and private networks) never applied there. innot-start.cmd added a rule tied to innot's own
pythonw.exe on every network, after each boot. Since 2026.12.18.3 `innot session` does it itself, on a portable
installation (dataroot.portable: D:\\innot) with a facility: when no such rule is there, it asks Windows once for an
administrator (one UAC prompt), at most once per boot (a marker in the temporary folder, itself reset at the boot),
and goes on whatever the answer: without the rule the session still runs, for this PC only.
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
from pathlib import Path

RULE = "innot session"
PORT = 8933
MARKER = "innot-firewall-asked"


def commands(pythonw: str, port: int = PORT, rule: str = RULE) -> list[str]:
    """What the administrator's part runs: earlier rules for pythonw.exe go first (a Cancel on Windows' own question
    about it adds a block rule, which wins over an allow rule), then the rule: TCP port, inbound, to that program only,
    on every network category."""
    return [f'netsh advfirewall firewall delete rule name=all dir=in program="{pythonw}"',
            f'netsh advfirewall firewall delete rule name="{rule}"',
            f'netsh advfirewall firewall add rule name="{rule}" dir=in action=allow program="{pythonw}" '
            f'protocol=TCP localport={int(port)} profile=any']


def rule_ok(text: str, port: int = PORT) -> bool:
    """netsh's description of the rule: it allows the port, and on Public networks too ('any' is listed as
    Domain,Private,Public)."""
    return bool(re.search(rf"(?<!\d){int(port)}(?!\d)", text or "")) and "public" in (text or "").lower()


def present(port: int = PORT, rule: str = RULE) -> bool | None:
    """Whether the rule is there and covers Public networks (None: cannot tell)."""
    try:
        r = subprocess.run(["netsh", "advfirewall", "firewall", "show", "rule", f"name={rule}"],
                           capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    return r.returncode == 0 and rule_ok(r.stdout, port)


def marker() -> Path:
    return Path(tempfile.gettempdir()) / MARKER


def ensure(port: int = PORT) -> dict:
    """At the session's start: ask for the rule when it is missing (portable installation, facility, Windows).
    Returns what happened, for the log; never raises."""
    try:
        from . import config, dataroot
        inst = dataroot.portable()
        if os.name != "nt" or inst is None:
            return {"asked": False, "why": "not a portable installation on Windows"}
        if not config.facility_active():
            return {"asked": False, "why": "no facility: the session is for this PC only"}
        if present(port):
            return {"asked": False, "why": "the rule is there"}
        m = marker()
        if m.exists():
            return {"asked": False, "why": "asked once since this boot"}
        m.write_text("asked\n", encoding="utf-8")
        pythonw = str(inst / "python" / "pythonw.exe")
        args = '/c "' + " & ".join(commands(pythonw, port)) + '"'
        import ctypes
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", args, None, 0)   # 0: no window
        return {"asked": True, "accepted": rc > 32, "code": rc}
    except Exception as ex:  # noqa: BLE001
        return {"asked": False, "why": f"{type(ex).__name__}: {ex}"}
