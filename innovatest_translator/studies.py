"""studies.py: the study format: what a chat may ask, how it is checked, how long it takes.

A request is {name: study}; each study has a `kind`. TEMPLATE: the two kinds here are placeholders that show the
machinery: `wait` (something that takes a while; STOP ends it), and `move` (something a person must allow first:
the go-ahead). Replace them with the Innovatest's own kinds (GUIDE.md, "The study format"); keep every error saying the
fix. Make the first real kinds ones that only read: then the installer, the session window, the facility and the chat
are tried on the real instrument with nothing able to move (instront, 2026-12-11); motion comes after the chat tests.

`diagnostics` stays: the admin's, read only (every value the software shows: Instrument.snapshot(), and its open
dialogs), never a facility user's (facility.py) nor in a user's study_format. Phase 1 ("every value compared with the
screen") then runs from the chat, with a screenshot of the software beside it (ftirt found every bench item so).
"""
from __future__ import annotations

import math
import re

from . import config

ADMIN_KINDS = ("diagnostics",)              # the instrument admin's only (read only): never a facility user's
SIM_ONLY = ("wait", "move")                 # template placeholder kinds: simulator only (INNOT_MODE=sim)
KINDS = ("read", "hardness_test", "hardness_test_remote", "method", "overview", "nudge", "goto", "turret",
         "sample") + SIM_ONLY + ADMIN_KINDS
DEFAULT_KINDS = ("wait", "read", "hardness_test")   # a facility user's until an admin allows more (wait: sim only);
#                                    hardness_test_remote (innot presses START) only where the admin page allows it
READ_ONLY_KINDS = ADMIN_KINDS + ("read",)    # run even while Impressions shows a dialog: they only read it
GO_AHEAD_KINDS = ("move", "hardness_test_remote", "method", "overview", "nudge", "goto", "turret", "sample")  # a person allows these first, at the PC (or in the chat if allowed);
#                                    hardness_test needs none: the person at the PC presses START
TEST_KINDS = ("hardness_test", "hardness_test_remote")
PRESS = ("point", "message", "click", "invoke")   # how innot presses START (hardness_test_remote); "point" the default
SCALE_RE = re.compile(r"^(HR[A-Z0-9]{1,4}|HV[0-9.]{1,5}|HK[0-9.]{1,5}|HB[A-Z0-9._/]{1,12})$")
TEST_TIMEOUT_S = (20, 600, 180)             # hardness_test's timeout_s: least, most, default
SERIES_COUNT = (1, 5, 1)                    # hardness_test_remote's count: least, most, default (his practice: 3-5)
STEP_MAX_MM = 5.0                           # a series' step_mm, each axis
SERIES_MAX_MM = 10.0                        # a series' whole length (the overview's limit)


def default_step_mm(scale) -> dict:
    """The stage's move between a series' tests when step_mm is not given, by the scale's method (2026-12-22): well
    clear of the last indent (Vickers/Knoop indents at the facility's loads are under 0.1 mm across; HR15T's under
    0.3 mm): to check against the standards' spacings for other loads and materials."""
    sc = str(scale or "").replace(" ", "").upper()
    if sc.startswith(("HV", "HK")):
        return {"x": 0.25, "y": 0.0}
    if sc.startswith("HB"):
        return {"x": 4.0, "y": 0.0}
    return {"x": 2.0, "y": 0.0}


def step_of(study) -> dict:
    st = study.get("step_mm")
    if isinstance(st, dict):
        return {"x": st.get("x", 0), "y": st.get("y", 0)}
    return default_step_mm(study.get("scale"))
# What a chat gets of the results (labt's compact): lists over 30 items cut to 30 evenly spaced ones, unless named here
# (tables: every row counts), by key ("table") or dotted path ("results.*.peaks"); CUT_IN_CHAT "series" cuts only
# lists of numbers, of rows of numbers or of records of numbers, whatever their names (instront 2026.12.12).
WHOLE_IN_CHAT: tuple = ()
CUT_IN_CHAT = "all"
# A line of this instrument's own after labt's reporting note, in every `instrument` and `study_status` answer
# (labt 2026.12.16.1: chats linked values of their own accord despite the instructions; the note travels with them).
REPORTING = ""
# This instrument's own reporting rules, as bullets ("- ..."), put after the template's in the MCP server's instructions
# (its software's names and units, what never to rename): write them here, not in mcp_server.py, so the template's
# own bullets merge at each `copier update` (labt 2026.12.16.2).
REPORTING_RULES = """- A hardness value goes with its scale exactly as Impressions gives it ("81.2 HR15T"): never converted to another scale,
  rounded, or compared with a material's expected hardness unless the person asks.
- Impressions' words, ids and units as returned (lab2 "HR15T", "Z:19.3953 mm"); a picture (get_image) is described as
  what it shows, not interpreted."""

