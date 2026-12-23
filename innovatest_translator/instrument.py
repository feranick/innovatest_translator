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

from contextlib import contextmanager, nullcontext
import time

from lab_translator import store

from . import config
from .impressions import live_reach, view_fraction


class Stopped(Exception):
    """STOP arrived while the instrument acted."""


AF_STILL_S = 1.5         # Autofocus is over when, the screen unlocked, Z has not changed for this long
AF_SETTLE_S = 1.0        # and then this much more before START
START_BLUE_S = 30.0      # after Autofocus, START drawn blue (ready) within this (2026-12-21: grey a while after it)
AUTOFOCUS_S = 60.0       # Autofocus (2026-12-21: ~13 s by hand): the screen locks, then unlocks; at most this long
ROW_LATE_S = 15.0        # TEST PROGRESS closed: RESULTS gets the test's row within this (r18: 3 s later)
START_SEEN_S = 15.0      # innot pressed START: a test shows its TEST PROGRESS within this, else the press did nothing
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")


def shown_scale(results: dict) -> str | None:
    """The scale Impressions is set to: from the current result's words ("0.0 HR15T", "188.0 HV 0.3"), which name it
    for every method; else the label beside the method (lab2: "HR15T" for Rockwell, but the force, "300 gf", for
    Vickers: 2026-12-21)."""
    cur = str((results or {}).get("current") or "").split()
    if len(cur) >= 2:
        try:
            float(cur[0])
            return " ".join(cur[1:])
        except ValueError:
            pass
    return (results or {}).get("scale")


def series(rows, scale: str | None) -> dict | None:
    """The RESULTS list's tests of this scale (Nr, Value, Scale rows) with their spread, for comparing a series
    (Rockwell: the first test on a sample is often off, the facility runs 3-5: 2026-12-21). All kept, none chosen."""
    vals = []
    for r in rows or []:
        try:
            if scale and len(r) > 2 and str(r[2]).replace(" ", "") != scale.replace(" ", ""):
                continue
            vals.append({"nr": str(r[0]), "value": float(r[1])})
        except (TypeError, ValueError, IndexError):
            continue
    if not vals:
        return None
    v = [x["value"] for x in vals]
    n, mean = len(v), sum(v) / len(v)
    std = (sum((x - mean) ** 2 for x in v) / (n - 1)) ** 0.5 if n > 1 else None
    return {"scale": scale, "n": n, "values": vals, "mean": round(mean, 3),
            "std": round(std, 3) if std is not None else None, "min": min(v), "max": max(v),
            "range": round(max(v) - min(v), 3)}


def row_time(row) -> float | None:
    """A live-export row's own time (Year, Month by name, Day, Hour, Minute, Seconds), as epoch seconds, local."""
    try:
        import datetime as _dt
        r = row or {}
        m = MONTHS.index(r["Month"]) + 1 if not str(r["Month"]).isdigit() else int(r["Month"])
        return _dt.datetime(int(r["Year"]), m, int(r["Day"]), int(r["Hour"]), int(r["Minute"]),
                            int(float(r["Seconds"]))).timestamp()
    except Exception:  # noqa: BLE001
        return None


class AutofocusError(RuntimeError):
    """Autofocus did not start or end: START not pressed; the timeline seen goes in the study's result."""

    def __init__(self, why: str, detail: dict):
        super().__init__(why)
        self.detail = detail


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

    def read(self, folder: str | None, pictures: bool = True) -> dict:
        """The `read` kind: what Impressions shows now (values, results, START's state, files) and its pictures."""
        raise NotImplementedError

    def check_ready(self, study: dict) -> dict:
        """Before a test is asked for: what must hold (the scale, START ready); raises with the fix."""
        return {}

    def set_method(self, scale: str, archive: str | None = None, archive_name: str | None = None) -> dict:
        """The `method` kind: the method and scale set, then read back; Impressions' question whether to archive the
        RESULTS answered as `archive` says."""
        raise NotImplementedError

    def method_ready(self) -> dict:
        """Before a `method` is asked for: {"rows": RESULTS' tests now, "shown": the scale shown}."""
        return {}

    def set_turret(self, to: str, now: str | None = None) -> dict:
        """The `turret` kind: an objective turned into place on Quick Controls' wheel."""
        raise NotImplementedError

    def hardness_test(self, folder: str | None, scale: str, timeout_s: float, stopped, pictures: bool = True,
                      press: str | None = None, say=None, diagonal_tolerance_pct: float | None = None,
                      series_from: int | None = None, autofocus: bool = True, autofocus_press: str = "click") -> dict:
        """The test kinds: one test at the current position (START by the person, or by innot: press), then the new
        result read back."""
        raise NotImplementedError

    def overview(self, folder: str | None, pictures: bool = True, overview_bmp: bool = True) -> dict:
        """The `overview` kind: the overview camera on (the stage moves), its pictures, then off (the stage back)."""
        raise NotImplementedError

    def overview_ready(self) -> dict:
        """Before an `overview` is asked for: the overview is known to be off; raises with the fix."""
        return {}

    def live_rows(self) -> dict:
        """Every row of Impressions' live export (where each test was: the `sample` kind keeps clear of them)."""
        return {"rows": []}

    def turret_now(self) -> dict:
        """The tool the turret has in place ({"position", "name", "how", "autofocus_enabled"}; position None, with
        "why", when it cannot be told)."""
        return {"position": None, "why": "not known here"}

    def focus(self, stopped) -> dict:
        """Autofocus on what is under the cross (the head moves down to it), waited for to end: the `sample` kind's
        first step, so the overview camera, on the head, sees the sample's surface at its calibrated scale."""
        raise NotImplementedError

    def nudge(self, direction: str, hold_s: float, times: int) -> dict:
        """The `nudge` kind: one of Impressions' pad buttons pressed (the stage moves), X and Y followed."""
        raise NotImplementedError

    def nudge_ready(self) -> dict:
        """Before a `nudge` is asked for: the overview off, Impressions not busy, no test running."""
        return {}

    def goto(self, folder: str | None, view: str, fx=None, fy=None, pictures: bool = True, dx_mm=None,
             dy_mm=None) -> dict:
        """The `goto` kind: a double-click on Impressions' view (live, or through the overview) moves the stage: at
        fx, fy of the view, or by dx_mm, dy_mm (goto_steps)."""
        raise NotImplementedError

    def stop_now(self) -> None:
        """Stop what the instrument is doing at once (STOP), where it can."""

    def preflight(self):
        """Context manager for the runner's pre-flight checks (Bridged caches read-only checks within it)."""
        return nullcontext()

    def restore(self, before: dict) -> dict:
        """Put back the set-up a request changed (the request's last step, however it ended). before: the snapshot
        taken before the request. TEMPLATE: put back each setting that can be set; the runner then compares."""
        return {}


