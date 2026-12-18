"""instrument.py: the Innovatest itself: the few verbs innot needs, and a simulator behind the same verbs.

TEMPLATE: this is the instrument's part, written for the Innovatest (GUIDE.md, "Finding the control surface"):
`Instrument` is what every study uses, and nothing else talks to the instrument. Keep it small: a few verbs, each
one read back after it acts (never assume a setting took), each one stoppable where the instrument allows
(`stopped()` is checked while it waits). `Simulated` answers the same verbs from a file, so the whole project runs
and is tested with no instrument (`INNOT_MODE=sim`).

Two ways to it. `local()`: the instrument as this process reaches it directly (its SDK, its software's scripting);
the bridge's verbs call this one, in the desktop session where Impressions runs. `connect()`: what the CLI, the
MCP server and the runner use: `local()` when Impressions answers from any session (an SDK), else an object whose
methods call the bridge's verbs (bridge.Link). A bridge verb never calls `connect()`: in a bridge translator that
is the bridge itself (instront, 2026-12-12).

Rebuild `Simulated` from the first probe (`innot probe`): the same names, units and error shapes the software
returned (instront: "KiloNewtons", not "Kilonewtons"). Every finding at the instrument becomes simulator behaviour
and a test that fails without its fix (`sim_stop_leaves` below is ftirt's: OMNIC's Collect window left open by a STOP).
"""
from __future__ import annotations

import time

from lab_translator import store

from . import config


class Stopped(Exception):
    """STOP arrived while the instrument acted."""


class Instrument:
    """The verbs innot uses. TEMPLATE: implement them for the Innovatest (its SDK, its software's scripting, or its
    user interface as the last resort), each reading back what it did."""

    VOLATILE = ("time", "live.*")   # TEMPLATE: snapshot keys that change by themselves (readings, clocks): ignored
    #                                  when the runner compares the instrument before and after a request

    def status(self) -> dict:
        """The instrument now: whether it can be reached ({reachable, why}), and what `instrument` shows."""
        raise NotImplementedError

    def snapshot(self) -> dict:
        """Everything readable about the instrument, as its software shows it: every setting and state, read only.
        The runner reads it before a request and again after it, and reports what still differs (a side effect of
        the software's own stop: ftirt's open Collect window, the range a stopped alignment left at 5500); the admin's
        `diagnostics` kind returns it. TEMPLATE: every value the software's screens show, by their names there."""
        return self.status()

    def dialogs(self) -> list:
        """The software's open modal dialogs, by their titles ("Smart Accessory Change"): while one is open nothing
        that changes the instrument is sent (the runner refuses to start, the bridge refuses tier 1-2 verbs), since a
        command could go into the dialog. TEMPLATE: list them (UI Automation, the software's own API)."""
        return []

    def wait(self, seconds: float, stopped) -> dict:
        """The placeholder study kind `wait`: TEMPLATE: replace with the instrument's own measurement."""
        raise NotImplementedError

    def move(self, to_mm: float, stopped) -> dict:
        """The placeholder study kind `move`, something a person must allow first (the go-ahead): TEMPLATE."""
        raise NotImplementedError

    def stop_now(self) -> None:
        """Stop what the instrument is doing at once (STOP), where it can."""

    def restore(self, before: dict) -> dict:
        """Put back the set-up a request changed (the request's last step, however it ended). before: the snapshot
        taken before the request. TEMPLATE: put back each setting that can be set; the runner then compares."""
        return {}


class Simulated(Instrument):
    """The same verbs, answered from out/sim_instrument.json: any computer, no instrument."""

    def _path(self):
        return config.out_dir() / "sim_instrument.json"

    def _state(self) -> dict:
        return {"position_mm": 0.0, **(store.read_json(self._path()) or {})}

    def _write(self, **changes) -> None:
        self._path().parent.mkdir(parents=True, exist_ok=True)
        store.write_json(self._path(), {**self._state(), **changes})

    def status(self) -> dict:
        st = self._state()
        return {"reachable": True, "why": "simulated", "simulated": True, "position_mm": st["position_mm"]}

    def snapshot(self) -> dict:
        st = {k: v for k, v in self._state().items() if not k.startswith("sim_")}
        return {"reachable": True, "time": time.time(), **st}

    def dialogs(self) -> list:
        return list(self._state().get("dialogs") or [])

    def _stopped(self, why: str):
        leaves = self._state().get("sim_stop_leaves")
        if leaves:                            # the software's own stop changing something else (a test sets it)
            self._write(**leaves)
        raise Stopped(why)

    def wait(self, seconds: float, stopped) -> dict:
        end = time.monotonic() + float(seconds)
        while time.monotonic() < end:
            if stopped():
                self._stopped("STOP while waiting")
            time.sleep(min(0.1, max(0.0, end - time.monotonic())))
        return {"waited_s": float(seconds)}

    def move(self, to_mm: float, stopped) -> dict:
        start = self._state()["position_mm"]
        steps = 10
        for k in range(1, steps + 1):
            if stopped():
                self._stopped("STOP during the move")
            pos = start + (float(to_mm) - start) * k / steps
            self._write(position_mm=round(pos, 6))
            time.sleep(0.02)
        return {"position_mm": self._state()["position_mm"]}          # read back, as the real one must

    def restore(self, before: dict) -> dict:
        if "position_mm" in before:                         # what the runner set; nothing else (as a real one)
            self._write(position_mm=before["position_mm"])
        return {"position_mm": self._state()["position_mm"]}