FORMAT = {
    "kinds": {
        "wait": {"seconds": "how long (0.1 to the profile's study_minutes_max)", "example": {"kind": "wait",
                                                                                           "seconds": 2}},
        "move": {"to_mm": "where to (|to_mm| <= the profile's move_max_mm); a person allows it first (the go-ahead)",
                 "example": {"kind": "move", "to_mm": 1.5}},
        "overview": {"what": "the whole sample photographed with Impressions' overview camera: innot presses its "
                             "button (the STAGE MOVES about 52 mm in Y to put the sample under that camera), reads "
                             "the screen with pictures (live.png: the overview as on screen) and Impressions' own "
                             "Overview.bmp (overview.png, full resolution), presses it again (the stage moves back) "
                             "and checks the stage returned within 0.05 mm. Refused when the overview is already on. "
                             "A person allows it first. Not a facility user's unless the admin page allows it. "
                             "Returns the stage before, under the camera and after (camera_offset_mm).",
                     "example": {"kind": "overview"}},
        "sample": {"what": "where on the loaded sample a sitting's tests go, planned from Impressions' overview: innot "
                           "first presses Autofocus on the sample under the cross (the HEAD MOVES down to its "
                           "surface; the turret turned to 10x first if an indenter is in place; focus: false skips "
                           "it, only when the head is already focused on this sample: the overview camera is on the "
                           "head and its scale holds only so), then turns the overview on (the STAGE MOVES about 52 mm under its camera and back, as "
                           "`overview`), finds the sample (the region under the red cross, brighter than the mount: the "
                           "cross must be on the sample) and the indents "
                           "it can see (Rockwell, heavy Vickers; HV0.3's are under a pixel), adds the tests it knows of "
                           "(its own records of the last `hours`, default 24, and Impressions' live export; "
                           "since: \"YYYY-MM-DD HH:MM\" or \"HH:MM\" counts only those from then, as when the "
                           "sample was put back; tests a sitting made with another `label` are another sample's and set "
                           "aside: give each sample its own label; new_sample: true ignores them all, for a fresh "
                           "sample, with a `warning` "
                           "when the plan falls on them; a `warning` when known tests "
                           "fall off the sample's outline: it may have been moved), and places every requested test "
                           "group inside the sample, clear of the edge (margin_mm 1.0, rockwell_margin_mm 1.5, "
                           "brinell_margin_mm 2.5) and of every indent (vickers_clear_mm 0.3, big_clear_mm 1.0, "
                           "rockwell_clear_mm 2.0, brinell_clear_mm 3.0), nearest the sample's middle and within "
                           "10 mm of the cross (and within 10 mm between consecutive groups). Specify either `tests`: "
                           "an ordered list of 1-8 groups [{scale (any HR/HV/HK/HBW scale), count (1-5; default 3 "
                           "for HV/HK, 1 for HR/HBW), step_mm?, name?, autofocus?, diagonal_tolerance_pct?, "
                           "margin_mm?, clear_mm?}], OR the shorthand `vickers` ({scale, count, step_mm}) and/or "
                           "`rockwell` ({scale, count, step_mm}). Moves nothing else and tests nothing: returns "
                           "plan.png (get_image: outline green, indents seen yellow, known orange, each planned group "
                           "in its colour starting cyan, magenta, lime, blue...), `tests` (each group's spots as "
                           "moves and stage X, Y) and `sitting`: the ready request (turret to 10x before autofocus "
                           "whenever an indenter is in place, methods with unique archives named from `label`, gotos, "
                           "series, turret_after default \"10x\" or null), to run unchanged with run_studies after "
                           "looking at the plan, the stage not moved in between. A person allows the overview first.",
                   "example": {"kind": "sample", "tests": [{"scale": "HV0.3", "count": 3},
                                                           {"scale": "HR15T", "count": 3}], "label": "sample 12"}},
        "turret": {"what": "an objective turned into place by a click on its position on Quick Controls' turret "
                           "wheel, as a person does it (innot moves the PC's pointer): to \"10x\" (or \"2.5x\", "
                           "\"20x\", \"40x\"). After a Rockwell test the indenter stays in place (the live view "
                           "dark, Autofocus greyed, also after a method change): this brings the live view back. now: "
                           "the tool in place (\"HR1/16\", \"HRDIA\", \"10x\"...), else told from the newest "
                           "export row. Done when Autofocus is enabled again. A person allows it first (the turret "
                           "turns).",
                   "example": {"kind": "turret", "to": "10x"}},
        "goto": {"what": "the stage moved to a spot by a double-click on Impressions' big view, as a person does it "
                         "(innot moves the PC's pointer). fx, fy: where, from the red cross, as fractions of the "
                         "view's half width and half height (right and down positive; within ±0.95). view: \"live\" "
                         "(the default: within the camera's field, a fraction of a mm) or \"overview\" (innot turns "
                         "the overview on, the STAGE MOVES about 52 mm in Y, double-clicks on the sample there, turns "
                         "it off: the spot under the indenter; at most 10 mm). A person allows it first. Refused while "
                         "the overview is on, Impressions is busy or a test runs. Returns the stage before and after "
                         "(moved_mm), mm_per_px, and pictures (read: the live view at the new spot). Or by a "
                         "distance: dx_mm, dy_mm (stage mm, at most 10; either may be left out as 0) in place of fx, "
                         "fy: view \"auto\" (the default then) takes the live view within its reach (about 0.25 mm "
                         "in X, 0.2 mm in Y) and the overview beyond it, finishing with a live double-click; returns "
                         "off_target_mm.",
                 "example": {"kind": "goto", "dx_mm": 1.5, "dy_mm": 0}},
        "nudge": {"what": "the stage moved with one of the arrows of Impressions' on-screen pad: innot puts the "
                          "PC's pointer on it and presses it `times` times (1-5, default 1), each held `hold_s` "
                          "(0.05-1.0 s, default 0.15), and follows the stage's X, Y until still after each. direction: "
                          "up, down, left, right, left_up, right_up, left_down, right_down (the pad's buttons as they "
                          "look on screen). No further press once the stage is 2 mm from where the study began. A "
                          "person allows it first. Refused while the overview is on, Impressions is busy or a test "
                          "runs. Returns each press's move (moved_mm) and its timeline.",
                  "example": {"kind": "nudge", "direction": "right"}},
        "method": {"what": "Impressions set to a method and scale through its Method popup, as a person does it "
                           "(innot moves the PC's pointer: Method, then the method, then the scale's button), then "
                           "checked on the main screen; nothing pressed when it already shows that scale. A person "
                           "allows it first (the go-ahead: the turret may turn to the method's indenter). Not a "
                           "facility user's unless the admin page allows it. scale: Rockwell \"HR15T\", \"HRC\"; "
                           "Vickers \"HV0.3\", \"HV10\"; Knoop \"HK0.2\"; Brinell \"HBW2.5/62.5\" (ball mm / load "
                           "kgf). A test after it in the same request is checked against the new scale. "
                           "archive: when RESULTS holds tests (now, or from tests earlier in the request) Impressions "
                           "asks \"Do you want to save your results into an archive?\" when the method changes; "
                           "\"save\" answers Yes and saves them under archive_name (letters, digits, space . _ -; up "
                           "to 60; not one already in its Archive folder), \"discard\" answers No; refused before "
                           "the go-ahead when it is needed and not given.",
                   "example": {"kind": "method", "scale": "HR15T", "archive": "save",
                               "archive_name": "sample 12 vickers"}},
        "read": {"what": "read only: what Impressions shows now (the scale, the RESULTS list, settings it shows, whether "
                         "START can be pressed, the newest result files and export files) and pictures of its window and "
                         "live view (pictures: true, the default; get_image shows them)",
                 "example": {"kind": "read"}},
        "hardness_test": {"what": "one hardness test at the stage's current position, START pressed by the person at the "
                                  "PC: innot checks the scale and that no dialog is open, asks the person to press START "
                                  "in Impressions, then follows the test and reads back the result (Impressions' row of "
                                  "its live export, the RESULTS row, pictures). The sample is placed and focused by the "
                                  "person (asked to press Autofocus, then START; autofocus: false asks for START "
                                  "only); scale: the one Impressions must show (it is not changed); timeout_s: how long "
                                  "to wait for START and the result (20-600, default 180). The tester is stopped with "
                                  "Impressions' red STOP or the emergency stop. Rockwell, the facility's practice: "
                                  "the first test on a sample is often off (mechanical seating), so run 3-5 (several "
                                  "hardness_test studies in one request, the sample moved and focused before each "
                                  "START) and compare them: each result has `series`, the RESULTS list's values of "
                                  "this scale with their mean, std, min, max and range; which to use is the user's "
                                  "choice. Vickers: each result has `diagonals`, the indentation's d1 and d2, their "
                                  "difference in % of their mean and whether it is within diagonal_tolerance_pct "
                                  "(default 5: ISO 6507-1 7.7, flat surfaces; a larger difference is stated in the "
                                  "report); measured and flagged, no test dropped",
                          "example": {"kind": "hardness_test", "scale": "HR15T"}},
        "hardness_test_remote": {"what": "the same, START pressed by innot after a person's go-ahead at the PC (the "
                                         "admin's, and a user's only where the admin page allows it). press: how "
                                         "(point, the default: the PC's mouse pointer moved onto START, then the "
                                         "button's own mouse-down, held 0.15 s, and mouse-up; START took them only with "
                                         "the pointer on it, 2026-12-21; message: the same without moving the pointer; "
                                         "click: a quick real click; invoke: UI Automation's Invoke, which did not start a "
                                         "test on 2026-12-21). autofocus: true (the default) has innot press Impressions' Autofocus first and wait for it, "
                                         "then START (the facility's practice, 2026-12-21); false skips it. autofocus_press: how (click, the default: a real "
                                         "click with the PC's mouse pointer, the only way that started it on "
                                         "2026-12-21; point; message; invoke). count: "
                                         "how many tests (1-5, default 1): the first where the stage is, each next "
                                         "after moving the stage by step_mm ({\"x\", \"y\"} mm, each within ±5; "
                                         "default by the scale: Vickers/Knoop 0.25 in X, Rockwell 2 in X, Brinell 4 "
                                         "in X; the whole series within 10 mm) with a double-click on Impressions' "
                                         "view (as goto). Two tests in one request need a goto (or a count's step) "
                                         "between them: else the second would indent the same spot. Returns each "
                                         "test (`tests`, with the stage's X, Y), the moves, and the series (mean, "
                                         "std, range). innot's STOP ends the waiting only. sample_label: the sample's label "
                                         "(a `sample` sitting sets it), kept with the tests",
                                 "example": {"kind": "hardness_test_remote", "scale": "HV0.3", "count": 3}},
        "diagnostics": {"what": "the admin's only, read only: every value Impressions shows, and its open dialogs",
                        "example": {"kind": "diagnostics"}},
    },
    "conventions": ("A request is {name: study}; studies run in `order` (run_studies' list of the names), else in "
                    "the order the names arrive, which on the way from a chat may be sorted alphabetically (ftirt, "
                    "2026-12-11): give order whenever it matters. Units: s, mm."),
}


