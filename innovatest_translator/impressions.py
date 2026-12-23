"""impressions.py: what innot reads of Impressions 4 (hardnessTester.exe) on the tester's PC, read only.

The first probe (planning.md 1.3): the program's process and version, whether it listens on the network (its
robotic interface: `RoboticInterfacePort` in its machine settings, planning.md 1.1), its windows and their controls as
UI Automation and Win32 see them (Q4: DevExpress 19.2 WinForms), and its newest result files. Nothing here clicks,
types or writes: every call reads. pywinauto and pywin32 are imported inside the functions that use them, so
`innot-mcp` starts light and this module imports on any computer (the tests).
"""
from __future__ import annotations

import heapq
import os
import re
import time
from pathlib import Path

EXE = "hardnessTester.exe"
TREE_DEPTH = 6                  # how deep the probe's dump of a window goes
TREE_ITEMS = 600                # at most this many controls per window and backend (the dump says when it stopped)
NEWEST = 8                      # newest files listed per data folder
MAIN = "MainForm"               # Impressions' main window (title "IMPRESSIONS"), probes of 2026-12-18
NOT_DIALOGS = ("SplashWindow",) # visible windows that are not dialogs (class): the full-screen splash behind MainForm
SCREEN_DEPTH = 10               # how deep the screen's reading goes (MainForm's controls sit at depth 4-5)
SCREEN_ITEMS = 800              # at most this many controls per window
WANTED = ("listViewResults", "lab2", "btnStartTest", "cameraView", "directShowCamera", "labResult",
          "btnAutoFocus", "btnMethod")


def process():
    """Impressions' running process (psutil.Process), or None."""
    import psutil
    for p in psutil.process_iter(["name", "exe", "pid", "create_time"]):
        if (p.info.get("name") or "").lower() == EXE.lower():
            return p
    return None


def folder(proc=None) -> Path | None:
    """Impressions' folder: the running program's, else where the setup looks (winsetup.find_impressions)."""
    exe = None
    if proc is not None:
        try:
            exe = proc.exe()
        except Exception:                                  # another account's process: no access
            exe = None
    if exe:
        return Path(exe).parent
    from .winsetup import find_impressions
    found = find_impressions()
    return found.parent if found else None


def network(pid: int, conns=None) -> dict:
    """The process's sockets: what it listens on (TCP), binds (UDP) and is connected to. conns: psutil's list (tests)."""
    if conns is None:
        import psutil
        conns = psutil.net_connections(kind="inet")
    listen, udp, peers = [], [], []
    for c in conns:
        if c.pid != pid:
            continue
        local = f"{c.laddr.ip}:{c.laddr.port}" if c.laddr else None
        if c.status == "LISTEN":
            listen.append(local)
        elif c.type == 2 and not c.raddr:                  # SOCK_DGRAM
            udp.append(local)
        elif c.raddr:
            peers.append({"local": local, "remote": f"{c.raddr.ip}:{c.raddr.port}", "status": c.status})
    return {"tcp_listening": sorted(set(listen)), "udp_bound": sorted(set(udp)), "connections": peers}


