"""viewer.py: what `innot view` draws, the Innovatest's data, live (labt's view window: lab_translator.viewer).

The window is labt's, beside the session window (Start > innot > innot view): each second it calls collect()
and draws what it returns. This file is the project's own from the start: `copier update` never overwrites it.

collect() -> {"title": str, "unit": str (y), "x_label": str (default "nm"),
              "series": [{"name": str, "x": [float], "y": [float]}, ...],
              "points": int, "expected": int | None, "live": bool, "time": "HH:MM:SS", "note": str?, "file": str?}

Read only, from files: follows Impressions' LiveExport.csv in the remembered export folder (<home>/export.json,
populated when Settings > Export is seen during a `read`), cached by (path, size, mtime_ns). Never calls
Impressions or the instrument.
"""
from __future__ import annotations

import math
import time
from pathlib import Path

NO_DATA = {"title": "no data yet", "series": [], "points": 0, "expected": None, "live": False}
MAX_POINTS = 200                # trailing rows shown per scale from a long-lived LiveExport.csv
_LAST: dict = {}                # cached (path, size, mtime_ns) -> dict returned by collect()


def _num(v) -> float | None:
    try:
        f = float(str(v).strip())
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _parse_live_csv(path: Path, st) -> dict:
    from .impressions import csv_rows, row_dict
    header, raw_rows = csv_rows(path.read_text(encoding="utf-8-sig", errors="replace"))
    parsed = []
    for r in raw_rows:
        d = row_dict(header, r)
        val = _num(d.get("Result"))
        if val is None:
            continue
        scale = str(d.get("Scale") or "").strip() or "hardness"
        parsed.append((scale, val))
    if not parsed:
        return {**NO_DATA, "file": path.name,
                "time": time.strftime("%H:%M:%S", time.localtime(st.st_mtime)),
                "note": f"no numeric Result rows in {path.name} yet"}
    latest_scale = parsed[-1][0]
    same_scale = [val for scale, val in parsed if scale == latest_scale]
    shown = same_scale[-MAX_POINTS:]
    start_idx = len(same_scale) - len(shown) + 1
    xs = [float(i) for i in range(start_idx, start_idx + len(shown))]
    note = f"last {shown[-1]:g} {latest_scale} ({len(same_scale)} {latest_scale} of {len(parsed)} rows)"
    return {
        "title": f"Impressions {latest_scale}",
        "unit": latest_scale,
        "x_label": "indentation #",
        "series": [{"name": latest_scale, "x": xs, "y": shown}],
        "points": len(shown),
        "expected": None,
        "live": False,
        "time": time.strftime("%H:%M:%S", time.localtime(st.st_mtime)),
        "note": note,
        "file": path.name,
    }


def collect() -> dict:
    """Hardness values from Impressions' LiveExport.csv (newest scale, cached by path/size/mtime_ns); NO_DATA when
    no export path or LiveExport.csv exists yet. Files only: never calls Impressions."""
    from .impressions import LIVE_CSV, export_path
    folder = export_path()
    if not folder:
        return {**NO_DATA, "note": "open Settings > Export during a read once (Enable live csv) to view live exports"}
    p = Path(folder) / LIVE_CSV
    try:
        st = p.stat()
    except OSError:
        return {**NO_DATA, "note": f"no {LIVE_CSV} in {folder}"}
    key = (str(p), st.st_size, st.st_mtime_ns)
    if _LAST.get("key") != key:
        _LAST.update(key=key, data=_parse_live_csv(p, st))
    return dict(_LAST["data"])