def _num(v) -> bool:
    """A real, finite number: not a bool, not NaN or Infinity (JSON from a chat can carry them, and every comparison
    with NaN is false, so `s < 0.1` and `s > max` both let it through: instront, ftirt, 2026-12-12)."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def available_kinds() -> tuple[str, ...]:
    """Kinds available in the current mode: SIM_ONLY (wait, move) only under INNOT_MODE=sim."""
    return KINDS if config.simulated() else tuple(k for k in KINDS if k not in SIM_ONLY)


def describe(kind: str | None = None, allowed_kinds=None) -> dict:
    """FORMAT filtered by mode, facility policy (`allowed_kinds`) and optional `kind` (single or comma-separated)."""
    all_kinds = FORMAT["kinds"]
    live = set(available_kinds())
    avail = [k for k in all_kinds if k in live and (allowed_kinds is None or k in allowed_kinds)]
    extra: dict = {}
    if kind:
        req = [x.strip() for x in re.split(r"[,\s]+", str(kind)) if x.strip()]
        picked = [k for k in req if k in avail]
        unknown = [k for k in req if k not in avail]
        kinds_out = {k: all_kinds[k] for k in picked}
        extra["all_kinds"] = avail
        if unknown:
            extra["unknown_kinds"] = unknown
    else:
        kinds_out = {k: all_kinds[k] for k in avail}
    return {"kinds": kinds_out, **extra, "conventions": FORMAT["conventions"]}


def estimate_s(study: dict) -> float:
    k = study.get("kind")
    if k == "wait":
        return float(study.get("seconds") or 0)
    if k == "move":
        return 2.0
    if k == "diagnostics":
        return 1.0
    if k == "read":
        return 5.0
    if k == "method":
        return 10.0
    if k == "overview":
        return 120.0
    if k == "sample":
        return 150.0 + (25.0 if study.get("focus", True) else 0.0)
    if k == "turret":
        return 30.0
    if k == "goto":
        if "dx_mm" in study or "dy_mm" in study:
            return 25.0 if study.get("view") == "live" else 180.0
        return 150.0 if study.get("view") == "overview" else 25.0
    if k == "nudge":
        return 20.0 * int(study.get("times", 1) if isinstance(study.get("times"), int) else 1)
    if k in TEST_KINDS:
        n = study.get("count", 1) if isinstance(study.get("count"), int) else 1
        return 60.0 * n + 50.0 * max(n - 1, 0)
    return 0.0


def check(name: str, study, prof: dict) -> list[str]:
    """Every error in one study, each saying the fix."""
    avail = available_kinds()
    if not isinstance(study, dict):
        return [f"{name}: a study is an object with a kind ({', '.join(avail)})"]
    k = study.get("kind")
    if k not in avail:
        if k in SIM_ONLY:
            return [f"{name}: kind {k!r} is for the simulator only (INNOT_MODE=sim); on the tester use "
                    f"{', '.join(avail)}"]
        return [f"{name}: kind {k!r} is not one of {', '.join(avail)}"]
    lim = prof["limits"]
    errors = []
    if k == "wait":
        s = study.get("seconds")
        if not _num(s) or s < 0.1:
            errors.append(f"{name}: seconds: a finite number, at least 0.1")
        elif s > lim["study_minutes_max"] * 60:
            errors.append(f"{name}: seconds {s:g} is over the longest study ({lim['study_minutes_max']:g} min): "
                          "split it")
    if k == "move":
        to = study.get("to_mm")
        if not _num(to):
            errors.append(f"{name}: to_mm: a finite number (mm)")
        elif abs(to) > lim["move_max_mm"]:
            errors.append(f"{name}: to_mm {to:g} is beyond {lim['move_max_mm']:g} mm (the profile's move_max_mm)")
    if k == "method":
        from .impressions import method_target, ARCHIVE_NAME_RE
        try:
            method_target(study.get("scale"))
        except ValueError as ex:
            errors.append(f"{name}: {ex}")
        a = study.get("archive")
        if a is not None and a not in ("save", "discard"):
            errors.append(f"{name}: archive: \"save\" (with archive_name) or \"discard\"")
        elif a == "save" and not (isinstance(study.get("archive_name"), str)
                                  and ARCHIVE_NAME_RE.match(study["archive_name"])):
            errors.append(f"{name}: archive_name: letters, digits, space . _ - (up to 60; starting with a letter or "
                          "digit)")
        elif a != "save" and "archive_name" in study:
            errors.append(f"{name}: archive_name goes with archive \"save\" only")
    if k == "nudge":
        from .impressions import NUDGE_BUTTONS, NUDGE_HOLD_S, NUDGE_TIMES
        if study.get("direction") not in NUDGE_BUTTONS:
            errors.append(f"{name}: direction: one of {', '.join(NUDGE_BUTTONS)}")
        h = study.get("hold_s", NUDGE_HOLD_S[2])
        if not _num(h) or not NUDGE_HOLD_S[0] <= h <= NUDGE_HOLD_S[1]:
            errors.append(f"{name}: hold_s: {NUDGE_HOLD_S[0]:g} to {NUDGE_HOLD_S[1]:g} s")
        t = study.get("times", NUDGE_TIMES[2])
        if isinstance(t, bool) or not isinstance(t, int) or not NUDGE_TIMES[0] <= t <= NUDGE_TIMES[1]:
            errors.append(f"{name}: times: a whole number, {NUDGE_TIMES[0]} to {NUDGE_TIMES[1]}")
    if k == "turret":
        from .impressions import TURRET, TURRET_OBJECTIVES, turret_position
        if study.get("to") not in TURRET_OBJECTIVES:
            errors.append(f"{name}: to: one of {', '.join(TURRET_OBJECTIVES)}")
        if "now" in study and turret_position(study["now"]) is None:
            errors.append(f"{name}: now: one of {', '.join(TURRET.values())}")
    if k == "sample":
        errors += _sample_errors(name, study)
    if k == "goto":
        from .impressions import GOTO_F_MAX, GOTO_OVERVIEW_MAX_MM
        by_mm = "dx_mm" in study or "dy_mm" in study
        if by_mm and ("fx" in study or "fy" in study):
            errors.append(f"{name}: either fx, fy (a point of the view) or dx_mm, dy_mm (a distance), not both")
        elif by_mm:
            if study.get("view", "auto") not in ("auto", "live", "overview"):
                errors.append(f"{name}: view: \"auto\", \"live\" or \"overview\"")
            d = [study.get(a, 0) for a in ("dx_mm", "dy_mm")]
            for a, v in zip(("dx_mm", "dy_mm"), d):
                if not _num(v) or abs(v) > GOTO_OVERVIEW_MAX_MM:
                    errors.append(f"{name}: {a}: a number of mm within ±{GOTO_OVERVIEW_MAX_MM:g}")
            if all(_num(v) for v in d):
                from .impressions import live_reach
                if not any(d):
                    errors.append(f"{name}: dx_mm, dy_mm: both 0, nothing to move")
                elif study.get("view") == "live" and not live_reach(*d):
                    errors.append(f"{name}: ({d[0]:g}, {d[1]:g}) mm is beyond the live view's reach (about 0.25 mm "
                                  "in X, 0.2 mm in Y): view \"auto\" or \"overview\"")
        else:
            if study.get("view", "live") not in ("live", "overview"):
                errors.append(f"{name}: view: \"live\" or \"overview\"")
            for a in ("fx", "fy"):
                v = study.get(a)
                if not _num(v) or abs(v) > GOTO_F_MAX:
                    errors.append(f"{name}: {a}: a number within ±{GOTO_F_MAX:g} (a fraction of the view's half "
                                  "size from the red cross; right and down positive), or dx_mm, dy_mm")
    if k in ("read", "overview", "goto") and "pictures" in study and not isinstance(study["pictures"], bool):
        errors.append(f"{name}: pictures: true or false")
    if k in TEST_KINDS:
        sc = study.get("scale")
        if not isinstance(sc, str) or not SCALE_RE.match(sc.replace(" ", "")):
            errors.append(f"{name}: scale: the scale Impressions shows, as it shows it (\"HR15T\", \"HRC\", \"HV1\")")
        lo, hi, _ = TEST_TIMEOUT_S
        to = study.get("timeout_s", TEST_TIMEOUT_S[2])
        if not _num(to) or not lo <= to <= hi:
            errors.append(f"{name}: timeout_s: {lo} to {hi} s")
        if "pictures" in study and not isinstance(study["pictures"], bool):
            errors.append(f"{name}: pictures: true or false")
        dt = study.get("diagonal_tolerance_pct", 5)
        if not _num(dt) or not 0.1 <= dt <= 50:
            errors.append(f"{name}: diagonal_tolerance_pct: 0.1 to 50 (% of the diagonals' mean; default 5, ISO 6507-1)")
        if "autofocus" in study and not isinstance(study["autofocus"], bool):
            errors.append(f"{name}: autofocus: true or false")
        if k == "hardness_test_remote" and study.get("autofocus_press", "click") not in PRESS:
            errors.append(f"{name}: autofocus_press: one of {', '.join(PRESS)}")
        if k == "hardness_test_remote" and study.get("press", PRESS[0]) not in PRESS:
            errors.append(f"{name}: press: one of {', '.join(PRESS)}")
        if k == "hardness_test_remote":
            c = study.get("count", SERIES_COUNT[2])
            if isinstance(c, bool) or not isinstance(c, int) or not SERIES_COUNT[0] <= c <= SERIES_COUNT[1]:
                errors.append(f"{name}: count: a whole number, {SERIES_COUNT[0]} to {SERIES_COUNT[1]}")
            elif "step_mm" in study or c > 1:
                st = study.get("step_mm", default_step_mm(study.get("scale")))
                if not isinstance(st, dict) or set(st) - {"x", "y"} or not all(_num(st.get(a, 0)) for a in "xy") \
                        or max(abs(st.get("x", 0)), abs(st.get("y", 0))) > STEP_MAX_MM:
                    errors.append(f"{name}: step_mm: {{\"x\", \"y\"}} mm, each within ±{STEP_MAX_MM:g}")
                elif not (st.get("x", 0) or st.get("y", 0)):
                    errors.append(f"{name}: step_mm: not 0 in both: each test would indent the same spot")
                elif (c - 1) * max(abs(st.get("x", 0)), abs(st.get("y", 0))) > SERIES_MAX_MM:
                    errors.append(f"{name}: the series is {(c - 1) * max(abs(st.get('x', 0)), abs(st.get('y', 0))):g} mm "
                                  f"long, beyond {SERIES_MAX_MM:g} mm")
    if k in TEST_KINDS and "sample_label" in study:
        from .impressions import ARCHIVE_NAME_RE
        sl = study["sample_label"]
        if not isinstance(sl, str) or not ARCHIVE_NAME_RE.match(sl) or len(sl) > 36:
            errors.append(f"{name}: sample_label: the sample's label, as `sample`'s label (letters, digits, space . _ -; "
                          "up to 36)")
    test_keys = {"kind", "scale", "timeout_s", "pictures", "diagonal_tolerance_pct", "autofocus", "sample_label"}
    keys = {"wait": {"kind", "seconds"}, "move": {"kind", "to_mm"}, "diagnostics": {"kind"},
            "read": {"kind", "pictures"}, "hardness_test": test_keys, "method": {"kind", "scale", "archive", "archive_name"}, "overview": {"kind", "pictures"},
            "nudge": {"kind", "direction", "hold_s", "times"},
            "goto": {"kind", "view", "fx", "fy", "dx_mm", "dy_mm", "pictures"},
            "turret": {"kind", "to", "now"},
            "sample": {"kind", "tests", "vickers", "rockwell", "label", "new_sample", "hours", "since", "turret_after",
                       "focus", "margin_mm", "rockwell_margin_mm", "brinell_margin_mm", "vickers_clear_mm",
                       "big_clear_mm", "rockwell_clear_mm", "brinell_clear_mm"},
            "hardness_test_remote": test_keys | {"press", "autofocus_press", "count", "step_mm"}}[k]
    extra = set(study) - keys
    if extra:
        errors.append(f"{name}: unknown keys {', '.join(sorted(extra))} (study_format lists each kind's)")
    return errors


SAMPLE_MM = {"margin_mm": (0.3, 5.0), "rockwell_margin_mm": (0.5, 5.0), "brinell_margin_mm": (0.5, 6.0),
             "vickers_clear_mm": (0.1, 5.0), "big_clear_mm": (0.3, 5.0), "rockwell_clear_mm": (1.0, 10.0),
             "brinell_clear_mm": (1.0, 10.0)}
MAX_SAMPLE_GROUPS = 8
SAMPLE_GROUP_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$")
SAMPLE_GROUP_KEYS = {"scale", "count", "step_mm", "autofocus", "diagonal_tolerance_pct", "margin_mm", "clear_mm"}


def _sample_group_errors(prefix: str, t, want_prefixes=None, allow_name: bool = False) -> list:
    from .impressions import method_target
    if not isinstance(t, dict):
        return [f"{prefix}: {{\"scale\", \"count\"?, \"step_mm\"?}}"]
    errs = []
    allowed = SAMPLE_GROUP_KEYS | ({"name"} if allow_name else set())
    extra = set(t) - allowed
    if extra:
        errs.append(f"{prefix}: unknown keys {', '.join(sorted(extra))} ({', '.join(sorted(allowed))})")
    if allow_name and "name" in t:
        gn = t["name"]
        if not isinstance(gn, str) or not SAMPLE_GROUP_NAME_RE.match(gn) or gn in ("turret_first", "back_to_10x"):
            errs.append(f"{prefix}: name: letters, digits, _ or - (up to 32; not turret_first or back_to_10x)")
    sc = t.get("scale")
    sc_norm = sc.replace(" ", "").upper() if isinstance(sc, str) else ""
    if want_prefixes is not None:
        if not isinstance(sc, str) or not SCALE_RE.match(sc_norm) or not sc_norm.startswith(want_prefixes):
            errs.append(f"{prefix}: scale: " + ("a Vickers or Knoop scale (\"HV0.3\", \"HK0.2\")"
                                                if "HV" in want_prefixes else "a Rockwell scale (\"HR15T\", \"HRC\")"))
            return errs
    if not isinstance(sc, str) or not SCALE_RE.match(sc_norm):
        errs.append(f"{prefix}: scale: a supported scale (\"HV0.3\", \"HK0.2\", \"HR15T\", \"HRC\", \"HBW2.5/62.5\")")
        return errs
    try:
        method_target(sc)
    except ValueError as ex:
        errs.append(f"{prefix}: {ex}")
        return errs
    default_c = 3 if sc_norm.startswith(("HV", "HK")) else 1
    c = t.get("count", default_c)
    if isinstance(c, bool) or not isinstance(c, int) or not SERIES_COUNT[0] <= c <= SERIES_COUNT[1]:
        errs.append(f"{prefix}: count: a whole number, {SERIES_COUNT[0]} to {SERIES_COUNT[1]}")
    else:
        st = t.get("step_mm", default_step_mm(sc)) if ("step_mm" in t or c > 1) else None
        if st is not None:
            if not isinstance(st, dict) or set(st) - {"x", "y"} or not all(_num(st.get(a, 0)) for a in "xy") \
                    or max(abs(st.get("x", 0)), abs(st.get("y", 0))) > STEP_MAX_MM or not (st.get("x") or st.get("y")):
                errs.append(f"{prefix}: step_mm: {{\"x\", \"y\"}} mm, each within ±{STEP_MAX_MM:g}, not both 0")
            elif (c - 1) * max(abs(st.get("x", 0)), abs(st.get("y", 0))) > SERIES_MAX_MM:
                errs.append(f"{prefix}: series length {(c - 1) * max(abs(st.get('x', 0)), abs(st.get('y', 0))):g} mm "
                            f"is beyond {SERIES_MAX_MM:g} mm (fewer tests or smaller step_mm)")
    if "autofocus" in t and not isinstance(t["autofocus"], bool):
        errs.append(f"{prefix}: autofocus: true or false")
    if "diagonal_tolerance_pct" in t:
        dt = t["diagonal_tolerance_pct"]
        if not _num(dt) or not 0.1 <= dt <= 50:
            errs.append(f"{prefix}: diagonal_tolerance_pct: 0.1 to 50")
    if "margin_mm" in t and (not _num(t["margin_mm"]) or not 0.3 <= t["margin_mm"] <= 6.0):
        errs.append(f"{prefix}: margin_mm: 0.3 to 6 mm")
    if "clear_mm" in t and (not _num(t["clear_mm"]) or not 0.1 <= t["clear_mm"] <= 10.0):
        errs.append(f"{prefix}: clear_mm: 0.1 to 10 mm")
    return errs


def _sample_errors(name: str, study: dict) -> list:
    errors = []
    has_tests = "tests" in study
    has_legacy = "vickers" in study or "rockwell" in study
    if has_tests and has_legacy:
        errors.append(f"{name}: use either tests (a list of test groups) or vickers/rockwell, not both")
    elif not has_tests and not has_legacy:
        errors.append(f"{name}: give tests (a list of test groups, e.g. "
                      "[{\"scale\": \"HV0.3\", \"count\": 3}, {\"scale\": \"HR15T\", \"count\": 3}]) or vickers/rockwell")
    elif has_tests:
        ts = study["tests"]
        if not isinstance(ts, list) or not 1 <= len(ts) <= MAX_SAMPLE_GROUPS:
            errors.append(f"{name}: tests: a list of 1 to {MAX_SAMPLE_GROUPS} test groups")
        else:
            seen_names, reserved = set(), {"turret_first", "back_to_10x"}
            for i, g in enumerate(ts):
                g_errs = _sample_group_errors(f"{name}: tests[{i}]", g, want_prefixes=None, allow_name=True)
                errors += g_errs
                if isinstance(g, dict) and isinstance(g.get("name"), str) and SAMPLE_GROUP_NAME_RE.match(g["name"]):
                    gn = g["name"]
                    if gn in seen_names:
                        errors.append(f"{name}: tests[{i}]: duplicate group name {gn!r}")
                    seen_names.add(gn)
                    gen = {gn, f"{gn}_method", f"to_{gn}", f"turret_before_{gn}"}
                    if gen & reserved:
                        errors.append(f"{name}: tests[{i}]: name {gn!r} collides with another group's generated study")
                    reserved |= gen
    else:
        for part, want in (("vickers", ("HV", "HK")), ("rockwell", ("HR",))):
            if part not in study or study[part] is None:
                continue
            errors += _sample_group_errors(f"{name}: {part}", study[part], want_prefixes=want, allow_name=False)
        if not study.get("vickers") and not study.get("rockwell"):
            errors.append(f"{name}: vickers or rockwell: at least one test group is required")
    lab = study.get("label", "innot sample")
    from .impressions import ARCHIVE_NAME_RE
    if not isinstance(lab, str) or not ARCHIVE_NAME_RE.match(lab) or len(lab) > 36:
        errors.append(f"{name}: label: letters, digits, space . _ - (up to 36; starting with a letter or digit): the "
                      "archives are named \"<label> before <date time>\" and \"<label> <group> <date time>\"")
    if "new_sample" in study and not isinstance(study["new_sample"], bool):
        errors.append(f"{name}: new_sample: true or false")
    if "focus" in study and not isinstance(study["focus"], bool):
        errors.append(f"{name}: focus: true or false")
    if "since" in study:
        from .sample import parse_since
        try:
            parse_since(study["since"])
        except (ValueError, TypeError):
            errors.append(f"{name}: since: \"YYYY-MM-DD HH:MM\", or \"HH:MM\" for today (the tester PC's time): "
                          "only the tests made from then count")
        if study.get("new_sample"):
            errors.append(f"{name}: since or new_sample, not both (new_sample counts no tests at all)")
    h = study.get("hours", 24)
    if not _num(h) or not 0 <= h <= 24 * 30:
        errors.append(f"{name}: hours: 0 to 720 (how far back innot's records count)")
    ta = study.get("turret_after", "10x")
    from .impressions import TURRET_OBJECTIVES
    if ta is not None and ta not in TURRET_OBJECTIVES:
        errors.append(f"{name}: turret_after: one of {', '.join(TURRET_OBJECTIVES)}, or null")
    for key, (lo, hi) in SAMPLE_MM.items():
        if key in study and (not _num(study[key]) or not lo <= study[key] <= hi):
            errors.append(f"{name}: {key}: {lo:g} to {hi:g} mm")
    return errors


def order_errors(studies: dict, order) -> list:
    """`order`, when given: every study's name once, nothing else (ftirt 2026.12.11.49)."""
    if order is None or order == []:
        return []
    if not isinstance(order, list) or not all(isinstance(n, str) for n in order):
        return ["order: a list of the studies' names"]
    errs = []
    if len(set(order)) != len(order):
        errs.append("order: each name once")
    missing, extra = [n for n in studies if n not in order], [n for n in order if n not in studies]
    if missing:
        errs.append(f"order: missing {', '.join(missing)}")
    if extra:
        errs.append(f"order: no study named {', '.join(extra)}")
    return errs