def newest_files(base: Path | None) -> dict:
    """The newest files in Impressions' data folders (names, sizes, times): where results land. One scan and one
    stat per file (2026.12.18.11, the audit: Data walked twice, three stats a file); Data/Snapshots listed by itself,
    not inside Data."""
    if base is None:
        return {}

    def scan(d: Path, deep: bool, skip=()) -> list:
        out, stack = [], [d]
        while stack:
            cur = stack.pop()
            try:
                with os.scandir(cur) as it:
                    for e in it:
                        if e.is_dir(follow_symlinks=False):
                            if deep and e.name not in skip:
                                stack.append(Path(e.path))
                        elif e.is_file(follow_symlinks=False):
                            st = e.stat()
                            out.append((st.st_mtime, st.st_size, e.path))
            except OSError:
                continue
        return [(mt, size, Path(p)) for mt, size, p in heapq.nlargest(NEWEST, out, key=lambda t: t[0])]

    out = {}
    for sub, deep, skip in (("Data", True, ("Snapshots",)), ("Programs", False, ()), ("Archive", False, ()),
                            ("Data/Snapshots", False, ())):
        d = base / sub
        if not d.is_dir():
            continue
        out[sub] = [{"file": str(p.relative_to(base)), "bytes": size,
                     "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mt))}
                    for mt, size, p in scan(d, deep, skip)]
    return out


def tree(wrapper, depth: int = TREE_DEPTH, items: int = TREE_ITEMS) -> dict:
    """A window's controls as nested rows {type, name, id, class, enabled, children}, depth- and count-limited."""
    count = [0]

    def row(w, d):
        count[0] += 1
        ei = w.element_info
        r = {"type": _get(lambda: ei.control_type), "name": _get(lambda: ei.name),
             "id": _get(lambda: ei.automation_id) or None, "class": _get(lambda: ei.class_name),
             "enabled": _get(lambda: ei.enabled)}
        r = {k: v for k, v in r.items() if v not in (None, "")}
        if d < depth:
            kids = []
            for c in _get(w.children, []) or []:
                if count[0] >= items:
                    r["cut"] = True
                    break
                kids.append(row(c, d + 1))
            if kids:
                r["children"] = kids
        return r

    out = row(wrapper, 0)
    return {"controls": count[0], "complete": count[0] < items, "root": out}


def _get(f, default=None):
    try:
        return f()
    except Exception:
        return default


def _try(f):
    """f()'s value, or the error in its own words (a probe's point)."""
    try:
        return f()
    except Exception as ex:  # noqa: BLE001
        return {"error": f"{type(ex).__name__}: {ex}"}


def windows(pid: int, backend: str = "uia", dump: bool = False) -> list:
    """Impressions' top-level windows (title, class, visible, rectangle); dump=True adds each one's control tree."""
    from pywinauto import Desktop
    out = []
    for w in Desktop(backend=backend).windows(process=pid):
        r = {"title": _get(w.window_text), "class": _get(w.class_name), "visible": _get(w.is_visible),
             "rect": _get(lambda: str(w.rectangle()))}
        if dump:
            t0 = time.monotonic()
            r["tree"] = tree(w)
            r["tree"]["seconds"] = round(time.monotonic() - t0, 2)
        out.append(r)
    return out


GENERIC = ("panelBackground", "tbValue")   # ids Impressions repeats inside every number field (probes of 2026-12-18)
NAME_PARTS = 3                  # a dialog's name: its id and at most this many of its words
NAME_CHARS = 90


def _value(w, typ: str, cid: str | None):
    """A control's setting, read only: a check box's tick (True/False; None: mixed), an option button's selection,
    a text or number field's text. Never a password field's."""
    if typ == "CheckBox":
        st = _get(lambda: w.iface_toggle.CurrentToggleState)
        return {0: False, 1: True}.get(st) if st is not None else None
    if typ == "RadioButton":
        sel = _get(lambda: w.iface_selection_item.CurrentIsSelected)
        return bool(sel) if sel is not None else None
    if typ == "Edit" and "password" not in (cid or "").lower():
        return _get(lambda: w.iface_value.CurrentValue)
    return None


def _value_key(typ: str, cid: str | None, ancestors: list) -> str:
    """The key of a setting: its own id, but a number field's text box (tbValue_textbox, the same id in every field)
    under the field's own id (nudDwellTime, editLowerLimit, numericUpDownDelay); txtArchivePath_textbox:
    txtArchivePath."""
    cid = cid or typ.lower()
    if cid.endswith("_textbox"):
        base = cid[: -len("_textbox")]
        if base not in GENERIC:
            return base
        for a in reversed(ancestors):
            if a and not any(a.startswith(g) for g in GENERIC):
                return a
    return cid


def _heading(text: str) -> bool:
    """A dialog's heading: capitals, mostly letters ('SYSTEM SETTINGS', 'LIMITS'; not '% RH', not a serial number)."""
    alnum = [c for c in text if c.isalnum()]
    letters = [c for c in alnum if c.isalpha()]
    return text.isupper() and len(letters) >= 3 and len(letters) >= 0.6 * len(alnum)


def _dialog_name(cid, title, heads: list, tabs: list, words: list, buttons: list) -> str:
    """A dialog by its id and a few of its words: its heading (capitals: 'SYSTEM SETTINGS'), the tab shown, else
    its first words, else (a popup menu) its buttons. 'SettingsDlg: SYSTEM SETTINGS / Sensors',
    'HelpMenu: Manual / Service', 'WarningForm: Tester starts initializing, keep hands away'."""
    parts = []
    for p in heads + tabs + ([] if heads or tabs else words) + ([] if heads or tabs or words else buttons):
        if p and p not in parts:
            parts.append(p)
    more = len(parts) > NAME_PARTS
    text = " / ".join(parts[:NAME_PARTS]) + (" / ..." if more else "")
    if len(text) > NAME_CHARS:
        text = text[: NAME_CHARS - 3].rstrip() + "..."
    return f"{cid or title or 'a window'}: {text or title or ''}".rstrip(": ")


def _elem_info(w):
    ei = w.element_info
    return (_get(lambda: ei.control_type), _get(lambda: ei.name), _get(lambda: ei.automation_id) or None,
            _get(lambda: ei.enabled))


def _node_dialog_name(w, cid, title) -> str:
    heads, tabs, words, buttons = [], [], [], []
    for c in _get(w.descendants, []) or []:
        typ, name, ccid, _ = _elem_info(c)
        name = " ".join(str(name or "").split())
        if not name:
            continue
        if typ == "Text":
            (heads if _heading(name) else words).append(name)
        elif typ == "Pane" and (ccid or "").lower().startswith("tab") and "control" not in (ccid or "").lower():
            tabs.append(name)
        elif typ == "Button":
            buttons.append(name)
    return _dialog_name(cid, title, heads, tabs, words, buttons)


def _is_chart(cid) -> bool:
    """Impressions' charts (chartForce: the force curve after a test; chartCaseDepth): their insides are left out."""
    return str(cid or "").lower().startswith("chart")


def read_window(wrapper, depth: int = SCREEN_DEPTH, items: int = SCREEN_ITEMS) -> dict:
    """One window, compact (probes of 2026-12-18: every WinForms control has its name as automation id):
    {"id", "title", "texts": {key: text}, "values": {key: setting}, "disabled": [ids],
     "controls": ["Button btnStartTest 'START'", ... "(disabled)"], "dialogs": [names], "inner", "complete"}.
    texts: the words Impressions shows in Text (label) controls, keyed by id; an id seen twice gets its parent's id
    in front ("labD1.label"), then a number. values: check boxes, option buttons, text and number fields (_value).
    disabled: the ids of the controls that cannot be used now (Measure, the main window behind a dialog).
    dialogs: windows inside this one (WarningForm, SettingsDlg, LimitsEditor, Info sit inside MainForm), each named
    by _dialog_name. inner: the first id below the window itself (a popup menu's: HelpMenu, Method)."""
    texts: dict = {}
    values: dict = {}
    disabled: list = []
    controls: list = []
    dialogs: list = []
    count = [0]
    inner = [None]
    found: dict = {}

    def put(d: dict, key: str, val, parent):
        if key in d:
            key = f"{parent}.{key}" if parent else key
            n = 2
            while key in d:
                key, n = f"{key.rsplit('#', 1)[0]}#{n}", n + 1
        d[key] = val

    def walk(w, d, ancestors):
        if count[0] >= items:
            return False
        typ, name, cid, enabled = _elem_info(w)
        if typ == "Image" and str(name or "").startswith("Data Point"):
            return True                                       # a chart's point (2026-12-21: ~800 after a test)
        count[0] += 1
        parent = ancestors[-1] if ancestors else None
        label = f"{typ} {cid or '-'}" + (f" {name!r}" if name else "") + ("" if enabled is not False else " (disabled)")
        controls.append(label)
        if d > 0 and cid and inner[0] is None:
            inner[0] = cid
        if cid in WANTED and cid not in found:
            found[cid] = w
        if enabled is False and cid and d > 0:
            disabled.append(cid)
        if typ == "Text" and name:
            put(texts, cid or "text", " ".join(str(name).split()), parent)
        if typ in ("CheckBox", "RadioButton", "Edit"):
            v = _value(w, typ, cid)
            if v is not None:
                put(values, _value_key(typ, cid, ancestors), v, parent)
        if typ == "Window" and d > 0:
            dialogs.append(_node_dialog_name(w, cid, name))
        if d < depth and not _is_chart(cid):                  # a chart's inside: its points, legend, axes
            for c in _get(w.children, []) or []:
                if walk(c, d + 1, ancestors + [cid]) is False:
                    return False
        return True

    complete = walk(wrapper, 0, []) is not False
    typ, name, cid, _ = _elem_info(wrapper)
    return {"id": cid, "title": name, "texts": texts, "values": values, "disabled": sorted(set(disabled)),
            "controls": controls, "dialogs": dialogs, "inner": inner[0], "complete": complete,
            "name": _node_dialog_name(wrapper, cid or inner[0], name) if cid != MAIN else None, "found": found}


INNER_PANELS = {"labTitlePatternEditor": "PatternEditor"}   # panels inside MainForm that lock it as a dialog does,
#                                 by their title label (2026-12-21: the Pattern Editor is a Pane, not a Window, and
#                                 was not named as a dialog; it disables START and 70 controls). Shown only while open.


def screen(pid: int) -> dict:
    """Impressions' visible windows, read compact (read_window), and every dialog it shows (probes of 2026-12-18):
    any window of its own other than the main one (LoginForm 'Login', Info, and the untitled popup menus: HelpMenu,
    TestSettingsMenu, Method, DwellTime...), and a window inside the main one (WarningForm, SettingsDlg). Empty
    windows (a menu's shadow: one Pane; the disabled one behind a dialog) are left out.
    {"windows": {id: ...}, "dialogs": [...], "seconds"}."""
    t0 = time.monotonic()
    out, own, inside = {}, [], []
    tops, how = top_windows(pid)
    for w in tops:
        if not _get(w.is_visible) or _get(w.class_name) in NOT_DIALOGS:
            continue
        r = read_window(w)
        name = r.pop("name")
        if r["id"] != MAIN and not r["inner"] and not r["texts"] and not r["title"]:
            continue                                          # empty: a shadow, or the window behind a dialog
        key = r["id"] or r["inner"] or r["title"] or f"window{len(out) + 1}"
        while key in out:
            key += "+"
        out[key] = r
        inside += r.pop("dialogs")
        if r["id"] != MAIN:
            own.append(name)
    for r in out.values():
        if r.get("id") == MAIN:
            for lab, panel in INNER_PANELS.items():
                if (r.get("texts") or {}).get(lab):
                    inside.append(f"{panel}: {r['texts'][lab]}")
    names = list(dict.fromkeys(own + inside))                # one window can be seen both ways
    found = {}
    for r in out.values():
        for cid, node in (r.pop("found", None) or {}).items():
            found.setdefault(cid, node)
    return {"windows": out, "dialogs": names, "seconds": round(time.monotonic() - t0, 2), "read_by": how,
            "_found": found, "_main": next((w for w in tops if _get(lambda: w.element_info.automation_id) == MAIN),
                                           None)}


def top_windows(pid: int) -> tuple[list, str]:
    """Impressions' top-level windows: through UI Automation's cache (uia.py: one call a window, walked locally),
    else pywinauto (another computer's tests, or the cache failing: said in `read_by`)."""
    why = "pywinauto"
    if os.name == "nt":
        try:
            from . import uia
            u = uia.UIA.get()
            try:
                wins = u.windows(pid, skip_classes=NOT_DIALOGS)
            except TypeError:
                wins = u.windows(pid)
            if wins:
                return wins, "uia cache"
            why = "pywinauto (the cache found no window of the process)"
        except Exception as ex:  # noqa: BLE001
            why = f"pywinauto (the cache failed: {type(ex).__name__}: {ex})"
    from pywinauto import Desktop
    return list(Desktop(backend="uia").windows(process=pid)), why


def dialogs(pid: int) -> list:
    """Only the dialogs, for the runner's check before a request that changes anything (UIA without walking
    MainForm's full tree, else screen()'s)."""
    if os.name == "nt":
        try:
            from . import uia
            u = uia.UIA.get()
            if hasattr(u, "dialog_windows"):
                has_inner = True
                try:
                    got = u.dialog_windows(pid, main_id=MAIN, skip_classes=NOT_DIALOGS,
                                           inner_ids=tuple(INNER_PANELS))
                except TypeError:
                    has_inner = False
                    got = u.dialog_windows(pid, main_id=MAIN, skip_classes=NOT_DIALOGS)
                if got is not None:
                    own_nodes, inside_nodes = got
                    own, inside = [], []
                    for w in own_nodes:
                        r = read_window(w)
                        name = r.pop("name")
                        if r["id"] != MAIN and not r["inner"] and not r["texts"] and not r["title"]:
                            continue                                  # empty: a shadow, or the window behind a dialog
                        inside += r["dialogs"]
                        if r["id"] != MAIN:
                            own.append(name)
                    for d in inside_nodes:
                        _, title, cid, _ = _elem_info(d)
                        if cid in INNER_PANELS:
                            if not getattr(d, "offscreen", False) and _name(d):
                                inside.append(f"{INNER_PANELS[cid]}: {_name(d)}")
                        else:
                            inside.append(_node_dialog_name(d, cid, title))
                    if not has_inner:
                        got_in = u.find_many(pid, [(lab, False) for lab in INNER_PANELS], skip_classes=NOT_DIALOGS)
                        for lab, panel in INNER_PANELS.items():
                            n = got_in.get(lab)
                            if n is not None and not getattr(n, "offscreen", False) and _name(n):
                                inside.append(f"{panel}: {_name(n)}")
                    return list(dict.fromkeys(own + inside))
        except Exception:  # noqa: BLE001
            pass
    return screen(pid)["dialogs"]


def _win32_windows(pid: int) -> list[dict]:
    """Top-level windows of pid via win32gui (no pywinauto wrapper per window): [{"visible", "title"}]."""
    try:
        import win32gui
        import win32process
    except ImportError:
        return windows(pid, backend="win32")
    out = []

    def cb(hwnd, _):
        try:
            _, wpid = win32process.GetWindowThreadProcessId(hwnd)
            if wpid == pid:
                vis = bool(win32gui.IsWindowVisible(hwnd))
                out.append({"visible": vis, "title": win32gui.GetWindowText(hwnd) if vis else ""})
        except Exception:  # noqa: BLE001
            pass
        return True

    win32gui.EnumWindows(cb, None)
    return out


def file_version(exe: Path) -> str | None:
    from .winsetup import _file_version
    return _file_version(exe)


def status() -> dict:
    """Cheap: whether Impressions runs, its version and main window's title (Win32: no UI Automation walk)."""
    if os.name != "nt":
        return {"reachable": False, "why": "Impressions runs on the tester's Windows PC"}
    p = process()
    if p is None:
        return {"reachable": False, "why": f"Impressions ({EXE}) is not running in any session"}
    base = folder(p)
    st = {"reachable": True, "why": "Impressions runs", "pid": p.pid,
          "program": str(base / EXE) if base else None,
          "version": file_version(base / EXE) if base else None}
    wins = _try(lambda: _win32_windows(p.pid))
    if isinstance(wins, dict) or not wins:
        st["why"] = ("Impressions runs, but this session sees none of its windows (the bridge runs in its desktop "
                     "session)")
        st["windows_error"] = wins.get("error") if isinstance(wins, dict) else None
    else:
        st["windows"] = [w["title"] for w in wins if w.get("visible") and w.get("title")]
    return st


def probe(full: bool = False) -> dict:
    """Everything readable, read only (`innot probe`, the diagnostics kind, the runner's before/after): the process,
    its sockets, the screen compact (screen()), the newest files. full=True adds both full window trees (UI
    Automation and Win32: the first probe's form, 600 000 characters: discovery only)."""
    st = status()
    if not st.get("pid"):
        return {**st, "files": _try(lambda: newest_files(folder()))}
    pid = st["pid"]
    base = Path(st["program"]).parent if st.get("program") else folder()
    sc = _try(lambda: screen(pid))
    out = {**st,
           "network": _try(lambda: network(pid)),
           "dialogs": sc.get("dialogs", []) if isinstance(sc, dict) and "error" not in sc else sc,
           "screen": {k: v["texts"] for k, v in sc["windows"].items()} if "windows" in sc else sc,
           "values": {k: v["values"] for k, v in sc["windows"].items() if v["values"]} if "windows" in sc else None,
           "disabled": {k: v["disabled"] for k, v in sc["windows"].items()} if "windows" in sc else None,
           "controls": {k: v["controls"] for k, v in sc["windows"].items()} if "windows" in sc else None,
           "screen_seconds": sc.get("seconds") if isinstance(sc, dict) else None,
           "screen_read_by": sc.get("read_by") if isinstance(sc, dict) else None,
           "files": _try(lambda: newest_files(base))}
    if full:
        out["uia"] = _try(lambda: windows(pid, "uia", dump=True))
        out["win32"] = _try(lambda: windows(pid, "win32", dump=True))
    return out


# ---- 2026.12.18.9: what a study reads and does (the `read` and `hardness_test` kinds), in the bridge's session

START = "btnStartTest"          # the START/STOP button (manual 5.4.30: blue START ready, red STOP busy: pressing it
#                                 then stops the machine; START disabled: not ready). Its colour is not in UI Automation.
STATUS = "StatusForm"           # the TEST PROGRESS window, there while a test runs (2026-12-21, a test by hand:
STATUS_TEXT = "labStatus"       # "Applying preload", "Preload dwelling", ..., "Recovery dwelling"); START stays enabled
RESULTS = "listViewResults"     # the RESULTS list (Nr, Value, Scale)
LIVE = ("cameraView", "directShowCamera")   # the live view's panes, in this order
SCALE = "lab2"                  # the method button's second line: the scale ("HR15T")


def main_window(pid: int):
    """Impressions' MainForm (pywinauto UIA wrapper), or None."""
    from pywinauto import Desktop
    for w in Desktop(backend="uia").windows(process=pid):
        if _get(lambda: w.element_info.automation_id) == MAIN:
            return w
    return None


def find(root, cid: str):
    """The first control below root with this automation id, or None."""
    for c in _get(root.descendants, []) or []:
        if _get(lambda: c.element_info.automation_id) == cid:
            return c
    return None


def rows_of(lst) -> list | None:
    """The RESULTS list's rows from its node (cached or live): each item's name and its cells' words, in order."""
    if lst is None:
        return None
    rows = []
    for item in _get(lst.children, []) or []:
        if _get(lambda: item.element_info.control_type) in ("Header", "HeaderItem", "ScrollBar"):
            continue
        cells = [" ".join(str(_get(lambda: item.element_info.name) or "").split())]
        for c in _get(item.descendants, []) or []:
            n = " ".join(str(_get(lambda: c.element_info.name) or "").split())
            if n and n not in cells:
                cells.append(n)
        rows.append([x for x in cells if x])
    return rows


def _name(node) -> str | None:
    return " ".join(str(_get(lambda: node.element_info.name) or "").split()) if node is not None else None


def _current(lab) -> str | None:
    """labResult's words (its Text child: "0.0 HR15T")."""
    if lab is None:
        return None
    for c in _get(lab.descendants, []) or []:
        if _get(lambda: c.element_info.control_type) == "Text" and _name(c):
            return _name(c)
    return _name(lab)


def _start(b) -> dict:
    return {"found": b is not None, "enabled": _get(lambda: b.element_info.enabled) if b is not None else None,
            "name": _get(lambda: b.element_info.name) if b is not None else None}


def from_found(found: dict) -> dict:
    """What the kinds need, from one screen() pass: the results, the scale, START's state."""
    return {"results": {"rows": rows_of(found.get(RESULTS)), "current": _current(found.get("labResult")),
                        "scale": _name(found.get(SCALE))},
            "start": _start(found.get(START))}


def _status_from_node(w) -> dict:
    if w is None:
        return {"testing": False, "progress": None}
    text = next((c for c in (_get(w.descendants, []) or [])
                 if _get(lambda c=c: c.element_info.automation_id) == STATUS_TEXT), None)
    return _testing(w, text)


def _status_window(u, pid: int) -> dict:
    """The TEST PROGRESS window among Impressions' own visible top windows (2026-12-21: found by id under the main
    window it was a hidden copy, so a running Vickers test went unseen while the screen showed it)."""
    try:
        got = u.dialog_windows(pid, main_id=MAIN, skip_classes=NOT_DIALOGS)
    except Exception:  # noqa: BLE001
        got = None
    for w in (got or ([], []))[0]:
        if _get(lambda w=w: w.element_info.automation_id) == STATUS:
            return _status_from_node(w)
    return {"testing": False, "progress": None}


def _testing(status, text) -> dict:
    """Whether a test runs: the TEST PROGRESS window shown and its line saying a step. Impressions keeps that window,
    hidden, after a test (2026-12-21: found by id with no test running, its line empty), so found is not enough."""
    words = _name(text) if text is not None else None
    shown = status is not None and bool(_get(lambda: status.is_visible(), _get(lambda: status.is_visible, True)))
    running = bool(shown and words and words.strip())
    return {"testing": running, "progress": words if running else None}


def test_state(pid: int) -> dict:
    """The polling of a running test (hardness_test): the RESULTS list, the current result, the scale and START,
    each found by its id (UI Automation's FindFirst, cached: a few small calls, no window walked: the audit,
    2026-12-18: 4 full walks a second before). Elsewhere (tests) from one screen()."""
    if os.name == "nt":
        try:
            from . import uia
            u = uia.UIA.get()
            if hasattr(u, "find_many"):
                specs = [(RESULTS, True), (START, False), ("labResult", True), (SCALE, False)]
                has_top = True
                try:
                    got = u.find_many(pid, specs, skip_classes=NOT_DIALOGS, top_windows=(STATUS,))
                except TypeError:
                    has_top = False
                    try:
                        got = u.find_many(pid, specs, skip_classes=NOT_DIALOGS)
                    except TypeError:
                        got = u.find_many(pid, specs)
                lst, start = got.get(RESULTS), got.get(START)
                if lst is not None or start is not None:      # else (none found): one screen() below
                    prog = _status_from_node(got.get(STATUS)) if has_top else _status_window(u, pid)
                    return {"results": {"rows": rows_of(lst), "current": _current(got.get("labResult")),
                                        "scale": _name(got.get(SCALE))},
                            "start": _start(start), **prog, "read_by": "uia find"}
            else:
                lst, start = u.find(pid, RESULTS, subtree=True), u.find(pid, START)
                if lst is not None or start is not None:      # else (none found): one screen() below
                    return {"results": {"rows": rows_of(lst),
                                        "current": _current(u.find(pid, "labResult", subtree=True)),
                                        "scale": _name(u.find(pid, SCALE))},
                            "start": _start(start), "read_by": "uia find"}
        except Exception:  # noqa: BLE001
            pass
    sc = screen(pid)
    prog = (sc["windows"].get(STATUS) or {}).get("texts", {}).get(STATUS_TEXT)
    return {**from_found(sc["_found"]), "testing": STATUS in sc["windows"], "progress": prog, "read_by": "screen"}


def results(pid: int) -> dict:
    """The RESULTS list as Impressions shows it: {"rows", "current", "scale"}."""
    return test_state(pid)["results"]


def start_state(pid: int) -> dict:
    """The START/STOP button: whether it can be pressed now."""
    if os.name == "nt":
        try:
            from . import uia
            u = uia.UIA.get()
            if hasattr(u, "find_many"):
                try:
                    got = u.find_many(pid, [(START, False)], skip_classes=NOT_DIALOGS)
                except TypeError:
                    got = u.find_many(pid, [(START, False)])
                if got.get(START) is not None:
                    return _start(got[START])
        except Exception:  # noqa: BLE001
            pass
    return test_state(pid)["start"]


def takes(fn, name: str) -> bool:
    """Whether fn takes the keyword name (asked of its signature, not by calling it)."""
    import inspect
    try:
        ps = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False
    return name in ps or any(p.kind is p.VAR_KEYWORD for p in ps.values())


def _click_checked(u, pid: int, cid: str, method: str, cover_msg, window: str | None = None, **kw) -> dict:
    """Press cid checking no other window covers it in one UIA lookup (a separate cover check first where the click
    has no check_cover). Never pressed twice: whether check_cover is taken is asked of the signature, not by a
    TypeError (2026.12.22.38 caught one and pressed again: a TypeError from inside a press, after its mouse-up, would
    have pressed START a second time)."""
    from . import uia
    fn = getattr(u, method)
    if takes(fn, "check_cover"):
        try:
            return fn(pid, cid, window=window, check_cover=True, **kw)
        except uia.CoveredError as ex:
            raise RuntimeError(cover_msg(ex.by)) from None
    cov = u.covered_by(pid, cid, window=window)
    if cov:
        raise RuntimeError(cover_msg(cov)) from None
    return fn(pid, cid, window=window, **kw)


PRESS = ("point", "message", "click", "invoke")   # how START is pressed; "point" the default (2026-12-21)


def press_start(pid: int, how: str = "point") -> dict:
    """START, once, only when the button is enabled; returns the time and how. 2026-12-21: UI Automation's Invoke
    did nothing (Impressions starts a test on the button's mouse events, as a hand's click gives them), and the
    button's own mouse messages started a test only while the PC's real pointer rested on START (r15; r12-r14 with
    the pointer elsewhere did nothing). "point" (the default): the pointer moved onto START, then those messages, the
    button held 0.15 s; "message": the messages alone (the pointer stays where it is); "click": a real click via UIA;
    "invoke": UI Automation's Invoke. For all but invoke, START is checked not covered by another window first (the
    click counts only where START is on top)."""
    if how not in PRESS:
        raise ValueError(f"press: one of {', '.join(PRESS)}")
    st = start_state(pid)
    if not st["found"]:
        raise RuntimeError("Impressions' START button (btnStartTest) not found")
    if not st.get("enabled"):
        why = "disabled" if st.get("enabled") is False else "not known to be enabled"
        raise RuntimeError(f"Impressions' START is {why}: the tester is not ready (focus, settings: manual 5.4.30)")
    if os.name != "nt":
        raise RuntimeError("START is pressed on the tester's Windows PC only")
    from . import uia
    u = uia.UIA.get()
    cover_msg = lambda cov: (f"Impressions' START is covered by {cov!r} at the PC: move that window off START "
                             "(a click counts only where START is on top)")
    t = time.time()
    if how == "point":
        return {"pressed": t, "by": "point", **_click_checked(u, pid, START, "point_click", cover_msg)}
    if how == "message":
        return {"pressed": t, "by": "message", **_click_checked(u, pid, START, "post_click", cover_msg)}
    if how == "invoke":
        if not u.invoke(pid, START):
            raise RuntimeError("START has no Invoke pattern")
        return {"pressed": t, "by": "invoke"}
    return {"pressed": t, "by": "click", **_click_checked(u, pid, START, "real_click", cover_msg)}


AUTOFOCUS = "btnAutoFocus"      # Impressions' Autofocus (2026-12-21, by hand: ~13 s; the main screen locks, 78 controls
#                                 disabled, no TEST PROGRESS, Z moves; done when it unlocks: btnAutoFocus enabled again)


LOCKED_BY = "btnMethod"         # greyed while Impressions focuses or tests (2026-12-21, Autofocus by hand): the lock


def autofocus_state(pid: int) -> dict:
    """Autofocus's button (found, enabled) and whether the screen is locked (the Method button greyed: Impressions
    focusing or testing; Autofocus's own button may stay enabled, 2026-12-21)."""
    if os.name == "nt":
        try:
            from . import uia
            got = uia.UIA.get().find_many(pid, [(AUTOFOCUS, False), (LOCKED_BY, False), ("labZpos", False)],
                                          skip_classes=NOT_DIALOGS)
            if got.get(AUTOFOCUS) is not None:
                m = got.get(LOCKED_BY)
                return {**_start(got[AUTOFOCUS]),
                        "locked": None if m is None else _get(lambda: m.element_info.enabled) is False,
                        "z": _name(got.get("labZpos"))}
        except Exception:  # noqa: BLE001
            pass
    sc = screen(pid)
    m = (sc["_found"] or {}).get(LOCKED_BY)
    z = next((t for w in sc["windows"].values() for k, t in (w.get("texts") or {}).items() if k == "labZpos"), None)
    return {**_start((sc["_found"] or {}).get(AUTOFOCUS)),
            "locked": None if m is None else _get(lambda: m.element_info.enabled) is False, "z": z}


def press_autofocus(pid: int, how: str = "click") -> dict:
    """Autofocus, once, only when it is enabled and nothing covers it. how: as START (point, message, click, invoke);
    2026-12-21: its own mouse messages and Invoke did not start it, a real click did ("click", the default)."""
    if how not in PRESS:
        raise ValueError(f"autofocus_press: one of {', '.join(PRESS)}")
    st = autofocus_state(pid)
    if not st["found"]:
        raise RuntimeError("Impressions' Autofocus button (btnAutoFocus) not found")
    if not st.get("enabled"):
        raise RuntimeError("Impressions' Autofocus is not enabled now")
    if os.name != "nt":
        raise RuntimeError("Autofocus is pressed on the tester's Windows PC only")
    from . import uia
    u = uia.UIA.get()
    cover_msg = lambda cov: f"Impressions' Autofocus is covered by {cov!r} at the PC: move that window off it"
    t = time.time()
    if how == "point":
        return {"pressed": t, "by": "point", **_click_checked(u, pid, AUTOFOCUS, "point_click", cover_msg, window=MAIN)}
    if how == "message":
        return {"pressed": t, "by": "message", **_click_checked(u, pid, AUTOFOCUS, "post_click", cover_msg, window=MAIN)}
    if how == "invoke":
        if not u.invoke(pid, AUTOFOCUS, window=MAIN):
            raise RuntimeError("Autofocus has no Invoke pattern")
        return {"pressed": t, "by": "invoke"}
    return {"pressed": t, "by": "click", **_click_checked(u, pid, AUTOFOCUS, "real_click", cover_msg, window=MAIN)}


def looks_ready(rgb) -> bool | None:
    """START drawn blue (ready) rather than grey (Impressions busy): blue well above red. None when unknown."""
    if not rgb:
        return None
    r, g, b = rgb
    return b >= 120 and b - r >= 60


def start_color(pid: int) -> dict:
    """START's colour on screen and whether it looks ready (blue): what a person sees, which UI Automation does not
    (2026-12-21: START enabled throughout Autofocus for UI Automation, drawn disabled for the eye)."""
    if os.name != "nt":
        return {"rgb": None, "ready": None}
    try:
        from . import uia
        rgb = uia.UIA.get().button_rgb(pid, START)
    except Exception as ex:  # noqa: BLE001
        return {"rgb": None, "ready": None, "why": f"{type(ex).__name__}: {ex}"}
    return {"rgb": rgb, "ready": looks_ready(rgb)}


def autofocus_clear(pid: int) -> dict:
    """Whether Autofocus can take a click: found, enabled, and what covers it."""
    st = autofocus_state(pid)
    out = {**st, "covered_by": None}
    if os.name == "nt" and st["found"] and st.get("enabled") is not False:   # a disabled button takes no point:
        from . import uia                       # WindowFromPoint names the main window (2026-12-22 14:19)
        out["covered_by"] = uia.UIA.get().covered_by(pid, AUTOFOCUS, window=MAIN)
    return out


def start_clear(pid: int) -> dict:
    """Whether START can take a click: found, enabled, and not covered by another window (None: not on Windows)."""
    st = start_state(pid)
    out = {"found": st["found"], "enabled": st.get("enabled"), "covered_by": None}
    if os.name == "nt" and st["found"]:
        from . import uia
        out["covered_by"] = uia.UIA.get().covered_by(pid, START)
    return out


def _window_rect(w):
    r = w.rectangle()
    return (r.left, r.top, r.right, r.bottom)


def capture(pid: int, folder: str, main=None, found: dict | None = None) -> dict:
    """Pictures of Impressions, written to folder (PNG): window.png (the main window drawn by Windows' PrintWindow,
    whole even where another window covers it, the camera's picture included: the tester, 2026-12-18), screen.png (the
    main window's place on the screen, as seen: the session window included if it is on top), live.png (the live view,
    cut from window.png, else from screen.png). What UI Automation cannot read is in them: the force readout, the statistics line, the turret
    dial, the camera's picture. {"files": {name: {"path", "bytes", "size"}}, "errors": {...}}."""
    from PIL import Image, ImageGrab
    out, errors = {}, {}
    d = Path(folder)
    d.mkdir(parents=True, exist_ok=True)
    w = main if main is not None else main_window(pid)
    if w is None:
        return {"files": {}, "errors": {"all": "Impressions' main window not found"}}
    box = _window_rect(w)
    found = found or {}

    def keep(name, img):
        p = d / f"{name}.png"
        img.save(p)
        out[name] = {"path": str(p), "bytes": p.stat().st_size, "size": list(img.size)}

    whole = None
    try:                                                    # PrintWindow (pywin32, with pywinauto)
        import win32gui
        import win32ui
        hwnd = getattr(w, "handle", None) or _get(lambda: w.element_info.handle)
        wd, ht = box[2] - box[0], box[3] - box[1]
        if not hwnd or wd <= 0 or ht <= 0:
            raise ValueError(f"invalid window handle or size ({hwnd}, {wd}x{ht})")
        hdc = src_dc = mem = bmp = old = None
        try:
            hdc = win32gui.GetWindowDC(hwnd)
            src_dc = win32ui.CreateDCFromHandle(hdc)
            mem = src_dc.CreateCompatibleDC()
            bmp = win32ui.CreateBitmap()
            bmp.CreateCompatibleBitmap(src_dc, wd, ht)
            old = mem.SelectObject(bmp)
            import ctypes
            if not ctypes.windll.user32.PrintWindow(hwnd, mem.GetSafeHdc(), 2):      # PW_RENDERFULLCONTENT
                raise RuntimeError("PrintWindow returned 0")
            info, bits = bmp.GetInfo(), bmp.GetBitmapBits(True)
            whole = Image.frombuffer("RGB", (info["bmWidth"], info["bmHeight"]), bits, "raw", "BGRX", 0, 1)
            keep("window", whole)
        finally:
            if mem is not None and old is not None:
                _get(lambda: mem.SelectObject(old))
            if bmp is not None:
                _get(lambda: win32gui.DeleteObject(bmp.GetHandle()))
            if mem is not None:
                _get(mem.DeleteDC)
            if src_dc is not None:
                _get(src_dc.DeleteDC)
            if hdc:
                _get(lambda: win32gui.ReleaseDC(hwnd, hdc))
    except Exception as ex:  # noqa: BLE001
        errors["window"] = f"{type(ex).__name__}: {ex}"
    shot = None
    try:
        shot = ImageGrab.grab(bbox=box, all_screens=True)
        keep("screen", shot)
    except Exception as ex:  # noqa: BLE001
        errors["screen"] = f"{type(ex).__name__}: {ex}"
    # the live view, cut from window.png (whole even where windows cover it: at the tester the camera's picture is in
    # it, 2026-12-18 15:30; cut from the screen it showed Explorer), else from screen.png
    src, name = (whole, "window") if whole is not None else (shot, "screen")
    if src is not None:
        try:
            for cid in LIVE:
                pane = found.get(cid) if cid in found else find(w, cid)
                if pane is None:
                    continue
                r = _window_rect(pane)
                if r[2] - r[0] > 50 and r[3] - r[1] > 50:
                    keep("live", src.crop((r[0] - box[0], r[1] - box[1], r[2] - box[0], r[3] - box[1])))
                    out["live"].update({"from": cid, "cut_from": name})
                    break
            else:
                errors["live"] = "the live view's pane (cameraView, directShowCamera) not found"
        except Exception as ex:  # noqa: BLE001
            errors["live"] = f"{type(ex).__name__}: {ex}"
    return {"files": out, "errors": errors}


LIVE_CSV = "LiveExport.csv"     # Settings, Export: Enable live csv: one row per indentation (the tester, 2026-12-18)


def csv_rows(text: str) -> tuple[list, list]:
    """Impressions' export CSV ("sep=," or "sep=;" first, then a header): (header, rows as lists)."""
    import csv
    import io
    lines = text.splitlines()
    delim = ","
    if lines:
        first = lines[0].strip(" \r\n").strip('"')
        if first.lower().startswith("sep="):
            if len(first) == 5:
                delim = first[4]
            lines = lines[1:]
    rows = list(csv.reader(io.StringIO("\n".join(lines)), delimiter=delim))
    return (rows[0], rows[1:]) if rows else ([], [])


def row_dict(header: list, row: list) -> dict:
    """A row by its column names, empty cells left out."""
    return {h: v for h, v in zip(header, row) if v not in ("", None)}


DIAGONAL_TOL_PCT = 5.0   # ISO 6507-1 7.7: on a flat surface the two diagonals should not differ by more than 5 %; a
#                          larger difference is stated in the test report (the facility's check, 2026-12-21)


def diagonals(row: dict | None, tolerance_pct: float | None = None) -> dict | None:
    """A Vickers (or Knoop) row's two diagonals (d1, d2 in mm, as Impressions exports them), their mean, their
    difference in mm and in % of the mean, and whether that is within the tolerance (default 5 %, ISO 6507-1 7.7).
    None when the row has no two diagonals (Rockwell). Measured and flagged only: no test is dropped."""
    try:
        d1, d2 = float((row or {})["d1"]), float((row or {})["d2"])
    except (KeyError, TypeError, ValueError):
        return None
    if d1 <= 0 or d2 <= 0:
        return None
    tol = float(DIAGONAL_TOL_PCT if tolerance_pct is None else tolerance_pct)
    mean = (d1 + d2) / 2
    pct = abs(d1 - d2) / mean * 100
    return {"d1_mm": d1, "d2_mm": d2, "mean_mm": round(mean, 6), "difference_mm": round(abs(d1 - d2), 6),
            "difference_pct": round(pct, 2), "tolerance_pct": tol, "within": pct <= tol,
            "criterion": f"|d1 - d2| <= {tol:g} % of their mean (ISO 6507-1 7.7, flat surfaces: a larger "
                         "difference is stated in the test report)"}


def live_csv(path: str | None, known: dict | None = None) -> dict:
    """The live export (LiveExport.csv in the export path): {"file", "rows": count, "last": the newest row by column,
    "size", "mtime", "modified"}; {"why"} when there is none. known: an earlier answer's size and mtime: when they
    are the same the file is not read again ({"unchanged": true, ...}: the test's polling, the audit 2026-12-18)."""
    if not path:
        return {"why": "the export path is not known yet: open Settings, Export during a read once"}
    p = Path(path) / LIVE_CSV
    try:
        st = p.stat()
    except OSError:
        return {"why": f"no {LIVE_CSV} in {path} (Settings, Export: Enable live csv)"}
    stamp = {"size": st.st_size, "mtime": st.st_mtime}
    if known and known.get("size") == st.st_size and known.get("mtime") == st.st_mtime:
        return {"unchanged": True, "rows": known.get("rows"), **stamp}
    header, rows = csv_rows(p.read_text(encoding="utf-8-sig", errors="replace"))
    last = row_dict(header, rows[-1]) if rows else None
    out = {"file": str(p), "rows": len(rows), "last": last, **stamp,
           "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime))}
    dg = diagonals(last)
    if dg:
        out["last_diagonals"] = dg
    return out


LIVE_ROW_KEYS = ("Result", "Scale", "X", "Y", "Year", "Month", "Day", "Hour", "Minute", "Seconds", "Objective",
                 "Method", "Indenter", "IndenterSize")


def live_rows(path: str | None) -> dict:
    """Every row of the live export, cut to LIVE_ROW_KEYS (where each test was, its scale and time: the `sample`
    kind keeps clear of them): {"file", "rows": [...]}, {"why"} when there is none."""
    if not path:
        return {"why": "the export path is not known yet: open Settings, Export during a read once", "rows": []}
    p = Path(path) / LIVE_CSV
    try:
        text = p.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return {"why": f"no {LIVE_CSV} in {path} (Settings, Export: Enable live csv)", "rows": []}
    header, rows = csv_rows(text)
    out = []
    for r in rows:
        d = row_dict(header, r)
        out.append({k: d[k] for k in LIVE_ROW_KEYS if k in d})
    return {"file": str(p), "rows": out}


def indentation_picture(row: dict | None, folder: str | None) -> dict | None:
    """The indentation's own picture a live export row names (ImagePath, Filename), saved into folder as
    indentation.png (get_image); None when the row names none."""
    if not row or not folder or not row.get("ImagePath") or not row.get("Filename"):
        return None
    src = Path(row["ImagePath"]) / row["Filename"]
    if not src.is_file():
        return {"error": f"{src} not found"}
    d = Path(folder)
    d.mkdir(parents=True, exist_ok=True)
    dst = d / "indentation.png"
    try:
        if src.suffix.lower() == ".png":
            import shutil
            shutil.copyfile(src, dst)
        else:
            from PIL import Image
            with Image.open(src) as im:
                im.save(dst, "PNG")
        return {"path": str(dst), "bytes": dst.stat().st_size, "from": str(src)}
    except Exception as ex:  # noqa: BLE001
        try:
            dst.unlink(missing_ok=True)
        except OSError:
            pass
        return {"error": f"{src}: {type(ex).__name__}: {ex}"}


def export_files(path: str | None, n: int = 3, tail: int = 3, _live: dict | None = None) -> dict:
    """Impressions' own export (Settings, Export: Auto Export, Enable live csv, Export path): the newest files there,
    each with its last lines when it is text. {} without a path."""
    if not path:
        return {}
    d = Path(path)
    if not d.is_dir():
        return {"path": path, "why": "not a folder on this PC"}
    entries = []
    try:
        with os.scandir(d) as it:
            for e in it:
                try:
                    if e.is_file(follow_symlinks=False):
                        st = e.stat()
                        entries.append((st.st_mtime, st.st_size, e.name, e.path))
                except OSError:
                    continue
    except OSError as ex:
        return {"path": path, "why": str(ex)}
    out = []
    for mt, size, name, full in heapq.nlargest(n, entries, key=lambda t: t[0]):
        row = {"file": name, "bytes": size,
               "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mt))}
        if name.lower().endswith(".csv") and size < 5_000_000:
            if (_live is not None and name.lower() == LIVE_CSV.lower() and tail == 1
                    and _live.get("size") == size and _live.get("mtime") == mt and "rows" in _live):
                row.update(rows=_live["rows"], last_rows=[_live["last"]] if _live.get("last") else [])
            else:
                try:                                        # the rows by column name, the newest last
                    header, rows = csv_rows(Path(full).read_text(encoding="utf-8-sig", errors="replace"))
                    row.update(rows=len(rows), last_rows=[row_dict(header, r) for r in rows[-tail:]])
                except (OSError, ValueError) as ex:
                    row["error"] = str(ex)
        out.append(row)
    return {"path": path, "newest": out}


def read_all(pid: int, folder: str | None, pictures: bool = True) -> dict:
    """The `read` kind, from ONE read of each window (screen(): the audit, 2026-12-18: 7-9 walks before): the screen
    compact, the results, START's state, the newest files, the export folder and live export, and the pictures."""
    sc = screen(pid)
    out = {"dialogs": sc["dialogs"],
           "screen": {k: v["texts"] for k, v in sc["windows"].items()},
           "values": {k: v["values"] for k, v in sc["windows"].items() if v["values"]},
           "disabled": {k: v["disabled"] for k, v in sc["windows"].items()},
           **from_found(sc["_found"]),
           "screen_read": {"seconds": sc["seconds"], "by": sc.get("read_by")},
           "files": _try(lambda: newest_files(folder_of(pid)))}
    out["overview"] = overview_on(out["disabled"].get(MAIN))  # the overview camera on (the stage under it): 2026-12-22
    path = None
    for v in out["values"].values():                         # the export path, when Settings' Export tab shows
        path = v.get("txtExportPath") or path
    path = remember_export_path(path)
    lc = _try(lambda: live_csv(path))
    live_hit = lc if isinstance(lc, dict) and "rows" in lc else None
    out["export"] = _try(lambda: export_files(path, n=3, tail=1, _live=live_hit)) if path else \
        {"why": "the export path is not known yet: open Settings, Export during a read once"}
    out["live_csv"] = lc
    if pictures and folder:
        out["pictures"] = _try(lambda: capture(pid, folder, sc["_main"], sc["_found"]))
    return out


def remember_export_path(seen: str | None) -> str | None:
    """Impressions' export path is readable only while Settings' Export tab shows: kept from the last read that saw it
    (<home>\\export.json)."""
    from lab_translator import store
    from . import config
    p = config.home() / "export.json"
    try:
        if seen:
            p.parent.mkdir(parents=True, exist_ok=True)
            store.write_json(p, {"export_path": seen, "seen": time.time()})
            return seen
        return (store.read_json(p) or {}).get("export_path")
    except Exception:  # noqa: BLE001
        return seen


def export_path() -> str | None:
    """The export path innot keeps (remember_export_path)."""
    return remember_export_path(None)


def folder_of(pid: int) -> Path | None:
    import psutil
    try:
        return folder(psutil.Process(pid))
    except Exception:  # noqa: BLE001
        return folder()


# The method and scale (Method popup, read 2026-12-21: planning.md 1.6). btnMethod opens the popup `Method`, a button
# per method; the pointer resting on a method opens its grid, a window of its own whose option buttons are the scales
# or loads (one True: the one set). Clicking one sets method and scale together.
METHOD_BUTTON = "btnMethod"
METHODS = {          # the study's scale's letters -> (the method's button in `Method`, its grid window)
    "HR": ("btnRockwell", "Rockwell"), "HV": ("btnVickers", "Vickers"), "HK": ("btnKnoop", "Knoop"),
    "HBW": ("btnBrinell", "Brinell"),
}
METHOD_WAIT_S = 3.0      # for a popup or grid to show
METHOD_SET_S = 6.0       # for the main screen to show the new scale


def _num(x: float) -> str:
    """A load or ball as Impressions' ids write it: 2.5 -> "2_5", 10 -> "10"."""
    return (f"{x:g}" if x != int(x) else str(int(x))).replace(".", "_")


def norm_id(cid: str) -> str:
    """A grid button's id with Brinell's spellings evened out ("btn1_25Kg_1mm" -> "btn1_25K_1mm")."""
    return re.sub(r"Kgf?", "K", cid or "")


def method_target(scale: str) -> dict:
    """What sets `scale`: the method's button, its grid window and the grid button's id (normalized, norm_id).
    Rockwell "HR15T", "HRC"; Vickers "HV0.3", "HV10"; Knoop "HK0.2", "HK1"; Brinell "HBW2.5/62.5" (ball mm/load kgf).
    Raises ValueError for any other (HBT, HVT, Ball 2039/1, DIN 51917: not yet)."""
    s = str(scale or "").replace(" ", "").upper()
    m = re.fullmatch(r"HR(1[5]|30|45)([NTWXY])|HR([A-HKLMPRSV])", s)
    if m:
        name = f"HR{m.group(1)}{m.group(2)}" if m.group(1) else f"HR{m.group(3)}"
        return {"method": "Rockwell", "button": "btnRockwell", "grid": "Rockwell", "target": f"btn{name}",
                "shown": name}
    m = re.fullmatch(r"(HV|HK)(\d+(?:\.\d+)?)", s)
    if m:
        kgf = float(m.group(2))
        cid = f"btn{int(round(kgf * 1000))}gf" if kgf < 1 else f"btn{_num(kgf)}K"
        meth, grid = METHODS[m.group(1)]
        return {"method": grid, "button": meth, "grid": grid, "target": cid, "shown": f"{m.group(1)}{m.group(2)}"}
    m = re.fullmatch(r"HBW(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)", s)
    if m:
        ball, kgf = float(m.group(1)), float(m.group(2))
        return {"method": "Brinell", "button": "btnBrinell", "grid": "Brinell",
                "target": f"btn{_num(kgf)}K_{_num(ball)}mm", "shown": s}
    raise ValueError(f"scale {scale!r}: innot sets Rockwell (\"HR15T\", \"HRC\"), Vickers (\"HV0.3\"), Knoop "
                     "(\"HK0.2\") and Brinell (\"HBW2.5/62.5\"); other methods at the PC")


def _same_scale(shown: str | None, want: str) -> bool:
    return (shown or "").replace(" ", "").upper() == want.replace(" ", "").upper()


def _grid_buttons(u, pid: int, grid: str) -> dict | None:
    """The grid window's option buttons: {id: {"enabled", "set"}} (None while the grid is not shown)."""
    try:
        wins = u.windows(pid, skip_classes=NOT_DIALOGS, skip_ids=(MAIN,))
    except TypeError:
        wins = u.windows(pid, skip_classes=NOT_DIALOGS)
    for w in wins:
        ids = [w] + list(w.children()) + [g for k in w.children() for g in k.children()]
        if not any(_get(lambda n=n: n.element_info.automation_id) == grid for n in ids):
            continue                    # a popup's window has no id; its panel has (2026-12-21)
        out = {}
        for c in w.descendants():
            cid = _get(lambda c=c: c.element_info.automation_id) or ""
            if cid.startswith("btn"):
                sel = getattr(getattr(c, "iface_selection_item", None), "CurrentIsSelected", None)
                out[cid] = {"enabled": _get(lambda c=c: c.element_info.enabled), "set": bool(sel)}
        return out
    return None


def _wait_for(fn, seconds: float, step: float = 0.2):
    end = time.monotonic() + seconds
    while True:
        got = fn()
        if got or time.monotonic() > end:
            return got
        time.sleep(step)


def _close_popups(u, pid: int, names: tuple) -> dict:
    """Escape pressed while one of `names` (the Method popup, its grid) still shows, at most twice, as a person
    closes them (2026-12-21, by hand); never when none shows (Escape on the main screen has its own meaning)."""
    pressed = 0
    for _ in range(2):
        open_now = [n for n in names if n in u.top_ids(pid)]
        if not open_now:
            break
        u.key_escape()
        pressed += 1
        time.sleep(0.4)
    left = [n for n in names if n in u.top_ids(pid)]
    return {"escape_pressed": pressed, "still_open": left}


# Changing the method with tests in RESULTS (2026-12-22 13:56, P9.2): Impressions asks in a WarningForm "Do you want
# to save your results into an archive?" (Cancel, No, Yes) and stays on the old scale until it is answered. Yes opens
# SAVE ARCHIVE (a window of its own, SaveArchive: Edit boxes Name, Operator, Scale, Test Pattern; btnSelectLocation,
# btnAdd, btnDelete, btnCancel, btnOk) with an on-screen keyboard (GrayOnScreenKeyboard). His colleague typed a name,
# pressed Ok: Archive\<name>.tar/.db/.md5 written, RESULTS emptied, Impressions on the new scale.
ARCHIVE_QUESTION = "save your results into an archive"
ARCHIVE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,59}$")
ARCHIVE_WAIT_S = 60.0


def _warning(u, pid: int) -> dict | None:
    """Impressions' WarningForm while it shows: {"text", "buttons": {name lower: id}}; else None."""
    w = u.find(pid, "WarningForm", subtree=True)
    if w is None:
        return None
    text, buttons = [], {}
    for c in [w] + list(w.descendants()):
        typ = _get(lambda c=c: c.element_info.control_type)
        name = _get(lambda c=c: c.element_info.name) or ""
        cid = _get(lambda c=c: c.element_info.automation_id) or ""
        if typ == "Button" and cid and name:
            buttons[name.strip().lower()] = cid
        elif name and typ in ("Text", "Pane"):
            text.append(name)
    joined = " ".join(text).replace("\\n", " ")         # 2026-12-22 14:35: "Do you want to save\nyour results\ninto
    return {"text": " ".join(joined.split()), "buttons": buttons}   # an archive?": the line breaks made spaces


def _archive_form(u, pid: int):
    """SAVE ARCHIVE while it shows (None when gone or hidden: 2026-12-22 15:09 it stayed in the tree after Ok, with
    the archive written, RESULTS emptied and the new scale shown)."""
    n = u.find(pid, "SaveArchive")
    return None if n is None or getattr(n, "offscreen", False) else n


def answer_archive(u, pid: int, archive: str | None, name: str | None, step=lambda what: None,
                   done=lambda: False) -> dict | None:
    """The archive question answered as the request says (save: Yes, the name, Ok; discard: No); with none given,
    Cancel and a refusal. None when the question is not showing."""
    w = _warning(u, pid)
    if not w or ARCHIVE_QUESTION not in w["text"].lower():
        return None
    b = w["buttons"]

    def press(label):
        cid = b.get(label)
        if not cid:
            raise RuntimeError(f"the archive question has no {label!r} button (its buttons: {', '.join(b) or 'none'})")
        u.point_click(pid, cid, window="WarningForm")
        step(f"archive question: {label} ({cid}) pressed")
    if archive not in ("save", "discard"):
        press("cancel")
        raise RuntimeError("Impressions asked whether to save its RESULTS into an archive; the request said neither "
                           "(method's archive: \"save\" with archive_name, or \"discard\"): Cancel pressed, nothing set")
    if archive == "discard":
        press("no")
        return {"archive": "discard"}
    press("yes")
    if not _wait_for(lambda: _archive_form(u, pid) is not None, 10):   # inside MainForm (2026-12-22 14:53:
        #                                                    top_ids does not read MainForm's tree; find does)
        raise RuntimeError("SAVE ARCHIVE did not open within 10 s of Yes: see Impressions at the PC")
    step("SAVE ARCHIVE open")
    got = u.set_edit_text(pid, "SaveArchive", 0, name)
    if (got or "").strip() != name:
        u.point_click(pid, "btnCancel", window="SaveArchive")
        raise RuntimeError(f"the archive's Name read back {got!r}, not {name!r}: SAVE ARCHIVE cancelled")
    step(f"Name set to {name!r}")
    u.point_click(pid, "btnOk", window="SaveArchive")
    step("Ok pressed")
    closed = _wait_for(lambda: _archive_form(u, pid) is None or done(), ARCHIVE_WAIT_S, 0.5)
    files = archive_files(pid, name)
    if not closed and not files:
        raise RuntimeError(f"SAVE ARCHIVE still open {ARCHIVE_WAIT_S:g} s after Ok and no archive {name!r} written: "
                           "see Impressions at the PC")
    step(f"archive {name!r} written: {', '.join(files) or 'no files seen'}")
    return {"archive": "save", "name": name, "files": files, **({} if closed else {"form_still_listed": True})}


def archive_files(pid: int, name: str) -> list[str]:
    """The files of Impressions' Archive folder named name.<ext> (case ignored, as Windows does)."""
    base = folder_of(pid)
    d = os.path.join(str(base), "Archive") if base else None
    if not d or not os.path.isdir(d):
        return []
    want = name.lower() + "."
    return sorted(f for f in os.listdir(d) if f.lower().startswith(want))


def archive_exists(pid: int, name: str) -> bool:
    return bool(archive_files(pid, name))


def set_method(pid: int, scale: str, archive: str | None = None, archive_name: str | None = None) -> dict:
    """Impressions set to `scale` through its Method popup, as a person does it: Method pressed, then the method
    (its grid opens), then the scale's button; done when the main screen shows the scale. Nothing pressed when it
    already shows it. A refusal after the popup opened closes it again (Escape). 2026-12-21 at the tester: set
    HV 0.5 -> HR15T in 7.1 s and HR15T -> HV 0.3 in 7.6 s; the pointer resting on a method did not open its grid
    for innot (gliding onto it neither), pressing it did; a disabled scale refused before it was pressed."""
    t = method_target(scale)
    st = test_state(pid)
    if st.get("testing"):
        raise RuntimeError("a test is running in Impressions: wait for its end")
    shown = st["results"].get("current")
    before = None
    cur = str(shown or "").split()
    if len(cur) >= 2:
        before = " ".join(cur[1:])
    if _same_scale(before, t["shown"]):
        return {"changed": False, "scale": before, "why": "Impressions already shows it"}
    if archive == "save" and archive_exists(pid, archive_name):
        raise RuntimeError(f"an archive named {archive_name!r} is already in Impressions' Archive folder: choose "
                           "another name; nothing set")
    if os.name != "nt":
        raise RuntimeError("the method is set on the tester's Windows PC only")
    from . import uia
    u = uia.UIA.get()
    t0, steps = time.monotonic(), []
    popups = ("Method", t["grid"])

    def step(what):
        steps.append({"s": round(time.monotonic() - t0, 1), "step": what})

    def refuse(why):
        c = _close_popups(u, pid, popups)
        said = ("; the popup closed again (Escape)" if c["escape_pressed"] and not c["still_open"] else
                f"; still open at the PC: {', '.join(c['still_open'])} (close it: Escape, or a click beside it)"
                if c["still_open"] else "")
        raise RuntimeError(f"{why}; nothing was set{said}")

    _click_checked(u, pid, METHOD_BUTTON, "point_click",
                   lambda cov: f"Impressions' Method button is covered by {cov!r} at the PC: move that window off it",
                   window=MAIN)
    step("Method pressed")
    if not _wait_for(lambda: "Method" in u.top_ids(pid), METHOD_WAIT_S):
        refuse(f"the Method popup did not open within {METHOD_WAIT_S:g} s")
    step("Method popup open")
    u.point_click(pid, t["button"], window="Method")
    step(f"{t['button']} pressed")
    grid = _wait_for(lambda: _grid_buttons(u, pid, t["grid"]), METHOD_WAIT_S)
    if not grid:
        refuse(f"{t['method']}'s grid did not open within {METHOD_WAIT_S:g} s of pressing {t['button']}")
    step(f"{t['grid']} grid open")
    hit = [cid for cid in grid if norm_id(cid) == t["target"]]
    if not hit:
        refuse(f"{t['method']} has no button for {scale!r} (its choices: {', '.join(sorted(grid))})")
    cid = hit[0]
    if grid[cid]["enabled"] is False:
        refuse(f"{scale!r} is disabled in {t['method']}'s grid on this tester")
    u.point_click(pid, cid, window=t["grid"])
    step(f"{cid} pressed")

    def current_text():
        lab = u.find(pid, "labResult", subtree=True)
        return _current(lab) if lab is not None else test_state(pid)["results"].get("current")

    def shows():
        w = str(current_text() or "").split()
        now = " ".join(w[1:]) if len(w) >= 2 else None
        return now if _same_scale(now, t["shown"]) else None

    archived = None

    def shows_or_asked():
        nonlocal archived
        if archived is None:
            a = answer_archive(u, pid, archive, archive_name, step, done=lambda: bool(shows()))
            if a is not None:
                archived = a
        return shows()

    now = _wait_for(shows_or_asked, METHOD_SET_S, 0.4)
    if not now and archived is not None:            # the archive answered: the switch follows it
        now = _wait_for(shows, ARCHIVE_WAIT_S, 0.5)
    still = [w for w in popups if w in u.top_ids(pid)]
    if not now:
        raise RuntimeError(f"after pressing {cid}, Impressions shows {current_text()!r}, not {scale!r} "
                           f"(within {METHOD_SET_S:g} s){'; still open: ' + ', '.join(still) if still else ''}")
    step(f"shows {now}")
    return {"changed": True, "from": before, "scale": now, "button": cid, "steps": steps,
            "popups_open": still, "seconds": round(time.monotonic() - t0, 1),
            **({"archive": archived} if archived else {})}


# The overview camera (2026-12-22, read at the tester with his colleague): a low-magnification camera beside the turret
# shows the whole sample in the main live view. Its button `btnOverview` (the camera icon under the live view) turns
# it on and off; on, the button blinks and the STAGE MOVES to put the sample under that camera (Y 60.75 -> 112.69 mm,
# X 60.30 -> 60.05 mm, read by hand), and back when pressed again. START stays enabled while it is on. The screen tells
# it: on, `cameraView` is disabled and START enabled (2026.12.22.4; see overview_on). Impressions saves the overview as
# Data\<scale>\Overview.bmp (12 MB, full resolution).
OVERVIEW_BUTTON = "btnOverview"
OVERVIEW_ON_DISABLED, OVERVIEW_OFF_DISABLED = "cameraView", "directShowCamera"
OVERVIEW_SET_S = 45.0          # for the stage to arrive and the screen to show the other mode
OVERVIEW_STILL_S = 1.5         # the stage's X and Y unchanged this long: arrived
OVERVIEW_RETURN_MM = 0.05      # back within this of where it was


def overview_on(disabled) -> bool | None:
    """Whether the overview is on, from the main window's disabled controls: `cameraView` disabled with START enabled
    (2026-12-22: the overview read so; the Autofocus settings panel disables cameraView with START; with the overview
    off directShowCamera read disabled at 10:09 and enabled at 11:03, so it tells nothing). None: not read."""
    if disabled is None:
        return None
    s = set(disabled)
    return OVERVIEW_ON_DISABLED in s and START not in s


def stage_mm(text) -> float | None:
    """'X:60.0475 mm' -> 60.0475."""
    m = re.search(r"-?\d+(?:\.\d+)?", str(text or ""))
    return float(m.group(0)) if m else None


BUSY_SIGN = "btnMethod"     # disabled for about a minute after leaving the overview, START enabled (2026-12-22 11:58)


def overview_state(pid: int) -> dict:
    """{"on": True/False/None, "busy": True/False/None, "x", "y" (mm, the stage as the screen shows it)}: five
    controls found by id. busy: Method disabled (Impressions in the middle of something, START perhaps enabled)."""
    from . import uia
    u = uia.UIA.get()
    ids = [(OVERVIEW_ON_DISABLED, False), (START, False), ("labXpos", False), ("labYpos", False), (BUSY_SIGN, False)]
    try:
        got = u.find_many(pid, ids, skip_classes=NOT_DIALOGS)
    except TypeError:
        got = u.find_many(pid, ids)
    if got.get(OVERVIEW_ON_DISABLED) is None or got.get(START) is None:
        on = None                        # not found: cannot tell (nothing is pressed then)
    else:
        on = overview_on([cid for cid in (OVERVIEW_ON_DISABLED, START)
                          if _get(lambda cid=cid: got[cid].element_info.enabled) is False])
    m = got.get(BUSY_SIGN)
    busy = None if m is None else _get(lambda: m.element_info.enabled) is False
    return {"on": on, "busy": busy, "x": stage_mm(_name(got.get("labXpos"))),
            "y": stage_mm(_name(got.get("labYpos")))}


def _press_overview(pid: int) -> None:
    """The overview button pressed with the pointer on it (as START), unless something covers it."""
    from . import uia
    u = uia.UIA.get()
    _click_checked(u, pid, OVERVIEW_BUTTON, "point_click",
                   lambda cov: f"Impressions' overview button is covered by {cov!r} at the PC: move that window off it",
                   window=MAIN)


def set_overview(pid: int, on: bool, state=overview_state, sleep=time.sleep, press=_press_overview) -> dict:
    """The overview turned on or off with its button (the pointer on it, as START), then waited for: the screen in
    the other mode and the stage still for OVERVIEW_STILL_S. The stage moves (the caller has the go-ahead)."""
    s0 = state(pid)
    if s0["on"] is None:
        raise RuntimeError("innot cannot tell whether Impressions' overview is on (the camera views' states read "
                           "neither way): nothing pressed")
    if s0["on"] == on:
        return {"on": on, "changed": False, "at": {"x": s0["x"], "y": s0["y"]}}
    press(pid)
    t0 = time.monotonic()
    timeline, last, still_since = [], None, None
    while time.monotonic() - t0 < OVERVIEW_SET_S:
        sleep(0.5)
        s = state(pid)
        pos = (s["x"], s["y"])
        now = time.monotonic()
        if pos != last:
            last, still_since = pos, now
            timeline.append({"s": round(now - t0, 1), "on": s["on"], "x": s["x"], "y": s["y"]})
        if s["on"] == on and now - still_since >= OVERVIEW_STILL_S:
            return {"on": on, "changed": True, "from": {"x": s0["x"], "y": s0["y"]}, "to": {"x": s["x"], "y": s["y"]},
                    "seconds": round(now - t0, 1), "timeline": timeline}
    raise RuntimeError(f"the overview did not turn {'on' if on else 'off'} with the stage still within "
                       f"{OVERVIEW_SET_S:g} s of pressing its button (last: {last}); see Impressions at the PC")


def overview_picture(pid: int, folder: str | None, since: float | None = None, wait_s: float = 10.0) -> dict | None:
    """Impressions' newest Data\\<scale>\\Overview.bmp saved into folder as overview.png (get_image). Impressions
    writes it when the overview is turned OFF (2026-12-22: 11:19:09, as the stage came back; P5.1 copied the one from
    10:09): with `since` (epoch s), one written after it is waited for up to wait_s, else none is copied."""
    base = folder_of(pid)
    if not base or not folder:
        return None

    def newest():
        best = None
        for p in Path(base, "Data").glob("*/Overview.bmp"):
            try:
                mt = p.stat().st_mtime
            except OSError:
                continue
            if best is None or mt > best[0]:
                best = (mt, p)
        return best

    end = time.monotonic() + wait_s
    hit = newest()
    while since is not None and (hit is None or hit[0] < since) and time.monotonic() < end:
        time.sleep(0.5)
        hit = newest()
    if hit is None:
        return {"why": f"no Overview.bmp under {Path(base, 'Data')}"}
    mt, src = hit
    if since is not None and mt < since:
        return {"why": "Impressions saved no new Overview.bmp for this overview (the newest is from "
                       + time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mt)) + ")"}
    d = Path(folder)
    d.mkdir(parents=True, exist_ok=True)
    dst = d / "overview.png"
    from PIL import Image
    with Image.open(src) as im:
        size = list(im.size)
        im.save(dst, "PNG")
    return {"path": str(dst), "bytes": dst.stat().st_size, "size": size, "from": str(src),
            "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mt))}


# ---- nudge: the stage moved with Impressions' on-screen pad (2026-12-22: his photos; the joystick is the tester's) ----
NUDGE_BUTTONS = {"up": "btnUp", "down": "btnDown", "left": "btnLeft", "right": "btnRight", "left_up": "btnLeftUp",
                 "right_up": "btnRightUp", "left_down": "btnLeftDown", "right_down": "btnRightDown"}
NUDGE_HOLD_S = (0.05, 1.0, 0.15)    # how long one press is held: least, most, default
NUDGE_TIMES = (1, 5, 1)             # presses in one study: least, most, default
NUDGE_MAX_MM = 2.0                  # no further press once the stage is this far (X or Y) from where the study began
NUDGE_STILL_S = 1.0                 # the stage still this long: the press's move is over
NUDGE_WAIT_S = 15.0                 # a press's move not over in this long: an error (see Impressions at the PC)


def nudge(pid: int, direction: str, hold_s: float = NUDGE_HOLD_S[2], times: int = 1, state=overview_state,
          press=None, sleep=time.sleep, clock=time.monotonic) -> dict:
    """One pad button pressed `times` times, each held hold_s with the pointer on it (as START), the stage's X, Y
    followed after each until still. Refused, nothing pressed, when the overview is on, Impressions is busy or the
    position cannot be read; no further press once the stage is NUDGE_MAX_MM from where it began. The caller has the
    go-ahead."""
    from . import uia
    cid = NUDGE_BUTTONS.get(direction)
    if cid is None:
        raise ValueError(f"direction: one of {', '.join(NUDGE_BUTTONS)}")
    s0 = state(pid)
    if s0.get("on") is not False:
        raise RuntimeError("Impressions' overview is on (or cannot be told): nothing pressed")
    if s0.get("busy"):
        raise RuntimeError("Impressions is busy (its Method button is disabled): nothing pressed; ask again in a minute")
    if s0.get("x") is None or s0.get("y") is None:
        raise RuntimeError("the stage's X, Y cannot be read: nothing pressed")
    if press is None:
        u = uia.UIA.get()

        def press(pid, cid, hold):
            return _click_checked(u, pid, cid, "point_click",
                                  lambda cov, c=cid: f"Impressions' {c} is covered by {cov!r} at the PC: move that window off it",
                                  window=MAIN, hold_s=hold)
    presses, last = [], (s0["x"], s0["y"])
    for i in range(times):
        if abs(last[0] - s0["x"]) >= NUDGE_MAX_MM or abs(last[1] - s0["y"]) >= NUDGE_MAX_MM:
            presses.append({"skipped": f"the stage {NUDGE_MAX_MM:g} mm or more from where it began"})
            break
        before = last
        press(pid, cid, hold_s)
        t0 = clock()
        timeline, still_since = [], clock()
        while True:
            sleep(0.25)
            s = state(pid)
            pos, now = (s.get("x"), s.get("y")), clock()
            if pos != last:
                last, still_since = pos, now
                timeline.append({"s": round(now - t0, 2), "x": pos[0], "y": pos[1]})
            if now - still_since >= NUDGE_STILL_S:
                break
            if now - t0 > NUDGE_WAIT_S:
                raise RuntimeError(f"the stage still moving {NUDGE_WAIT_S:g} s after pressing {cid} (last {last}): "
                                   "see Impressions at the PC (the emergency stop stops the tester)")
        presses.append({"press": i + 1, "from": {"x": before[0], "y": before[1]}, "to": {"x": last[0], "y": last[1]},
                        "moved_mm": {"x": round(last[0] - before[0], 4), "y": round(last[1] - before[1], 4)},
                        "seconds": round(clock() - t0, 2), "timeline": timeline})
    return {"direction": direction, "button": cid, "hold_s": hold_s, "times": times,
            "from": {"x": s0["x"], "y": s0["y"]}, "to": {"x": last[0], "y": last[1]},
            "moved_mm": {"x": round(last[0] - s0["x"], 4), "y": round(last[1] - s0["y"], 4)}, "presses": presses}


# ---- goto: the stage moved by a double-click on Impressions' view (2026-12-22 12:35, his colleague: on the live view
# the stage goes to the spot double-clicked; with the overview on, likewise across the sample) ----
VIEW = "cameraView"                # the live view's control
OVERVIEW_VIEW = "directShowCamera" # the overview's (2026-12-22 12:55: with the overview on, cameraView is disabled and
#                                    another window is over it; directShowCamera is disabled only while it is off)
GOTO_F_MAX = 0.95                  # fx, fy: at most this far from the cross (fractions of the view's half size)
GOTO_WAIT_S = 30.0                 # the stage not still this long after the double-click: an error
GOTO_LIVE_MAX_MM = 2.0             # a move through the live view beyond this: an error (the field is far smaller)
GOTO_OVERVIEW_MAX_MM = 10.0        # through the overview (the admin's limit, 2026-12-22)
# Measured 2026-12-22 (P7): the view 780 x 624 px; screen right +X, screen down -Y.
VIEW_PX = (780, 624)
LIVE_MM_PER_PX = (0.000718, 0.000717)      # X: 0.000732, 0.000703; Y: 0.000717, 0.000716 (P7.1, P7.2; zoom 100 %)
OVERVIEW_MM_PER_PX = (0.0993, 0.0993)      # X: 0.099263, 0.09924, 0.099269; Y: 0.09927 (P7.3, P8.2-P8.4)
GOTO_TOL_MM = 0.005                        # a move through the overview finished with a live double-click beyond this


def view_fraction(view: str, dx_mm: float, dy_mm: float) -> tuple[float, float]:
    """The point of the view (fx, fy from the cross) a double-click on which moves the stage by dx_mm, dy_mm (P7:
    screen right +X, screen down -Y)."""
    k = OVERVIEW_MM_PER_PX if view == "overview" else LIVE_MM_PER_PX
    return round(dx_mm / (k[0] * VIEW_PX[0] / 2), 4), round(-dy_mm / (k[1] * VIEW_PX[1] / 2), 4)


def live_reach(dx_mm: float, dy_mm: float) -> bool:
    fx, fy = view_fraction("live", dx_mm, dy_mm)
    return max(abs(fx), abs(fy)) <= GOTO_F_MAX


def view_double_click(pid: int, fx: float, fy: float, state=overview_state, click=None, sleep=time.sleep,
                      clock=time.monotonic) -> dict:
    """A double-click on Impressions' view (live, or the overview when on) at fx, fy from the red cross, then the
    stage followed until still. Refused, nothing pressed, when Impressions is busy or the position cannot be read."""
    if not (isinstance(fx, (int, float)) and isinstance(fy, (int, float))) or max(abs(fx), abs(fy)) > GOTO_F_MAX:
        raise ValueError(f"fx, fy: numbers within ±{GOTO_F_MAX:g} (fractions of the view's half size from the cross)")
    s0 = state(pid)
    if s0.get("on") is None:
        raise RuntimeError("innot cannot tell whether Impressions' overview is on: nothing pressed")
    if s0.get("busy"):
        raise RuntimeError("Impressions is busy (its Method button is disabled): nothing pressed; ask again in a minute")
    if s0.get("x") is None or s0.get("y") is None:
        raise RuntimeError("the stage's X, Y cannot be read: nothing pressed")
    if click is None:
        from . import uia
        u = uia.UIA.get()

        def click(pid, fx, fy, cid):
            return u.double_click_at(pid, cid, fx, fy, window=MAIN)
    cid = OVERVIEW_VIEW if s0["on"] else VIEW
    at = dict(click(pid, fx, fy, cid) or {}, control=cid)
    t0 = clock()
    last, still_since, timeline = (s0["x"], s0["y"]), clock(), []
    while True:
        sleep(0.25)
        s = state(pid)
        pos, now = (s.get("x"), s.get("y")), clock()
        if pos != last:
            last, still_since = pos, now
            timeline.append({"s": round(now - t0, 2), "x": pos[0], "y": pos[1]})
        if now - still_since >= NUDGE_STILL_S and now - t0 >= 2.0:
            break
        if now - t0 > GOTO_WAIT_S:
            raise RuntimeError(f"the stage still moving {GOTO_WAIT_S:g} s after the double-click (last {last}): see "
                               "Impressions at the PC (the emergency stop stops the tester)")
    mx, my = round(last[0] - s0["x"], 4), round(last[1] - s0["y"], 4)
    out = {"view": "overview" if s0["on"] else "live", "fx": fx, "fy": fy, "click": at,
           "from": {"x": s0["x"], "y": s0["y"]}, "to": {"x": last[0], "y": last[1]}, "moved_mm": {"x": mx, "y": my},
           "seconds": round(clock() - t0, 2), "timeline": timeline}
    d = (at or {}).get("from_centre_px") or [0, 0]
    out["mm_per_px"] = {"x": round(mx / d[0], 6) if d[0] else None, "y": round(my / d[1], 6) if d[1] else None}
    return out


# ---- the turret (2026-12-22 15:35, his word: back to the live view "the turret has to change to 10X (or 2.5X)", by
# clicking that position on Quick Controls' wheel). After a Rockwell test the indenter stays under the sample: the
# live view dark, Autofocus greyed, also after a method change (P10.3). The wheel turns so that the tool in place is
# at its bottom (the white circle); its nine positions, 40 degrees apart on a circle 60 px from btnTurret's centre
# (window.png 1920 x 1080, 15:36): ----
TURRET_BUTTON = "btnTurret"
TURRET = {1: "2.5x", 2: "HV", 3: "HB/2.5", 4: "HR1/16", 5: "HRDIA", 6: "40x", 7: "Probe", 8: "20x", 9: "10x"}
TURRET_OBJECTIVES = ("10x", "2.5x", "20x", "40x")
TURRET_INDENTERS = ("HR1/16", "HRDIA")
TURRET_R_PX = 60                     # measured 15:36: the nine circles 60.1-60.4 px from the centre, 40.0 deg apart
TURRET_STEP_DEG = 40.0
TURRET_WAIT_S = 30.0


def turret_position(label) -> int | None:
    for k, v in TURRET.items():
        if str(label or "").replace(" ", "").lower() == v.lower():
            return k
    return None


def turret_now_from_row(row: dict | None) -> int | None:
    """The tool in place from the newest export row: a Vickers row names its objective ("10x", "2.5x"; the turret
    returns to it to measure), a Rockwell row its indenter ("1/16\" Ball": HR1/16; a diamond: HRDIA)."""
    r = row or {}
    obj = turret_position(r.get("Objective"))
    if obj:
        return obj
    if str(r.get("Method", "")).lower() == "rockwell":
        size = str(r.get("IndenterSize", "")).lower()
        if "1/16" in size:
            return 4
        if "diamond" in size or not size or r.get("Indenter") == "HR" and "ball" not in size:
            return 5
    return None


def turret_offset(now: int, to: int) -> tuple[int, int]:
    """The screen pixels from btnTurret's centre to position `to` while `now` is at the bottom: the positions run
    bottom, right, top, left as their numbers rise (15:36: 4 at the bottom, 5 right of it, 8 and 9 at the top)."""
    import math
    phi = math.radians((to - now) * TURRET_STEP_DEG)
    return int(round(TURRET_R_PX * math.sin(phi))), int(round(TURRET_R_PX * math.cos(phi)))


TURRET_MEMORY = "turret.json"     # <home>: the tool innot last turned into place, and when (P11.1, 2026-12-22 15:50:
#                                   after it the export's newest row still named HR1/16, so a second turret study would
#                                   have been taken from there and clicked a wrong position)


def remember_turret(position: int, path=None) -> None:
    from lab_translator import store
    from . import config
    p = Path(path) if path else config.home() / TURRET_MEMORY
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        store.write_json(p, {"position": position, "name": TURRET.get(position), "time": time.time(),
                             "when": time.strftime("%Y-%m-%d %H:%M:%S")})
    except Exception:  # noqa: BLE001  (then the next turret study is told from the export row and Autofocus)
        pass


def turret_now(row=None, af=None, path=None) -> dict:
    """The tool in place: the one innot last turned into place (TURRET_MEMORY) unless a test was made since, else
    from the newest export row (a test leaves its tool in place: an objective after Vickers, the indenter after
    Rockwell). Checked against Autofocus, enabled under an objective and greyed under an indenter: when they disagree
    the tool is not known ({"position": None, "why"}). The turret turned by hand since innot did is not seen."""
    from lab_translator import store
    from . import config
    from .instrument import row_time
    if row is None:
        row = (live_csv(export_path()) or {}).get("last")
    rt = row_time(row)
    try:
        mem = store.read_json(Path(path) if path else config.home() / TURRET_MEMORY) or {}
    except Exception:  # noqa: BLE001
        mem = {}
    if mem.get("position") in TURRET and (rt is None or float(mem.get("time") or 0) >= rt):
        n, how = int(mem["position"]), f"turned into place by innot at {mem.get('when')}"
    else:
        n, how = turret_now_from_row(row), "from the newest export row"
    enabled = (af() if af else {}).get("enabled")
    out = {"position": n, "name": TURRET.get(n), "how": how, "autofocus_enabled": enabled}
    if n is None:
        return {**out, "why": "innot cannot tell which tool the turret has in place"}
    if TURRET[n] in TURRET_INDENTERS and enabled is True:
        return {**out, "position": None, "name": None,
                "why": f"{TURRET[n]} ({how}), but Autofocus is enabled (it is greyed with an indenter in place)"}
    if TURRET[n] in TURRET_OBJECTIVES and enabled is False:
        return {**out, "position": None, "name": None,
                "why": f"{TURRET[n]} ({how}), but Autofocus is greyed out (as with an indenter in place)"}
    return out


def set_turret(pid: int, to: str, now: str | None = None, row=None, click=None, af=None, sleep=time.sleep,
               clock=time.monotonic) -> dict:
    """The turret turned to `to` (an objective) by a click on its position on the wheel; done when Autofocus is
    enabled again. now: the tool in place (else from the newest export row). Refused, nothing pressed, when it
    cannot be told."""
    t = turret_position(to)
    if t is None or TURRET[t] not in TURRET_OBJECTIVES:
        raise ValueError(f"to: one of {', '.join(TURRET_OBJECTIVES)}")
    if af is None:
        af = lambda: autofocus_state(pid)
    if now is not None:
        n = turret_position(now)
        how = "given"
    else:
        told = turret_now(row, af)
        n, how = told["position"], told["how"]
        if n is None:
            raise RuntimeError(f"{told['why']}: give now (" + ", ".join(TURRET.values()) + "); nothing pressed")
    if n is None:
        raise RuntimeError("innot cannot tell which tool the turret has in place: give now (" +
                           ", ".join(TURRET.values()) + "); nothing pressed")
    if n == t:
        return {"changed": False, "now": TURRET[n], "why": f"{TURRET[n]} already in place ({how})",
                "autofocus_enabled": af().get("enabled")}
    dx, dy = turret_offset(n, t)
    if click is None:
        from . import uia
        u = uia.UIA.get()

        def click(dx, dy):
            return u.click_at_offset(pid, TURRET_BUTTON, dx, dy, window=MAIN)
    at = click(dx, dy)
    t0 = clock()
    while clock() - t0 < TURRET_WAIT_S:
        sleep(0.5)
        if af().get("enabled"):
            remember_turret(t)
            return {"changed": True, "from": TURRET[n], "from_how": how, "to": TURRET[t], "click": at,
                    "seconds": round(clock() - t0, 1), "autofocus_enabled": True}
    raise RuntimeError(f"Autofocus not enabled {TURRET_WAIT_S:g} s after clicking {TURRET[t]} on the turret wheel "
                       f"(taken to have {TURRET[n]} in place, {how}): see Impressions at the PC")
