"""The `sample` kind's planning (sample.py) on a drawn overview: a mount, a square sample, two old Rockwell indents."""
import json
import math
import time
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
Image = pytest.importorskip("PIL.Image")

from innovatest_translator import profile, runner, sample as P, studies as S   # noqa: E402

K = P.MM_PER_PX
W, H = 780, 624
SPECKS_PX = [(380, 300), (350, 330)]          # two old Rockwell indents near the middle


def overview(path, glare=False, notch=False):
    """Like the tester's 11:43 overview: stage ~30, a 31 mm mount ~40, a 16 mm square sample ~75 a little left of and
    above the cross, two bright indents. glare: a bright patch on the mount below the sample (16:36); notch: a darker
    part of the sample at its left edge."""
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.full((H, W), 30, np.uint8)
    a[(xx - 390) ** 2 + (yy - 312) ** 2 < 157 ** 2] = 40
    a[(abs(xx - 370) < 80) & (abs(yy - 300) < 80)] = 75
    if glare:
        a[((xx - 380) / 45) ** 2 + ((yy - 430) / 20) ** 2 < 1] = 180
    if notch:
        a[(abs(xx - 300) < 12) & (abs(yy - 280) < 25)] = 45
    for x, y in SPECKS_PX:
        a[(xx - x) ** 2 + (yy - y) ** 2 < 4 ** 2] = 200
    Image.fromarray(np.stack([a] * 3, axis=-1)).save(path)
    return path


def test_the_sample_and_its_indents_found(tmp_path):
    img = Image.open(overview(tmp_path / "live.png")).convert("RGB")
    f = P.find_sample(img)
    assert 159 * 159 * 0.95 < f["mask"].sum() < 161 * 161 * 1.05
    assert abs(f["centre_px"][0] - 370) < 2 and abs(f["centre_px"][1] - 300) < 2
    sp = P.find_specks(img, f["mask"])
    assert sorted((round(x), round(y)) for x, y in sp) == sorted(SPECKS_PX)
    assert P.px_to_mm((390, 312), (H, W)) == (0.0, 0.0)
    assert P.px_to_mm((400, 302), (H, W)) == (round(10 * K, 4), round(10 * K, 4))   # right +X, up +Y


def test_no_sample_is_said(tmp_path):
    Image.fromarray(np.full((H, W, 3), 30, np.uint8)).save(tmp_path / "flat.png")
    with pytest.raises(RuntimeError, match="no sample found"):
        P.find_sample(Image.open(tmp_path / "flat.png"))


def test_the_plan_keeps_clear(tmp_path):
    pic = overview(tmp_path / "live.png")
    at = {"x": 65.0, "y": 64.0}
    known = [{"X": "65.10", "Y": "64.20", "Result": "160", "Scale": "HV 0.3"},      # an HV0.3 test of today
             {"X": "63.50", "Y": "65.00", "Result": "87", "Scale": "HR15T"}]
    out = P.plan_from_overview(pic, at, None, tmp_path, extra_rows=known)
    assert (tmp_path / "plan.png").is_file() and out["indents_known"] == 2
    v = [tuple(s["move_mm"]) for s in out["vickers"]]
    r = [tuple(s["move_mm"]) for s in out["rockwell"]]
    assert len(v) == 3 and len(r) == 1
    assert all(math.isclose(b[0] - a[0], 0.25, abs_tol=1e-3) and a[1] == b[1] for a, b in zip(v, v[1:]))
    seen = [P.px_to_mm(p, (H, W)) for p in SPECKS_PX]
    big = seen + [(-1.5, 1.0)]
    small = [(0.1, 0.2)]
    sample_px = (290, 450, 220, 380)               # x0, x1, y0, y1 of the drawn square

    def inside(d, margin):
        px, py = P.mm_to_px(d, (H, W))
        return sample_px[0] + margin / K <= px <= sample_px[1] - margin / K and \
            sample_px[2] + margin / K <= py <= sample_px[3] - margin / K
    for d in v:
        assert inside(d, 0.9)
        assert all(math.dist(d, b) >= 1.0 for b in big) and all(math.dist(d, s) >= 0.3 for s in small)
    for d in r:
        assert inside(d, 1.4)
        assert all(math.dist(d, b) >= 2.0 for b in big + small + v)
    assert out["vickers"][0]["at"] == {"x": round(65.0 + v[0][0], 4), "y": round(64.0 + v[0][1], 4)}