def validate(studies, prof: dict, order=None) -> dict:
    """{ok, studies: {name: {ok, kind, errors, estimate_s}}, order, minutes, errors}. order: the names in the order
    they run (a chat's {name: study} may reach innot with its names sorted); else the order they came in."""
    if not isinstance(studies, dict) or not studies:
        return {"ok": False, "studies": {}, "order": [], "minutes": 0, "errors": ["studies: {name: study}, at least one"]}
    oerr = order_errors(studies, order)
    names = list(order) if order and not oerr else list(studies)
    last_test = None                     # 2026-12-21: a second press at the same spot indents it again; since
    for n in names:                      # 2026-12-22.15 innot moves the stage (goto): one between any two tests
        st = studies.get(n)
        if not isinstance(st, dict):
            continue
        if st.get("kind") == "goto":
            last_test = None
        elif st.get("kind") in TEST_KINDS:      # hardness_test: the person at the PC moves the sample between
            if last_test is not None and st.get("kind") == "hardness_test_remote":
                oerr = list(oerr) + [f"{last_test}, {n}: two tests with no goto between them: the second would "
                                     "indent the same spot; put a goto between them, or use count with step_mm"]
            last_test = n
    out, total = {}, 0.0
    for name, s in studies.items():
        errs = check(name, s, prof)
        est = estimate_s(s) if isinstance(s, dict) else 0
        total += est
        out[name] = {"ok": not errs, "kind": s.get("kind") if isinstance(s, dict) else None, "errors": errs,
                     "estimate_s": round(est, 1)}
    return {"ok": all(r["ok"] for r in out.values()) and not oerr, "studies": out,
            "order": list(order) if order and not oerr else list(studies),
            "minutes": round(total / 60.0, 2), "errors": oerr}


