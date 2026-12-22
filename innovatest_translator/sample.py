"""The `sample` kind's planning: where on a loaded sample a sitting's tests go (2026-12-22, his aim: "a sample is
loaded, and 3 vickers tests and one Rockwell are done in one sitting, automatically").

From the overview view (`live.png` read while the overview is on: 780 x 624 px, 0.0993 mm per pixel, screen right
+X, screen down -Y; its red cross is where the indenter is once the overview is off, the move kept within 0.0005 mm:
P7, P8) innot finds the sample (the brighter region nearest the cross, inside the mount), the indents it can see
(bright specks: Rockwell and HV 25 sized; HV 0.3 ones are under a pixel) and adds the tests it knows of (its own run
records and Impressions' live export, as stage X, Y). It then picks a line for the Vickers series and a spot for the
Rockwell test, clear of the edges and of every known indent, nearest the sample's middle, and draws the plan.

numpy and Pillow only (no scipy: the installer's size, as dsxt)."""
from __future__ import annotations

import json
import math
import time
from collections import deque
from pathlib import Path

MM_PER_PX = 0.0993                 # the overview view (P7.3, P8: X 0.09924-0.09927, Y 0.09927)
MIN_AREA_MM2 = 9.0                 # a sample's least area (3 x 3 mm)
MAX_AREA_MM2 = 900.0               # its most (30 x 30 mm: within a 1.25" mount)
GRID_MM = 0.1                      # the candidate spots' spacing (a pixel of the overview)
DEFAULTS = {                       # the facility's starting values (2026-12-22), well beyond the standards' least
    "margin_mm": 1.0,              # a Vickers spot from the sample's edge as seen (the outline is good to ~0.1 mm)
    "rockwell_margin_mm": 1.5,     # a Rockwell spot from the edge
    "vickers_clear_mm": 0.3,       # a Vickers spot from a light Vickers indent (HV0.3's are ~0.05 mm: ISO 6507 3 d)
    "big_clear_mm": 1.0,           # a Vickers spot from a Rockwell, Brinell or heavy Vickers indent
    "rockwell_clear_mm": 2.0,      # a Rockwell spot from any indent, this sitting's Vickers line included
}


def _gray(img):
    return img.convert("L")


def _mask_img(mask):
    from PIL import Image
    import numpy as np
    return Image.fromarray((mask * 255).astype(np.uint8))


def _morph(mask, kind: str, k: int):
    from PIL import ImageFilter
    import numpy as np
    f = ImageFilter.MinFilter(k) if kind == "erode" else ImageFilter.MaxFilter(k)
    return np.asarray(_mask_img(mask).filter(f)) > 0


def erode(mask, r: int):
    """mask shrunk by r pixels (an octagon: square and cross steps by turns; PIL's MinFilter at a 100 px size takes
    seconds)."""
    import numpy as np
    m = mask.copy()
    for t in range(r):
        p = np.pad(m, 1, constant_values=False)
        n = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        if t % 2:
            n &= p[:-2, :-2] & p[:-2, 2:] & p[2:, :-2] & p[2:, 2:]
        m = n
    return m


def otsu(values) -> int:
    import numpy as np
    h, _ = np.histogram(values, bins=256, range=(0, 256))
    p = h / max(h.sum(), 1)
    w = np.cumsum(p)
    m = np.cumsum(p * np.arange(256))
    s = (m[-1] * w - m) ** 2 / (w * (1 - w) + 1e-12)
    return int(np.argmax(s))


def _erode3(m):
    """3x3 square erosion with replicate-edge padding (matches PIL MinFilter(3) without PIL round-trips)."""
    import numpy as np
    p = np.pad(m, ((0, 0), (1, 1)), mode="edge")
    h = p[:, :-2] & p[:, 1:-1] & p[:, 2:]
    q = np.pad(h, ((1, 1), (0, 0)), mode="edge")
    return q[:-2, :] & q[1:-1, :] & q[2:, :]


def _dilate3(m):
    """3x3 square dilation with replicate-edge padding (matches PIL MaxFilter(3) without PIL round-trips)."""
    import numpy as np
    p = np.pad(m, ((0, 0), (1, 1)), mode="edge")
    h = p[:, :-2] | p[:, 1:-1] | p[:, 2:]
    q = np.pad(h, ((1, 1), (0, 0)), mode="edge")
    return q[:-2, :] | q[1:-1, :] | q[2:, :]


