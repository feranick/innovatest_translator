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
FAST_S = 10             # a read this quick ends the slow start (2026-12-18: about 90 s each after a boot, then 0.8 s)
WARM_MAX_S = 900        # read again for at most this long; a "reading" record older than this is not believed
READ_TIMEOUT_S = 180    # the first read may be slow; nobody waits for it
RETRY_S = 5.0           # minimum spacing between retries when a first read fails quickly
MAX_READS = 20          # cap warm-up entries kept in session_start.json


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


def warm(link=None, fast_s: float = FAST_S, max_s: float = WARM_MAX_S, retry_s: float = RETRY_S) -> dict:
    """First reads until one is quick (2026.12.18.8): after a boot each read of Impressions took about 90 s for some
    minutes (14:36: 91.69 s, then 90.76 s; 0.79 s at 14:44). Recorded as it goes: {"state": "reading" | "done" |
    "gave up", "since", "reads": [...]}; while "reading", requests are refused at once (reading())."""
    since = time.time()
    t0 = time.monotonic()
    rec = {"state": "reading", "since": since, "reads": []}
    _write(first_read=rec)
    if link is None:
        from .bridge import Link
        link = Link()
    while True:
        r = first_read(link)
        rec["reads"].append(r)
        if len(rec["reads"]) > MAX_READS:
            rec["reads"] = rec["reads"][-MAX_READS:]
        if "error" not in r and r.get("seconds", 1e9) < fast_s:
            rec["state"] = "done"
        elif time.monotonic() - t0 >= max_s or r.get("bridge_after_s") is None:
            rec["state"] = "gave up"
        _write(first_read=rec)
        if rec["state"] != "reading":
            return rec
        wait = retry_s - float(r.get("seconds") or 0.0)
        remaining = max_s - (time.monotonic() - t0)
        if wait > 0:
            if wait >= remaining:
                rec["state"] = "gave up"
                _write(first_read=rec)
                return rec
            time.sleep(wait)
        if time.monotonic() - t0 >= max_s:
            rec["state"] = "gave up"
            _write(first_read=rec)
            return rec


def reading(rec: dict | None = None, now: float | None = None) -> str:
    """While the session's first reads go on: why a request waits, in words ("" otherwise)."""
    rec = (rec if rec is not None else (read() or {})).get("first_read") or {}
    since = rec.get("since")
    now = time.time() if now is None else now
    if rec.get("state") != "reading" or not since or now - float(since) > WARM_MAX_S + 60:
        return ""
    reads = rec.get("reads") or []
    last = f"; the last took {reads[-1]['seconds']:.0f} s" if reads and reads[-1].get("seconds") else ""
    return (f"innot is still on its first reads of Impressions since the session started at "
            f"{time.strftime('%H:%M', time.localtime(float(since)))} (after a boot each read takes about 90 s for "
            f"some minutes{last}): try again in a few minutes")


def begin(firewall: dict | None, delay_s: float = DELAY_S, link=None) -> threading.Thread | None:
    """Record the start and the firewall's answer; read the screen in the background until a read is quick (not
    simulated)."""
    _write(started=time.strftime("%Y-%m-%d %H:%M:%S"), version=__version__, firewall=firewall,
           first_read=None if config.simulated() else {"state": "reading", "since": time.time(), "reads": []})
    if config.simulated():
        return None

    def run():
        time.sleep(delay_s)
        warm(link)

    t = threading.Thread(target=run, name="innot first reads", daemon=True)
    t.start()
    return t