def test_no_room_is_said(tmp_path):
    pic = overview(tmp_path / "live.png")
    with pytest.raises(RuntimeError, match="no room"):
        P.plan_from_overview(pic, {"x": 0, "y": 0}, None, None, margin_mm=5.0, rockwell_margin_mm=5.0,
                             vickers=(5, (2.0, 0.0)))


def test_only_the_tests_own_rows_are_taken():
    """18:35: a result quotes the newest export files' last rows too; only each test's own export_row counts."""
    res = {"tests": [{"export_row": {"row": {"X": "1", "Y": "2", "Result": "3"}},
                      "after": {"export": {"newest": [{"last_rows": [{"X": "-12.5", "Y": "8.3", "Result": "9"}]}]},
                                "live_csv": {"last": {"X": "1", "Y": "2", "Result": "3"}}}},
                     {"other": {"newest": [{"last_rows": [{"X": "-11.8", "Y": "7.3", "Result": "9"}]}]}}],
           "export_row": {"row": {"X": "4", "Y": "5", "Result": "6"}}}
    assert sorted(r["X"] for r in P._rows_in(res)) == ["1", "4"]


def test_known_indents_from_records_and_the_export(tmp_path):
    run = tmp_path / "run_20261222_152425_308_b9e9" / "series"
    run.mkdir(parents=True)
    row = {"X": "65.7236", "Y": "64.8035", "Result": "140.8", "Scale": "HV 0.3"}
    (run / "result.json").write_text(json.dumps({"tests": [{"export_row": {"row": row}}]}), encoding="utf-8")
    got = P.known_indents(tmp_path, {"x": 65.0, "y": 65.0}, 24,
                          [dict(row), {"X": "64.2240", "Y": "64.8033", "Result": "87.3", "Scale": "HR15T"},
                           {"X": "62.0476", "Y": "56.5637", "Result": "105.0", "Scale": "HV 25"}])
    assert [(g["scale"], g["big"]) for g in got] == [("HV0.3", False), ("HR15T", True), ("HV25", True)]
    assert got[0]["d_mm"] == [0.7236, -0.1965]
    old = time.time() - 48 * 3600
    import os
    os.utime(run / "result.json", (old, old))
    assert P.known_indents(tmp_path, {"x": 0, "y": 0}, 24) == []


def test_the_sitting_is_a_valid_request(tmp_path):
    plan = {"vickers": [{"move_mm": [-1.9, 0.8]}, {"move_mm": [-1.65, 0.8]}, {"move_mm": [-1.4, 0.8]}],
            "rockwell": [{"move_mm": [-1.4, 2.8]}]}
    sit = P.sitting(plan, {"scale": "HV0.3"}, {"scale": "HR15T"}, "sample 12", "2026-12-22 1600", True)
    assert sit["order"] == ["turret_first", "vickers_method", "to_vickers", "vickers", "rockwell_method",
                            "to_rockwell", "rockwell", "back_to_10x"]
    st = sit["studies"]
    assert st["to_vickers"] == {"kind": "goto", "dx_mm": -1.9, "dy_mm": 0.8}
    assert st["vickers"]["step_mm"] == {"x": 0.25, "y": 0.0} and st["vickers"]["count"] == 3
    assert st["to_rockwell"] == {"kind": "goto", "dx_mm": 0.0, "dy_mm": 2.0}
    assert st["rockwell_method"]["archive_name"] == "sample 12 vickers 2026-12-22 1600"
    v = S.validate(st, profile.load(), sit["order"])
    assert v["ok"], v
    plain = P.sitting(plan, {"scale": "HV0.3"}, None, "s", "x", False)
    assert plain["order"] == ["vickers_method", "to_vickers", "vickers"]