def _components(mask, seeds_mask, stride: int = 25):
    """Connected regions (4-neighbours) of mask that touch seeds_mask: [(pixels as (ys, xs)), ...]."""
    import numpy as np
    H, W = mask.shape
    lab = np.zeros(mask.shape, dtype=np.int32)
    out = []
    ys, xs = np.where(mask & seeds_mask)
    for y0, x0 in zip(ys[::stride], xs[::stride]):
        if lab[y0, x0]:
            continue
        n = len(out) + 1
        q = deque([(int(y0), int(x0))])
        lab[y0, x0] = n
        py, px = [], []
        while q:
            y, x = q.popleft()
            py.append(y)
            px.append(x)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                u, v = y + dy, x + dx
                if 0 <= u < H and 0 <= v < W and mask[u, v] and not lab[u, v]:
                    lab[u, v] = n
                    q.append((u, v))
        out.append((np.array(py), np.array(px)))
    return out


# The stage's holes in the overview with the head focused on a 1 cm sample (16:36, 0.0993 mm/px at its surface): their
# distances do not change as the stage moves. The overview camera is on the head (18:10): focused on a thin foil the
# head is ~12 mm lower and the holes show x1.17 (18:03); the sample's surface is at 0.0993 mm/px whenever the head is
# focused on it. So their scale is reported, not acted on: it tells the head's height, not a fault.
REF_HOLES_PX = ((58.2, 61.1), (72.9, 164.2), (77.4, 586.5), (141.9, 212.2), (142.3, 540.5), (210.0, 259.8),
                (210.2, 493.4), (545.1, 493.6), (545.2, 260.4), (613.6, 541.3), (613.7, 211.9), (678.6, 587.6),
                (683.6, 164.1), (699.6, 58.0), (751.0, 117.8))
SCALE_MIN_HOLES = 5                 # fewer holes found: the scale is not checked (said so)
SCALE_MIN_MATCH = 0.6               # the share of hole distances matched at the best scale


def stage_holes(img, gray=None) -> list[tuple[float, float]]:
    """The stage's holes in the overview: dark, compact, 200-3000 px, not cut by the picture's edge."""
    from PIL import ImageFilter
    import numpy as np
    g = np.asarray((gray if gray is not None else _gray(img)).filter(ImageFilter.GaussianBlur(2))).astype(int)
    H, W = g.shape
    m = _morph(_morph(g < 22, "erode", 5), "dilate", 5)
    out = []
    for ys, xs in _components(m, np.ones_like(m)):
        if 200 < len(xs) < 3000 and len(xs) > 0.6 * (np.ptp(xs) + 1) * (np.ptp(ys) + 1) and xs.min() > 0 \
                and ys.min() > 0 and xs.max() < W - 1 and ys.max() < H - 1:
            out.append((float(xs.mean()), float(ys.mean())))
    return out


def overview_scale(img, gray=None) -> dict:
    """The overview's scale against its calibration, from the stage holes' distances: {"scale" (1: as calibrated),
    "match", "holes"}, or {"scale": None, "holes", "why"} when too few holes show to tell."""
    import itertools
    import numpy as np
    holes = stage_holes(img, gray=gray)
    if len(holes) < SCALE_MIN_HOLES:
        return {"scale": None, "holes": len(holes), "why": f"{len(holes)} stage holes seen: the scale not checked"}

    def dists(pts):
        return np.array([math.dist(a, b) for a, b in itertools.combinations(pts, 2)])
    ref, d = dists(REF_HOLES_PX), dists(holes)
    best = (0.0, 1.0)
    for sc in np.arange(0.70, 1.60, 0.005):
        share = float((np.min(np.abs(d[:, None] / sc - ref[None, :]), axis=1) < 1.5).mean())
        if share > best[0] + 1e-9 or (abs(share - best[0]) < 1e-9 and abs(sc - 1) < abs(best[1] - 1)):
            best = (share, float(sc))
    if best[0] < SCALE_MIN_MATCH:
        return {"scale": None, "holes": len(holes), "match": round(best[0], 2),
                "why": "the stage holes' distances match no scale well: the scale not checked"}
    return {"scale": round(best[1], 3), "match": round(best[0], 2), "holes": len(holes)}


def grow(mask, seed, limit: int = 2000):
    """The part of mask connected to seed (8 neighbours), or None when it reaches the picture's edge."""
    import numpy as np
    H, W = mask.shape
    r = seed & mask
    if not r.any():
        return None
    if r[0].any() or r[-1].any() or r[:, 0].any() or r[:, -1].any():
        return None
    ys, xs = np.where(r)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    buf = np.zeros((H + 2, W + 2), bool)
    buf[1:-1, 1:-1] = r
    for _ in range(limit):
        y0, y1 = max(0, y0 - 1), min(H, y1 + 1)
        x0, x1 = max(0, x0 - 1), min(W, x1 + 1)
        sub = buf[y0:y1 + 2, x0:x1 + 2]
        horiz = sub[:, :-2] | sub[:, 1:-1] | sub[:, 2:]
        n = (horiz[:-2, :] | horiz[1:-1, :] | horiz[2:, :]) & mask[y0:y1, x0:x1]
        cur = buf[y0 + 1:y1 + 1, x0 + 1:x1 + 1]
        if (n == cur).all():
            return buf[1:-1, 1:-1]
        if (y0 == 0 and n[0].any()) or (y1 == H and n[-1].any()) \
                or (x0 == 0 and n[:, 0].any()) or (x1 == W and n[:, -1].any()):
            return None
        buf[y0 + 1:y1 + 1, x0 + 1:x1 + 1] = n
    return None


