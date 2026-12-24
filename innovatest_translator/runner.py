"""runner.py: one request, in its own process (`innot run-request <folder>`), started detached by api.run_studies.

In order: take the instrument (labt's lock: one request at a time, whoever's), read it as it is (refused while the
software shows a dialog: a command could go into it), ask the go-ahead once for every study that needs it (a person
allows it, or those studies are skipped), run the studies with STOP looked for between and inside them, and, however
it ended, put the set-up back, read everything again and report what still differs from before (`left_changed`:
the software's own stop may change more than innot set: ftirt's open Collect window, its range left at 5500), let
go of the instrument and write the end (state.json, the usage line). The heartbeat (runner.json) says it is alive.

TEMPLATE: the studies' own work is `KIND_RUNNERS`; keep a study's result to what was read back from the instrument.
"""
from __future__ import annotations

from contextlib import nullcontext
import sys
import threading
import time
import traceback
from pathlib import Path

from lab_translator import goahead, procs, statecompare
from lab_translator import requests as R
from lab_translator.lifecycle import Lifecycle
from lab_translator.lock import InstrumentLock

from . import __version__, config, profile, studies as S       # instrument: imported in run() (the MCP server and the session
#                                                  import this module for LIFE: they must start without it)

LIFE = Lifecycle("innot")
HEARTBEAT_S = 5.0


class Refused(Exception):
    """The request cannot start (nothing was done)."""


def _wait(inst, study, stopped) -> dict:
    return inst.wait(study["seconds"], stopped)


def _move(inst, study, stopped) -> dict:
    return inst.move(study["to_mm"], stopped)


def _diagnostics(inst, study, stopped) -> dict:
    """The admin's, read only: everything the software shows, and its open dialogs."""
    snap = inst.snapshot()
    dlgs = snap["dialogs"] if isinstance(snap.get("dialogs"), list) else inst.dialogs()
    return {"snapshot": snap, "dialogs": dlgs}


def _method(inst, study, stopped) -> dict:
    """The method and scale set through Impressions' Method popup (after the go-ahead), then read back."""
    return inst.set_method(study["scale"], study.get("archive"), study.get("archive_name"))


def _overview(inst, study, stopped) -> dict:
    """The overview camera on (the stage moves), its pictures, then off (the stage back, checked)."""
    return inst.overview(study.get("_pictures_dir"), bool(study.get("pictures", True)))


def _nudge(inst, study, stopped) -> dict:
    """One of Impressions' pad buttons pressed (after the go-ahead): the stage moves; X, Y followed."""
    from .impressions import NUDGE_HOLD_S, NUDGE_TIMES
    return inst.nudge(study["direction"], float(study.get("hold_s", NUDGE_HOLD_S[2])),
                      int(study.get("times", NUDGE_TIMES[2])))


def _goto(inst, study, stopped) -> dict:
    """A double-click on Impressions' view (after the go-ahead): the stage moves to that spot."""
    if "dx_mm" in study or "dy_mm" in study:
        return inst.goto(study.get("_pictures_dir"), study.get("view", "auto"), pictures=bool(study.get("pictures", True)),
                         dx_mm=float(study.get("dx_mm", 0)), dy_mm=float(study.get("dy_mm", 0)))
    return inst.goto(study.get("_pictures_dir"), study.get("view", "live"), float(study["fx"]), float(study["fy"]),
                     bool(study.get("pictures", True)))


def _turret(inst, study, stopped) -> dict:
    """An objective turned into place on the turret wheel (after the go-ahead): the live view and Autofocus back."""
    return inst.set_turret(study["to"], study.get("now"))


def _read(inst, study, stopped) -> dict:
    """read only: what Impressions shows, and its pictures in the request's folder (get_image)."""
    return inst.read(study.get("_pictures_dir"), bool(study.get("pictures", True)))


def _hardness_test(inst, study, stopped) -> dict:
    """START pressed by the person at the PC (2026-12-21: a facility user's test is started by hand, for safety)."""
    return inst.hardness_test(study.get("_pictures_dir"), study["scale"], float(study.get("timeout_s", S.TEST_TIMEOUT_S[2])),
                              stopped, bool(study.get("pictures", True)), press=None, say=study.get("_say"),
                              diagonal_tolerance_pct=study.get("diagonal_tolerance_pct"),
                              series_from=study.get("_series_from"),
                              autofocus=bool(study.get("autofocus", True)),
                              autofocus_press=study.get("autofocus_press", "click"))