def test_the_sample_study_checked():
    prof = profile.load()
    ok = S.validate({"p": {"kind": "sample", "vickers": {"scale": "HV0.3", "count": 3},
                           "rockwell": {"scale": "HR15T"}, "label": "sample 12"}}, prof)
    assert ok["ok"], ok
    bad = S.validate({"p": {"kind": "sample", "vickers": {"scale": "HR15T", "count": 9}, "rockwell": {"scale": "HV1"},
                            "label": "x/y", "margin_mm": 9, "turret_after": "5x", "colour": 1}}, prof)
    e = " ".join(bad["studies"]["p"]["errors"])
    for part in ("vickers: scale", "rockwell: scale", "label", "margin_mm", "turret_after", "unknown keys colour"):
        assert part in e, part
    assert "sample" in S.GO_AHEAD_KINDS
    assert "overview camera" in S.question_text(["p"], {"p": {"kind": "sample"}})


def test_the_runner_plans_from_the_overview(tmp_path, monkeypatch):
    monkeypatch.setattr(runner.config, "out_dir", lambda: tmp_path)

    class Fake:
        def overview(self, folder, pictures=True):
            Path(folder).mkdir(parents=True, exist_ok=True)
            overview(Path(folder) / "live.png")
            return {"start": {"x": 65.0, "y": 64.0}, "returned": {"x": 65.0001, "y": 64.0}}

        def turret_now(self):
            return {"position": None, "why": "not known here"}

        def focus(self, stopped):
            return {"by": "click", "seconds": 17.0}

        def live_rows(self):
            return {"rows": [{"X": "63.5", "Y": "65.0", "Result": "87.3", "Scale": "HR15T", "Method": "Rockwell",
                              "IndenterSize": "1/16\" Ball", "Year": "2026", "Month": "12", "Day": "22",
                              "Hour": "15", "Minute": "31", "Seconds": "0"}]}
    req = tmp_path / "run_x"
    res = runner._sample(Fake(), {"kind": "sample", "vickers": {"scale": "HV0.3"}, "rockwell": {"scale": "HR15T"},
                                  "focus": False, "_pictures_dir": str(req / "pictures" / "plan")}, lambda: False)
    assert res["plan"]["plan_picture"] == "pictures/plan/plan.png"
    assert res["tool_in_place"]["name"] == "HR1/16" and res["sitting"]["order"][0] == "turret_first"
    assert res["plan"]["indents_known"] == 1 and res["export_rows"] == 1
    assert S.validate(res["sitting"]["studies"], profile.load(), res["sitting"]["order"])["ok"]


def test_the_turret_told_from_innots_last_turn(tmp_path):
    from innovatest_translator import impressions as I
    m = tmp_path / "turret.json"
    rock = {"Method": "Rockwell", "IndenterSize": "1/16\" Ball", "Year": "2026", "Month": "12", "Day": "22",
            "Hour": "15", "Minute": "31", "Seconds": "0"}
    greyed, enabled = (lambda: {"enabled": False}), (lambda: {"enabled": True})
    assert I.turret_now(rock, greyed, m)["name"] == "HR1/16"
    t = I.turret_now(rock, enabled, m)               # P11.1 after: the row still says HR1/16, Autofocus enabled
    assert t["position"] is None and "Autofocus is enabled" in t["why"]
    I.remember_turret(9, m)
    t = I.turret_now(rock, enabled, m)
    assert t["name"] == "10x" and t["how"].startswith("turned into place by innot")
    later = dict(rock, Year="2030")                  # a test since innot's turn: the row again
    assert I.turret_now(later, greyed, m)["name"] == "HR1/16"
    with pytest.raises(RuntimeError, match="give now"):
        I.set_turret(0, "10x", row=rock, af=enabled, click=lambda dx, dy: pytest.fail("clicked"))