SCAN = (20, 160, 2)                 # the thresholds tried for the region under the cross
SEED_PX = 20                        # the region must reach within this of the cross (full-size pixels)


def scan_threshold(g) -> tuple[int | None, list]:
    """The threshold at which the region under the cross is most compact (its area over its bounding box's), at
    half size: the middle one of those within 0.03 of the best. (None, []) when no threshold gives a closed region
    under the cross of a sample's size. 2026-12-22 16:36: a glare on the mount (~181) put Otsu's threshold at 78,
    above the sample (~55), and the sample merged with the mount's lit edge below 48; only 48-50 kept it apart."""
    from PIL import Image
    import numpy as np
    h = np.asarray(Image.fromarray(g.astype(np.uint8)).resize((g.shape[1] // 2, g.shape[0] // 2), Image.BILINEAR))
    H, W = h.shape
    yy, xx = np.mgrid[0:H, 0:W]
    seed = (xx - W // 2) ** 2 + (yy - H // 2) ** 2 <= (SEED_PX // 2) ** 2
    lo, hi = MIN_AREA_MM2 / MM_PER_PX ** 2, MAX_AREA_MM2 / MM_PER_PX ** 2
    tmax = int(h[seed].max()) if seed.any() else -1         # opening <= mask, so t >= tmax is empty on seed
    seen = []
    for t in range(*SCAN):
        if t >= tmax:
            break
        r = grow(_dilate3(_erode3(h > t)), seed)
        if r is None:
            continue
        ys, xs = np.where(r)
        if lo <= 4 * len(xs) <= hi:
            seen.append((t, 4 * len(xs), round(len(xs) / ((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1)), 3)))
    if not seen:
        return None, []
    best = max(f for _, _, f in seen)
    good = [t for t, _, f in seen if f >= best - 0.03]
    return good[len(good) // 2], seen


def find_sample(img, gray=None) -> dict:
    """The sample in the overview view: {"mask", "area_mm2", "centre_px", "bbox_px", "threshold", "how"}; raises
    when none can be told. After a 3 px blur: the region under the cross at the threshold where it is most compact
    (scan_threshold); else the compact region nearest the cross at Otsu's threshold over the middle, or Otsu's again
    below it. An opening (7 px), not touching the picture's edge, holes (indents, scratches) filled."""
    from PIL import ImageFilter
    import numpy as np
    g = np.asarray((gray if gray is not None else _gray(img)).filter(ImageFilter.GaussianBlur(3))).astype(float)
    H, W = g.shape
    cy, cx = H // 2, W // 2
    yy, xx = np.mgrid[0:H, 0:W]
    central = (yy - cy) ** 2 + (xx - cx) ** 2 < (min(H, W) * 0.33) ** 2
    lo, hi = MIN_AREA_MM2 / MM_PER_PX ** 2, MAX_AREA_MM2 / MM_PER_PX ** 2
    best = None
    t, _ = scan_threshold(g)
    if t is not None:
        r = grow(_morph(_morph(g > t, "erode", 7), "dilate", 7), (yy - cy) ** 2 + (xx - cx) ** 2 <= SEED_PX ** 2)
        if r is not None and lo <= r.sum() <= hi:
            ys, xs = np.where(r)
            best, how = (0, ys, xs, t), "the region under the cross"
    if best is None:
        t1 = otsu(g[central])
        below = g[central & (g <= t1)]
        for t in [t1] + ([otsu(below)] if below.size else []):
            mask = _morph(_morph(g > t, "erode", 7), "dilate", 7)
            for ys, xs in _components(mask, central):
                if not lo <= len(xs) <= hi or ys.min() == 0 or xs.min() == 0 or ys.max() == H - 1 or xs.max() == W - 1:
                    continue
                if len(xs) < 0.5 * (xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1):     # not compact
                    continue
                d = (xs.mean() - cx) ** 2 + (ys.mean() - cy) ** 2
                if best is None or d < best[0]:
                    best, how = (d, ys, xs, t), "the region nearest the cross"
    if best is None:
        raise RuntimeError("no sample found in the overview (a closed region brighter than the mount, between "
                           f"{MIN_AREA_MM2:g} and {MAX_AREA_MM2:g} mm2, under or near the cross)")
    _, ys, xs, t = best
    s = np.zeros(g.shape, bool)
    s[ys, xs] = True
    s = s | ~_outside(s)
    hull = convex_fill(s)
    convex = hull.sum() <= HULL_MAX * s.sum()
    if convex:                          # a notch where part of the sample is darker (16:36: its left edge at 48)
        s = hull
    ys, xs = np.where(s)
    return {"mask": s, "convex_hull": bool(convex), "area_mm2": round(len(xs) * MM_PER_PX ** 2, 1),
            "centre_px": [round(float(xs.mean()), 1), round(float(ys.mean()), 1)],
            "bbox_px": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], "threshold": int(t), "how": how}


HULL_MAX = 1.15                     # the region's convex hull taken for it when at most this much larger


def convex_fill(mask):
    """mask's convex hull, filled (Andrew's monotone chain over per-row x-extrema, drawn with Pillow)."""
    from PIL import Image, ImageDraw
    import numpy as np
    ys = np.flatnonzero(mask.any(axis=1))
    if not len(ys):
        return mask.copy()
    sub = mask[ys]
    x_min = np.argmax(sub, axis=1)
    x_max = mask.shape[1] - 1 - np.argmax(sub[:, ::-1], axis=1)
    pts_set = set()
    for y, x0, x1 in zip(ys.tolist(), x_min.tolist(), x_max.tolist()):
        pts_set.add((x0, y))
        pts_set.add((x1, y))
    pts = sorted(pts_set)
    if len(pts) < 3:
        return mask.copy()

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for q in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    for q in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    im = Image.new("L", (mask.shape[1], mask.shape[0]), 0)
    ImageDraw.Draw(im).polygon(lower[:-1] + upper[:-1], fill=255, outline=255)
    return np.asarray(im) > 0


def _outside(s):
    """What the picture's edge reaches without crossing s (4-connected, within s's bounding box)."""
    import numpy as np
    out = np.ones(s.shape, bool)
    ys = np.flatnonzero(s.any(axis=1))
    if not len(ys):
        return out
    xs = np.flatnonzero(s.any(axis=0))
    y0, y1 = int(ys[0]), int(ys[-1]) + 1
    x0, x1 = int(xs[0]), int(xs[-1]) + 1
    free = ~s[y0:y1, x0:x1]
    h, w = free.shape
    buf = np.zeros((h + 2, w + 2), bool)
    buf[0, :] = buf[-1, :] = buf[:, 0] = buf[:, -1] = True
    cur = buf[1:-1, 1:-1]
    while True:
        nxt = (cur | buf[:-2, 1:-1] | buf[2:, 1:-1] | buf[1:-1, :-2] | buf[1:-1, 2:]) & free
        if np.array_equal(nxt, cur):
            break
        cur[:] = nxt
    out[y0:y1, x0:x1] = cur
    return out


def find_specks(img, mask, rise: float = 35.0, min_px: int = 6, gray=None) -> list[list[float]]:
    """Bright specks inside the sample (indents large enough to show: Rockwell, HV 25): their centres in pixels."""
    from PIL import ImageFilter
    import numpy as np
    g_img = gray if gray is not None else _gray(img)
    raw = np.asarray(g_img).astype(float)
    bg = np.asarray(g_img.filter(ImageFilter.GaussianBlur(8))).astype(float)
    inner = _morph(mask, "erode", 5)
    spots = (raw - bg > rise) & inner
    out = []
    for ys, xs in _components(_morph(spots, "dilate", 5), spots, stride=1):
        if len(xs) >= min_px:
            out.append([round(float(xs.mean()), 1), round(float(ys.mean()), 1)])
    return out


def px_to_mm(p, shape) -> tuple[float, float]:
    """A pixel of the overview view to the stage move that brings it under the indenter (mm)."""
    H, W = shape
    return round((p[0] - W / 2) * MM_PER_PX, 4), round(-(p[1] - H / 2) * MM_PER_PX, 4)


def mm_to_px(d, shape) -> tuple[float, float]:
    H, W = shape
    return W / 2 + d[0] / MM_PER_PX, H / 2 - d[1] / MM_PER_PX


def known_indents(out_dir, at, hours: float = 24.0, extra_rows=()) -> list[dict]:
    """Tests innot knows of, as moves from `at` (the stage now, {x, y}): every export row (a dict with X, Y and Result)
    in innot's run records of the last `hours`, and extra_rows (Impressions' live export, all rows). Repeats (the same
    X, Y to 1 µm) merged. "big": a Rockwell, Brinell or heavier Vickers test (anything but HV/HK under 1 kgf).
    "label": the sample's label its sitting gave the test (a study's `sample_label`, 2026.12.22.33), else None."""
    rows = list(extra_rows or [])
    labels = {}
    cut = time.time() - hours * 3600
    base = Path(out_dir) if out_dir else None
    if base and base.is_dir():
        for f in base.glob("run_*/*/result.json"):
            try:
                if f.stat().st_mtime < cut:
                    continue
                res = json.loads(f.read_text(encoding="utf-8"))
                found = _rows_in(res)
                lab = res.get("sample_label") if isinstance(res, dict) else None
                if lab:
                    for r in found:
                        try:
                            labels[(round(float(r["X"]), 3), round(float(r["Y"]), 3))] = lab
                        except (KeyError, TypeError, ValueError):
                            pass
                rows.extend(found)
            except (OSError, ValueError):
                continue
    from .instrument import row_time
    seen, out = set(), []
    for r in rows:
        try:
            x, y = float(r["X"]), float(r["Y"])
        except (KeyError, TypeError, ValueError):
            continue
        key = (round(x, 3), round(y, 3))
        if key in seen:
            continue
        seen.add(key)
        sc = str(r.get("Scale") or "").replace(" ", "").upper()
        out.append({"x": x, "y": y, "scale": sc, "big": not _light(sc), "time": row_time(r),
                    "result": r.get("Result"), "label": labels.get(key),
                    "d_mm": [round(x - at["x"], 4), round(y - at["y"], 4)]})
    return out


def parse_since(text, now=None) -> float:
    """`since` as epoch seconds, the PC's local time: "YYYY-MM-DD HH:MM", or "HH:MM" for today. Raises ValueError."""
    import datetime as dt
    t = str(text or "").strip()
    try:
        return dt.datetime.strptime(t, "%Y-%m-%d %H:%M").timestamp()
    except ValueError:
        pass
    hm = dt.datetime.strptime(t, "%H:%M")         # ValueError when neither
    day = dt.datetime.fromtimestamp(now if now is not None else time.time())
    return day.replace(hour=hm.hour, minute=hm.minute, second=0, microsecond=0).timestamp()


def outside_sample(known, mask, grace_px: int = 3) -> list[dict]:
    """The known tests on the overview but off the sample's outline (grown by grace_px): made on another sample, or
    this one was moved since."""
    H, W = mask.shape
    grown = ~erode(~mask, grace_px)
    out = []
    for i in known:
        px, py = mm_to_px(i["d_mm"], mask.shape)
        j, k = int(round(px)), int(round(py))
        if 0 <= k < H and 0 <= j < W and not grown[k, j]:
            out.append(i)
    return out


def _light(scale: str) -> bool:
    """HV or HK under 1 kgf (HV0.3, HK0.2): an indent tens of µm across, under a pixel of the overview."""
    import re
    m = re.match(r"^H[VK]([0-9.]+)$", scale)
    try:
        return bool(m) and float(m.group(1)) < 1
    except ValueError:
        return False


_SKIP_ROW_KEYS = frozenset({"after", "before", "controls", "screen", "values", "disabled", "timeline", "pictures",
                            "plan", "sitting", "files", "network", "uia", "win32", "steps", "progress", "autofocus",
                            "series"})


def _rows_in(obj) -> list:
    """The tests' own rows inside a result: each `export_row`'s `row` (a dict with X, Y and Result), skipping large
    non-row subtrees. Not the other rows a result quotes (the newest export files' last rows: 18:35, two rows of an
    old export at X -12.5, Y 8.3 were taken for the "brass 1" sitting's own and given its label)."""
    out = []
    if isinstance(obj, dict):
        er = obj.get("export_row")
        if isinstance(er, dict) and isinstance(er.get("row"), dict) and {"X", "Y", "Result"} <= set(er["row"]):
            out.append(er["row"])
        for k, v in obj.items():
            if k != "export_row" and k not in _SKIP_ROW_KEYS:
                out.extend(_rows_in(v))
    elif isinstance(obj, list):
        for v in obj:
            out.extend(_rows_in(v))
    return out


def plan_spots(mask, specks_mm, known, vickers=(3, (0.25, 0.0)), rockwell=(1, (2.0, 0.0)), reach_mm: float = 10.0,
               **opts) -> dict:
    """A line of Vickers spots (count, step (x, y) mm) and a line of Rockwell spots (or None), as moves (mm) from the
    cross: inside the sample by the margins, clear of every indent and of each other, every spot within reach_mm of
    the cross in X and Y (goto's limit); the Vickers line nearest the sample's middle, the Rockwell line the nearest
    to the Vickers line's end that keeps its distances. Raises when none fits."""
    import numpy as np
    o = {**DEFAULTS, **{k: v for k, v in opts.items() if k in DEFAULTS and v is not None}}
    H, W = mask.shape
    k = MM_PER_PX

    def inside(margin_mm):
        return erode(mask, max(1, int(round(margin_mm / k))))

    in_v, in_r = inside(o["margin_mm"]), inside(o["rockwell_margin_mm"])
    big = np.array([tuple(p) for p in specks_mm] + [tuple(i["d_mm"]) for i in known if i["big"]], float).reshape(-1, 2)
    small = np.array([tuple(i["d_mm"]) for i in known if not i["big"]], float).reshape(-1, 2)
    ys, xs = np.where(mask)
    mid = px_to_mm((xs.mean(), ys.mean()), mask.shape)

    g = np.arange(-reach_mm, reach_mm + GRID_MM / 2, GRID_MM)       # candidate spots inside the sample's bbox
    x_min_mm, y_max_mm = px_to_mm((int(xs.min()), int(ys.min())), mask.shape)
    x_max_mm, y_min_mm = px_to_mm((int(xs.max()), int(ys.max())), mask.shape)
    gx = g[(g >= x_min_mm - GRID_MM) & (g <= x_max_mm + GRID_MM)]
    gy = g[(g >= y_min_mm - GRID_MM) & (g <= y_max_mm + GRID_MM)]
    cx, cy = (a.ravel() for a in np.meshgrid(gx, gy))

    def on(m, x, y):                    # inside mask m, and within reach
        j = np.rint(W / 2 + x / k).astype(int)
        i = np.rint(H / 2 - y / k).astype(int)
        good = (np.abs(x) <= reach_mm + 1e-9) & (np.abs(y) <= reach_mm + 1e-9) & (i >= 0) & (i < H) & (j >= 0) & (j < W)
        out = np.zeros(x.shape, bool)
        out[good] = m[i[good], j[good]]
        return out

    def clear(x, y, pts, r):            # at least r from every point
        if not len(pts):
            return np.ones(x.shape, bool)
        d2 = (x[:, None] - pts[None, :, 0]) ** 2 + (y[:, None] - pts[None, :, 1]) ** 2
        return (d2 >= r * r - 1e-12).all(axis=1)

    vn, (vsx, vsy) = vickers
    okv = np.ones(cx.shape, bool)
    for n in range(vn):
        x, y = cx + n * vsx, cy + n * vsy
        okv &= on(in_v, x, y) & clear(x, y, big, o["big_clear_mm"]) & clear(x, y, small, o["vickers_clear_mm"])
    idx = np.where(okv)[0]
    idx = idx[np.argsort(np.hypot(cx[idx] - mid[0], cy[idx] - mid[1]), kind="stable")]

    def line(x0, y0, count, sx, sy):
        return [(round(float(x0 + n * sx), 4), round(float(y0 + n * sy), 4)) for n in range(count)]
    if not rockwell:
        if len(idx):
            return {"vickers": line(cx[idx[0]], cy[idx[0]], vn, vsx, vsy), "rockwell": None, "middle_mm": mid,
                    "options": o}
    else:
        rn, (rsx, rsy) = rockwell
        okr = np.ones(cx.shape, bool)
        known_all = np.vstack([big, small])
        for n in range(rn):
            x, y = cx + n * rsx, cy + n * rsy
            okr &= on(in_r, x, y) & clear(x, y, known_all, o["rockwell_clear_mm"])
        ridx = np.where(okr)[0]
        r2 = o["rockwell_clear_mm"] ** 2
        if len(ridx):
            for v in idx[:4000]:
                vl = np.array(line(cx[v], cy[v], vn, vsx, vsy))
                fine = np.ones(len(ridx), bool)
                for n in range(rn):
                    x, y = cx[ridx] + n * rsx, cy[ridx] + n * rsy
                    fine &= (((x[:, None] - vl[None, :, 0]) ** 2 + (y[:, None] - vl[None, :, 1]) ** 2) >= r2 - 1e-12).all(1)
                if fine.any():
                    cand = ridx[fine]
                    r = cand[np.argmin(np.hypot(cx[cand] - vl[-1, 0], cy[cand] - vl[-1, 1]))]
                    return {"vickers": [tuple(p) for p in vl.tolist()], "rockwell": line(cx[r], cy[r], rn, rsx, rsy),
                            "middle_mm": mid, "options": o}
    raise RuntimeError("no room on this sample for the Vickers line" + (" and the Rockwell spot" if rockwell else "") +
                       " with these margins and clearances: fewer tests, smaller margins, or another sample")


def draw_plan(img, found, specks, known, plan, path, ignored=()) -> str:
    """The overview with the sample's outline (green), the indents seen (yellow), known from records (orange) or
    known but ignored (new_sample: grey), the planned Vickers spots (cyan) and Rockwell spots (magenta)."""
    from PIL import Image, ImageDraw
    import numpy as np
    m = found["mask"]
    edge = m & ~_morph(m, "erode", 3)
    a = np.asarray(img.convert("RGB")).copy()
    a[edge] = (0, 255, 0)
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)

    def ring(p, r, colour, width=2):
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], outline=colour, width=width)
    for p in specks:
        ring(p, 6, (255, 255, 0))
    for i in ignored:
        ring(mm_to_px(i["d_mm"], m.shape), 6 if i["big"] else 3, (150, 150, 150))
    for i in known:
        ring(mm_to_px(i["d_mm"], m.shape), 6 if i["big"] else 3, (255, 140, 0))
    for v in plan["vickers"]:
        ring(mm_to_px(v, m.shape), 3, (0, 255, 255))
    for r in plan.get("rockwell") or []:
        ring(mm_to_px(r, m.shape), 7, (255, 0, 255), 3)
    im.save(path)
    return str(path)


def plan_from_overview(picture_path, at, out_dir, folder, vickers=(3, (0.25, 0.0)), rockwell=(1, (2.0, 0.0)),
                       new_sample=False, hours=24.0, extra_rows=(), reach_mm=10.0, since=None, label=None,
                       **opts) -> dict:
    """The planning from the overview view's picture (`live.png`, read with the overview on) and `at`, where the
    indenter is ({x, y}, the stage after the overview). The spots as moves from there and as stage X, Y; plan.png in
    folder. since (epoch s): only the tests made from then count (the sample put back then); tests without a time are
    then left out too. A warning when known tests on the overview are off the sample. label: this sample's; tests
    another sitting made with another label are set aside (another sample's), those with this label or none count."""
    from PIL import Image
    with Image.open(picture_path) as im:
        img = im.convert("RGB")
    gray = _gray(img)
    scale = overview_scale(img, gray=gray)  # the stage holes' scale: with the head focused on the sample it differs
    #                                         with the sample's thickness (18:03, x1.17 on a foil), so said only
    found = find_sample(img, gray=gray)
    specks = find_specks(img, found["mask"], gray=gray)
    specks_mm = [px_to_mm(p, found["mask"].shape) for p in specks]
    all_known = known_indents(out_dir, at, hours, extra_rows)
    others, known = [], []
    for i in all_known:
        (others if label and i["label"] and i["label"] != label else known).append(i)
    same = [i for i in known if label and i["label"] == label]
    ignored = []
    if new_sample:                      # kept aside: checked against the plan below (17:17: the plan on the same
        ignored, known = known, []      # sample with new_sample put every spot on P12.3's own, to within 1 µm)
    before, kept = [], []
    for i in known:
        (before if since is not None and (i["time"] is None or i["time"] < since) else kept).append(i)
    known = kept
    on_view = [i for i in known if max(abs(i["d_mm"][0]), abs(i["d_mm"][1])) < 40]
    off = outside_sample(on_view, found["mask"])
    try:
        plan = plan_spots(found["mask"], specks_mm, on_view, vickers, rockwell, reach_mm, **opts)
    except RuntimeError as ex:          # the picture still drawn: what was found, and why no spot fits
        if folder:
            draw_plan(img, found, specks, on_view, {"vickers": [], "rockwell": None}, Path(folder) / "plan.png")
        c = px_to_mm(found["centre_px"], found["mask"].shape)
        raise RuntimeError(f"{ex} (the sample found: {found['area_mm2']:g} mm2, its middle X {c[0]:+g}, Y {c[1]:+g} "
                           f"mm from the cross, {found['how']}; {len(specks)} indents seen, {len(on_view)} known"
                           + ("; plan.png beside live.png shows them" if folder else "") + ")") from None
    o = plan["options"]
    ignored_view = [i for i in ignored if max(abs(i["d_mm"][0]), abs(i["d_mm"][1])) < 40]
    off_ignored = {id(i) for i in outside_sample(ignored_view, found["mask"])} if ignored_view else set()
    on_it = [i for i in ignored_view if id(i) not in off_ignored]

    def near(d, r_small, r_big):
        return [i for i in on_it if math.dist(d, i["d_mm"]) < (r_big if i["big"] else r_small)]
    hit = {id(i): i for d in plan["vickers"] for i in near(d, o["vickers_clear_mm"], o["big_clear_mm"])}
    hit.update({id(i): i for d in (plan["rockwell"] or []) for i in near(d, o["rockwell_clear_mm"],
                                                                            o["rockwell_clear_mm"])})
    pic = draw_plan(img, found, specks, on_view, plan, Path(folder) / "plan.png", ignored=on_it) if folder else None

    def spot(d):
        return {"move_mm": [d[0], d[1]], "at": {"x": round(at["x"] + d[0], 4), "y": round(at["y"] + d[1], 4)}}
    return {"from": {"x": at["x"], "y": at["y"]}, "overview_scale": scale,
            "sample": {kk: v for kk, v in found.items() if kk != "mask"},
            "indents_seen_mm": specks_mm, "indents_known": len(on_view),
            **({"indents_before_since": len(before)} if since is not None else {}),
            **({"warning": f"{len(off)} known test{'s' if len(off) > 1 else ''} on the overview "
                           f"{'are' if len(off) > 1 else 'is'} off this sample's outline: made on another sample, "
                           "or this sample was moved since. If it was moved, their real indents are elsewhere on it "
                           "(HV0.3 ones do not show): plan again with since (the time it was put back) or new_sample",
                "off_sample": [{"at": {"x": i["x"], "y": i["y"]}, "scale": i["scale"], "result": i["result"],
                                "time": time.strftime("%Y-%m-%d %H:%M", time.localtime(i["time"]))
                                if i["time"] else None} for i in off[:20]]} if off else {}),
            **({"indents_ignored": len(on_it)} if new_sample else {}),
            **({"indents_other_samples": len(others), "indents_this_label": len(same)} if label else {}),
            **({"warning": f"new_sample: {len(on_it)} of innot's tests of the last {hours:g} h "
                           + (f"(with this label or none; {len(others)} of other samples set aside) " if label else "")
                           + f"lie on this sample's outline, and the planned spots fall on {len(hit)} of them: if this "
                           "is not a fresh sample (another sample was not put under the cross), the sitting would test "
                           "those spots again. Plan without new_sample (with since if the sample was moved)"
                           + (f"; {sum(1 for i in hit.values() if i['label'] == label)} of them were made with this "
                              "very label" if label and any(i["label"] == label for i in hit.values()) else ""),
                "on_ignored": [{"at": {"x": i["x"], "y": i["y"]}, "scale": i["scale"], "result": i["result"],
                                "time": time.strftime("%Y-%m-%d %H:%M", time.localtime(i["time"]))
                                if i["time"] else None} for i in list(hit.values())[:20]]} if hit else {}),
            "vickers": [spot(v) for v in plan["vickers"]],
            "rockwell": [spot(r) for r in plan["rockwell"]] if plan["rockwell"] else None,
            "middle_mm": list(plan["middle_mm"]), "options": plan["options"], "plan_picture": pic}


def sitting(plan: dict, vickers: dict, rockwell: dict | None, label: str, stamp: str, turret_first: bool,
            turret_after: str | None = "10x") -> dict:
    """The run_studies request for the planned sitting, from where the planning left the stage: (the turret to 10x
    when a Rockwell indenter is in place: Autofocus stays greyed until then); the Vickers method (RESULTS saved to
    an archive if Impressions asks); the stage to the first Vickers spot; the Vickers series; the Rockwell method
    (the Vickers results saved); the stage to the Rockwell spot; the Rockwell test(s); the turret back to 10x. One
    go-ahead for all of it."""
    studies, order = {}, []
    tag = {"sample_label": label}

    def add(name, st):
        studies[name] = st
        order.append(name)
    if turret_first:
        add("turret_first", {"kind": "turret", "to": "10x"})
    add("vickers_method", {"kind": "method", "scale": vickers["scale"], "archive": "save",
                           "archive_name": f"{label} before {stamp}"[:60]})
    v0, vl = plan["vickers"][0]["move_mm"], plan["vickers"]
    add("to_vickers", {"kind": "goto", "dx_mm": v0[0], "dy_mm": v0[1]})
    vs = {"kind": "hardness_test_remote", "scale": vickers["scale"], "count": len(vl), **tag}
    if len(vl) > 1:
        vs["step_mm"] = {"x": round(vl[1]["move_mm"][0] - v0[0], 4), "y": round(vl[1]["move_mm"][1] - v0[1], 4)}
    add("vickers", vs)
    if plan.get("rockwell") and rockwell:
        r0, rl = plan["rockwell"][0]["move_mm"], plan["rockwell"]
        last = vl[-1]["move_mm"]
        add("rockwell_method", {"kind": "method", "scale": rockwell["scale"], "archive": "save",
                                "archive_name": f"{label} vickers {stamp}"[:60]})
        add("to_rockwell", {"kind": "goto", "dx_mm": round(r0[0] - last[0], 4), "dy_mm": round(r0[1] - last[1], 4)})
        rs = {"kind": "hardness_test_remote", "scale": rockwell["scale"], "count": len(rl), **tag}
        if len(rl) > 1:
            rs["step_mm"] = {"x": round(rl[1]["move_mm"][0] - r0[0], 4), "y": round(rl[1]["move_mm"][1] - r0[1], 4)}
        add("rockwell", rs)
        if turret_after:
            add("back_to_10x", {"kind": "turret", "to": turret_after})
    return {"studies": studies, "order": order}
