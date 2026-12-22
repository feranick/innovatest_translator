"""bridge.py: innot's desktop-session bridge (labt's `lab_translator.bridge`), and how the rest of innot calls it.

Some instrument software answers only in the desktop session where it runs (UI Automation, DDE, an API that attaches
to the running program): not over SSH, not from a service. Then one process in that session, the bridge, does the
instrument's verbs, and everything else (innot's CLI, the MCP server, the runner, over SSH too) asks it through
files in its folder (config.bridge_dir()). GUIDE.md, "Finding the control surface". It runs in the session window
(session.py: `host()`), so a person at the PC sees it with the request and STOP, and ending the session ends it.

  innot session                      the session window with the bridge (Start > innot > innot session)
  innot bridge start | at-logon      the session window opened, minimized, in this account's desktop from
                                     anywhere, SSH too (a scheduled task, "innot session") | at each of its log-ins
  innot bridge stop                  the task removed (End session closes an open window)
  innot bridge status | ping         its heartbeat | one round trip through it
  innot bridge [--sim]               the bridge alone, in this console: tests and diagnosis

It serves `ping` (a round trip, nothing touched), `status` and `snapshot` (read in the bridge's session, from
`instrument.local()`: never `connect()`, which in a bridge translator is this bridge) from the first day, on the
simulator too, so the installer, the start from SSH and the round trip are tried
before the instrument's own verbs exist. TEMPLATE: when the probes show the instrument's software answers only in its
desktop session, add its verbs to `verbs()` (tier 0 reads, 1 sets, 2 moves; an allowance each) and have
`instrument.py`'s real `Instrument` call them through `Link`; `info()` says how the instrument is, for the heartbeat
(cheap: never a verb). When the probes work over SSH too (an SDK like phnt's), the bridge is not needed: remove this
file, the bridge's rows of the session windows, its CLI command, and its tests (the session window stays: the
request, STOP and the go-ahead at the PC).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

from . import __version__, config

TASK = "innot session"
START_HINT = ("open the session window at the PC, in the account where Impressions runs (Start > innot > "
              "innot session), or from SSH with `innot bridge start` while that account is logged on")


def verbs() -> dict:
    """What the bridge does. TEMPLATE: the instrument's own verbs join here."""
    from lab_translator import bridge
    from . import instrument

    def ping(ctx):
        return {"pong": time.time(), "version": __version__, "mode": config.mode()}

    def status(ctx):
        st = instrument.local().status()                # local: connect() would call this bridge (instront)
        ctx.publish(st)                                 # the session window has it at once
        return st

    def snapshot(ctx):
        snap = instrument.local().snapshot()           # Impressions' snapshot carries its dialogs (probes 2026-12-18)
        return {"snapshot": snap, "dialogs": snap.get("dialogs") if isinstance(snap.get("dialogs"), list)
                else instrument.local().dialogs()}

    def dialogs_verb(ctx):
        return {"dialogs": instrument.local().dialogs()}

    def read(ctx):
        return instrument.local().read(ctx.args.get("folder"), bool(ctx.args.get("pictures", True)))

    def results(ctx):
        return instrument.local().results()

    def start_state(ctx):
        from . import impressions
        return impressions.start_state(instrument.local()._pid())

    def press_start(ctx):
        return instrument.local().press_start(ctx.args.get("how") or "point")

    def start_clear(ctx):
        return instrument.local().start_clear()

    def overview_state(ctx):
        return instrument.local().overview_state()

    def set_overview(ctx):
        return instrument.local().set_overview(bool(ctx.args.get("on")))

    def overview_picture(ctx):
        return instrument.local().overview_picture(ctx.args.get("folder"), ctx.args.get("since")) or {}

    def nudge(ctx):
        a = ctx.args
        return instrument.local().nudge(str(a.get("direction") or ""), float(a.get("hold_s") or 0.15),
                                        int(a.get("times") or 1))

    def set_turret(ctx):
        return instrument.local().set_turret(str(ctx.args.get("to") or ""), ctx.args.get("now"))

    def view_double_click(ctx):
        return instrument.local().view_double_click(float(ctx.args.get("fx")), float(ctx.args.get("fy")))

    def set_method(ctx):
        return instrument.local().set_method(str(ctx.args.get("scale") or ""), ctx.args.get("archive"),
                                             ctx.args.get("archive_name"))

    def autofocus_state(ctx):
        from . import impressions
        return impressions.autofocus_state(instrument.local()._pid())

    def press_autofocus(ctx):
        from . import impressions
        return impressions.press_autofocus(instrument.local()._pid(), ctx.args.get("how") or "click")

    def start_color(ctx):
        from . import impressions
        return impressions.start_color(instrument.local()._pid())

    def autofocus_clear(ctx):
        from . import impressions
        return impressions.autofocus_clear(instrument.local()._pid())

    def live_csv(ctx):
        from . import impressions
        return impressions.live_csv(impressions.export_path(), ctx.args.get("known"))

    def turret_now(ctx):
        from . import impressions
        pid = instrument.local()._pid()
        return impressions.turret_now(None, lambda: impressions.autofocus_state(pid))

    def live_rows(ctx):
        from . import impressions
        return impressions.live_rows(impressions.export_path())

    def test_state(ctx):
        from . import impressions
        return impressions.test_state(instrument.local()._pid())

    def indentation(ctx):
        from . import impressions
        return impressions.indentation_picture(ctx.args.get("row"), ctx.args.get("folder")) or {}

    return {"ping": bridge.Verb(ping, 5, tier=0, doc="a round trip: nothing touched"),
            "status": bridge.Verb(status, 30, tier=0, doc="the instrument now, read in this session"),
            "snapshot": bridge.Verb(snapshot, 60, tier=0, doc="everything readable, and the software's dialogs"),
            "dialogs": bridge.Verb(dialogs_verb, 30, tier=0, doc="the software's open dialogs, with their words"),
            "read": bridge.Verb(read, 120, tier=0, doc="what Impressions shows, its results and pictures (read only)"),
            "results": bridge.Verb(results, 30, tier=0, doc="Impressions' RESULTS list and the scale"),
            "start_state": bridge.Verb(start_state, 30, tier=0, doc="whether START can be pressed"),
            "start_clear": bridge.Verb(start_clear, 30, tier=0, doc="START found, enabled, and what covers it"),
            "autofocus_state": bridge.Verb(autofocus_state, 30, tier=0, doc="Autofocus found and enabled"),
            "start_color": bridge.Verb(start_color, 30, tier=0, doc="START's colour on screen: blue when ready"),
            "autofocus_clear": bridge.Verb(autofocus_clear, 30, tier=0, doc="Autofocus found, enabled, what covers it"),
            "press_autofocus": bridge.Verb(press_autofocus, 20, tier=2, doc="Autofocus once (the request's go-ahead "
                                                                            "first): the head moves to focus"),
            "test_state": bridge.Verb(test_state, 30, tier=0, doc="a running test's polling: RESULTS, scale, START"),
            "live_csv": bridge.Verb(live_csv, 30, tier=0, doc="Impressions' live export: its rows and the newest"),
            "turret_now": bridge.Verb(turret_now, 30, tier=0, doc="the tool the turret has in place (innot's last "
                                      "turn, else the newest export row), checked against Autofocus"),
            "live_rows": bridge.Verb(live_rows, 30, tier=0, doc="every row of Impressions' live export: where each "
                                     "test was, its scale and time"),
            "indentation": bridge.Verb(indentation, 30, tier=0, doc="an indentation's picture copied to a request"),
            "overview_state": bridge.Verb(overview_state, 15, doc="whether Impressions' overview camera is on, and "
                                          "the stage's X and Y"),
            "set_overview": bridge.Verb(set_overview, 60, tier=2, doc="the overview camera on or off with its button "
                                        "(the stage moves), waited for until the stage is still"),
            "overview_picture": bridge.Verb(overview_picture, 60, doc="Impressions' newest Overview.bmp saved into "
                                            "the request's folder as overview.png"),
            "nudge": bridge.Verb(nudge, 100, tier=2, doc="one of Impressions' pad buttons pressed (the stage "
                                 "moves), X and Y followed until still"),
            "set_turret": bridge.Verb(set_turret, 50, tier=2, doc="an objective turned into place by a click on "
                                      "its position on Quick Controls' turret wheel; done when Autofocus is enabled"),
            "view_double_click": bridge.Verb(view_double_click, 50, tier=2, doc="a double-click on Impressions' "
                                             "view at fx, fy from the cross (the stage moves there), followed until "
                                             "still"),
            "set_method": bridge.Verb(set_method, 140, tier=2, doc="the method and scale set through Impressions' "
                                      "Method popup (the pointer moves), then read back"),
            "press_start": bridge.Verb(press_start, 20, tier=2, doc="START once: a hardness test at the current "
                                                                    "position (the request's go-ahead first)")}


