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

import time
import types


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:  # noqa: BLE001
        return default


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
    """The UI Automation client and its cache requests (built once per process)."""

    _one = None

    @classmethod
    def get(cls) -> "UIA":
        if cls._one is None:
            cls._one = cls()
        return cls._one

    def __init__(self):
        import comtypes.client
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
        g = lambda n: _safe(lambda: el.GetCachedPropertyValue(P[n])) if n in P else None   # noqa: E731
        ct = g("ControlType")
        typ = self.ctypes.get(ct, ct)
        info = {"type": typ, "name": g("Name"), "id": g("AutomationId"), "enabled": bool(g("IsEnabled")),
                "offscreen": bool(g("IsOffscreen")), "class": g("ClassName"), "hwnd": g("NativeWindowHandle") or None}
        r = _safe(lambda: el.CachedBoundingRectangle)
        if r is not None and r.right > r.left and r.bottom > r.top:
            info["rect"] = (r.left, r.top, r.right, r.bottom)
        if typ == "CheckBox" and g("IsTogglePatternAvailable"):
            info["toggle"] = g("ToggleToggleState")
        elif typ == "RadioButton" and g("IsSelectionItemPatternAvailable"):
            info["selected"] = bool(g("SelectionItemIsSelected"))
        elif typ == "Edit" and g("IsValuePatternAvailable") and not (g("ValueIsPassword") or g("IsPassword")) \
                and "password" not in str(info["id"] or "").lower():
            info["value"] = g("ValueValue")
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

    def windows(self, pid: int) -> list[Node]:
        """Every top-level window of the process, each read whole in one cross-process call."""
        U = self.U
        cond = self.auto.CreatePropertyCondition(self.P["ProcessId"], pid)
        arr = self.auto.GetRootElement().FindAll(U.TreeScope_Children, cond)
        out = []
        for i in range(arr.Length):
            el = arr.GetElement(i)
            top = _safe(lambda: el.BuildUpdatedCache(self.subtree))
            if top is not None:
                out.append(self._tree(top))
        return out

    def find(self, pid: int, cid: str, subtree: bool = False) -> Node | None:
        """One control by automation id under the process's windows (UIA's FindFirst), cached: the control alone,
        or its subtree (the RESULTS list). For the test's polling: no window walked."""
        root = self._find_live(pid, cid)
        if root is None:
            return None
        cached = _safe(lambda: root.BuildUpdatedCache(self.subtree if subtree else self.element))
        return self._tree(cached) if cached is not None else None

    def _find_live(self, pid: int, cid: str):
        U = self.U
        pc = self.auto.CreatePropertyCondition(self.P["ProcessId"], pid)
        arr = self.auto.GetRootElement().FindAll(U.TreeScope_Children, pc)
        cond = self.auto.CreatePropertyCondition(self.P["AutomationId"], cid)
        for i in range(arr.Length):
            el = _safe(lambda: arr.GetElement(i).FindFirst(U.TreeScope_Subtree, cond))
            if el is not None:
                return el
        return None

    def invoke(self, pid: int, cid: str) -> bool:
        """Invoke (a click) on one control found by id; False when it has no Invoke pattern."""
        el = self._find_live(pid, cid)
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