def test_since_and_the_moved_sample_warning(tmp_path):
    pic = overview(tmp_path / "live.png")
    at = {"x": 65.0, "y": 64.0}

    def row(x, y, hour, scale="HR15T"):
        return {"X": str(x), "Y": str(y), "Result": "87", "Scale": scale, "Year": "2026", "Month": "12",
                "Day": "22", "Hour": str(hour), "Minute": "0", "Seconds": "0"}
    rows = [row(65.5, 56.0, 11), row(65.1, 64.2, 15, "HV 0.3")]     # 8 mm below the cross: off the drawn sample
    out = P.plan_from_overview(pic, at, None, None, extra_rows=rows)
    assert out["indents_known"] == 2 and "off this sample's outline" in out["warning"]
    assert out["off_sample"] == [{"at": {"x": 65.5, "y": 56.0}, "scale": "HR15T", "result": "87",
                                  "time": "2026-12-22 11:00"}]
    since = P.parse_since("2026-12-22 14:00")
    out = P.plan_from_overview(pic, at, None, None, extra_rows=rows, since=since)
    assert out["indents_known"] == 1 and out["indents_before_since"] == 1 and "warning" not in out
    today = P.parse_since("14:00", now=since + 3600)
    assert today == since
    with pytest.raises(ValueError):
        P.parse_since("2 pm")
    prof = profile.load()
    v = S.validate({"p": {"kind": "sample", "vickers": {"scale": "HV0.3"}, "since": "14:00"}}, prof)
    assert v["ok"], v
    e = " ".join(S.validate({"p": {"kind": "sample", "vickers": {"scale": "HV0.3"}, "since": "2 pm",
                                   "new_sample": True}}, prof)["studies"]["p"]["errors"])
    assert "since: \"YYYY-MM-DD HH:MM\"" in e and "not both" in e


def test_a_glare_and_a_darker_patch(tmp_path):
    img = Image.open(overview(tmp_path / "live.png", glare=True, notch=True)).convert("RGB")
    f = P.find_sample(img)                                  # 16:36: Otsu's threshold went above the sample
    assert f["how"] == "the region under the cross" and f["convex_hull"]
    assert abs(f["centre_px"][0] - 370) < 3 and abs(f["centre_px"][1] - 300) < 3
    assert 159 * 159 * 0.95 < f["mask"].sum() < 161 * 161 * 1.05
    assert f["mask"][280, 300]                              # the darker patch counted as the sample


def test_no_room_still_draws_what_was_found(tmp_path):
    pic = overview(tmp_path / "live.png")
    with pytest.raises(RuntimeError, match=r"no room.*the sample found: .* mm2.*plan.png"):
        P.plan_from_overview(pic, {"x": 0, "y": 0}, None, tmp_path, margin_mm=5.0, rockwell_margin_mm=5.0,
                             vickers=(5, (2.0, 0.0)))
    assert (tmp_path / "plan.png").is_file()


def test_new_sample_on_a_used_one_is_warned(tmp_path):
    """17:17: new_sample on the sample of P12.3 put the Vickers line and the Rockwell spot on P12.3's own."""
    pic = overview(tmp_path / "live.png")
    at = {"x": 65.0, "y": 64.0}
    first = P.plan_from_overview(pic, at, None, None, new_sample=True)
    rows = [{"X": str(v["at"]["x"]), "Y": str(v["at"]["y"]), "Result": "160", "Scale": "HV 0.3"}
            for v in first["vickers"]] + [{"X": str(first["rockwell"][0]["at"]["x"]),
                                           "Y": str(first["rockwell"][0]["at"]["y"]), "Result": "87", "Scale": "HR15T"}]
    again = P.plan_from_overview(pic, at, None, tmp_path, new_sample=True, extra_rows=rows)
    assert again["vickers"] == first["vickers"] and again["indents_ignored"] == 4
    assert "new_sample: 4 of innot's tests" in again["warning"] and len(again["on_ignored"]) == 4
    used = P.plan_from_overview(pic, at, None, None, extra_rows=rows)        # without it: clear of them
    assert "warning" not in used and used["vickers"] != first["vickers"]


