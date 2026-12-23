"""uia.py: Impressions' windows read through UI Automation's cache: one cross-process call per window.

innot 2026.12.18.10 read Impressions with pywinauto, control by control: several cross-process COM calls per control
over ~800 WinForms controls, and the main window walked 7-9 times per `read` (an audit, 2026-12-18). Here, as dsxt's
uia.py (DSX-BSW, WPF), one cache request over a window's subtree brings every control's id, name, type, enabled,
rectangle and setting (tick, selection, text) across in one call; the cached copy is walked locally as `Node`s, which
answer what impressions.read_window walks (element_info, children(), descendants(), the setting interfaces). Only
pressing START needs a live element (`find_live` + Invoke).

Windows only (comtypes, with pywinauto); elsewhere impressions.py falls back to pywinauto, or to the tests' fakes.
"""
from __future__ import annotations

import threading
import time
import types


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:  # noqa: BLE001
        return default


def prim(v):
    """Only JSON primitives from UIA properties (NotSupported returns a truthy COM pointer)."""
    if v is None or isinstance(v, (str, int, float, bool)):
        return v
    if isinstance(v, (list, tuple)):
        return [prim(x) for x in v]
    return None


class CoveredError(RuntimeError):
    """Another window covers a control's centre (carries `.by`, the covering window's title)."""

    def __init__(self, by: str):
        super().__init__(by)
        self.by = by


class Node:
    """One cached control, shaped like a pywinauto wrapper for what impressions.py reads."""

    def __init__(self, info: dict, kids: list):
        self.element_info = types.SimpleNamespace(control_type=info.get("type"), name=info.get("name"),
                                                  automation_id=info.get("id") or "", enabled=info.get("enabled"),
                                                  class_name=info.get("class"))
        self.kids = kids
        self.rect = info.get("rect")                     # (left, top, right, bottom) on the screen
        self.handle = info.get("hwnd")
        self.offscreen = info.get("offscreen")
        if "toggle" in info:
            self.iface_toggle = types.SimpleNamespace(CurrentToggleState=info["toggle"])
        if "selected" in info:
            self.iface_selection_item = types.SimpleNamespace(CurrentIsSelected=info["selected"])
        if "value" in info:
            self.iface_value = types.SimpleNamespace(CurrentValue=info["value"])

    def children(self):
        return self.kids

    def descendants(self):
        out, stack = [], list(reversed(self.kids))
        while stack:
            n = stack.pop()
            out.append(n)
            stack.extend(reversed(n.kids))
        return out

    def is_visible(self):
        return not self.offscreen

    def class_name(self):
        return self.element_info.class_name

    def window_text(self):
        return self.element_info.name

    def rectangle(self):
        left, top, right, bottom = self.rect or (0, 0, 0, 0)
        return types.SimpleNamespace(left=left, top=top, right=right, bottom=bottom)