def question_text(names: list[str], studies: dict) -> str:
    """The go-ahead's question: what will move or open, and how far. TEMPLATE: the Innovatest's own words."""
    tests = [n for n in names if studies[n].get("kind") == "hardness_test_remote"]
    moves = [n for n in names if studies[n].get("kind") == "move"]
    methods = [n for n in names if studies[n].get("kind") == "method"]
    views = [n for n in names if studies[n].get("kind") in ("overview", "sample")]
    nudges = [n for n in names if studies[n].get("kind") == "nudge"]
    gotos = [n for n in names if studies[n].get("kind") == "goto"]
    turrets = [n for n in names if studies[n].get("kind") == "turret"]
    parts = []
    if turrets:
        parts.append(f"innot will turn the turret to {', '.join(str(studies[n].get('to')) for n in turrets)} by a "
                     "click on Quick Controls' wheel: the turret turns above the sample. Is the way clear? Nobody "
                     "touches the mouse until Autofocus is back (innot moves it).")
    if gotos:
        from .impressions import live_reach

        def through_overview(st):
            if "dx_mm" in st or "dy_mm" in st:
                v = st.get("view", "auto")
                return v == "overview" or (v == "auto" and _num(st.get("dx_mm", 0)) and _num(st.get("dy_mm", 0))
                                           and not live_reach(st.get("dx_mm", 0), st.get("dy_mm", 0)))
            return st.get("view") == "overview"

        def where(st):
            if "dx_mm" in st or "dy_mm" in st:
                return f"by X {st.get('dx_mm', 0):+g} mm, Y {st.get('dy_mm', 0):+g} mm"
            return f"to ({st.get('fx')}, {st.get('fy')}) of the {st.get('view', 'live')} view"
        ov = [n for n in gotos if through_overview(studies[n])]
        parts.append(f"innot will move the stage by double-clicking Impressions' view ({', '.join(where(studies[n]) for n in gotos)}) "
                     "under the indenter" + (" (through the overview: first about 52 mm under the overview camera "
                                             "and back, at most 10 mm to the spot)" if ov else " (within the camera's "
                                                                                              "field)") +
                     ". Is the indenter up and the way clear around the stage? Nobody touches the mouse until it is "
                     "still (innot moves it). The emergency stop stops the tester.")
    if nudges:
        what = ", ".join(f"{studies[n].get('direction')} x{studies[n].get('times', 1)} "
                         f"({studies[n].get('hold_s', 0.15):g} s)" for n in nudges)
        parts.append(f"innot will press the arrows of Impressions' stage pad ({what}): the stage moves under the "
                     "indenter, at most 2 mm per study. Is the indenter up and the way clear around the stage? Nobody "
                     "touches the mouse until it is still (innot moves it). The emergency stop stops the tester.")
    focus = [n for n in names if studies[n].get("kind") == "sample" and studies[n].get("focus", True)]
    if focus:
        parts.append("innot will press Autofocus on the sample under the cross: the head moves down to its surface "
                     "(the turret turned to 10x first if an indenter is in place). Is the red cross on the sample?")
    if views:
        parts.append("innot will turn on Impressions' overview camera: the stage moves about 52 mm to put the "
                     "sample under it, then back. Is the way clear around the stage? Nobody touches the mouse until "
                     "it is back (innot moves it).")
    if methods:
        parts.append(f"innot will set Impressions to {', '.join(str(studies[n].get('scale')) for n in methods)} "
                     "through its Method popup: the turret may turn to that method's indenter. Is the way clear? "
                     "Nobody touches the mouse until it is set (innot moves it).")
        arch = [studies[n] for n in methods if studies[n].get("archive")]
        if arch:
            parts.append("If Impressions asks whether to save its RESULTS into an archive, innot answers: " + "; ".join(
                f"before {st.get('scale')}: " + (f"Yes, saved as {st.get('archive_name')!r}" if st["archive"] == "save"
                                                  else "No (not saved)") for st in arch) + ".")
    series_ = [n for n in tests if studies[n].get("count", 1) > 1]
    if series_:
        parts.append("Between the tests of " + ", ".join(
            f"{n} ({studies[n]['count']} tests)" for n in series_) + " innot moves the stage by " + ", ".join(
            f"X {step_of(studies[n])['x']:+g}, Y {step_of(studies[n])['y']:+g} mm" for n in series_) +
            " with double-clicks on Impressions' view (beyond about 0.25 mm through the overview: the stage goes "
            "about 52 mm under its camera and back).")
    if tests:
        af = any(studies[n].get("autofocus", True) for n in tests)
        mouse = af or any(studies[n].get("press", PRESS[0]) in ("point", "click") for n in tests)
        parts.append(f"innot will press {'Autofocus, then ' if af else ''}START in Impressions "
                     f"({', '.join(f'{n}: {studies[n].get('scale')}' for n in tests)}): "
                     f"the indenter comes down at the current position. Is the sample in place{'' if af else ' and focused'}, "
                     f"and the way clear?{' Nobody touches the mouse until START is pressed (innot moves it).' if mouse else ''} innot's STOP does not stop the tester: Impressions' red STOP or the emergency stop does.")
    if moves:
        where = ", ".join(f"{n} to {studies[n].get('to_mm')} mm" for n in moves)
        parts.append(f"innot will move the Innovatest ({where}). Is the way clear, and may it move?")
    return " ".join(parts) + " Answer yes or no."