def test_labels_set_other_samples_aside(tmp_path):
    """17:38: on a new sample the new_sample warning fired on 22 recorded positions of the old one."""
    pic = overview(tmp_path / "live.png")
    at = {"x": 65.0, "y": 64.0}
    first = P.plan_from_overview(pic, at, None, None, new_sample=True)
    spots = [v["at"] for v in first["vickers"]] + [first["rockwell"][0]["at"]]

    def record(label, scale, where, n):
        d = tmp_path / f"run_2026122{n}" / "t"
        d.mkdir(parents=True)
        res = {"complete": True, "tests": [{"export_row": {"row": {"X": str(w["x"]), "Y": str(w["y"]), "Result": "1",
                                                                  "Scale": scale}}} for w in where]}
        if label:
            res["sample_label"] = label
        (d / "result.json").write_text(json.dumps(res), encoding="utf-8")
    record("old one", "HV 0.3", spots[:3], 1)
    record("old one", "HR15T", spots[3:], 2)
    new = P.plan_from_overview(pic, at, tmp_path, None, new_sample=True, label="new one")
    assert "warning" not in new and new["indents_other_samples"] == 4 and new["vickers"] == first["vickers"]
    old = P.plan_from_overview(pic, at, tmp_path, None, label="old one")       # the old sample again: kept clear
    assert old["indents_this_label"] == 4 and old["vickers"] != first["vickers"]
    again = P.plan_from_overview(pic, at, tmp_path, None, new_sample=True, label="old one")
    assert "made with this very label" in again["warning"]
    record(None, "HV 0.3", [{"x": spots[0]["x"] + 0.05, "y": spots[0]["y"]}], 3)   # by hand: no label, counts
    hand = P.plan_from_overview(pic, at, tmp_path, None, new_sample=True, label="new one")
    assert "warning" in hand and "4 of other samples set aside" in hand["warning"]
    sit = P.sitting({"vickers": first["vickers"], "rockwell": first["rockwell"]}, {"scale": "HV0.3"},
                    {"scale": "HR15T"}, "new one", "x", False)
    assert sit["studies"]["vickers"]["sample_label"] == "new one" == sit["studies"]["rockwell"]["sample_label"]
    assert S.validate(sit["studies"], profile.load(), sit["order"])["ok"]
    bad = S.validate({"t": {"kind": "hardness_test_remote", "scale": "HV0.3", "sample_label": "a/b"}}, profile.load())
    assert "sample_label" in " ".join(bad["studies"]["t"]["errors"])


def test_the_holes_scale_is_reported_not_acted_on(tmp_path):
    """18:03: the stage holes x1.17 after focusing on a foil (the camera on the head, 12 mm lower), the surface at
    its calibrated scale: told, not refused (2026.12.22.34 refused it)."""
    def with_holes(path, k, dx=0, dy=0):
        overview(path)
        a = np.asarray(Image.open(path).convert("L")).copy()
        yy, xx = np.mgrid[0:H, 0:W]
        for x, y in P.REF_HOLES_PX:
            hx, hy = 390 + (x - 390) * k + dx, 312 + (y - 312) * k + dy
            a[(xx - hx) ** 2 + (yy - hy) ** 2 < (12 * k) ** 2] = 5
        Image.fromarray(np.stack([a] * 3, axis=-1)).save(path)
        return path
    ok = P.plan_from_overview(with_holes(tmp_path / "a.png", 1.0, 20, -15), {"x": 0, "y": 0}, None, None)
    assert ok["overview_scale"]["scale"] == 1.0 and ok["overview_scale"]["holes"] >= 10
    big = P.plan_from_overview(with_holes(tmp_path / "b.png", 1.17, -30, 10), {"x": 0, "y": 0}, None, None)
    assert big["overview_scale"]["scale"] == 1.17
    plain = P.plan_from_overview(overview(tmp_path / "c.png"), {"x": 0, "y": 0}, None, None)
    assert plain["overview_scale"]["scale"] is None and "not checked" in plain["overview_scale"]["why"]


def test_the_sample_focuses_first(tmp_path, monkeypatch):
    monkeypatch.setattr(runner.config, "out_dir", lambda: tmp_path)
    calls = []

    class Fake:
        def __init__(self, tool, af):
            self.tool, self.af = tool, af

        def turret_now(self):
            return {"position": self.tool, "autofocus_enabled": self.af}

        def set_turret(self, to, now=None):
            calls.append(("turret", to, now))
            self.tool, self.af = 9, True
            return {"changed": True, "from": now, "to": to}

        def focus(self, stopped):
            calls.append(("focus",))
            return {"by": "click", "seconds": 17.0, "timeline": []}

        def overview(self, folder, pictures=True):
            calls.append(("overview",))
            Path(folder).mkdir(parents=True, exist_ok=True)
            overview(Path(folder) / "live.png")
            return {"start": {"x": 65.0, "y": 64.0}, "returned": {"x": 65.0, "y": 64.0}}

        def live_rows(self):
            return {"rows": []}
    st = {"kind": "sample", "vickers": {"scale": "HV0.3"}, "rockwell": {"scale": "HR15T"},
          "_pictures_dir": str(tmp_path / "run_x" / "pictures" / "plan")}
    res = runner._sample(Fake(4, False), st, lambda: False)
    assert calls == [("turret", "10x", "HR1/16"), ("focus",), ("overview",)]
    assert res["focus"]["seconds"] == 17.0 and res["sitting"]["order"][0] == "vickers_method"
    calls.clear()
    runner._sample(Fake(9, True), {**st, "focus": False}, lambda: False)
    assert calls == [("overview",)]
    q = S.question_text(["p"], {"p": {"kind": "sample"}})
    assert "Autofocus on the sample under the cross" in q and "overview camera" in q


