"""impressions.py: what innot reads of Impressions 4 (hardnessTester.exe) on the tester's PC, read only.

The first probe (planning.md 1.3): the program's process and version, whether it listens on the network (its
robotic interface: `RoboticInterfacePort` in its machine settings, planning.md 1.1), its windows and their controls as
UI Automation and Win32 see them (Q4: DevExpress 19.2 WinForms), and its newest result files. Nothing here clicks,
types or writes: every call reads. pywinauto and pywin32 are imported inside the functions that use them, so
`innot-mcp` starts light and this module imports on any computer (the tests).
"""
from __future__ import annotations

import os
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
    """The newest files in Impressions' data folders (names, sizes, times): where results land."""
    if base is None:
        return {}
    out = {}
    for sub in ("Data", "Programs", "Archive", "Data/Snapshots"):
        d = base / sub
        if not d.is_dir():
            continue
        files = [p for p in d.rglob("*") if p.is_file()] if sub == "Data" else [p for p in d.iterdir() if p.is_file()]
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        out[sub] = [{"file": str(p.relative_to(base)), "bytes": p.stat().st_size,
                     "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime))}
                    for p in files[:NEWEST]]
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

    def info(w):
        ei = w.element_info
        return (_get(lambda: ei.control_type), _get(lambda: ei.name), _get(lambda: ei.automation_id) or None,
                _get(lambda: ei.enabled))

    def put(d: dict, key: str, val, parent):
        if key in d:
            key = f"{parent}.{key}" if parent else key
            n = 2
            while key in d:
                key, n = f"{key.rsplit('#', 1)[0]}#{n}", n + 1
        d[key] = val

    def name_of(w, cid, title) -> str:
        heads, tabs, words, buttons = [], [], [], []
        for c in _get(w.descendants, []) or []:
            typ, name, ccid, enabled = info(c)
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

    def walk(w, d, ancestors):
        if count[0] >= items:
            return False
        count[0] += 1
        typ, name, cid, enabled = info(w)
        parent = ancestors[-1] if ancestors else None
        label = f"{typ} {cid or '-'}" + (f" {name!r}" if name else "") + ("" if enabled is not False else " (disabled)")
        controls.append(label)
        if d > 0 and cid and inner[0] is None:
            inner[0] = cid
        if enabled is False and cid and d > 0:
            disabled.append(cid)
        if typ == "Text" and name:
            put(texts, cid or "text", " ".join(str(name).split()), parent)
        if typ in ("CheckBox", "RadioButton", "Edit"):
            v = _value(w, typ, cid)
            if v is not None:
                put(values, _value_key(typ, cid, ancestors), v, parent)
        if typ == "Window" and d > 0:
            dialogs.append(name_of(w, cid, name))
        if d < depth:
            for c in _get(w.children, []) or []:
                if walk(c, d + 1, ancestors + [cid]) is False:
                    return False
        return True

    complete = walk(wrapper, 0, []) is not False
    typ, name, cid, _ = info(wrapper)
    return {"id": cid, "title": name, "texts": texts, "values": values, "disabled": sorted(set(disabled)),
            "controls": controls, "dialogs": dialogs, "inner": inner[0], "complete": complete,
            "name": name_of(wrapper, cid or inner[0], name) if cid != MAIN else None}


def screen(pid: int) -> dict:
    """Impressions' visible windows, read compact (read_window), and every dialog it shows (probes of 2026-12-18):
    any window of its own other than the main one (LoginForm 'Login', Info, and the untitled popup menus: HelpMenu,
    TestSettingsMenu, Method, DwellTime...), and a window inside the main one (WarningForm, SettingsDlg). Empty
    windows (a menu's shadow: one Pane; the disabled one behind a dialog) are left out.
    {"windows": {id: ...}, "dialogs": [...], "seconds"}."""
    from pywinauto import Desktop
    t0 = time.monotonic()
    out, own, inside = {}, [], []
    for w in Desktop(backend="uia").windows(process=pid):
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
    names = list(dict.fromkeys(own + inside))                # one window can be seen both ways
    return {"windows": out, "dialogs": names, "seconds": round(time.monotonic() - t0, 2)}


def dialogs(pid: int) -> list:
    """Only the dialogs (screen's), for the runner's check before a request that changes anything."""
    return screen(pid)["dialogs"]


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
    wins = _try(lambda: windows(p.pid, backend="win32"))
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
    sc = _try(lambda: screen(pid))
    out = {**st,
           "network": _try(lambda: network(pid)),
           "dialogs": sc.get("dialogs", []) if isinstance(sc, dict) and "error" not in sc else sc,
           "screen": {k: v["texts"] for k, v in sc["windows"].items()} if "windows" in sc else sc,
           "values": {k: v["values"] for k, v in sc["windows"].items() if v["values"]} if "windows" in sc else None,
           "disabled": {k: v["disabled"] for k, v in sc["windows"].items()} if "windows" in sc else None,
           "controls": {k: v["controls"] for k, v in sc["windows"].items()} if "windows" in sc else None,
           "screen_seconds": sc.get("seconds") if isinstance(sc, dict) else None,
           "files": _try(lambda: newest_files(folder(process())))}
    if full:
        out["uia"] = _try(lambda: windows(pid, "uia", dump=True))
        out["win32"] = _try(lambda: windows(pid, "win32", dump=True))
    return out


# ---- 2026.12.18.9: what a study reads and does (the `read` and `hardness_test` kinds), in the bridge's session

START = "btnStartTest"          # the START/STOP button (manual 5.4.30: blue START ready, red STOP busy: pressing it
#                                 then stops the machine; START disabled: not ready). Its colour is not in UI Automation.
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


def results(pid: int) -> dict:
    """The RESULTS list as Impressions shows it: {"rows": [[cells...]], "current", "scale"}. A row: its item's name and
    its cells' words, in order (the columns Nr, Value, Scale; 2026-12-18 the list was empty: to confirm with a test)."""
    w = main_window(pid)
    if w is None:
        return {"rows": None, "why": "Impressions' main window not found"}
    lst = find(w, RESULTS)
    rows = []
    for item in (_get(lst.children, []) or []) if lst is not None else []:
        typ = _get(lambda: item.element_info.control_type)
        if typ in ("Header", "HeaderItem", "ScrollBar"):
            continue
        cells = [" ".join(str(_get(lambda: item.element_info.name) or "").split())]
        for c in _get(item.descendants, []) or []:
            n = " ".join(str(_get(lambda: c.element_info.name) or "").split())
            if n and n not in cells:
                cells.append(n)
        rows.append([x for x in cells if x])
    texts = read_window(w)["texts"]
    return {"rows": rows, "current": texts.get("labResult.label") or texts.get("label"),
            "scale": _get(lambda: " ".join(str(find(w, SCALE).element_info.name).split()))}


def start_state(pid: int) -> dict:
    """The START/STOP button: whether it can be pressed now, and the start delay (Settings, General)."""
    w = main_window(pid)
    b = find(w, START) if w is not None else None
    return {"found": b is not None, "enabled": _get(lambda: b.element_info.enabled) if b is not None else None,
            "name": _get(lambda: b.element_info.name) if b is not None else None}


def press_start(pid: int) -> dict:
    """START, once (UI Automation's Invoke, as a click). Only when the button is enabled; returns the time."""
    w = main_window(pid)
    b = find(w, START) if w is not None else None
    if b is None:
        raise RuntimeError("Impressions' START button (btnStartTest) not found")
    if _get(lambda: b.element_info.enabled) is False:
        raise RuntimeError("Impressions' START is disabled: the tester is not ready (focus, settings: manual 5.4.30)")
    t = time.time()
    try:
        b.invoke()
    except Exception:  # noqa: BLE001  (no Invoke pattern: a click)
        b.click_input()
    return {"pressed": t}


def _window_rect(w):
    r = w.rectangle()
    return (r.left, r.top, r.right, r.bottom)


def capture(pid: int, folder: str) -> dict:
    """Pictures of Impressions, written to folder (PNG): window.png (the main window drawn by Windows' PrintWindow,
    whole even where another window covers it, the camera's picture included: the tester, 2026-12-18), screen.png (the
    main window's place on the screen, as seen: the session window included if it is on top), live.png (the live view,
    cut from window.png, else from screen.png). What UI Automation cannot read is in them: the force readout, the statistics line, the turret
    dial, the camera's picture. {"files": {name: {"path", "bytes", "size"}}, "errors": {...}}."""
    from PIL import Image, ImageGrab
    out, errors = {}, {}
    d = Path(folder)
    d.mkdir(parents=True, exist_ok=True)
    w = main_window(pid)
    if w is None:
        return {"files": {}, "errors": {"all": "Impressions' main window not found"}}
    box = _window_rect(w)

    def keep(name, img):
        p = d / f"{name}.png"
        img.save(p)
        out[name] = {"path": str(p), "bytes": p.stat().st_size, "size": list(img.size)}

    whole = None
    try:                                                    # PrintWindow (pywin32, with pywinauto)
        import win32gui
        import win32ui
        hwnd = w.handle
        wd, ht = box[2] - box[0], box[3] - box[1]
        hdc = win32gui.GetWindowDC(hwnd)
        src = win32ui.CreateDCFromHandle(hdc)
        mem = src.CreateCompatibleDC()
        bmp = win32ui.CreateBitmap()
        bmp.CreateCompatibleBitmap(src, wd, ht)
        mem.SelectObject(bmp)
        import ctypes
        ctypes.windll.user32.PrintWindow(hwnd, mem.GetSafeHdc(), 2)      # PW_RENDERFULLCONTENT
        info, bits = bmp.GetInfo(), bmp.GetBitmapBits(True)
        whole = Image.frombuffer("RGB", (info["bmWidth"], info["bmHeight"]), bits, "raw", "BGRX", 0, 1)
        keep("window", whole)
        win32gui.DeleteObject(bmp.GetHandle())
        mem.DeleteDC()
        src.DeleteDC()
        win32gui.ReleaseDC(hwnd, hdc)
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
                pane = find(w, cid)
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
    """Impressions' export CSV ("sep=," first, then a header): (header, rows as lists)."""
    import csv
    import io
    lines = text.splitlines()
    if lines and lines[0].strip().strip('"').lower().startswith("sep="):
        lines = lines[1:]
    rows = list(csv.reader(io.StringIO("\n".join(lines))))
    return (rows[0], rows[1:]) if rows else ([], [])


def row_dict(header: list, row: list) -> dict:
    """A row by its column names, empty cells left out."""
    return {h: v for h, v in zip(header, row) if v not in ("", None)}


def live_csv(path: str | None) -> dict:
    """The live export (LiveExport.csv in the export path): {"file", "rows": count, "last": the newest row by column,
    "modified"}; {"why"} when there is none."""
    if not path:
        return {"why": "the export path is not known yet: open Settings, Export during a read once"}
    p = Path(path) / LIVE_CSV
    if not p.is_file():
        return {"why": f"no {LIVE_CSV} in {path} (Settings, Export: Enable live csv)"}
    header, rows = csv_rows(p.read_text(encoding="utf-8-sig", errors="replace"))
    return {"file": str(p), "rows": len(rows), "last": row_dict(header, rows[-1]) if rows else None,
            "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime))}


def indentation_picture(row: dict | None, folder: str | None) -> dict | None:
    """The indentation's own picture a live export row names (ImagePath, Filename), copied into folder as
    indentation.png (get_image); None when the row names none."""
    if not row or not folder or not row.get("ImagePath") or not row.get("Filename"):
        return None
    src = Path(row["ImagePath"]) / row["Filename"]
    if not src.is_file():
        return {"error": f"{src} not found"}
    import shutil
    d = Path(folder)
    d.mkdir(parents=True, exist_ok=True)
    dst = d / "indentation.png"
    shutil.copyfile(src, dst)
    return {"path": str(dst), "bytes": dst.stat().st_size, "from": str(src)}


def export_files(path: str | None, n: int = 3, tail: int = 3) -> dict:
    """Impressions' own export (Settings, Export: Auto Export, Enable live csv, Export path): the newest files there,
    each with its last lines when it is text. {} without a path."""
    if not path:
        return {}
    d = Path(path)
    if not d.is_dir():
        return {"path": path, "why": "not a folder on this PC"}
    files = sorted((p for p in d.iterdir() if p.is_file()), key=lambda p: p.stat().st_mtime, reverse=True)[:n]
    out = []
    for p in files:
        row = {"file": p.name, "bytes": p.stat().st_size,
               "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime))}
        if p.suffix.lower() == ".csv" and p.stat().st_size < 5_000_000:
            try:                                            # the rows by column name, the newest last
                header, rows = csv_rows(p.read_text(encoding="utf-8-sig", errors="replace"))
                row.update(rows=len(rows), last_rows=[row_dict(header, r) for r in rows[-tail:]])
            except (OSError, ValueError) as ex:
                row["error"] = str(ex)
        out.append(row)
    return {"path": path, "newest": out}


def read_all(pid: int, folder: str | None, pictures: bool = True) -> dict:
    """The `read` kind: the screen compact (screen()), the results, START's state, the newest files, the export
    folder's newest files (its path from Settings when the dialog was read; else none), and the pictures."""
    sc = screen(pid)
    out = {"dialogs": sc["dialogs"],
           "screen": {k: v["texts"] for k, v in sc["windows"].items()},
           "values": {k: v["values"] for k, v in sc["windows"].items() if v["values"]},
           "disabled": {k: v["disabled"] for k, v in sc["windows"].items()},
           "results": _try(lambda: results(pid)),
           "start": _try(lambda: start_state(pid)),
           "files": _try(lambda: newest_files(folder_of(pid)))}
    path = None
    for v in out["values"].values():                         # the export path, when Settings' Export tab shows
        path = v.get("txtExportPath") or path
    path = remember_export_path(path)
    out["export"] = _try(lambda: export_files(path, n=3, tail=1)) if path else \
        {"why": "the export path is not known yet: open Settings, Export during a read once"}
    out["live_csv"] = _try(lambda: live_csv(path))
    if pictures and folder:
        out["pictures"] = _try(lambda: capture(pid, folder))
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