class Impressions(Instrument):
    """The tester through Impressions 4, read only for now (planning.md 1.3: the first probe). Its verbs run in the
    bridge, in Impressions' desktop session (`local()`); everything else reaches them through `Bridged`."""

    # What changes by itself, ignored by the runner's before/after comparison (probes of 2026-12-18): the clock and
    # the process, the newest files and connections, and the stage's readouts (Y read 60.7473 then 60.7474 mm with
    # nothing moving). When innot moves the stage, compare them with a tolerance instead (planning.md 1.4).
    # controls: the full list of the screen's controls, for reading; some carry the readouts in their names
    # (panelMetalloscopeButton 'Z:19.3953 mm'). What it holds is compared as texts, values, disabled and dialogs.
    VOLATILE = ("time", "pid", "screen_seconds", "files", "files.*", "network.connections",
                "screen.*.labXpos", "screen.*.labYpos", "screen.*.labZpos", "controls", "controls.*",
                "session_start", "session_start.*")

    def status(self) -> dict:
        from . import impressions
        return impressions.status()

    def snapshot(self) -> dict:
        from . import impressions, startlog
        return {"time": time.time(), **impressions.probe(), "session_start": startlog.read()}

    def dialogs(self) -> list:
        """Impressions' dialogs, each with its words: a titled window other than MainForm (LoginForm 'Login'), or a
        window inside MainForm (WarningForm: 'Tester starts initializing, keep hands away'). Probes of 2026-12-18."""
        from . import impressions
        p = impressions.process()
        return impressions.dialogs(p.pid) if p is not None else []

    def wait(self, seconds: float, stopped) -> dict:
        raise NotImplementedError("innot is read only on the tester so far (planning.md 1.3)")

    def move(self, to_mm: float, stopped) -> dict:
        raise NotImplementedError("innot is read only on the tester so far (planning.md 1.3)")


class Bridged(Instrument):
    """The instrument from any session (the CLI, the MCP server, the runner, over SSH): each verb asks the bridge."""

    VOLATILE = Impressions.VOLATILE     # the runner compares through this class (2026-12-18: without it, the whole
    #                                     window tree was reported as "left changed")

    def __init__(self):
        from .bridge import Link
        self.link = Link()

    def status(self) -> dict:
        from . import startlog
        why = startlog.reading()          # after a boot: refused at once, in these words (2026.12.18.8)
        if why:
            return {"reachable": False, "why": why}
        try:
            return self.link.call("status")
        except Exception as ex:  # noqa: BLE001  (labt's BridgeError: not running, too slow, or its error)
            return {"reachable": False, "why": str(ex)}

    def snapshot(self) -> dict:
        return self.link.call("snapshot", timeout_s=120)["snapshot"]

    def dialogs(self) -> list:
        """The bridge's quick read of Impressions' dialogs. A read that fails counts as a dialog, so the runner
        refuses rather than sends a command that could go into one."""
        try:
            return list(self.link.call("dialogs", timeout_s=30).get("dialogs") or [])
        except Exception as ex:  # noqa: BLE001
            return [f"(Impressions' dialogs could not be read: {ex})"]

    def wait(self, seconds: float, stopped) -> dict:
        raise NotImplementedError("innot is read only on the tester so far (planning.md 1.3)")

    def move(self, to_mm: float, stopped) -> dict:
        raise NotImplementedError("innot is read only on the tester so far (planning.md 1.3)")


def local() -> Instrument:
    """The instrument as this process reaches it directly (the bridge's verbs, `innot probe --direct`), or the
    simulator. Impressions answers UI Automation only in its own desktop session: the bridge's."""
    if config.simulated():
        return Simulated()
    import os
    if os.name != "nt":
        raise RuntimeError("Impressions runs on the tester's Windows PC: elsewhere use INNOT_MODE=sim")
    return Impressions()


def close() -> None:
    """Release what local() holds, once the bridge stopped: nothing (UI Automation holds no connection)."""


def connect() -> Instrument:
    """The instrument for the CLI, the MCP server and the runner: the simulator, or the bridge's verbs."""
    if config.simulated():
        return Simulated()
    return Bridged()