def overview_off(s: dict) -> dict:
    """The overview's state, if it is known to be off; else raises with the fix (nothing pressed)."""
    if s.get("on") is None:
        raise RuntimeError("innot cannot tell whether Impressions' overview is on: nothing pressed")
    if s.get("on"):
        raise RuntimeError("Impressions' overview is already on (its button blinks): leave it at the PC, then ask again")
    return s


def goto_round(state, set_on, dblclick, read, folder, view: str, fx: float, fy: float, pictures: bool = True) -> dict:
    """The `goto` kind's steps, wherever the verbs run. live: the overview off; a double-click on the live view at fx,
    fy from the cross; the stage followed until still. overview: on (the stage under the overview camera), the
    double-click there, off again whatever happened; the move under the camera is the one the stage keeps (checked:
    the stage after off differs from where it was by the move under the camera, within OVERVIEW_RETURN_MM). Moves
    beyond the limits are errors (after the fact: a double-click lands inside the view)."""
    from .impressions import OVERVIEW_RETURN_MM, GOTO_LIVE_MAX_MM, GOTO_OVERVIEW_MAX_MM
    s0 = overview_off(state())
    out = {"view": view, "start": {"x": s0.get("x"), "y": s0.get("y")}}
    if view == "live":
        out["move"] = dblclick(fx, fy)
        if pictures:
            out["read"] = read(folder, True)
        m = out["move"]["moved_mm"]
        out["moved_mm"] = m
        if max(abs(m["x"]), abs(m["y"])) > GOTO_LIVE_MAX_MM:
            raise RuntimeError(f"the stage moved {m} mm through the live view, beyond {GOTO_LIVE_MAX_MM:g} mm: check "
                               "Impressions at the PC")
        return out
    try:
        out["on"] = set_on(True)
        out["move"] = dblclick(fx, fy)
        if pictures:
            out["read_overview"] = read(folder, True)
    finally:
        out["off"] = set_on(False)
    back = out["off"].get("to") or out["off"].get("at") or {}
    if back.get("x") is None or s0.get("x") is None:
        raise RuntimeError("the stage's position after the overview could not be read: check Impressions at the PC")
    m = {"x": round(back["x"] - s0["x"], 4), "y": round(back["y"] - s0["y"], 4)}
    out["moved_mm"] = m
    mv = out["move"]["moved_mm"]
    d = max(abs(m["x"] - mv["x"]), abs(m["y"] - mv["y"]))
    out["kept"] = {"under_camera_mm": mv, "after_off_mm": m, "off_by_mm": round(d, 4), "within_mm": OVERVIEW_RETURN_MM}
    if max(abs(m["x"]), abs(m["y"])) > GOTO_OVERVIEW_MAX_MM:
        raise RuntimeError(f"the stage moved {m} mm through the overview, beyond {GOTO_OVERVIEW_MAX_MM:g} mm: check "
                           "Impressions at the PC")
    if pictures:
        out["read"] = read(folder, True)       # the live view at the new spot
    return out