class UIA:
    """The UI Automation client and its cache requests (built once per thread)."""

    _tls = threading.local()

    @classmethod
    def get(cls) -> "UIA":
        u = getattr(cls._tls, "one", None)
        if u is None:
            u = cls()
            cls._tls.one = u
        return u

    def __init__(self):
        import comtypes
        import comtypes.client
        try:
            comtypes.CoInitializeEx()
        except OSError:
            pass                                      # thread already initialized (e.g. STA in Tkinter)
        comtypes.client.GetModule("UIAutomationCore.dll")
        from comtypes.gen import UIAutomationClient as U
        self.U = U
        self.auto = comtypes.client.CreateObject(U.CUIAutomation, interface=U.IUIAutomation)
        self.ctypes = {getattr(U, n): n[4:-13] for n in dir(U) if n.startswith("UIA_") and n.endswith("ControlTypeId")}
        P = {n[4:-10]: getattr(U, n) for n in dir(U) if n.startswith("UIA_") and n.endswith("PropertyId")}
        self.P = P
        props = ["Name", "AutomationId", "ControlType", "IsEnabled", "IsOffscreen", "ClassName",
                 "NativeWindowHandle", "BoundingRectangle", "ValueValue", "IsValuePatternAvailable",
                 "ValueIsPassword" if "ValueIsPassword" in P else "IsPassword", "ToggleToggleState",
                 "IsTogglePatternAvailable", "SelectionItemIsSelected", "IsSelectionItemPatternAvailable",
                 "ProcessId"]
        self.subtree = self._cache(props, U.TreeScope_Subtree)
        self.element = self._cache(props, U.TreeScope_Element)

    def _cache(self, names, scope):
        cr = self.auto.CreateCacheRequest()
        for n in names:
            if n in self.P:
                _safe(lambda: cr.AddProperty(self.P[n]))
        cr.TreeScope = scope
        cr.TreeFilter = self.auto.ControlViewCondition
        return cr

    def _info(self, el) -> dict:
        P = self.P
        g = lambda n: prim(_safe(lambda: el.GetCachedPropertyValue(P[n]))) if n in P else None   # noqa: E731
        ct = g("ControlType")
        typ = self.ctypes.get(ct, ct)
        en, off = g("IsEnabled"), g("IsOffscreen")
        info = {"type": typ, "name": g("Name"), "id": g("AutomationId"),
                "enabled": bool(en) if en is not None else None,
                "offscreen": bool(off) if off is not None else False,
                "class": g("ClassName"), "hwnd": g("NativeWindowHandle") or None}
        r = _safe(lambda: el.CachedBoundingRectangle)
        if r is not None and r.right > r.left and r.bottom > r.top:
            info["rect"] = (r.left, r.top, r.right, r.bottom)
        if typ == "CheckBox" and g("IsTogglePatternAvailable"):
            tog = g("ToggleToggleState")
            if tog is not None:
                info["toggle"] = tog
        elif typ == "RadioButton" and g("IsSelectionItemPatternAvailable"):
            sel = g("SelectionItemIsSelected")
            if sel is not None:
                info["selected"] = bool(sel)
        elif typ == "Edit" and g("IsValuePatternAvailable") and not (g("ValueIsPassword") or g("IsPassword")) \
                and "password" not in str(info["id"] or "").lower():
            val = g("ValueValue")
            if val is not None:
                info["value"] = val
        return info

    def _tree(self, top) -> Node:
        """The cached copy of an element's subtree as Nodes (locally: no cross-process call)."""
        def build(el, depth):
            kids = []
            arr = _safe(lambda: el.GetCachedChildren())
            n = _safe(lambda: arr.Length, 0) if arr else 0
            for k in range(n):
                kid = _safe(lambda: arr.GetElement(k))
                if kid is not None and depth < 60:
                    kids.append(build(kid, depth + 1))
            return Node(self._info(el), kids)
        return build(top, 0)

    def _top_elements(self, pid: int) -> list:
        """Top-level windows of the process, with element-only properties cached (one cross-process call)."""
        U = self.U
        cond = self.auto.CreatePropertyCondition(self.P["ProcessId"], pid)
        arr = self.auto.GetRootElement().FindAllBuildCache(U.TreeScope_Children, cond, self.element)
        n = _safe(lambda: arr.Length, 0) if arr else 0
        return [el for i in range(n) if (el := _safe(lambda i=i: arr.GetElement(i))) is not None]

    def windows(self, pid: int, skip_classes=(), skip_ids=()) -> list[Node]:
        """Visible top-level windows of the process (skipping skip_classes/skip_ids), each read whole in one call."""
        skip = set(skip_classes)
        skip_id = set(skip_ids)
        out = []
        for el in self._top_elements(pid):
            info = self._info(el)
            if info["offscreen"] or (skip and info["class"] in skip) or (skip_id and info["id"] in skip_id):
                continue
            top = _safe(lambda el=el: el.BuildUpdatedCache(self.subtree))
            if top is not None:
                out.append(self._tree(top))
        return out

    def dialog_windows(self, pid: int, main_id: str = "MainForm",
                       skip_classes=(), inner_ids: tuple[str, ...] = ()) -> tuple[list[Node], list[Node]] | None:
        """Dialog-bearing windows of pid without caching MainForm's full tree: (own_top_windows, main_child_dialogs).
        inner_ids: automation ids of non-Window panels inside main_id (checked in the same pass).
        Returns None when no top-level window of pid is seen (caller falls back to screen()/pywinauto)."""
        U = self.U
        tops = self._top_elements(pid)
        if not tops:
            return None
        skip = set(skip_classes)
        own, inside = [], []
        cond = None
        for el in tops:
            info = self._info(el)
            if info["offscreen"] or (skip and info["class"] in skip):
                continue
            if info.get("id") == main_id:
                if cond is None:
                    wcond = self.auto.CreatePropertyCondition(self.P["ControlType"], U.UIA_WindowControlTypeId)
                    cv = getattr(self.auto, "ControlViewCondition", None)
                    cond = (_safe(lambda: self.auto.CreateAndCondition(cv, wcond), wcond)
                            if cv is not None else wcond)
                arr = _safe(lambda el=el, cond=cond: el.FindAllBuildCache(U.TreeScope_Descendants, cond, self.subtree))
                n = _safe(lambda: arr.Length, 0) if arr else 0
                for i in range(n):
                    child = _safe(lambda i=i: arr.GetElement(i))
                    if child is not None:
                        inside.append(self._tree(child))
                for cid in inner_ids:
                    icond = self.auto.CreatePropertyCondition(self.P["AutomationId"], cid)
                    hit = _safe(lambda el=el, icond=icond:
                                el.FindFirstBuildCache(U.TreeScope_Subtree, icond, self.element))
                    if hit is not None:
                        inside.append(self._tree(hit))
            else:
                top = _safe(lambda el=el: el.BuildUpdatedCache(self.subtree))
                if top is not None:
                    own.append(self._tree(top))
        return own, inside

    def find_many(self, pid: int, specs: list[tuple[str, bool]], skip_classes=(),
                  top_windows: tuple[str, ...] = ()) -> dict[str, Node | None]:
        """Several controls by automation id in one top-level window lookup (FindFirstBuildCache per control).
        top_windows: visible top-level window automation ids to also cache whole in the same pass (e.g. StatusForm)."""
        U = self.U
        skip = set(skip_classes)
        want_top = set(top_windows)
        out: dict[str, Node | None] = {cid: None for cid, _ in specs}
        for wid in top_windows:
            out.setdefault(wid, None)
        tops = []
        for el in self._top_elements(pid):
            info = self._info(el)
            if info["offscreen"] or (skip and info["class"] in skip):
                continue
            wid = info.get("id")
            if wid in want_top and out.get(wid) is None:
                cached = _safe(lambda el=el: el.BuildUpdatedCache(self.subtree))
                if cached is not None:
                    out[wid] = self._tree(cached)
            tops.append((wid != "MainForm", el))
        tops.sort(key=lambda t: t[0])
        if not tops:
            return out
        for cid, subtree in specs:
            cond = self.auto.CreatePropertyCondition(self.P["AutomationId"], cid)
            req = self.subtree if subtree else self.element
            for _, win in tops:
                cached = _safe(lambda win=win, cond=cond, req=req:
                               win.FindFirstBuildCache(U.TreeScope_Subtree, cond, req))
                if cached is not None:
                    out[cid] = self._tree(cached)
                    break
        return out

    def find(self, pid: int, cid: str, subtree: bool = False) -> Node | None:
        """One control by automation id under the process's windows (UIA's FindFirstBuildCache), cached: the control
        alone, or its subtree (the RESULTS list). For the test's polling: no window walked."""
        return self.find_many(pid, [(cid, subtree)]).get(cid)

    def _find_live(self, pid: int, cid: str, window: str | None = None):
        """The live control cid. window: only inside the top window, or the panel, of that automation id (2026-12-21:
        the Visual menu's Autofocus is btnAutoFocus too, as the main screen's; the Pattern Editor's + and - are btnAdd
        and btnDelete, as the jobs list's)."""
        U = self.U
        cond = self.auto.CreatePropertyCondition(self.P["AutomationId"], cid)
        tops = []
        for w in self._top_elements(pid):
            info = self._info(w)
            if info["offscreen"] or info["class"] == "SplashWindow":
                continue
            tops.append((info.get("id") or "", w))
        if window:
            direct = [w for wid, w in tops if wid == window]
            for win in direct:                                  # fast path: window is a top-level window (MainForm)
                el = _safe(lambda win=win: win.FindFirst(U.TreeScope_Subtree, cond))
                if el is not None:
                    return el
            wcond = self.auto.CreatePropertyCondition(self.P["AutomationId"], window)
            others = [(wid, w) for wid, w in tops if wid != window]
            if window != "MainForm":                            # popups (Method, Rockwell) are tiny top windows:
                others.sort(key=lambda t: t[0] == "MainForm")
            for _, w in others:
                inner = _safe(lambda w=w: w.FindFirst(U.TreeScope_Descendants, wcond))
                if inner is not None:
                    el = _safe(lambda inner=inner: inner.FindFirst(U.TreeScope_Subtree, cond))
                    if el is not None:
                        return el
            return None
        tops.sort(key=lambda t: t[0] != "MainForm")
        for _, win in tops:
            el = _safe(lambda win=win: win.FindFirst(U.TreeScope_Subtree, cond))
            if el is not None:
                return el
        return None

    def top_ids(self, pid: int) -> list[str]:
        """The ids of the process's visible top-level windows, and of the panels just inside the popups: a popup's
        window has no id, its panel has (2026-12-21: "Pane -" then "Pane Method", "Pane Rockwell"). MainForm's
        tree is not read."""
        out = []
        for el in self._top_elements(pid):
            info = self._info(el)
            if info["offscreen"]:
                continue
            out.append(info.get("id") or "")
            if info.get("id") == "MainForm":
                continue
            top = _safe(lambda el=el: el.BuildUpdatedCache(self.subtree))
            if top is None:
                continue
            node = self._tree(top)
            for k in node.kids:
                out.append(k.element_info.automation_id or "")
                out.extend(g.element_info.automation_id or "" for g in k.kids)
        return [i for i in out if i]

    def _center(self, pid: int, cid: str, window: str | None = None):
        """(hwnd, client centre (x, y), screen centre (x, y)) of a control that has its own window."""
        import ctypes
        from ctypes import wintypes
        el = self._find_live(pid, cid, window)
        if el is None:
            raise RuntimeError(f"{cid} not found")
        hwnd = int(_safe(lambda: el.CurrentNativeWindowHandle, 0) or 0)
        if not hwnd:
            raise RuntimeError(f"{cid} has no window of its own")
        u32 = ctypes.windll.user32
        r = wintypes.RECT()
        if not u32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(r)):
            raise RuntimeError(f"{cid}: GetClientRect failed")
        x, y = (r.right - r.left) // 2, (r.bottom - r.top) // 2
        pt = wintypes.POINT(x, y)
        u32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(pt))
        return hwnd, (x, y), (pt.x, pt.y)

    def button_rgb(self, pid: int, cid: str, window: str | None = None) -> list[int] | None:
        """The colour a button is drawn in on screen (mean of three points off its centre, clear of its words), as
        [r, g, b]; None if it cannot be read. 2026-12-21: Impressions draws START grey while it focuses and blue when
        ready, while UI Automation sees it enabled throughout."""
        import ctypes
        from ctypes import wintypes
        hwnd, (cx, cy), _ = self._center(pid, cid, window)
        u32, g32 = ctypes.windll.user32, ctypes.windll.gdi32
        u32.GetDC.restype = wintypes.HDC
        g32.GetPixel.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
        g32.GetPixel.restype = wintypes.DWORD
        dc = u32.GetDC(wintypes.HWND(hwnd))
        if not dc:
            return None
        try:
            pts = [(max(2, cx // 5), cy), (cx * 2 - max(2, cx // 5), cy), (cx, max(2, cy // 4))]
            rgbs = []
            for x, y in pts:
                c = g32.GetPixel(dc, x, y)
                if c == 0xFFFFFFFF:                            # CLR_INVALID
                    continue
                rgbs.append((c & 0xFF, (c >> 8) & 0xFF, (c >> 16) & 0xFF))
        finally:
            u32.ReleaseDC(wintypes.HWND(hwnd), dc)
        if not rgbs:
            return None
        return [round(sum(v[i] for v in rgbs) / len(rgbs)) for i in range(3)]

    def double_click_at(self, pid: int, cid: str, fx: float, fy: float, window: str | None = None) -> dict:
        """A real double-click (mouse input, as a hand gives it) at a point of the control: fx, fy from its centre, as
        fractions of its half width and half height (right and down positive). 2026-12-22: a double-click on
        Impressions' view moves the stage to that spot. Refused when another window is over that point."""
        import ctypes
        from ctypes import wintypes
        hwnd, (cx, cy), _ = self._center(pid, cid, window)
        u32 = ctypes.windll.user32
        r = wintypes.RECT()
        u32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(r))
        w, h = r.right - r.left, r.bottom - r.top
        px, py = int(round(cx + fx * w / 2)), int(round(cy + fy * h / 2))
        pt = wintypes.POINT(px, py)
        u32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(pt))
        u32.WindowFromPoint.argtypes = [wintypes.POINT]
        u32.WindowFromPoint.restype = wintypes.HWND
        top = int(u32.WindowFromPoint(wintypes.POINT(pt.x, pt.y)) or 0)
        if not (top == hwnd or (top and u32.IsChild(wintypes.HWND(hwnd), wintypes.HWND(top)))):
            cls, txt = ctypes.create_unicode_buffer(128), ctypes.create_unicode_buffer(128)
            if top:
                u32.GetClassNameW(wintypes.HWND(top), cls, 128)
                u32.GetWindowTextW(wintypes.HWND(top), txt, 128)
            raise RuntimeError(f"another window is over Impressions' {cid} there (window {top}, class {cls.value!r}, "
                               f"title {txt.value!r}): nothing pressed")
        if not u32.SetCursorPos(pt.x, pt.y):
            raise ctypes.WinError()
        time.sleep(0.15)
        for _ in range(2):                              # MOUSEEVENTF_LEFTDOWN, LEFTUP: within the double-click time
            u32.mouse_event(0x0002, 0, 0, 0, 0)
            time.sleep(0.04)
            u32.mouse_event(0x0004, 0, 0, 0, 0)
            time.sleep(0.08)
        return {"view_px": [w, h], "at_px": [px, py], "from_centre_px": [px - cx, py - cy], "pointer": [pt.x, pt.y]}

    def click_at_offset(self, pid: int, cid: str, dx: int, dy: int, window: str | None = None) -> dict:
        """A real click (mouse input) at dx, dy screen pixels from the control's centre, where only a drawing
        shows the targets (2026-12-22: the turret wheel's positions have no ids). Refused when the window there is
        not Impressions'."""
        import ctypes
        from ctypes import wintypes
        hwnd, _, (sx, sy) = self._center(pid, cid, window)
        x, y = int(round(sx + dx)), int(round(sy + dy))
        u32 = ctypes.windll.user32
        u32.WindowFromPoint.argtypes = [wintypes.POINT]
        u32.WindowFromPoint.restype = wintypes.HWND
        top = int(u32.WindowFromPoint(wintypes.POINT(x, y)) or 0)
        owner = wintypes.DWORD(0)
        if top:
            u32.GetWindowThreadProcessId(wintypes.HWND(top), ctypes.byref(owner))
        if owner.value != pid:
            raise RuntimeError(f"another program's window is at ({x}, {y}) beside Impressions' {cid}: nothing pressed")
        if not u32.SetCursorPos(x, y):
            raise ctypes.WinError()
        time.sleep(0.15)
        u32.mouse_event(0x0002, 0, 0, 0, 0)
        time.sleep(0.08)
        u32.mouse_event(0x0004, 0, 0, 0, 0)
        return {"pointer": [x, y], "from_centre_px": [dx, dy]}

    def _cover_at(self, hwnd: int, sx: int, sy: int) -> str | None:
        """The title of the window over screen point (sx, sy) if it is not hwnd or a child of hwnd; else None."""
        import ctypes
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        u32.WindowFromPoint.argtypes = [wintypes.POINT]
        u32.WindowFromPoint.restype = wintypes.HWND
        top = int(u32.WindowFromPoint(wintypes.POINT(int(sx), int(sy))) or 0)
        if top == hwnd or (top and u32.IsChild(wintypes.HWND(hwnd), wintypes.HWND(top))):
            return None
        root = int(u32.GetAncestor(wintypes.HWND(top), 2) or top) if top else 0      # GA_ROOT
        buf = ctypes.create_unicode_buffer(256)
        if root:
            u32.GetWindowTextW(wintypes.HWND(root), buf, 256)
        return buf.value or f"window {root or top}"

    def covered_by(self, pid: int, cid: str, window: str | None = None) -> str | None:
        """The title of the window over the control's centre, or None when the control is on top there."""
        hwnd, _, (sx, sy) = self._center(pid, cid, window)
        return self._cover_at(hwnd, sx, sy)

    def real_click(self, pid: int, cid: str, window: str | None = None, check_cover: bool = False) -> dict:
        """A real left click (mouse input) at the control's centre via UIA (no pywinauto 800-control walk).
        check_cover: raises CoveredError if another window covers the control's centre (reuses the same lookup)."""
        import ctypes
        hwnd, _, (sx, sy) = self._center(pid, cid, window)
        if check_cover:
            cov = self._cover_at(hwnd, sx, sy)
            if cov:
                raise CoveredError(cov)
        u32 = ctypes.windll.user32
        if not u32.SetCursorPos(int(sx), int(sy)):
            raise ctypes.WinError()
        time.sleep(0.15)
        u32.mouse_event(0x0002, 0, 0, 0, 0)                     # MOUSEEVENTF_LEFTDOWN
        time.sleep(0.08)
        u32.mouse_event(0x0004, 0, 0, 0, 0)                     # MOUSEEVENTF_LEFTUP
        return {"hwnd": hwnd, "pointer": [sx, sy]}

    def point_click(self, pid: int, cid: str, hold_s: float = 0.15, window: str | None = None,
                    check_cover: bool = False) -> dict:
        """The real pointer moved onto the control's centre, then its own mouse-down, held hold_s, and mouse-up
        (2026-12-21: START took a press only with the pointer over it and held a moment: `message` worked with the
        pointer left there by hand, a quick real click did not)."""
        import ctypes
        from ctypes import wintypes
        hwnd, (x, y), (sx, sy) = self._center(pid, cid, window)
        if check_cover:
            cov = self._cover_at(hwnd, sx, sy)
            if cov:
                raise CoveredError(cov)
        u32 = ctypes.windll.user32
        if not u32.SetCursorPos(int(sx), int(sy)):
            raise ctypes.WinError()
        time.sleep(0.1)
        u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u32.PostMessageW.restype = wintypes.BOOL
        lp = ((y & 0xFFFF) << 16) | (x & 0xFFFF)
        for msg, wp in ((0x0200, 0), (0x0201, 0x0001)):         # WM_MOUSEMOVE, WM_LBUTTONDOWN
            if not u32.PostMessageW(hwnd, msg, wp, lp):
                raise ctypes.WinError()
        time.sleep(hold_s)
        if not u32.PostMessageW(hwnd, 0x0202, 0, lp):           # WM_LBUTTONUP
            raise ctypes.WinError()
        return {"hwnd": hwnd, "at": [x, y], "pointer": [sx, sy], "held_s": hold_s}

    def key_escape(self) -> None:
        """Escape pressed and released as real keyboard input (it goes to the window in front: Impressions' popup,
        after innot pressed in it). 2026-12-21: Escape closes Impressions' popups by hand."""
        import ctypes
        u32 = ctypes.windll.user32
        u32.keybd_event(0x1B, 0, 0, 0)                   # VK_ESCAPE down
        time.sleep(0.05)
        u32.keybd_event(0x1B, 0, 0x0002, 0)              # KEYEVENTF_KEYUP

    def post_click(self, pid: int, cid: str, window: str | None = None, check_cover: bool = False) -> dict:
        """A left click as the control's own mouse messages (move, down, up at its centre), posted to its window: the
        cursor does not move. 2026-12-21: Impressions' START answered Invoke without starting a test."""
        import ctypes
        from ctypes import wintypes
        hwnd, (x, y), (sx, sy) = self._center(pid, cid, window)
        if check_cover:
            cov = self._cover_at(hwnd, sx, sy)
            if cov:
                raise CoveredError(cov)
        u32 = ctypes.windll.user32
        u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u32.PostMessageW.restype = wintypes.BOOL
        lp = ((y & 0xFFFF) << 16) | (x & 0xFFFF)
        for msg, wp in ((0x0200, 0), (0x0201, 0x0001)):         # WM_MOUSEMOVE, WM_LBUTTONDOWN (MK_LBUTTON)
            if not u32.PostMessageW(hwnd, msg, wp, lp):
                raise ctypes.WinError()
        time.sleep(0.08)
        if not u32.PostMessageW(hwnd, 0x0202, 0, lp):           # WM_LBUTTONUP
            raise ctypes.WinError()
        return {"hwnd": hwnd, "at": [x, y]}

    def set_edit_text(self, pid: int, window: str, index: int, text: str) -> str | None:
        """The index-th Edit box (in tree order) inside the window or panel of that automation id set to text with UI
        Automation's Value pattern; returns the value read back. 2026-12-22: Impressions' SAVE ARCHIVE form has four
        Edit boxes, all `_textbox` (Name, Operator, Scale, Test Pattern)."""
        U = self.U
        root = self._find_live(pid, window)
        if root is None:
            raise RuntimeError(f"{window} not found")
        cond = self.auto.CreatePropertyCondition(self.P["ControlType"], U.UIA_EditControlTypeId)
        arr = root.FindAll(U.TreeScope_Descendants, cond)
        n = _safe(lambda: arr.Length, 0) if arr else 0
        if index >= n:
            raise RuntimeError(f"{window} has {n} text boxes, not {index + 1}")
        el = arr.GetElement(index)
        p = el.GetCurrentPattern(U.UIA_ValuePatternId)
        if not p:
            raise RuntimeError(f"{window}'s text box {index + 1} takes no value")
        vp = p.QueryInterface(U.IUIAutomationValuePattern)
        vp.SetValue(text)
        time.sleep(0.2)
        return _safe(lambda: vp.CurrentValue)

    def invoke(self, pid: int, cid: str, window: str | None = None) -> bool:
        """Invoke (a click) on one control found by id; False when it has no Invoke pattern."""
        el = self._find_live(pid, cid, window)
        if el is None:
            raise RuntimeError(f"{cid} not found")
        U = self.U
        p = el.GetCurrentPattern(U.UIA_InvokePatternId)
        if not p:
            return False
        p.QueryInterface(U.IUIAutomationInvokePattern).Invoke()
        return True


def available() -> bool:
    import os
    if os.name != "nt":
        return False
    return _safe(lambda: UIA.get() is not None, False)


def timed(fn):
    t0 = time.monotonic()
    out = fn()
    return out, round(time.monotonic() - t0, 2)