def _hardness_test_remote(inst, study, stopped) -> dict:
    """START pressed by innot, after the go-ahead (the admin's; a user's where the admin page allows it). count > 1: a
    series, the stage moved by step_mm (goto by a distance) before each test after the first. On a Rockwell series,
    only the first test runs Autofocus: Rockwell leaves its indenter in place (Autofocus greyed) and finds the flat
    sample surface via preload."""
    n = int(study.get("count", 1))
    af0 = bool(study.get("autofocus", True))
    rockwell = str(study.get("scale") or "").replace(" ", "").upper().startswith("HR")

    def one(folder, af):
        return inst.hardness_test(folder, study["scale"], float(study.get("timeout_s", S.TEST_TIMEOUT_S[2])),
                                  stopped, bool(study.get("pictures", True)), press=study.get("press", S.PRESS[0]),
                                  say=study.get("_say"), diagonal_tolerance_pct=study.get("diagonal_tolerance_pct"),
                                  series_from=study.get("_series_from"),
                                  autofocus=af,
                                  autofocus_press=study.get("autofocus_press", "click"))
    if n <= 1:
        return one(study.get("_pictures_dir"), af0)
    step = S.step_of(study)
    base = study.get("_pictures_dir")
    tests, moves = [], []
    say = study.get("_say") or (lambda text: None)
    for i in range(n):
        if i:
            if stopped():
                from .instrument import Stopped
                raise Stopped(f"STOP after test {i} of {n}")
            say(f"moving the stage X {step['x']:+g}, Y {step['y']:+g} mm for test {i + 1} of {n}")
            mv = inst.goto(None, "auto", pictures=False, dx_mm=float(step["x"]), dy_mm=float(step["y"]))
            moves.append({k: mv.get(k) for k in ("route", "moved_mm", "off_target_mm")})
        say(f"test {i + 1} of {n}")
        r = one(str(Path(base) / f"test{i + 1}") if base else None, af0 and not (rockwell and i > 0))
        row = r.get("export_row") or {}
        at = (row.get("row") or {}) if isinstance(row, dict) else {}
        tests.append({"test": i + 1, "at": {"x": at.get("X"), "y": at.get("Y")}, **r})
    return {"count": n, "step_mm": step, "tests": tests, "moves": moves,
            "values": [t.get("result") for t in tests], "series": tests[-1].get("series")}