def goto_steps(state, set_on, dblclick, read, folder, view: str, fx=None, fy=None, dx_mm=None, dy_mm=None,
               pictures: bool = True) -> dict:
    """`goto` by a point of the view (fx, fy) or by a distance (dx_mm, dy_mm). By distance, view "auto": the live
    view when within its reach, else through the overview, then the rest by a live double-click (beyond
    GOTO_TOL_MM). Returns the steps, the move made and, by distance, how far from the target it ended."""
    from .impressions import GOTO_TOL_MM
    if dx_mm is None:
        return goto_round(state, set_on, dblclick, read, folder, view, fx, fy, pictures)
    if view == "auto":
        view = "live" if live_reach(dx_mm, dy_mm) else "overview"
    if view == "live" and not live_reach(dx_mm, dy_mm):
        raise RuntimeError(f"({dx_mm}, {dy_mm}) mm is beyond the live view's reach: view \"overview\" or \"auto\"")
    fx, fy = view_fraction(view, dx_mm, dy_mm)
    steps = [goto_round(state, set_on, dblclick, read, folder, view, fx, fy, pictures and view == "live")]
    steps[0]["fx"], steps[0]["fy"] = fx, fy
    moved = dict(steps[0]["moved_mm"])
    rest = (round(dx_mm - moved["x"], 4), round(dy_mm - moved["y"], 4))
    if view == "overview" and max(abs(rest[0]), abs(rest[1])) > GOTO_TOL_MM and live_reach(*rest):
        rx, ry = view_fraction("live", *rest)
        st = goto_round(state, set_on, dblclick, read, folder, "live", rx, ry, pictures)
        st["fx"], st["fy"] = rx, ry
        steps.append(st)
        moved = {"x": round(moved["x"] + st["moved_mm"]["x"], 4), "y": round(moved["y"] + st["moved_mm"]["y"], 4)}
    elif view == "overview" and pictures:
        steps[0]["read"] = read(folder, True)
    err = {"x": round(moved["x"] - dx_mm, 4), "y": round(moved["y"] - dy_mm, 4)}
    return {"by_mm": {"x": dx_mm, "y": dy_mm}, "route": [s.get("view") for s in steps],
            "start": steps[0].get("start"), "moved_mm": moved, "off_target_mm": err, "steps": steps}


