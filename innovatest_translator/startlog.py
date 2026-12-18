"""startlog.py: what `innot session` found when it started, and Impressions' screen read once, early.

At the tester (2026-12-18, after a reboot) the first read of Impressions' dialogs got no answer within 40 s, and the
reads after it took 1-2 s; the first request was refused on it (a failed read counts as a dialog). So the session
reads the dialogs once through its own bridge a few seconds after it starts: that slow first read happens then, not in
someone's first request (2026.12.18.7: once the bridge's heartbeat is fresh). What it found goes to <home>\\session_start.json, with the firewall step's answer
(firewall.ensure), and the `diagnostics` kind shows it (Impressions.snapshot's `session_start`).
"""
from __future__ import annotations

import threading
import time

from lab_translator import store

from . import __version__, config

DELAY_S = 2             # then wait for the bridge's heartbeat (it starts with the window)
BRIDGE_WAIT_S = 120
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


def wait_for_bridge(link, wait_s: float = BRIDGE_WAIT_S, step_s: float = 1.0) -> float | None:
    """Seconds until the bridge's heartbeat is fresh (None: not within wait_s). 2026.12.18.6 read after 5 s, before
    the window's bridge ran, and failed at once (its heartbeat from the session before the reboot)."""
    t0 = time.monotonic()
    while True:
        try:
            if link.heartbeat().get("alive"):
                return round(time.monotonic() - t0, 2)
        except Exception:  # noqa: BLE001
            pass
        if time.monotonic() - t0 >= wait_s:
            return None
        time.sleep(step_s)


def first_read(link=None, wait_s: float = BRIDGE_WAIT_S) -> dict:
    """Once the bridge runs, its dialogs verb, timed: {"bridge_after_s", "seconds", "dialogs" or "error"}."""
    if link is None:
        from .bridge import Link
        link = Link()
    waited = wait_for_bridge(link, wait_s)
    if waited is None:
        return {"bridge_after_s": None, "error": f"the bridge did not start within {wait_s:.0f} s"}
    t0 = time.monotonic()
    try:
        d = link.call("dialogs", timeout_s=READ_TIMEOUT_S).get("dialogs")
        return {"bridge_after_s": waited, "seconds": round(time.monotonic() - t0, 2), "dialogs": d}
    except Exception as ex:  # noqa: BLE001
        return {"bridge_after_s": waited, "seconds": round(time.monotonic() - t0, 2),
                "error": f"{type(ex).__name__}: {ex}"}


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