def test_find_specks_catches_small_indents_and_outside_fills_holes():
    # Two small 3x3 bright specks (9 px each) would risk being skipped under a 25-pixel stride
    a = np.full((200, 200), 75, np.uint8)
    mask = np.zeros((200, 200), bool)
    mask[20:180, 20:180] = True
    a[60:63, 60:63] = 200
    a[60:63, 95:98] = 200
    sp = P.find_specks(Image.fromarray(np.stack([a] * 3, axis=-1)), mask)
    assert len(sp) == 2
    assert sorted((round(x), round(y)) for x, y in sp) == [(61, 61), (96, 61)]

    # _outside fills interior holes while keeping even narrow edge pockets outside
    s = np.zeros((60, 60), bool)
    s[10:50, 10:50] = True
    s[25:35, 25:35] = False                                 # interior hole
    s[0:15, 29:32] = False                                  # narrow 3 px edge notch (open to top)
    out = P._outside(s)
    assert not out[30, 30] and out[5, 30] and out[12, 30]
    filled = s | ~out
    assert filled[30, 30] and not filled[12, 30]


def test_sample_skips_overview_bmp_and_redundant_turret_now(tmp_path, monkeypatch):
    monkeypatch.setattr(runner.config, "out_dir", lambda: tmp_path)
    turret_calls, bmp_flags = [0], []

    class Fake:
        def turret_now(self):
            turret_calls[0] += 1
            return {"position": 4, "autofocus_enabled": False}

        def set_turret(self, to, now=None):
            return {"changed": True, "from": now, "to": to}

        def focus(self, stopped):
            return {"by": "click", "seconds": 1.0}

        def overview(self, folder, pictures=True, overview_bmp=True):
            bmp_flags.append(overview_bmp)
            Path(folder).mkdir(parents=True, exist_ok=True)
            overview(Path(folder) / "live.png")
            return {"start": {"x": 65.0, "y": 64.0}, "returned": {"x": 65.0, "y": 64.0}}

        def live_rows(self):
            return {"rows": []}

    st = {"kind": "sample", "vickers": {"scale": "HV0.3"}, "rockwell": {"scale": "HR15T"},
          "_pictures_dir": str(tmp_path / "run_x" / "pictures" / "plan")}
    runner._sample(Fake(), st, lambda: False)
    assert turret_calls[0] == 1 and bmp_flags == [False]