def overview_round(state, set_on, read, picture, folder, pictures: bool = True, overview_bmp: bool = True) -> dict:
    """The `overview` kind's steps, wherever the verbs run: refuse unless it is off; on (the stage moves); the read
    with pictures (live.png: the overview as on screen) and Impressions' Overview.bmp; off again whatever happened;
    the stage checked back within OVERVIEW_RETURN_MM of where it was."""
    from .impressions import OVERVIEW_RETURN_MM
    s0 = overview_off(state())
    out = {"start": {"x": s0.get("x"), "y": s0.get("y")}}
    since = time.time()
    try:
        out["on"] = set_on(True)
        out["read"] = read(folder, pictures)
    finally:
        out["off"] = set_on(False)
    if pictures and overview_bmp:       # Impressions writes Overview.bmp when the overview is turned off (2026-12-22)
        out["overview_picture"] = picture(folder, since)
    to = out["on"].get("to") or {}
    if to.get("x") is not None and s0.get("x") is not None:
        out["camera_offset_mm"] = {"x": round(to["x"] - s0["x"], 4), "y": round(to["y"] - s0["y"], 4)}
    back = (out["off"].get("to") or out["off"].get("at") or {})
    if back.get("x") is None or s0.get("x") is None:
        raise RuntimeError("the stage's position after the overview could not be read: check Impressions at the PC")
    d = max(abs(back["x"] - s0["x"]), abs(back["y"] - s0["y"]))
    out["returned"] = {"x": back["x"], "y": back["y"], "off_by_mm": round(d, 4), "within_mm": OVERVIEW_RETURN_MM}
    if d > OVERVIEW_RETURN_MM:
        raise RuntimeError(f"after the overview the stage is at X {back['x']}, Y {back['y']} mm, not back at X "
                           f"{s0['x']}, Y {s0['y']} (off by {d:.4f} mm): check the sample's position before a test")
    return out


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

    def read(self, folder, pictures=True) -> dict:
        st = self._state()
        return {"dialogs": list(st.get("dialogs") or []), "results": {"rows": st.get("sim_results", []),
                "current": (st.get("sim_results") or [[None, "0.0 HR15T"]])[-1][1], "scale": st.get("sim_scale", "HR15T")},
                "start": {"found": True, "enabled": True, "name": None}, "pictures": {"files": {}, "errors": {}}}

    def set_method(self, scale: str, archive=None, archive_name=None) -> dict:
        from .impressions import method_target
        t = method_target(scale)
        st = self._state()
        before = st.get("sim_scale", "HR15T")
        if before == t["shown"]:
            return {"changed": False, "scale": before, "why": "Impressions already shows it"}
        out = {}
        if st.get("sim_results"):
            if archive not in ("save", "discard"):
                raise RuntimeError("Impressions asked whether to save its RESULTS into an archive; the request said "
                                   "neither: Cancel pressed, nothing set")
            if archive == "save":
                self._write(sim_archives=list(st.get("sim_archives") or []) + [archive_name])
            out["archive"] = {"archive": archive, **({"name": archive_name} if archive == "save" else {})}
        self._write(sim_scale=t["shown"], sim_results=[])
        return {"changed": True, "from": before, "scale": t["shown"], "button": t["target"], **out}

    def method_ready(self) -> dict:
        st = self._state()
        return {"rows": len(st.get("sim_results") or []), "shown": st.get("sim_scale", "HR15T")}

    def set_turret(self, to, now=None) -> dict:
        from .impressions import set_turret
        st = self._state()
        cur = now or st.get("sim_turret", "10x")
        r = set_turret(0, to, cur, click=lambda dx, dy: {"from_centre_px": [dx, dy]},
                       af=lambda: {"enabled": True}, sleep=lambda s: None)
        self._write(sim_turret=to)
        return r

    def focus(self, stopped) -> dict:
        self._write(sim_focused=True)
        return {"by": "sim", "seconds": 0.0}

    def _ov_state(self) -> dict:
        st = self._state()
        return {"on": bool(st.get("sim_overview")), "x": 60.30, "y": 112.69 if st.get("sim_overview") else 60.75}

    def _ov_set(self, on: bool) -> dict:
        s0 = self._ov_state()
        if s0["on"] == on:
            return {"on": on, "changed": False, "at": {"x": s0["x"], "y": s0["y"]}}
        self._write(sim_overview=on)
        s = self._ov_state()
        return {"on": on, "changed": True, "from": {"x": s0["x"], "y": s0["y"]}, "to": {"x": s["x"], "y": s["y"]}}

    def overview(self, folder, pictures=True, overview_bmp=True) -> dict:
        return overview_round(self._ov_state, self._ov_set, self.read, lambda f, since: None, folder, pictures,
                              overview_bmp=overview_bmp)

    def overview_ready(self) -> dict:
        return overview_off(self._ov_state())

    def nudge(self, direction, hold_s, times) -> dict:
        from .impressions import nudge, NUDGE_BUTTONS
        step = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0), "left_up": (-1, 1),
                "right_up": (1, 1), "left_down": (-1, -1), "right_down": (1, -1)}

        def state(pid):
            st = self._state()
            return {"on": bool(st.get("sim_overview")), "busy": False, "x": st.get("sim_x", 60.30),
                    "y": st.get("sim_y", 60.75)}

        def press(pid, cid, hold):
            d = step[[k for k, v in NUDGE_BUTTONS.items() if v == cid][0]]
            st = state(pid)
            self._write(sim_x=round(st["x"] + 0.1 * d[0], 4), sim_y=round(st["y"] + 0.1 * d[1], 4))

        t = [0.0]

        def clock():
            t[0] += 0.25
            return t[0]
        return nudge(0, direction, hold_s, times, state=state, press=press, sleep=lambda s: None, clock=clock)

    def nudge_ready(self) -> dict:
        return overview_off(self._ov_state())

    def goto(self, folder, view, fx=None, fy=None, pictures=True, dx_mm=None, dy_mm=None) -> dict:
        from .impressions import VIEW_PX, LIVE_MM_PER_PX, OVERVIEW_MM_PER_PX

        def state():
            st = self._state()
            on = bool(st.get("sim_overview"))
            x, y = st.get("sim_x", 60.30), st.get("sim_y", 60.75)
            return {"on": on, "busy": False, "x": x, "y": round(y + (51.94 if on else 0), 4)}

        def set_on(on):
            s0 = state()
            self._write(sim_overview=on)
            s = state()
            return {"on": on, "changed": s0["on"] != on, "from": {"x": s0["x"], "y": s0["y"]},
                    "to": {"x": s["x"], "y": s["y"]}}

        def dbl(fx, fy):
            s0 = state()
            k = OVERVIEW_MM_PER_PX if s0["on"] else LIVE_MM_PER_PX
            st = self._state()
            self._write(sim_x=round(st.get("sim_x", 60.30) + k[0] * VIEW_PX[0] / 2 * fx, 4),
                        sim_y=round(st.get("sim_y", 60.75) - k[1] * VIEW_PX[1] / 2 * fy, 4))
            s = state()
            return {"view": "overview" if s0["on"] else "live", "from": {"x": s0["x"], "y": s0["y"]},
                    "to": {"x": s["x"], "y": s["y"]},
                    "moved_mm": {"x": round(s["x"] - s0["x"], 4), "y": round(s["y"] - s0["y"], 4)}}
        return goto_steps(state, set_on, dbl, self.read, folder, view, fx, fy, dx_mm, dy_mm, pictures)

    def check_ready(self, study: dict) -> dict:
        st = self._state()
        if st.get("sim_overview"):
            raise RuntimeError("Impressions' overview is on: the sample is under the overview camera, not the indenter")
        if not study.get("_after_method") and st.get("sim_scale", "HR15T") != study.get("scale"):
            raise RuntimeError(f"Impressions is set to {st.get('sim_scale', 'HR15T')}, not {study.get('scale')}: set "
                               "it at the PC")
        return {"results": {"rows": list(st.get("sim_results") or [])}} if st.get("sim_results") else {}

    def hardness_test(self, folder, scale, timeout_s, stopped, pictures=True, press=None, say=None,
                      diagonal_tolerance_pct=None, series_from=None, autofocus=True, autofocus_press="click") -> dict:
        st = self._state()
        if st.get("sim_scale", "HR15T") != scale:
            raise RuntimeError(f"Impressions is set to {st.get('sim_scale', 'HR15T')}, not {scale}: set it at the PC")
        for _ in range(5):
            if stopped():
                self._stopped("STOP during the test")
            time.sleep(0.02)
        rows = list(st.get("sim_results") or []) + [[str(len(st.get("sim_results") or []) + 1), "81.2", scale]]
        self._write(sim_results=rows)
        return {"result": rows[-1], "rows": rows, "seconds_to_result": 0.1,
                "series": series(rows[series_from or 0:], scale),
                "started_by": f"innot ({press})" if press else "the person at the PC"}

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
    VOLATILE = ("time", "pid", "screen_seconds", "screen_read_by", "files", "files.*", "network.connections",
                "screen.*.labXpos", "screen.*.labYpos", "screen.*.labZpos", "controls", "controls.*",
                "session_start", "session_start.*",
                "screen.*.labResult.label", "screen.*.label", "screen.*.labD2.label",
                "screen.*.text#*", "screen.*.labD1.label")   # results, not the set-up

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

    def _pid(self) -> int:
        from . import impressions
        p = impressions.process()
        if p is None:
            raise RuntimeError(f"Impressions ({impressions.EXE}) is not running")
        return p.pid

    def read(self, folder, pictures=True) -> dict:
        from . import impressions
        return impressions.read_all(self._pid(), folder, pictures)

    def results(self) -> dict:
        from . import impressions
        return impressions.results(self._pid())

    def press_start(self, how: str = "point") -> dict:
        from . import impressions
        return impressions.press_start(self._pid(), how)

    def set_method(self, scale: str, archive=None, archive_name=None) -> dict:
        from . import impressions
        return impressions.set_method(self._pid(), scale, archive, archive_name)

    def overview_state(self) -> dict:
        from . import impressions
        return impressions.overview_state(self._pid())

    def set_overview(self, on: bool) -> dict:
        from . import impressions
        return impressions.set_overview(self._pid(), on)

    def overview_picture(self, folder, since=None) -> dict | None:
        from . import impressions
        return impressions.overview_picture(self._pid(), folder, since)

    def nudge(self, direction, hold_s, times) -> dict:
        from . import impressions
        return impressions.nudge(self._pid(), direction, hold_s, times)

    def view_double_click(self, fx, fy) -> dict:
        from . import impressions
        return impressions.view_double_click(self._pid(), fx, fy)

    def set_turret(self, to, now=None) -> dict:
        from . import impressions
        return impressions.set_turret(self._pid(), to, now)

    def start_clear(self) -> dict:
        from . import impressions
        return impressions.start_clear(self._pid())

    def live_rows(self) -> dict:
        from . import impressions
        return impressions.live_rows(impressions.export_path())

    def turret_now(self) -> dict:
        from . import impressions
        pid = self._pid()
        return impressions.turret_now(None, lambda: impressions.autofocus_state(pid))


