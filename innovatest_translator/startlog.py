"""startlog.py: what `innot session` found when it started, and Impressions' screen read once, early.

At the tester (2026-12-18, after a reboot) the first read of Impressions' dialogs got no answer within 40 s, and the
reads after it took 1-2 s; the first request was refused on it (a failed read counts as a dialog). So the session
reads the dialogs once through its own bridge a few seconds after it starts: that slow first read happens then, not in
someone's first request. What it found goes to <home>\\session_start.json, with the firewall step's answer
(firewall.ensure), and the `diagnostics` kind shows it (Impressions.snapshot's `session_start`).
"""
from __future__ import annotations

import threading
import time

from lab_translator import store

from . import __version__, config

DELAY_S = 5             # the bridge starts with the window
READ_TIMEOUT_S = 180    # the first read may be slow; nobody waits for it


def path():
    return config.home() / "session_start.json"


def read() -> dict | None:
    try:
        return store.read_json(path())
    except Exception:  # noqa: BLE001
        return None


def _write(**changes) -> None:
    try:
        path().parent.mkdir(parents=True, exist_ok=True)
        store.write_json(path(), {**(read() or {}), **changes})
    except Exception:  # noqa: BLE001
        pass


def first_read(link=None) -> dict:
    """The bridge's dialogs verb, timed: {"seconds", "dialogs"} or {"seconds", "error"}."""
    t0 = time.monotonic()
    try:
        if link is None:
            from .bridge import Link
            link = Link()
        d = link.call("dialogs", timeout_s=READ_TIMEOUT_S).get("dialogs")
        return {"seconds": round(time.monotonic() - t0, 2), "dialogs": d}
    except Exception as ex:  # noqa: BLE001
        return {"seconds": round(time.monotonic() - t0, 2), "error": f"{type(ex).__name__}: {ex}"}


def begin(firewall: dict | None, delay_s: float = DELAY_S, link=None) -> threading.Thread | None:
    """Record the start and the firewall's answer; read the screen once in the background (not simulated)."""
    _write(started=time.strftime("%Y-%m-%d %H:%M:%S"), version=__version__, firewall=firewall, first_read=None)
    if config.simulated():
        return None

    def run():
        time.sleep(delay_s)
        _write(first_read=first_read(link))

    t = threading.Thread(target=run, name="innot first read", daemon=True)
    t.start()
    return t