def dialogs() -> list:
    """The software's open dialogs, for the bridge's refusal of tier 1-2 verbs (labt) and the heartbeat."""
    from . import instrument
    try:
        return instrument.local().dialogs()
    except (RuntimeError, NotImplementedError):          # not connected yet (TEMPLATE): nothing to refuse for
        return []


WATCH_S = 5.0                   # how often the watcher reads the instrument while the bridge is idle


def watch() -> dict:
    """What the session window shows of the instrument, read every WATCH_S by labt's watcher on its own thread,
    only while no verb runs (instront's Watch). TEMPLATE: the values a person at the PC watches (the software's
    state, live readings with their units); a verb that reads them anyway publishes them (ctx.publish), so the window
    stays live during a request."""
    from . import instrument
    return instrument.local().status()


def info() -> dict:
    """How the instrument is, for the heartbeat every few seconds; the session window shows it (session.Panel.rows,
    which never calls the instrument itself). Never a verb: it would wait behind a running one and leave the heartbeat
    stale. TEMPLATE: what the last verb found (kept by the verbs), or a check that cannot block."""
    if config.simulated():
        return {"reachable": True, "why": "simulated", "dialogs": dialogs()}
    from . import impressions                           # cheap: the process table, no window walked
    p = impressions.process()
    return {"reachable": p is not None,
            "why": f"Impressions runs (pid {p.pid})" if p else f"Impressions ({impressions.EXE}) is not running",
            "dialogs": []}                              # read by the verbs (snapshot), never here: it walks windows