def test_flexible_multi_group_sample_plan_and_sitting(tmp_path, monkeypatch):
    """3 Vickers + 3 Rockwell + 2 Knoop + 1 Brinell planned and turned into a valid sitting in one request."""
    monkeypatch.setattr(runner.config, "out_dir", lambda: tmp_path)
    prof = profile.load()
    study = {
        "kind": "sample",
        "tests": [
            {"scale": "HV0.3", "count": 3},
            {"scale": "HR15T", "count": 3},
            {"scale": "HK0.2", "count": 2},
            {"scale": "HBW2.5/62.5", "count": 1},
        ],
        "label": "multi alloy 1",
        "focus": False,
        "_pictures_dir": str(tmp_path / "run_m" / "pictures" / "plan"),
    }
    v = S.validate({"p": {k: val for k, val in study.items() if not k.startswith("_")}}, prof)
    assert v["ok"], v

    class Fake:
        def turret_now(self):
            return {"position": 9, "autofocus_enabled": True}

        def overview(self, folder, pictures=True, overview_bmp=True):
            Path(folder).mkdir(parents=True, exist_ok=True)
            overview(Path(folder) / "live.png")
            return {"start": {"x": 65.0, "y": 64.0}, "returned": {"x": 65.0, "y": 64.0}}

        def live_rows(self):
            return {"rows": []}

    res = runner._sample(Fake(), study, lambda: False)
    planned = res["plan"]["tests"]
    assert [t["name"] for t in planned] == ["hv0_3", "hr15t", "hk0_2", "hbw2_5_62_5"]
    assert [t["color"] for t in planned] == ["cyan", "magenta", "lime", "blue"]
    assert [len(t["spots"]) for t in planned] == [3, 3, 2, 1]
    assert (tmp_path / "run_m" / "pictures" / "plan" / "plan.png").is_file()

    # Verify pairwise clearances between groups (HV0.3<->HR15T >= 2.0, HR15T<->HK0.2 >= 2.0, HBW<->all >= 3.0)
    by_n = {t["name"]: [tuple(s["move_mm"]) for s in t["spots"]] for t in planned}
    for a in by_n["hv0_3"]:
        assert all(math.dist(a, b) >= 2.0 - 1e-6 for b in by_n["hr15t"])
        assert all(math.dist(a, b) >= 0.3 - 1e-6 for b in by_n["hk0_2"])
        assert all(math.dist(a, b) >= 3.0 - 1e-6 for b in by_n["hbw2_5_62_5"])
    for a in by_n["hr15t"]:
        assert all(math.dist(a, b) >= 2.0 - 1e-6 for b in by_n["hk0_2"])
        assert all(math.dist(a, b) >= 3.0 - 1e-6 for b in by_n["hbw2_5_62_5"])

    # Sitting inserts turret_before_hk0_2 after Rockwell, has unique archive names, and validates cleanly
    sit = res["sitting"]
    order, studies = sit["order"], sit["studies"]
    assert "turret_before_hk0_2" in order
    assert order.index("hr15t") < order.index("turret_before_hk0_2") < order.index("hk0_2")
    assert studies["turret_before_hk0_2"] == {"kind": "turret", "to": "10x"}
    assert "back_to_10x" not in order                                # Brinell ends on objective, not Rockwell indenter
    archives = [s["archive_name"] for s in studies.values() if s["kind"] == "method"]
    assert len(archives) == len(set(archives)) == 4 and all(len(a) <= 60 for a in archives)
    sv = S.validate(studies, prof, order)
    assert sv["ok"], sv


def test_rockwell_only_same_scale_custom_names_and_new_sample_warning(tmp_path):
    pic = overview(tmp_path / "live.png")
    at = {"x": 65.0, "y": 64.0}
    prof = profile.load()

    # Rockwell-only via tests (and ends with back_to_10x)
    g_hr = P.normalize_groups({"tests": [{"scale": "HR15T", "count": 3}]})
    p_hr = P.plan_from_overview(pic, at, None, None, groups=g_hr, new_sample=True)
    assert len(p_hr["tests"]) == 1 and len(p_hr["tests"][0]["spots"]) == 3
    sit_hr = P.sitting(p_hr, label="s1", stamp="2026-12-24 1300", turret_first=False, groups=g_hr)
    assert sit_hr["order"][-1] == "back_to_10x"
    assert S.validate(sit_hr["studies"], prof, sit_hr["order"])["ok"]

    # Two groups of the same scale where auto-name must avoid colliding with explicit "hv0_3"
    st_same = {"tests": [{"scale": "HV0.3", "count": 2}, {"scale": "HV0.3", "count": 2, "name": "hv0_3"}]}
    g_same = P.normalize_groups(st_same)
    assert [g["name"] for g in g_same] == ["hv0_3_2", "hv0_3"]
    p_same = P.plan_from_overview(pic, at, None, None, groups=g_same, new_sample=True)
    sit_same = P.sitting(p_same, label="s2", stamp="2026-12-24 1300", groups=g_same)
    methods = [n for n in sit_same["order"] if sit_same["studies"][n]["kind"] == "method"]
    assert len(methods) == 1                                         # same scale: no redundant second method switch
    assert S.validate(sit_same["studies"], prof, sit_same["order"])["ok"]

    # Legacy rockwell-only shorthand is now accepted too
    assert S.validate({"p": {"kind": "sample", "rockwell": {"scale": "HR15T", "count": 3}}}, prof)["ok"]

    # new_sample warning fires when a Brinell group falls on a recorded indent
    g_hb = P.normalize_groups({"tests": [{"scale": "HBW2.5/62.5", "count": 1}]})
    first_hb = P.plan_from_overview(pic, at, None, None, groups=g_hb, new_sample=True)
    spot = first_hb["tests"][0]["spots"][0]["at"]
    again_hb = P.plan_from_overview(
        pic, at, None, None, groups=g_hb, new_sample=True,
        extra_rows=[{"X": str(spot["x"]), "Y": str(spot["y"]), "Result": "100", "Scale": "HV 0.3"}],
    )
    assert "new_sample:" in again_hb["warning"] and len(again_hb["on_ignored"]) == 1