def _sample(inst, study, stopped) -> dict:
    """The overview (after the go-ahead: the stage under its camera and back), then the planning from its picture
    (sample.py): where on the sample a sitting's tests go, plan.png, and the sitting as a ready request. Nothing else
    moves: the sitting is a request of its own, with its own go-ahead."""
    from . import sample as P
    from .impressions import GOTO_OVERVIEW_MAX_MM, TURRET, turret_now_from_row
    from .instrument import row_time
    say = study.get("_say") or (lambda text: None)
    folder = study.get("_pictures_dir")
    told = inst.turret_now() or {}          # innot's last turn, else the newest export row; checked against Autofocus
    focused = turned = None
    if study.get("focus", True):            # 18:10: the overview camera is on the head: its scale holds on the surface
        if told.get("position") in (4, 5) or told.get("autofocus_enabled") is False:     # it is focused on only
            say("the turret to 10x: Autofocus is greyed with an indenter in place")
            turned = inst.set_turret("10x", TURRET.get(told.get("position")) if told.get("position") else None)
            told = {"position": 9, "name": "10x", "how": "turned into place by innot", "autofocus_enabled": True}
        say("Autofocus on the sample under the cross: the head moves down to its surface")
        focused = inst.focus(stopped)
    say("the overview: the stage under its camera, a picture, and back")
    from .impressions import takes          # asked of the signature: after a TypeError from inside a round (the stage
    ov = (inst.overview(folder, True, overview_bmp=False) if takes(inst.overview, "overview_bmp")   # moved) no second
          else inst.overview(folder, True))  # round; sample plans from live.png: no 12 MB Overview.bmp wait
    pic = Path(folder) / "live.png"
    if not pic.is_file():
        raise RuntimeError("the overview's picture (live.png) was not taken: read its result's `overview` for why")
    back = ov.get("returned") or {}
    at = {"x": back.get("x"), "y": back.get("y")}
    if at["x"] is None or at["y"] is None:
        raise RuntimeError("the stage's position after the overview is not known: nothing planned")
    say("finding the sample and its indents in the overview")
    lr = inst.live_rows() or {}
    rows = list(lr.get("rows") or [])
    groups = P.normalize_groups(study)
    opts = {k: study[k] for k in P.DEFAULTS if k in study}
    label = str(study.get("label") or "innot sample")
    plan = P.plan_from_overview(pic, at, config.out_dir(), folder,
                                new_sample=bool(study.get("new_sample", False)),
                                hours=float(study.get("hours", 24)), extra_rows=rows,
                                reach_mm=GOTO_OVERVIEW_MAX_MM,
                                since=P.parse_since(study["since"]) if study.get("since") else None,
                                label=label, groups=groups, **opts)
    tool = told.get("position")
    if tool is None and told.get("autofocus_enabled") is None:
        timed = [x for x in rows if row_time(x) is not None]
        newest = max(timed, key=row_time) if timed else (rows[-1] if rows else None)
        tool = turret_now_from_row(newest)
        told = {**told, "position": tool, "how": "from the newest export row"}
    first = not focused and (tool in (4, 5) or told.get("autofocus_enabled") is False)   # focused: an objective is in
    stamp = time.strftime("%Y-%m-%d %H%M")
    sit = P.sitting(plan, label=label, stamp=stamp, turret_first=first,
                    turret_after=study.get("turret_after", "10x"), groups=groups)
    rel = lambda p_: str(Path(p_).relative_to(Path(folder).parents[1])).replace("\\", "/") if p_ else None  # noqa: E731
    legend = ", ".join(f"{t['name']} ({t['scale']}) {t['color']}" for t in plan.get("tests") or [])
    return {**({"turret": turned} if turned else {}),
            **({"focus": {k: focused.get(k) for k in ("by", "seconds") if k in focused}} if focused else {}),
            "overview": {k: ov.get(k) for k in ("start", "returned", "camera_offset_mm")},
            "plan": {**plan, "plan_picture": rel(plan.get("plan_picture"))},
            "overview_picture": rel(pic), "export_rows": len(rows), **({"export_why": lr["why"]} if lr.get("why") else {}),
            "tool_in_place": {"name": TURRET.get(tool), **{k: told[k] for k in ("how", "autofocus_enabled", "why")
                                                           if k in told}},
            "sitting": sit,
            "next": ("first: " + plan["warning"] + ". " if plan.get("warning") else "") +
                    "look at plan_picture (get_image): the sample's outline green, indents seen yellow, known orange, "
                    f"planned groups: {legend}. If it is right, run_studies with sitting's "
                    "studies and order, unchanged and with the stage not moved since: its own go-ahead."}


KIND_RUNNERS = {"wait": _wait, "move": _move, "diagnostics": _diagnostics,       # TEMPLATE: one function per kind
                "read": _read, "hardness_test": _hardness_test, "hardness_test_remote": _hardness_test_remote,
                "method": _method, "overview": _overview, "nudge": _nudge, "goto": _goto, "turret": _turret,
                "sample": _sample}