def make(sim: bool | None = None, kind: str = "console"):
    from lab_translator import bridge
    if sim:
        import os
        os.environ["INNOT_MODE"] = "sim"
    folder = config.bridge_dir()
    return bridge.Bridge("innot", verbs(), folder, version=__version__, info=info, dialogs=dialogs,
                         watch=watch, every_s=WATCH_S, mode="sim" if config.simulated() else "instrument", kind=kind)


def host():
    """The bridge as the session window hosts it (labt's bridge.Host): ending waits for a running request."""
    from lab_translator import bridge
    from lab_translator.lock import InstrumentLock
    from . import instrument
    return bridge.Host(make(kind="session"), holding=lambda: InstrumentLock(config.lock_path()).holder(),
                       on_end=instrument.close)          # what local() held, released once the bridge stopped


def serve(sim: bool | None = None, out=print) -> int:
    """`innot bridge`: serve in this process until Ctrl+C, or the setup's request to end (a running request first
    finishes putting the set-up back: labt's end_when_free)."""
    from lab_translator import bridge
    from lab_translator.lock import InstrumentLock
    from .runner import LIFE
    b = make(sim)
    return bridge.main_serve(b, lifecycle=LIFE, holding=lambda: InstrumentLock(config.lock_path()).holder(),
                             out=out, start_hint="")


def command() -> tuple[str, str]:
    """The session window's command for a scheduled task: pythonw beside this Python (no console) if there is one."""
    exe = Path(sys.executable)
    w = exe.with_name("pythonw.exe")
    return str(w if w.exists() else exe), "-m innovatest_translator.cli session --minimized"


class Link:
    """The bridge's verbs from anywhere (any session, over SSH), through its folder."""

    def __init__(self, folder: Path | None = None):
        from lab_translator import bridge
        self.client = bridge.Client("innot", folder or config.bridge_dir(), start_hint=START_HINT)

    def call(self, verb: str, args: dict | None = None, timeout_s: float = 30.0) -> dict:
        """The verb's result; labt's BridgeError when the bridge is not running, too slow, or answers an error."""
        return self.client.call(verb, args or {}, timeout_s=timeout_s, late_s=10)

    def heartbeat(self) -> dict:
        hb = self.client.heartbeat()
        ok, why = self.client.alive(hb)
        return {"alive": ok, "why": why, **{k: hb.get(k) for k in ("version", "mode", "pid", "state", "verb",
                                                                   "age_s", "instrument")}}
