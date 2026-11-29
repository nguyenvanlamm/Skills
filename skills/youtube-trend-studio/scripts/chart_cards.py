#!/usr/bin/env python3
"""Chart and map stills (1920x1080) for long videos, from a JSON spec. No per-video code.

    chart_cards.py videos/<slug>            reads videos/<slug>/charts.json, writes assets/charts/<id>.png
    chart_cards.py videos/<slug> --only id

charts.json is {"<id>": {"kind": ..., "title": ..., "sub": ..., "source": ..., ...}}.
Every card must carry "source": the channel promises a source for every number.
Use a card as a scene's "image" in the storyboard.

Kinds (fields in references/chart-cards.md):
    bars     horizontal bars, optionally a low-high range per row
    line     one or more series over time
    stat     one big number with a caption
    compare  two big numbers side by side
    map      a region with markers and dashed routes
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dtg_common as C  # noqa: E402
from dtg_common import BG, MUTED, PANEL, RED, WHITE, YELLOW  # noqa: E402

W, H, SS = 1920, 1080, 2
LAND, EDGE = (34, 44, 70), (70, 86, 124)
SERIES = [YELLOW, RED, C.GREEN, C.ORANGE, C.BLUE]


class Canvas:
    def __init__(self, project: C.Project):
        self.p = project
        self.img = Image.new("RGB", (W * SS, H * SS), BG)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def F(self, weight: str, size: int):
        return self.p.font(weight, size * SS)

    def text(self, xy, t, f, fill=WHITE, anchor="la", stroke=0):
        self.d.text((xy[0] * SS, xy[1] * SS), t, font=f, fill=fill, anchor=anchor,
                    stroke_width=stroke * SS, stroke_fill=BG)

    def width(self, t, f) -> float:
        return self.d.textlength(t, font=f) / SS

    def rect(self, x0, y0, x1, y1, fill, r=0):
        if x1 > x0:
            self.d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], radius=r * SS, fill=fill)

    def line(self, pts, fill, width):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=fill, width=width * SS, joint="curve")

    def frame(self, spec: dict):
        size = 62
        while self.width(spec["title"], self.F("ExtraBold", size)) > W - 240 and size > 36:
            size -= 2
        self.text((120, 110), spec["title"], self.F("ExtraBold", size))
        if spec.get("sub"):
            self.text((120, 200), spec["sub"], self.F("Medium", 34), MUTED)
        self.text((120, H - 70), "Nguồn: " + spec["source"], self.F("Medium", 24), MUTED)

    def save(self, path: Path):
        self.img.resize((W, H), Image.LANCZOS).save(path)


def num(v, digits=None) -> str:
    if digits is None:
        digits = 0 if abs(v) >= 100 or float(v).is_integer() else 1
    return C.vn_num(v, digits)


def card_bars(c: Canvas, s: dict):
    rows = s["rows"]
    vmax = s.get("max") or max(r.get("hi", r["value"]) for r in rows) * 1.0
    unit = s.get("unit", "")
    label_w = max(c.width(r["label"], c.F("Bold", 36)) for r in rows)
    x0, x1 = 120 + label_w + 40, 1560
    gap = min(150, 640 // len(rows))
    bar_h = min(70, gap - 30)
    y0 = 300 + (640 - gap * len(rows)) // 2
    for i, r in enumerate(rows):
        y = y0 + i * gap
        col = C.color(r.get("color"), SERIES[i % len(SERIES)])
        lo, hi = r["value"], r.get("hi", r["value"])
        c.text((120, y + bar_h / 2), r["label"], c.F("Bold", 36), anchor="lm")
        c.rect(x0, y, x1, y + bar_h, PANEL, 14)
        c.rect(x0, y, x0 + (x1 - x0) * lo / vmax, y + bar_h, col, 14)
        if hi > lo:
            c.rect(x0 + (x1 - x0) * lo / vmax, y, x0 + (x1 - x0) * hi / vmax, y + bar_h, col + (110,), 14)
        val = r.get("text") or (f"{num(lo)}–{num(hi)}" if hi > lo else num(lo)) + (f" {unit}" if unit else "")
        c.text((x0 + (x1 - x0) * hi / vmax + 24, y + bar_h / 2), val, c.F("ExtraBold", 38), anchor="lm")


def card_line(c: Canvas, s: dict):
    xs = s["x"]
    series = s["series"]
    vals = [v for se in series for v in se["values"] if v is not None]
    lo = s.get("min", 0 if min(vals) >= 0 else min(vals))
    hi = s.get("max", max(vals) * 1.1)
    x0, x1, y0, y1 = 220, 1640, 300, 900
    for k in range(5):
        v = lo + (hi - lo) * k / 4
        y = y1 - (y1 - y0) * k / 4
        c.line([(x0, y), (x1, y)], PANEL, 2)
        c.text((x0 - 20, y), num(v), c.F("Medium", 26), MUTED, anchor="rm")
    step = max(1, math.ceil(len(xs) / 10))
    for i, x in enumerate(xs):
        if i % step == 0 or i == len(xs) - 1:
            c.text((x0 + (x1 - x0) * i / max(len(xs) - 1, 1), y1 + 22), str(x), c.F("Medium", 26), MUTED, anchor="ma")
    for n, se in enumerate(series):
        col = C.color(se.get("color"), SERIES[n % len(SERIES)])
        pts = [(x0 + (x1 - x0) * i / max(len(xs) - 1, 1), y1 - (y1 - y0) * (v - lo) / (hi - lo))
               for i, v in enumerate(se["values"]) if v is not None]
        c.line(pts, col, 6)
        for x, y in pts:
            c.d.ellipse([(x - 7) * SS, (y - 7) * SS, (x + 7) * SS, (y + 7) * SS], fill=col)
        c.text((pts[-1][0] + 22, pts[-1][1]), se.get("name", ""), c.F("Bold", 32), col, anchor="lm", stroke=3)
    if s.get("unit"):
        c.text((x0, y0 - 44), s["unit"], c.F("Medium", 26), MUTED)


def card_stat(c: Canvas, s: dict):
    c.text((W / 2, 520), s["value"], c.F("ExtraBold", 240), C.color(s.get("color"), YELLOW), anchor="mm")
    if s.get("caption"):
        c.text((W / 2, 730), s["caption"], c.F("SemiBold", 48), WHITE, anchor="mm")


def card_compare(c: Canvas, s: dict):
    for i, it in enumerate(s["items"][:2]):
        cx = W / 4 + i * W / 2
        col = C.color(it.get("color"), SERIES[i])
        c.rect(cx - 380, 300, cx + 380, 900, PANEL, 28)
        c.text((cx, 400), it["label"], c.F("Bold", 46), WHITE, anchor="mm")
        size = 170
        while c.width(it["value"], c.F("ExtraBold", size)) > 700 and size > 60:
            size -= 6
        c.text((cx, 600), it["value"], c.F("ExtraBold", size), col, anchor="mm")
        if it.get("note"):
            c.text((cx, 790), it["note"], c.F("Medium", 36), MUTED, anchor="mm")
    if s.get("versus", True):
        c.text((W / 2, 600), "vs", c.F("ExtraBold", 54), MUTED, anchor="mm", stroke=6)


def card_map(c: Canvas, s: dict, atlas: C.Atlas):
    """Equirectangular map of a small region, scaled by cos(mid latitude). For locating, not for comparing sizes."""
    from shapely.geometry import box
    lon0, lat0, lon1, lat1 = s["bounds"]
    x0, y0, w, h = 120, 260, 1680, 730
    k = math.cos(math.radians((lat0 + lat1) / 2))
    sc = min(w / ((lon1 - lon0) * k), h / (lat1 - lat0))
    ox = x0 + (w - (lon1 - lon0) * k * sc) / 2
    oy = y0 + (h - (lat1 - lat0) * sc) / 2

    def P(lon, lat):
        return (ox + (lon - lon0) * k * sc, oy + (lat1 - lat) * sc)

    win = box(lon0, lat0, lon1, lat1)
    c.rect(x0, y0, x0 + w, y0 + h, (16, 24, 44), 18)
    tint = {code: C.color(col) for code, col in (s.get("countries") or {}).items()}
    for code in atlas.codes():
        g = atlas.lonlat(code)
        if not g.intersects(win):
            continue
        for p in C.polys(g.intersection(win)):
            c.d.polygon([(x * SS, y * SS) for x, y in (P(*xy) for xy in p.exterior.coords)],
                        fill=tint.get(code, LAND), outline=EDGE, width=2 * SS)
    for r in s.get("routes") or []:
        (xa, ya), (xb, yb) = P(*r["from"]), P(*r["to"])
        col = C.color(r.get("color"), YELLOW)
        for i in range(0, 40, 2):
            t0, t1 = i / 40, (i + 1) / 40
            c.line([(xa + (xb - xa) * t0, ya + (yb - ya) * t0), (xa + (xb - xa) * t1, ya + (yb - ya) * t1)], col, 5)
    for m in s.get("markers") or []:
        x, y = P(*m["at"])
        col = C.color(m.get("color"), RED)
        c.d.ellipse([(x - 14) * SS, (y - 14) * SS, (x + 14) * SS, (y + 14) * SS], fill=col, outline=WHITE, width=3 * SS)
        right = m.get("side", "right") == "right"
        c.text((x + (26 if right else -26), y), m["label"], c.F("ExtraBold", 40), WHITE, anchor="lm" if right else "rm", stroke=4)


KINDS = {"bars": ["rows"], "line": ["x", "series"], "stat": ["value"], "compare": ["items"], "map": ["bounds"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video_dir")
    ap.add_argument("--only")
    ap.add_argument("--spec", help="spec file (default: <video_dir>/charts.json)")
    ap.add_argument("--project")
    a = ap.parse_args()
    vd = Path(a.video_dir)
    specs = json.loads(Path(a.spec or vd / "charts.json").read_text(encoding="utf-8"))
    project = C.Project(Path(a.project) if a.project else C.find_project(vd))
    atlas = None
    out = vd / "assets/charts"
    out.mkdir(parents=True, exist_ok=True)
    for cid, s in specs.items():
        if a.only and cid != a.only:
            continue
        kind = s.get("kind")
        if kind not in KINDS:
            raise SystemExit(f"{cid}: unknown kind '{kind}'. Kinds: {', '.join(KINDS)}")
        missing = [k for k in ["title", "source", *KINDS[kind]] if not s.get(k)]
        if missing:
            raise SystemExit(f"{cid} ({kind}) needs: {', '.join(missing)}")
        c = Canvas(project)
        c.frame(s)
        if kind == "map":
            atlas = atlas or C.Atlas(project)
            card_map(c, s, atlas)
        else:
            {"bars": card_bars, "line": card_line, "stat": card_stat, "compare": card_compare}[kind](c, s)
        c.save(out / f"{cid}.png")
        print(f"[chart] {cid} {kind}")


if __name__ == "__main__":
    main()