def with_plot_page(f: Path, name: str, res: dict) -> dict:
    """A kind's result with "plot": {"title", "unit", "x_label", "series": [{"name", "x", "y"}], "meta"?} (the view
    window's series), or a map {"kind": "map", "title", "unit", "x_label", "y_label", "x", "y", "z", "meta"?} (z[i][j]
    at x[j], y[i]; labt 2026.12.17.8), gets its interactive page (labt's plotpage) in the study's folder, named in the
    result as plot_file (relative to the request's folder: get_file serves it to the chat); the data are in the page,
    not in result.json (labt 2026.12.17.3, duettat's request)."""
    if not isinstance(res, dict) or not isinstance(res.get("plot"), dict):
        return res
    from lab_translator import plotpage
    out = {k: v for k, v in res.items() if k != "plot"}
    p = dict(res["plot"], title=res["plot"].get("title") or name)
    meta = {"instrument": "the Innovatest", "request": R.request(f).get("id", f.name), "study": name,
            "written": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        plotpage.write_plot(Path(f) / name / "plot.html", p, meta, tool="innot " + __version__)
    except (OSError, ValueError, TypeError) as ex:           # the study's result stands without its page (ftirt)
        out["plot_error"] = f"the plot page was not written: {ex}"
        return out
    out["plot_file"] = f"{name}/plot.html"
    return out


def _heartbeat(f: Path, done: threading.Event) -> None:
    while not done.is_set():
        R.heartbeat(f)
        done.wait(HEARTBEAT_S)


def run(folder) -> dict:
    """Runs the request in `folder` to its end; returns its final state."""
    from . import instrument
    f = Path(folder)
    req, studies = R.request(f), R.studies(f)
    order = req.get("order") or list(studies)
    prof = profile.load()
    stopped = lambda: R.cancelled(f) is not None or LIFE.exit_requested()      # noqa: E731
    done = threading.Event()
    threading.Thread(target=_heartbeat, args=(f, done), daemon=True).start()
    lock = InstrumentLock(config.lock_path())
    t0, acquisition, state, error, before, inst, go = time.monotonic(), 0.0, "failed", None, {}, None, None
    try:
        R.set_state(f, state="running", stage="taking the instrument", studies=len(order))
        busy = lock.take(req["id"], {"tool": "innot"})
        if busy:
            raise Refused(f"the Innovatest is busy with request {busy.get('request')} ({busy.get('user')}, since "
                          f"{busy.get('since')}): wait, or cancel it")
        if not config.simulated() and not prof.get("reviewed"):
            raise Refused("the profile was not reviewed by a person: `innot profile show`, then "
                          "`innot profile set reviewed true`")
        inst = instrument.connect()
        now = inst.status()
        if not now.get("reachable"):
            raise Refused(f"the Innovatest cannot be reached: {now.get('why')}")
        all_read_only = all(studies[n].get("kind") in S.READ_ONLY_KINDS for n in order)
        dialogs = [] if all_read_only else inst.dialogs()
        if dialogs:
            raise Refused(f"Impressions shows {', '.join(repr(d) for d in dialogs)}: close "
                          f"{'it' if len(dialogs) == 1 else 'them'} at the PC first (a command could go into it)")
        series_from = None
        starts = {}                         # a test after a method change: its series from RESULTS' first row (17:05:
        #                                     the Vickers series began after the row RESULTS held at the start, n=2 of 3)
        overview_seen = nudge_seen = turret_seen = False
        set_to = None                       # a method study earlier in the request: the tests after it use its scale
        tests_before = 0                    # 2026-12-22 (P9.2): RESULTS fills during a request
        emptied = False                     # a method change earlier in the request: RESULTS emptied then
        with (inst.preflight() if hasattr(inst, "preflight") else nullcontext()):
            for n in order:                 # checked before anyone is asked (2026-12-21: the scale came after the go-ahead)
                if studies[n].get("kind") == "turret":
                    turret_seen = True
                if studies[n].get("kind") == "method":
                    now = inst.method_ready() or {}
                    shown = set_to if set_to is not None else now.get("shown")
                    changes = str(shown or "").replace(" ", "").upper() != \
                        str(studies[n].get("scale") or "").replace(" ", "").upper()
                    rows_now = 0 if emptied else now.get("rows", 0)
                    if changes and (rows_now or tests_before) and \
                            studies[n].get("archive") not in ("save", "discard"):
                        raise Refused(f"{n}: Impressions will ask whether to save its RESULTS "
                                      f"({rows_now} now{f', and {tests_before} from this request' if tests_before else ''}) "
                                      "into an archive when the method changes: say archive \"save\" with "
                                      "archive_name, or \"discard\"")
                    set_to = studies[n].get("scale")
                    if changes:
                        tests_before, emptied = 0, True     # an answered question empties RESULTS
                if studies[n].get("kind") in S.TEST_KINDS:
                    tests_before += int(studies[n].get("count", 1) or 1)
                if (studies[n].get("kind") in ("nudge", "goto", "turret") or studies[n].get("count", 1) > 1) \
                        and not nudge_seen:
                    nudge_seen = True
                    try:
                        inst.nudge_ready()
                    except RuntimeError as ex:
                        raise Refused(f"{n}: {ex}")
                if studies[n].get("kind") in ("overview", "sample") and not overview_seen:
                    overview_seen = True        # 2026-12-22 (P5.3): "already on" came after the go-ahead
                    try:
                        inst.overview_ready()
                    except RuntimeError as ex:
                        raise Refused(f"{n}: {ex}")
                if studies[n].get("kind") in S.TEST_KINDS:
                    if set_to is not None and str(set_to).replace(" ", "").upper() != \
                            str(studies[n].get("scale") or "").replace(" ", "").upper():
                        raise Refused(f"{n}: scale {studies[n].get('scale')!r}, but the method study before it sets "
                                      f"{set_to!r}")
                    try:
                        ready = inst.check_ready({**studies[n], "_after_method": set_to is not None,
                                                  "_after_turret": turret_seen}) or {}
                    except RuntimeError as ex:
                        raise Refused(f"{n}: {ex}")
                    if series_from is None:     # the RESULTS rows before this request: its series starts after them
                        series_from = len(((ready.get("results") or {}).get("rows")) or [])
                    if emptied:                 # a method change before it emptied RESULTS
                        starts[n] = 0
        before = {} if all_read_only else inst.snapshot()
        moving = [n for n in order if studies[n].get("kind") in S.GO_AHEAD_KINDS]
        if moving:
            R.set_state(f, stage="waiting for the go-ahead")
            go = goahead.ask(f, S.question_text(moving, studies), wait_s=prof["operator"]["answer_wait_min"] * 60,
                             stopped=lambda _f: LIFE.exit_requested())
            R.set_state(f, go_ahead={k: go.get(k) for k in ("answer", "answered_in", "waited_s")})
        state = "finished"
        for i, name in enumerate(order):
            if stopped():
                state = "stopped"
                for rest in order[i:]:              # every study has a result: these were never started
                    R.write_result(f, rest, {"complete": False, "skipped": "STOP before it started"})
                break
            s = studies[name]
            if name in moving and (go or {}).get("answer") != "yes":
                why = {"no": "the person said no", "none": "no answer in time",
                       "stopped": "STOP while waiting"}.get((go or {}).get("answer"), "no go-ahead")
                R.write_result(f, name, {"complete": False, "skipped": why})
                if (go or {}).get("answer") == "stopped":
                    state = "stopped"
                    break
                continue
            R.set_state(f, stage="running", study=name, study_index=i + 1)
            t = time.monotonic()
            try:
                res = with_plot_page(f, name, KIND_RUNNERS[s["kind"]](         # pictures: the request's folder
                    inst, {**s, "_pictures_dir": str(Path(f) / "pictures" / name), "_series_from": starts.get(name, series_from),
                           "_say": lambda text, _n=name: R.set_state(f, stage=text, study=_n)}, stopped))
                if s.get("sample_label"):          # the sample's label (2026.12.22.33): `sample` sets other labels' aside
                    res = {**res, "sample_label": s["sample_label"]}
                R.write_result(f, name, {"complete": True, "seconds": round(time.monotonic() - t, 2), **res})
            except instrument.Stopped as ex:
                R.write_result(f, name, {"complete": False, "stopped": str(ex),
                                         "seconds": round(time.monotonic() - t, 2)})
                state = "stopped"
                break
            except Exception as ex:                 # this study's error in its own result; the request ends
                R.write_result(f, name, {"complete": False, "error": f"{type(ex).__name__}: {ex}"[:1000],
                                         "seconds": round(time.monotonic() - t, 2),
                                         **({"autofocus": ex.detail} if getattr(ex, "detail", None) else {})})
                raise
            finally:
                acquisition += time.monotonic() - t
    except Refused as ex:
        state, error = "refused", str(ex)
    except Exception as ex:  # noqa: BLE001 - the request ends; the set-up is still put back
        state, error = "failed", f"{type(ex).__name__}: {ex}"
        traceback.print_exc()
    finally:
        restored, left = None, {}
        if inst is not None and before:
            try:
                restored = inst.restore(before)
            except Exception as ex:  # noqa: BLE001
                restored = {"error": f"{type(ex).__name__}: {ex}"}
            try:                                    # what still differs, whoever changed it
                left = statecompare.changes(before, inst.snapshot(), ignore=inst.VOLATILE)
            except Exception as ex:  # noqa: BLE001
                left = {"(could not read it again)": [None, f"{type(ex).__name__}: {ex}"[:200]]}
        lock.release(req["id"])
        why = {"refused": error, "failed": error, "stopped": "STOP"}.get(state) or state
        for n in order:                             # every study has a result: a chat tells "never started" from
            if not R.result(f, n):                  # "lost" (ftirt 2026.12.12.4)
                R.write_result(f, n, {"complete": False, "skipped": f"not started: {why}"})
        stop = R.cancelled(f)
        R.set_state(f, state=state, stage=None, error=error, restored=restored,
                    stopped_from=(stop or {}).get("by"), seconds=round(time.monotonic() - t0, 1),
                    **({"left_changed": left, "left_changed_said": "still different on the Innovatest from before the "
                        "request: " + statecompare.said(left)} if left else {}))
        done.set()
        try:
            from .facility import FAC
            FAC.record_usage(FAC.request_usage(f, {**req, "studies": studies}, state, acquisition_s=acquisition))
        except Exception:  # noqa: BLE001 - usage never fails a request
            pass
    return R.state(f)


def spawn(f) -> str:
    """The runner in its own process, detached: it outlives the MCP call (and the SSH session) that started it."""
    pkg_parent = Path(__file__).resolve().parents[1]
    return procs.spawn_detached([sys.executable, "-m", "innovatest_translator.cli", "run-request", str(f)], f,
                                pythonpath=pkg_parent)
