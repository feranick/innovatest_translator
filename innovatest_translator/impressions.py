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


def read_window(wrapper, depth: int = SCREEN_DEPTH, items: int = SCREEN_ITEMS) -> dict:
    """One window, compact (probes of 2026-12-18: every WinForms control has its name as automation id):
    {"id", "title", "texts": {key: text}, "controls": ["Button btnStartTest 'START'", ... "(disabled)"],
     "dialogs": ["WarningForm: Tester starts initializing, keep hands away"], "complete"}.
    texts: the words Impressions shows in Text (label) controls, keyed by id; an id seen twice gets its parent's id
    in front ("labD1.label"), then a number. dialogs: windows inside this one (Impressions' WarningForm sits inside
    MainForm, its Ok/Cancel the only controls enabled while it shows), with their words."""
    texts: dict = {}
    controls: list = []
    dialogs: list = []
    count = [0]

    def info(w):
        ei = w.element_info
        return (_get(lambda: ei.control_type), _get(lambda: ei.name), _get(lambda: ei.automation_id) or None,
                _get(lambda: ei.enabled))

    def words(w) -> list:
        out = []
        for c in _get(w.descendants, []) or []:
            typ, name, _, _ = info(c)
            if typ == "Text" and name:
                out.append(" ".join(str(name).split()))
        return out

    def walk(w, d, parent):
        if count[0] >= items:
            return False
        count[0] += 1
        typ, name, cid, enabled = info(w)
        label = f"{typ} {cid or '-'}" + (f" {name!r}" if name else "") + ("" if enabled is not False else " (disabled)")
        controls.append(label)
        if typ == "Text" and name:
            key = cid or "text"
            if key in texts:
                key = f"{parent}.{key}" if parent else key
                n = 2
                while key in texts:
                    key, n = f"{key.rsplit('#', 1)[0]}#{n}", n + 1
            texts[key] = " ".join(str(name).split())
        if typ == "Window" and d > 0:
            dialogs.append(f"{cid or name or 'a window'}: " + " / ".join(words(w) or [str(name or "")]))
        if d < depth:
            for c in _get(w.children, []) or []:
                if walk(c, d + 1, cid) is False:
                    return False
        return True

    complete = walk(wrapper, 0, None) is not False
    typ, name, cid, _ = info(wrapper)
    return {"id": cid, "title": name, "texts": texts, "controls": controls, "dialogs": dialogs,
            "complete": complete}


def screen(pid: int) -> dict:
    """Impressions' visible windows, read compact (read_window), and every dialog it shows: a titled window other
    than the main one (LoginForm 'Login'), and a window inside the main one (WarningForm). {"windows": {id: ...},
    "dialogs": [...], "seconds"}."""
    from pywinauto import Desktop
    t0 = time.monotonic()
    out, dialogs = {}, []
    for w in Desktop(backend="uia").windows(process=pid):
        if not _get(w.is_visible) or _get(w.class_name) in NOT_DIALOGS:
            continue
        r = read_window(w)
        key = r["id"] or r["title"] or f"window{len(out) + 1}"
        out[key] = r
        dialogs += r.pop("dialogs")
        if r["id"] != MAIN and r["title"]:
            dialogs.insert(0, f"{r['id'] or r['title']}: " + " / ".join(list(r["texts"].values())[:6] or [r["title"]]))
    return {"windows": out, "dialogs": dialogs, "seconds": round(time.monotonic() - t0, 2)}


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
           "controls": {k: v["controls"] for k, v in sc["windows"].items()} if "windows" in sc else None,
           "screen_seconds": sc.get("seconds") if isinstance(sc, dict) else None,
           "files": _try(lambda: newest_files(folder(process())))}
    if full:
        out["uia"] = _try(lambda: windows(pid, "uia", dump=True))
        out["win32"] = _try(lambda: windows(pid, "win32", dump=True))
    return out