def test_rockwell_series_autofocus_and_flexible_sample_validation():
    # _hardness_test_remote: Rockwell count=3 focuses only on test 1; Vickers count=3 focuses on all 3
    af_seen = []

    class Inst:
        def hardness_test(self, folder, scale, timeout_s, stopped, pictures=True, press=None, say=None,
                          diagonal_tolerance_pct=None, series_from=None, autofocus=True, autofocus_press="click"):
            af_seen.append((scale, autofocus))
            return {"result": ["1", "85.0", scale], "export_row": {"row": {"X": "60", "Y": "60"}},
                    "series": {"n": len(af_seen)}}

        def goto(self, *a, **k):
            return {"route": ["overview"], "moved_mm": {"x": 2.0, "y": 0.0}, "off_target_mm": {"x": 0.0, "y": 0.0}}

    runner._hardness_test_remote(Inst(), {"kind": "hardness_test_remote", "scale": "HR15T", "count": 3}, lambda: False)
    assert af_seen == [("HR15T", True), ("HR15T", False), ("HR15T", False)]
    af_seen.clear()
    runner._hardness_test_remote(Inst(), {"kind": "hardness_test_remote", "scale": "HV0.3", "count": 3}, lambda: False)
    assert af_seen == [("HV0.3", True), ("HV0.3", True), ("HV0.3", True)]

    # Validation catches conflicts, invalid scales, oversized Brinell series, duplicate/colliding names
    prof = profile.load()
    cases = [
        ({"kind": "sample", "tests": [{"scale": "HV0.3"}], "vickers": {"scale": "HV0.3"}}, "not both"),
        ({"kind": "sample"}, "give tests"),
        ({"kind": "sample", "tests": []}, "1 to 8"),
        ({"kind": "sample", "tests": [{"scale": "HVT10"}]}, "supported scale"),
        ({"kind": "sample", "tests": [{"scale": "HBT10"}]}, "innot sets Rockwell"),
        ({"kind": "sample", "tests": [{"scale": "HBW2.5/62.5", "count": 4}]}, "beyond 10"),
        ({"kind": "sample", "tests": [{"scale": "HV0.3", "name": "a"}, {"scale": "HR15T", "name": "a"}]}, "duplicate"),
        ({"kind": "sample", "tests": [{"scale": "HV0.3", "name": "foo"}, {"scale": "HR15T", "name": "to_foo"}]}, "collides"),
        ({"kind": "sample", "tests": [{"scale": "HV0.3", "margin_mm": 9, "clear_mm": 0, "autofocus": 1}]}, "margin_mm"),
    ]
    for st, want in cases:
        v = S.validate({"p": st}, prof)
        assert not v["ok"] and want in " ".join(v["studies"]["p"]["errors"]), (st, v)

    # _after_turret skips pre-flight greyed-Autofocus refusal on Bridged.check_ready()
    from innovatest_translator import instrument
    b = instrument.Bridged.__new__(instrument.Bridged)

    class _L:
        def call(self, verb, args=None, timeout_s=30):
            if verb == "overview_state":
                return {"on": False, "busy": False}
            if verb == "test_state":
                return {"results": {"rows": [], "current": "87.0 HR15T", "scale": "HR15T"},
                        "start": {"found": True, "enabled": True}, "testing": False}
            if verb == "start_clear":
                return {"found": True, "enabled": True, "covered_by": None}
            if verb == "autofocus_clear":
                return {"found": True, "enabled": False, "covered_by": None}
            raise AssertionError(verb)

    b.link = _L()
    with pytest.raises(RuntimeError, match="greyed out"):
        b.check_ready({"kind": "hardness_test_remote", "scale": "HR15T"})
    assert b.check_ready({"kind": "hardness_test_remote", "scale": "HR15T", "_after_turret": True}) is not None