class Bridged(Instrument):
    """The instrument from any session (the CLI, the MCP server, the runner, over SSH): each verb asks the bridge."""

    VOLATILE = Impressions.VOLATILE     # the runner compares through this class (2026-12-18: without it, the whole
    #                                     window tree was reported as "left changed")

    def __init__(self):
        from .bridge import Link
        self.link = Link()
        self._preflight_cache: dict | None = None

    @contextmanager
    def preflight(self):
        """Reuse read-only pre-flight bridge calls across studies in one request before the go-ahead."""
        self._preflight_cache = {}
        try:
            yield
        finally:
            self._preflight_cache = None

    def _call_preflight(self, verb: str, timeout_s: float = 30.0) -> dict:
        cache = getattr(self, "_preflight_cache", None)
        if cache is not None and verb in cache:
            return cache[verb]
        res = self.link.call(verb, timeout_s=timeout_s) or {}
        if cache is not None:
            cache[verb] = res
        return res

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

    def read(self, folder, pictures=True) -> dict:
        return self.link.call("read", {"folder": folder, "pictures": pictures}, timeout_s=180)

    def set_method(self, scale: str, archive=None, archive_name=None) -> dict:
        return self.link.call("set_method", {"scale": scale, "archive": archive, "archive_name": archive_name},
                              timeout_s=150)

    def set_turret(self, to, now=None) -> dict:
        return self.link.call("set_turret", {"to": to, "now": now}, timeout_s=60)

    def method_ready(self) -> dict:
        st = self._call_preflight("test_state", timeout_s=60)
        res = st.get("results") or {}
        return {"rows": len(res.get("rows") or []), "shown": shown_scale(res)}

    def overview(self, folder, pictures=True, overview_bmp=True) -> dict:
        return overview_round(lambda: self.link.call("overview_state", timeout_s=30),
                              lambda on: self.link.call("set_overview", {"on": on}, timeout_s=90),
                              self.read,
                              lambda f, since: self.link.call("overview_picture", {"folder": f, "since": since},
                                                              timeout_s=90),
                              folder, pictures, overview_bmp=overview_bmp)

    def overview_ready(self) -> dict:
        return overview_off(self._call_preflight("overview_state", timeout_s=30))

    def turret_now(self) -> dict:
        try:
            return self.link.call("turret_now", timeout_s=30) or {"position": None, "why": "no answer"}
        except Exception as ex:  # noqa: BLE001
            return {"position": None, "why": f"{type(ex).__name__}: {ex}"}

    def live_rows(self) -> dict:
        try:
            return self.link.call("live_rows", timeout_s=30) or {"rows": []}
        except Exception as ex:  # noqa: BLE001  (the records still count; the result says the export was not read)
            return {"why": f"{type(ex).__name__}: {ex}", "rows": []}

    def nudge(self, direction, hold_s, times) -> dict:
        return self.link.call("nudge", {"direction": direction, "hold_s": hold_s, "times": times}, timeout_s=120)

    def goto(self, folder, view, fx=None, fy=None, pictures=True, dx_mm=None, dy_mm=None) -> dict:
        return goto_steps(lambda: self.link.call("overview_state", timeout_s=30),
                          lambda on: self.link.call("set_overview", {"on": on}, timeout_s=90),
                          lambda fx, fy: self.link.call("view_double_click", {"fx": fx, "fy": fy}, timeout_s=60),
                          self.read, folder, view, fx, fy, dx_mm, dy_mm, pictures)

    def nudge_ready(self) -> dict:
        """Before anyone is asked: the overview off, Impressions not busy, no test running."""
        ov = overview_off(self._call_preflight("overview_state", timeout_s=30))
        if ov.get("busy"):
            raise RuntimeError("Impressions is busy (its Method button is disabled): ask again in a minute")
        if self._call_preflight("test_state", timeout_s=60).get("testing"):
            raise RuntimeError("a test is running in Impressions: wait for its end")
        return ov

    def check_ready(self, study: dict) -> dict:
        """Before anyone is asked or anything pressed (2026-12-21: the scale was checked after the go-ahead): the scale
        Impressions shows is the study's, START is enabled, no test runs, and, where innot presses START, nothing
        covers it."""
        scale = str(study.get("scale") or "")
        ov = self._call_preflight("overview_state", timeout_s=30)
        if ov.get("on"):                    # 2026-12-22: START stays enabled while the sample is under the camera
            raise RuntimeError("Impressions' overview is on (its button blinks): the sample is under the overview "
                               "camera, not the indenter: leave the overview first")
        if ov.get("busy"):                  # 2026-12-22 11:58: Method disabled for a minute, START enabled
            raise RuntimeError("Impressions is busy (its Method button is disabled, as for about a minute after "
                               "leaving the overview): ask again in a minute")
        state = self._call_preflight("test_state", timeout_s=60)
        res, st = state.get("results") or {}, state.get("start") or {}
        if state.get("testing"):
            raise RuntimeError(f"a test is running in Impressions ({state.get('progress') or 'TEST PROGRESS'}): wait "
                               "for its end")
        shown = shown_scale(res)
        if not study.get("_after_method") and (shown or "").replace(" ", "").upper() != scale.replace(" ", "").upper():
            raise RuntimeError(f"Impressions is set to {shown!r}, not {scale!r}: set the method and "
                               "scale at the PC, or put a method study first in the request")
        if not st.get("enabled"):
            raise RuntimeError("Impressions' START is not enabled: the tester is not ready (focus, settings)")
        if study.get("kind") == "hardness_test_remote" and study.get("press", "point") != "invoke":
            cov = self._call_preflight("start_clear", timeout_s=30).get("covered_by")
            if cov:
                raise RuntimeError(f"Impressions' START is covered by {cov!r} at the PC: move that window off START")
        if study.get("kind") == "hardness_test_remote" and study.get("autofocus", True) \
                and not study.get("_after_method"):     # 2026-12-22 14:19: a method change first changes the screen
            af = self._call_preflight("autofocus_clear", timeout_s=30)       # (Autofocus is checked when pressed)
            if not af.get("found"):
                raise RuntimeError("Impressions' Autofocus button was not found (the study's autofocus: false skips it)")
            if af.get("enabled") is False:      # greyed out after a Rockwell test (2026-12-21; 2026-12-22 12:01,
                raise RuntimeError("Impressions' Autofocus is greyed out (as after a Rockwell test): focus at the PC "
                                   "and give autofocus: false, or change the method first in the same request")
            if study.get("autofocus_press", "click") != "invoke" and af.get("covered_by"):
                raise RuntimeError(f"Impressions' Autofocus is covered by {af['covered_by']!r} at the PC: move that "
                                   "window off it")
        return state

    def hardness_test(self, folder, scale, timeout_s, stopped, pictures=True, press=None, say=None,
                      diagonal_tolerance_pct=None, series_from=None, autofocus=True,
                      autofocus_press="click") -> dict:
        """One test, then the result read back. press None: the person at the PC presses START (hardness_test);
        else innot presses it that way (hardness_test_remote, after the go-ahead). A test runs while Impressions
        shows its TEST PROGRESS window (StatusForm; START stays enabled: 2026-12-21, a test by hand); it is done when
        that window has gone and the RESULTS list has a new row or the live export a newer one. STOP ends innot's
        waiting only: innot does not press Impressions' STOP (the same button as START), so the person presses the
        red STOP in Impressions or the emergency stop."""
        say = say or (lambda text: None)
        state = self.check_ready({"kind": "hardness_test_remote" if press else "hardness_test", "scale": scale,
                                  "press": press or "point", "autofocus": autofocus,
                                  "autofocus_press": autofocus_press})
        n0 = len((state.get("results") or {}).get("rows") or [])
        live0 = self._live()
        t_wall = time.time()
        pressed = None
        focused = None
        if press:
            if autofocus:
                say("innot pressed Autofocus: Impressions focuses, then innot presses START")
                focused = self._autofocus(stopped, autofocus_press)
            say("innot pressed START: the test runs")
            pressed = self.link.call("press_start", {"how": press}, timeout_s=30)
            first_s = START_SEEN_S
        else:
            say(f"press Autofocus, then START in Impressions now (scale {scale}): innot follows the test"
                if autofocus else f"press START in Impressions now (scale {scale}): innot follows the test")
            first_s = timeout_s
        t0 = time.monotonic()            # the test's clock from START's press (r16, 2026-12-21: from before Autofocus,
        #                                  its ~20 s used up the 15 s for the test to show, and innot gave up on a test
        #                                  that ran)
        seen, progress, missing, started, ended = False, [], 0, None, None
        while True:
            if stopped():
                raise Stopped("STOP: innot stopped waiting for the result; it did not stop Impressions' test: press "
                              "the red STOP in Impressions, or the emergency stop, if the tester must stop")
            waited = time.monotonic() - t0
            if not seen and waited > first_s:
                if press:
                    af = f" after Autofocus ({focused['by']}, {focused['seconds']} s)" if focused else ""
                    why = (f"innot saw no test start within {first_s:g} s of pressing START ({press}){af}: read "
                           "Impressions' screen (a test may be running all the same); if none ran, START may need "
                           "another way of pressing (the study's press: point, message, click, invoke)")
                    if focused:
                        raise AutofocusError(why, focused)
                    raise RuntimeError(why)
                raise RuntimeError(f"START was not pressed within {timeout_s:g} s: no test ran")
            if seen and time.monotonic() - started > timeout_s:
                raise RuntimeError(f"the test did not end within {timeout_s:g} s of its start (Impressions' "
                                   "screen: read it)")
            time.sleep(0.5 if not seen else 1.0)
            state = self.link.call("test_state", timeout_s=60)
            now, st_now = state.get("results") or {}, state.get("start") or {}
            if state.get("testing"):
                if not seen:
                    seen, started = True, time.monotonic()
                    say("the test runs in Impressions")
                p = state.get("progress")
                if p and (not progress or progress[-1]["status"].split(" ")[0] != p.split(" ")[0]):
                    progress.append({"status": p, "s": round(time.monotonic() - t0, 1)})
                continue
            if now.get("rows") is None and not st_now.get("found"):
                missing += 1
                if missing >= 3:
                    raise RuntimeError("Impressions' main window disappeared during the test "
                                       "(RESULTS and START not found)")
                continue
            missing = 0
            new_row = len(now.get("rows") or []) > n0
            if not seen and not new_row:
                continue                                       # not started yet
            if not new_row:                                    # r18, 2026-12-21: TEST PROGRESS closed ~3 s before
                ended = ended or time.monotonic()              # RESULTS had the test's row
                if time.monotonic() - ended < ROW_LATE_S:
                    continue
            out = {"result": (now.get("rows") or [None])[-1] if new_row else None, "current": now.get("current"),
                   "rows": now.get("rows"), "scale": now.get("scale"),
                   "started_by": f"innot ({press})" if press else "the person at the PC",
                   "autofocus": focused if press else ("asked of the person" if autofocus else None),
                   "pressed": (pressed or {}).get("pressed"), "progress": progress,
                   "seconds_to_start": round(started - t0, 1) if started is not None else None,
                   "seconds_to_result": round(time.monotonic() - t0, 1),
                   "series": series((now.get("rows") or [])[series_from or 0:], scale),
                   "series_note": (f"this request's tests (RESULTS rows after the {series_from} there before it)"
                                   if series_from else "every test in Impressions' RESULTS list")}
            if not new_row:
                out["note"] = (f"the TEST PROGRESS window closed and no new RESULTS row followed within {ROW_LATE_S:g} s "
                               "(stopped in Impressions?)")
            out["export_row"] = self._new_live_row(live0, stopped, since=t_wall)
            from .impressions import diagonals            # Vickers: the indentation's two diagonals (2026-12-21)
            dg = diagonals((out["export_row"] or {}).get("row"), diagonal_tolerance_pct)
            if dg:
                out["diagonals"] = dg
            if pictures and folder:
                row = (out["export_row"] or {}).get("row")
                if row:
                    out["indentation_picture"] = self.link.call("indentation", {"row": row, "folder": folder},
                                                                timeout_s=30)
                out["after"] = self.read(folder, pictures=True)
            return out

    def focus(self, stopped) -> dict:
        return self._autofocus(stopped, "click")

    def _autofocus(self, stopped, how: str = "click") -> dict:
        """Autofocus pressed, then waited for to end: the screen locked (the Method button greyed) and unlocked again,
        and the Z position unchanged for AF_STILL_S, then AF_SETTLE_S more (2026-12-21: START is only drawn disabled
        while Impressions focuses, UI Automation sees it enabled, and a START pressed when Method came back was
        ignored; by hand START works as soon as focusing ends). The timeline goes in the result."""
        pressed = self.link.call("press_autofocus", {"how": how}, timeout_s=30)
        t0 = time.monotonic()
        busy, timeline, last_z, still_since = False, [], None, None

        def fail(why):
            raise AutofocusError(why, {"by": pressed.get("by"), "timeline": timeline})

        while True:
            if stopped():
                raise Stopped("STOP during Autofocus: START was not pressed")
            time.sleep(0.5)
            st = self.link.call("autofocus_state", timeout_s=30) or {}
            waited = round(time.monotonic() - t0, 1)
            locked = st.get("locked") if st.get("locked") is not None else st.get("enabled") is False
            z = st.get("z")
            timeline.append({"s": waited, "locked": locked, "z": z})
            busy = busy or bool(locked)
            if z != last_z or locked:
                still_since = None if locked else time.monotonic()
                last_z = z
            elif still_since is None:
                still_since = time.monotonic()
            if busy and not locked and still_since is not None and time.monotonic() - still_since >= AF_STILL_S:
                t1 = time.monotonic()                      # then START drawn blue, as a person waits for it
                while True:
                    if stopped():
                        raise Stopped("STOP during Autofocus: START was not pressed")
                    c = self.link.call("start_color", timeout_s=30) or {}
                    timeline.append({"s": round(time.monotonic() - t0, 1), "start_rgb": c.get("rgb"),
                                     "start_ready": c.get("ready")})
                    if c.get("ready") or c.get("ready") is None:       # blue, or the colour cannot be read
                        break
                    if time.monotonic() - t1 > START_BLUE_S:
                        fail(f"START was not drawn ready (blue) within {START_BLUE_S:g} s after Autofocus: START "
                             "was not pressed")
                    time.sleep(0.5)
                time.sleep(AF_SETTLE_S)
                return {"pressed": pressed.get("pressed"), "by": pressed.get("by"),
                        "seconds": round(time.monotonic() - t0, 1), "timeline": timeline}
            if not busy and waited > 5:
                fail(f"innot pressed Autofocus ({how}) but Impressions did not start focusing within 5 s: START was "
                     "not pressed (another autofocus_press: point, message, click, invoke; or autofocus: false)")
            if waited > AUTOFOCUS_S:
                fail(f"Autofocus did not end within {AUTOFOCUS_S:g} s: START was not pressed")

    def _live(self, known: dict | None = None) -> dict:
        try:
            return self.link.call("live_csv", {"known": known} if known else {}, timeout_s=30)
        except Exception as ex:  # noqa: BLE001
            return {"why": f"{type(ex).__name__}: {ex}"}


    def _new_live_row(self, before: dict, stopped, wait_s: float = 20.0, since: float | None = None) -> dict | None:
        """The test's row in Impressions' live export (LiveExport.csv: Result, Scale, Force, X, Y, the indentation's
        picture, the timings...): once the file changed and its last row is the test's (more rows than before, or a
        last row dated after START: Impressions rewrites the file, 2026-12-21: 3 rows, then 1). None without a live
        export. Impressions' own record of the test: what innot reports besides the screen's RESULTS row."""
        if not before or "rows" not in before:
            return None
        t0 = time.monotonic()
        known = {k: before.get(k) for k in ("size", "mtime", "rows")}
        while time.monotonic() - t0 < wait_s and not stopped():
            now = self._live(known)                          # read again only when the file changed
            if now.get("unchanged") or "rows" not in now:
                time.sleep(1.0)
                continue
            known = {k: now.get(k) for k in ("size", "mtime", "rows")}
            when = row_time(now.get("last"))
            if (now.get("rows") or 0) > before["rows"] or (since is not None and when is not None
                                                           and when >= since - 5):
                return {"row": now.get("last"), "file": now.get("file"), "rows_before": before["rows"],
                        "rows_after": now["rows"]}
            time.sleep(1.0)
        return {"why": f"no new row in the live export within {wait_s:g} s after the result", "rows": before["rows"]}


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
