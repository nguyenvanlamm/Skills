#!/usr/bin/env python3
"""Animated map clips for a vertical Short, driven by the storyboard. No per-video code.

Each scene of storyboard.json that carries a "map" object gets one clip, timed to its
narration. The storyboard's top-level "map" object holds defaults shared by all scenes.

    map_short.py videos/<slug> --facts     numbers only (areas, ratios, distances, packing count)
    map_short.py videos/<slug> --still     narration + two PNG frames per scene, for review
    map_short.py videos/<slug>             narration + clips, and fills in each scene's "video"

Then: build_video.py videos/<slug>/storyboard.json --tts files --audio-dir videos/<slug>/build/tts

Scene kinds ("map": {"kind": ...}); see references/map-short.md for every field:
    drop       a true-size country falls onto another one
    chain      copies of a country laid end to end along a path
    pack       whole copies of a country packed inside another, counted one by one
    fill       area sweep with a counter running up to the area ratio
    side       two countries side by side at the same scale
    highlight  colour some countries on the map
    distance   great-circle lines with their lengths
    bars       two-series bar comparison (any numbers)
    choice     closing question with two options
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dtg_common as C  # noqa: E402
from dtg_common import BG, BLUE, DARK_RED, LAND, LAND_EDGE, MUTED, RED, TARGET, TARGET_EDGE, WHITE, YELLOW  # noqa: E402

W, H, FPS, SS = 1080, 1920, 30, 2      # SS: supersampling for anti-aliased shapes
PAD = 1.5                               # seconds of held last frame, so build_video trims instead of looping
PAUSE = 0.35                            # build_video's default gap after each narration


def ease(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ease_out_back(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


class Fmt(dict):
    def __missing__(self, key):
        raise SystemExit(f"Text uses {{{key}}} but this scene kind does not compute it. Available: {', '.join(k for k in self if not k.startswith('_'))}")


# --------------------------------------------------------------------------- drawing
class Stage:
    def __init__(self, project: C.Project, atlas: C.Atlas):
        self.p, self.atlas = project, atlas
        self.views: dict[str, C.View] = {}
        self.bases: dict[str, Image.Image] = {}

    def view(self, spec: dict) -> C.View:
        focus = spec.get("focus") or spec.get("onto")
        if not focus:
            raise SystemExit("A map scene needs \"focus\" (country codes that frame the map), here or in the top-level \"map\".")
        key = json.dumps([focus, spec.get("center"), spec.get("span_km")])
        if key not in self.views:
            self.views[key] = C.View(self.atlas, focus, center=spec.get("center"), span_km=spec.get("span_km"))
        return self.views[key]

    def font(self, weight, size):
        return self.p.font(weight, size)

    def draw_geom(self, d, v: C.View, geom, fill, outline=None, width=1):
        for p in C.polys(geom):
            ring = [tuple(c * SS for c in v.px(x, y)) for x, y in p.exterior.coords]
            if len(ring) > 2:
                d.polygon(ring, fill=fill, outline=outline, width=width * SS if outline else 0)
            for hole in p.interiors:
                hr = [tuple(c * SS for c in v.px(x, y)) for x, y in hole.coords]
                if len(hr) > 2:
                    d.polygon(hr, fill=BG)

    def base(self, v: C.View, tint: dict | None = None) -> Image.Image:
        """Land in grey-blue, the focus countries lighter; tint = {code: colour} recolours countries."""
        key = json.dumps([id(v), tint], sort_keys=True, default=str)
        if key not in self.bases:
            img = Image.new("RGB", (W * SS, H * SS), BG)
            d = ImageDraw.Draw(img)
            self.draw_geom(d, v, v.land(), LAND, LAND_EDGE, 1)
            self.draw_geom(d, v, v.focus.intersection(v.window), TARGET, TARGET_EDGE, 2)
            for code, col in (tint or {}).items():
                self.draw_geom(d, v, v.country(code), C.color(col), WHITE, 2)
            self.bases[key] = img.resize((W, H), Image.LANCZOS)
        return self.bases[key]

    def overlay(self, base: Image.Image, v: C.View, shapes, glow=False) -> Image.Image:
        """shapes: list of (geometry, fill, outline, alpha 0..1)."""
        layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for g, fill, outline, a in shapes:
            al = int(255 * min(max(a, 0), 1))
            self.draw_geom(d, v, g, fill + (al,), (outline + (al,)) if outline else None, 2)
        layer = layer.resize((W, H), Image.LANCZOS)
        out = base.convert("RGBA")
        if glow:
            out.alpha_composite(layer.filter(ImageFilter.GaussianBlur(10)))
        out.alpha_composite(layer)
        return out

    def fit(self, d, s: str, weight: str, size: int, max_w: int = 1000):
        f = self.font(weight, size)
        while d.textlength(s, font=f) > max_w and size > 28:
            size -= 2
            f = self.font(weight, size)
        return f

    def centered(self, d, y: int, s: str, weight: str, size: int, fill, stroke=0):
        f = self.fit(d, s, weight, size)
        d.text(((W - d.textlength(s, font=f)) / 2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=BG)

    def header(self, img, spec: dict, facts: dict, alpha: float = 1.0):
        lines = spec.get("header") or []
        lines = [lines] if isinstance(lines, str) else lines
        d = ImageDraw.Draw(img)
        a = int(255 * alpha)
        for i, (line, col) in enumerate(zip(lines[:2], (WHITE, YELLOW))):
            if line:
                self.centered(d, 300 + i * 95, line.format_map(facts), "ExtraBold", 74, col + (a,), 3)
        if spec.get("sub"):
            self.centered(d, 510, spec["sub"].format_map(facts), "Medium", 40, MUTED + (a,))

    def footer(self, img, big: str, small: str = "", col=YELLOW, y: int = 1310):
        d = ImageDraw.Draw(img)
        if big:
            self.centered(d, y, big, "ExtraBold", 120, col + (255,), 4)
        if small:
            self.centered(d, y + 150, small, "SemiBold", 42, WHITE + (255,))

    def footer_spec(self, img, spec: dict, facts: dict, big: str | None = None, col=YELLOW):
        ft = spec.get("footer") or []
        ft = [ft] if isinstance(ft, str) else ft
        b = big if big is not None else (ft[0].format_map(facts) if ft else "")
        self.footer(img, b, ft[1].format_map(facts) if len(ft) > 1 else "", col)


class Clip:
    def __init__(self, path: Path, seconds: float, still: bool):
        self.n = math.ceil(seconds * FPS)
        self.still, self.path = still, path
        self.proc = None
        if not still:
            self.proc = subprocess.Popen(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                 "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                 "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE)

    def frames(self):
        if self.still:
            yield from (self.n // 3, self.n - 1)          # two review frames
        else:
            yield from range(self.n)

    def write(self, i: int, img: Image.Image):
        img = img.convert("RGB")
        if self.still:
            img.save(self.path.with_name(f"{self.path.stem}_{i:04d}.png"))
        else:
            self.proc.stdin.write(img.tobytes())

    def close(self):
        if self.proc:
            self.proc.stdin.close()
            if self.proc.wait() != 0:
                raise SystemExit(f"ffmpeg failed writing {self.path}")


# --------------------------------------------------------------------------- facts
def area_facts(st: Stage, a: str, b: str) -> dict:
    aa, ab = st.atlas.area_km2(a), st.atlas.area_km2(b)
    return {"area_a": C.vn_num(aa, 0), "area_b": C.vn_num(ab, 0), "ratio": C.vn_num(ab / aa, 1),
            "ratio_int": str(int(ab / aa)), "name_a": st.atlas.name(a), "name_b": st.atlas.name(b),
            "_area_a_km2": round(aa), "_area_b_km2": round(ab), "_ratio": round(ab / aa, 2)}


def long_axis(shape) -> tuple[float, float]:
    """(length in metres, angle in degrees from the x axis) of a shape's longest side-to-side extent."""
    rect = list(shape.minimum_rotated_rectangle.exterior.coords)
    sides = [(math.hypot(q[0] - p[0], q[1] - p[1]), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
             for p, q in zip(rect, rect[1:3])]
    return max(sides)


def packing(st: Stage, v: C.View, spec: dict, cache: Path) -> dict:
    """Greedy packing of whole, non-overlapping copies of spec["shape"] inside spec["onto"]."""
    from shapely import affinity
    from shapely.prepared import prep
    from shapely.strtree import STRtree
    key = hashlib.sha1(json.dumps([spec["shape"], spec["onto"], v.proj, spec.get("step_km")]).encode()).hexdigest()[:10]
    f = cache / f"packing_{spec['shape']}_{key}.json"
    if f.exists():
        return json.loads(f.read_text())
    t0 = time.time()
    shape = st.atlas.true_shape(spec["shape"], "mainland", 3000)
    target = C.project(st.atlas.lonlat(spec["onto"]), v.proj).buffer(0)
    step = (spec.get("step_km") or math.sqrt(shape.area) / 1000 / 9) * 1000
    variants = []
    for ang in range(0, 360, 30):
        for mirror in (False, True):
            g = affinity.rotate(affinity.scale(shape, xfact=-1 if mirror else 1, yfact=1, origin=(0, 0)), ang, origin=(0, 0))
            variants.append((ang, mirror, g))
    inside = prep(target)
    minx, miny, maxx, maxy = target.bounds
    placed, geoms, tree = [], [], None
    y = miny
    while y < maxy:
        x = minx
        while x < maxx:
            for ang, mirror, g in variants:
                cand = affinity.translate(g, x, y)
                if not inside.contains(cand):
                    continue
                if tree is not None and any(geoms[i].intersects(cand) for i in tree.query(cand)):
                    continue
                placed.append({"x": x, "y": y, "angle": ang, "mirror": mirror})
                geoms.append(cand.buffer(8000))               # small gap so shapes read as separate
                tree = STRtree(geoms)
                break
            x += step
        y += step
    placed.sort(key=lambda p: (p["x"], -p["y"]))
    result = {"count": len(placed), "placements": placed, "seconds": round(time.time() - t0, 1)}
    cache.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(result, indent=1))
    return result


def packed_pieces(st: Stage, spec: dict, pack: dict):
    from shapely import affinity
    shape = st.atlas.true_shape(spec["shape"], "mainland", 2000)
    out = []
    for p in pack["placements"]:
        g = affinity.rotate(affinity.scale(shape, xfact=-1 if p["mirror"] else 1, yfact=1, origin=(0, 0)), p["angle"], origin=(0, 0))
        out.append(affinity.translate(g, p["x"], p["y"]))
    return out


def chain_geometry(st: Stage, v: C.View, spec: dict):
    """Copies of a shape laid end to end along a path; returns (pieces, route px, facts)."""
    import numpy as np
    from pyproj import Geod
    from shapely import affinity
    from shapely.geometry import LineString, Polygon
    ll = spec["path"]
    geod = Geod(ellps="WGS84")
    true_m = sum(geod.inv(a[0], a[1], b[0], b[1])[2] for a, b in zip(ll, ll[1:]))
    dense = []
    for (a0, b0), (a1, b1) in zip(ll, ll[1:]):
        for s in np.linspace(0, 1, 40, endpoint=False):
            dense.append(v.ll(a0 + (a1 - a0) * s, b0 + (b1 - b0) * s))
    dense.append(v.ll(*ll[-1]))
    line = LineString(dense)
    shape = st.atlas.true_shape(spec["shape"], spec.get("parts", "mainland"))
    axis_m, axis_deg = long_axis(shape)
    unit_m = (spec.get("shape_length_km") or axis_m / 1000) * 1000    # real length one copy stands for
    piece_len = unit_m * line.length / true_m                          # the same length measured on the map path
    pieces, s = [], 0.0
    while s < line.length - 1:
        mid = min(s + piece_len / 2, line.length)
        p, q = line.interpolate(max(mid - 20_000, 0)), line.interpolate(min(mid + 20_000, line.length))
        ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
        c = line.interpolate(mid)
        g = affinity.rotate(affinity.scale(shape, piece_len / axis_m, piece_len / axis_m, origin=(0, 0)), ang - axis_deg, origin=(0, 0))
        g = affinity.translate(g, c.x, c.y)
        if s + piece_len > line.length:                                # last, partial copy: cut at the path end
            end = line.interpolate(line.length)
            half = affinity.rotate(affinity.translate(Polygon([(0, -1e7), (1e7, -1e7), (1e7, 1e7), (0, 1e7)]), end.x, end.y),
                                   ang + 180, origin=(end.x, end.y))
            cut = g.intersection(half)
            g = cut if not cut.is_empty else g
        pieces.append(g)
        s += piece_len
    n = true_m / unit_m
    facts = {"km": C.vn_num(true_m / 1000, 0), "unit_km": C.vn_num(unit_m / 1000, 0), "copies": C.vn_num(round(n * 2) / 2, 1),
             "_path_km": round(true_m / 1000), "_unit_km": round(unit_m / 1000), "_copies": round(n, 2)}
    return pieces, [v.px(x, y) for x, y in line.coords], facts


def distance_lines(v: C.View, spec: dict):
    from pyproj import Geod
    geod = Geod(ellps="WGS84")
    out = []
    for ln in spec["lines"]:
        a, b = ln["from"], ln["to"]
        km = geod.inv(a[0], a[1], b[0], b[1])[2] / 1000
        pts = [a] + [list(p) for p in geod.npts(a[0], a[1], b[0], b[1], 60)] + [b]
        out.append({"px": [v.px(*v.ll(lon, lat)) for lon, lat in pts], "km": km, "label": ln.get("label", ""),
                    "color": C.color(ln.get("color"), YELLOW)})
    return out


def scene_facts(st: Stage, spec: dict, cache: Path) -> dict:
    """Everything a scene computes from the map, so the script can quote it before any audio exists."""
    kind = spec["kind"]
    facts: dict = {}
    if kind in ("drop", "fill", "pack", "side") and spec.get("shape") and spec.get("onto"):
        facts.update(area_facts(st, spec["shape"], spec["onto"]))
    if kind == "pack":
        facts["count"] = str(packing(st, st.view(spec), spec, cache)["count"])
        facts["_count"] = int(facts["count"])
    if kind == "chain":
        facts.update(chain_geometry(st, st.view(spec), spec)[2])
    if kind == "distance":
        lines = distance_lines(st.view(spec), spec)
        facts["km"] = C.vn_num(lines[0]["km"], 0)
        facts["_km"] = [round(ln["km"]) for ln in lines]
    return facts


# --------------------------------------------------------------------------- scenes
def scene_drop(st, clip, dur, spec, facts, cache):
    v = st.view(spec)
    base = st.base(v)
    lon, lat = spec.get("at") or st.atlas.centre(spec["onto"])
    shape = st.atlas.true_shape(spec["shape"], spec.get("parts", "all"))
    fall = (H / 2) / v.scale * 1.6
    label = spec.get("label") or [st.atlas.name(spec["shape"]), "đúng tỉ lệ"]
    for i in clip.frames():
        t = i / FPS
        frame = Image.blend(Image.new("RGB", (W, H), BG), base, ease(t / 0.8))
        shapes = []
        if t > 1.0:
            from shapely import affinity
            drop = ease_out_back((t - 1.0) / 0.9)
            shapes.append((affinity.translate(v.place(shape, lon, lat, spec.get("angle", 0)), 0, (1 - drop) * fall), RED, YELLOW, 1.0))
        frame = st.overlay(frame, v, shapes, glow=True)
        st.header(frame, spec, facts, alpha=ease((t - 0.3) / 0.6))
        if t > 2.2 and label:
            d = ImageDraw.Draw(frame)
            x, y = v.px(*v.ll(lon, lat))
            a = int(255 * ease((t - 2.2) / 0.5))
            side = 1 if x < W * 0.55 else -1
            d.line([(x + side * 30, y + 20), (x + side * 230, y + 20)], fill=YELLOW + (a,), width=4)
            f1, f2 = st.font("Bold", 44), st.font("Medium", 34)
            tx = x + 245 if side > 0 else x - 245 - d.textlength(label[0], font=f1)
            d.text((tx, y - 12), label[0], font=f1, fill=WHITE + (a,), stroke_width=3, stroke_fill=BG)
            if len(label) > 1:
                d.text((tx, y + 40), label[1], font=f2, fill=MUTED + (a,), stroke_width=3, stroke_fill=BG)
        if t > 2.2:
            st.footer_spec(frame, spec, facts)
        clip.write(i, frame)


def scene_chain(st, clip, dur, spec, facts, cache):
    v = st.view(spec)
    base = st.base(v)
    pieces, route, _ = chain_geometry(st, v, spec)
    t_first, t_rest = 2.0, max(dur - 3.0, 1.0)
    small = (spec.get("footer") or ["", ""])[-1] if spec.get("footer") else ""
    for i in clip.frames():
        t = i / FPS
        frame = base.copy().convert("RGBA")
        d = ImageDraw.Draw(frame)
        upto = max(2, int(len(route) * ease((t - 0.3) / 1.4)))
        d.line(route[:upto], fill=MUTED + (200,), width=3)
        shown = 0 if t < t_first else min(len(pieces), 1 + int((t - t_first) / max(t_rest / len(pieces), 0.1)))
        frame = st.overlay(frame, v, [(g, RED, YELLOW, 1.0) for g in pieces[:shown]])
        st.header(frame, spec, facts)
        if shown:
            st.footer(frame, f"× {facts['copies']}" if shown == len(pieces) else f"× {shown}", small.format_map(facts))
        clip.write(i, frame)


def scene_pack(st, clip, dur, spec, facts, cache):
    from shapely import affinity
    v = st.view(spec)
    base = st.base(v)
    pieces = packed_pieces(st, spec, packing(st, v, spec, cache))
    if not pieces:
        raise SystemExit(f"No whole {spec['shape']} fits inside {spec['onto']}; use another scene kind.")
    t0, span = 1.2, max(dur - 2.6, 3.0)
    small = (spec.get("footer") or ["", ""])[-1] if spec.get("footer") else ""
    for i in clip.frames():
        t = i / FPS
        shown = 0 if t < t0 else min(len(pieces), 1 + int((t - t0) / (span / len(pieces))))
        shapes = []
        for j, g in enumerate(pieces[:shown]):
            age = t - (t0 + j * span / len(pieces))
            k = 0.6 + 0.4 * ease_out_back(age / 0.35)
            shapes.append((affinity.scale(g, k, k, origin=g.centroid), RED, YELLOW, min(1.0, 0.3 + age * 3)))
        frame = st.overlay(base, v, shapes)
        st.header(frame, spec, facts)
        st.footer(frame, str(shown), small.format_map(facts), YELLOW if shown < len(pieces) else WHITE)
        clip.write(i, frame)


def scene_fill(st, clip, dur, spec, facts, cache):
    from shapely.geometry import box
    v = st.view(spec)
    base = st.base(v)
    target = C.project(st.atlas.lonlat(spec["onto"]), v.proj).buffer(0).intersection(v.window)
    pieces = packed_pieces(st, spec, packing(st, v, spec, cache)) if spec.get("after_pack") else []
    minx, miny, maxx, maxy = target.bounds
    end = float(spec.get("to", facts["_ratio"]))
    start = float(spec.get("from", len(pieces)))
    digits = 0 if end >= 200 else 1
    t0, t1 = 2.0, max(dur - 3.0, 3.0)
    small = (spec.get("footer") or ["", ""])[-1] if spec.get("footer") else ""
    for i in clip.frames():
        t = i / FPS
        k = ease((t - t0) / (t1 - t0))
        shapes = [(g, RED, YELLOW, 1.0 - 0.8 * k) for g in pieces]
        if k > 0:
            shapes.insert(0, (target.intersection(box(minx, miny, minx + (maxx - minx) * k, maxy)), DARK_RED, None, 1.0))
        frame = st.overlay(base, v, shapes)
        val = start + (end - start) * k
        st.header(frame, spec, facts)
        st.footer(frame, C.vn_num(val, digits) if k >= 1 else C.vn_num(int(val), 0), small.format_map(facts))
        clip.write(i, frame)


def scene_side(st, clip, dur, spec, facts, cache):
    a, b = st.atlas.true_shape(spec["shape"], spec.get("parts", "main")), st.atlas.true_shape(spec["onto"], spec.get("parts", "main"))
    (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = a.bounds, b.bounds
    gap = 60
    sc = min((W - 120 - gap) / ((ax1 - ax0) + (bx1 - bx0)), 660 / max(ay1 - ay0, by1 - by0))
    wa, wb = (ax1 - ax0) * sc, (bx1 - bx0) * sc
    x_left = (W - wa - wb - gap) / 2
    items = [(a, x_left + wa / 2, RED, YELLOW, facts["name_a"], facts["area_a"], (ax0 + ax1) / 2, (ay0 + ay1) / 2),
             (b, x_left + wa + gap + wb / 2, BLUE, TARGET_EDGE, facts["name_b"], facts["area_b"], (bx0 + bx1) / 2, (by0 + by1) / 2)]
    for i in clip.frames():
        t = i / FPS
        frame = Image.new("RGBA", (W, H), BG + (255,))
        d = ImageDraw.Draw(frame)
        st.header(frame, spec, facts, alpha=ease(t / 0.5))
        for n, (g, cx, col, edge, name, area, gx, gy) in enumerate(items):
            k = ease((t - 0.5 - n * 0.9) / 0.7)
            al = int(255 * k)
            layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer)
            for p in C.polys(g):
                pts = [((cx + (x - gx) * sc) * SS, (930 - (y - gy) * sc) * SS) for x, y in p.exterior.coords]
                if len(pts) > 2:
                    ld.polygon(pts, fill=col + (al,), outline=edge + (al,), width=2 * SS)
            frame.alpha_composite(layer.resize((W, H), Image.LANCZOS))
            f1, f2 = st.font("ExtraBold", 50), st.font("Medium", 38)
            d.text((cx - d.textlength(name, font=f1) / 2, 1300), name, font=f1, fill=WHITE + (al,))
            s2 = f"{area} km²"
            d.text((cx - d.textlength(s2, font=f2) / 2, 1368), s2, font=f2, fill=MUTED + (al,))
        if t > 2.6 and spec.get("footer"):
            st.footer(frame, *([f.format_map(facts) for f in spec["footer"]] + [""])[:2], y=1480)
        clip.write(i, frame)


def scene_highlight(st, clip, dur, spec, facts, cache):
    v = st.view(spec)
    plain = st.base(v)
    tinted = st.base(v, spec.get("countries") or {})
    labels = spec.get("labels") or []
    for i in clip.frames():
        t = i / FPS
        frame = Image.blend(plain, tinted, ease((t - 0.6) / 0.8)).convert("RGBA")
        d = ImageDraw.Draw(frame)
        for n, lb in enumerate(labels):
            a = int(255 * ease((t - 1.2 - n * 0.4) / 0.5))
            x, y = v.px(*v.ll(*lb["at"]))
            f = st.font("Bold", 40)
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=WHITE + (a,))
            d.text((x + 18, y - 26), lb["text"], font=f, fill=WHITE + (a,), stroke_width=3, stroke_fill=BG)
        st.header(frame, spec, facts)
        if t > 1.6:
            st.footer_spec(frame, spec, facts)
        clip.write(i, frame)


def scene_distance(st, clip, dur, spec, facts, cache):
    v = st.view(spec)
    base = st.base(v, spec.get("countries") or {})
    lines = distance_lines(v, spec)
    span = max(dur - 2.0, 2.0) / len(lines)
    for i in clip.frames():
        t = i / FPS
        frame = base.copy().convert("RGBA")
        d = ImageDraw.Draw(frame)
        last = None
        for n, ln in enumerate(lines):
            k = ease((t - 0.6 - n * span) / min(span * 0.8, 1.6))
            if k <= 0:
                continue
            pts = ln["px"][: max(2, int(len(ln["px"]) * k))]
            d.line(pts, fill=ln["color"] + (255,), width=7)
            for x, y in (pts[0], pts[-1]):
                d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=WHITE + (255,), outline=BG + (255,), width=3)
            if k >= 1 and ln["label"]:
                mx, my = ln["px"][len(ln["px"]) // 2]
                f = st.font("Bold", 38)
                s = f"{ln['label']}  {C.vn_num(ln['km'], 0)} km"
                d.text((min(max(mx - d.textlength(s, font=f) / 2, 30), W - 30 - d.textlength(s, font=f)), my - 62), s,
                       font=f, fill=WHITE + (255,), stroke_width=4, stroke_fill=BG)
            last = ln
        st.header(frame, spec, facts)
        if last and spec.get("footer"):
            st.footer_spec(frame, spec, facts)
        elif last:
            st.footer(frame, f"{C.vn_num(last['km'], 0)} km", last["label"])
        clip.write(i, frame)


def scene_bars(st, clip, dur, spec, facts, cache):
    rows, names = spec["rows"], spec.get("names") or ["", ""]
    cols = [C.color(c) for c in (spec.get("colors") or ["blue", "red"])]
    step = min(420, 900 // len(rows))
    for i in clip.frames():
        t = i / FPS
        frame = Image.new("RGBA", (W, H), BG + (255,))
        d = ImageDraw.Draw(frame)
        st.header(frame, spec, facts)
        y = 700 if len(rows) > 1 else 820
        for r, row in enumerate(rows):
            k = ease((t - 0.6 - r * min(2.2, (dur - 2) / len(rows))) / 1.2)
            d.text((90, y), row["label"], font=st.font("Bold", 50), fill=WHITE)
            if row.get("note"):
                d.text((90, y + 64), row["note"], font=st.font("Medium", 36), fill=MUTED)
            top = max(row["a"], row["b"]) or 1
            for j, val in enumerate((row["a"], row["b"])):
                yy = y + 130 + j * 92
                d.rounded_rectangle([330, yy, 330 + max(8, 660 * val / top * k), yy + 70], radius=14, fill=cols[j])
                d.text((90, yy + 12), names[j], font=st.fit(d, names[j], "SemiBold", 36, 230), fill=WHITE)
            y += step
        clip.write(i, frame)


def scene_choice(st, clip, dur, spec, facts, cache):
    opts = spec["options"]
    for i in clip.frames():
        t = i / FPS
        frame = Image.new("RGBA", (W, H), BG + (255,))
        d = ImageDraw.Draw(frame)
        st.header(frame, spec, facts, alpha=ease(t / 0.5))
        for side, opt in enumerate(opts[:2]):
            k = ease((t - 0.4 - side * 0.5) / 0.6)
            al = int(255 * k)
            cx = 290 + side * 500
            col = C.color(opt.get("color"), BLUE if side == 0 else RED)
            if opt.get("shape"):
                g = st.atlas.true_shape(opt["shape"], "all")
                minx, miny, maxx, maxy = g.bounds
                sc = 380 / max(maxx - minx, maxy - miny)
                layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
                ld = ImageDraw.Draw(layer)
                for p in C.polys(g):
                    pts = [((cx + (x - (minx + maxx) / 2) * sc) * SS, (900 - (y - (miny + maxy) / 2) * sc) * SS) for x, y in p.exterior.coords]
                    if len(pts) > 2:
                        ld.polygon(pts, fill=col + (al,), outline=(YELLOW if side else TARGET_EDGE) + (al,), width=3 * SS)
                frame.alpha_composite(layer.resize((W, H), Image.LANCZOS))
            else:
                d.rounded_rectangle([cx - 190, 710, cx + 190, 1090], radius=36, fill=col + (al,))
            f = st.fit(d, opt["title"], "ExtraBold", 54, 470)
            d.text((cx - d.textlength(opt["title"], font=f) / 2, 1150), opt["title"], font=f, fill=WHITE + (al,))
            if opt.get("sub"):
                f2 = st.font("Medium", 38)
                d.text((cx - d.textlength(opt["sub"], font=f2) / 2, 1225), opt["sub"], font=f2, fill=MUTED + (al,))
        if t > 2.0:
            a = int(255 * ease((t - 2.0) / 0.5))
            st.centered(d, 1380, spec.get("prompt", "Bình luận cho mình nhé"), "Bold", 48, YELLOW + (a,))
        clip.write(i, frame)


SCENES = {"drop": scene_drop, "chain": scene_chain, "pack": scene_pack, "fill": scene_fill, "side": scene_side,
          "highlight": scene_highlight, "distance": scene_distance, "bars": scene_bars, "choice": scene_choice}
REQUIRED = {"drop": ["shape", "onto"], "chain": ["shape", "path"], "pack": ["shape", "onto"], "fill": ["shape", "onto"],
            "side": ["shape", "onto"], "highlight": [], "distance": ["lines"], "bars": ["rows"], "choice": ["options"]}


# --------------------------------------------------------------------------- narration
def narrate(sb: dict, vd: Path, voice: str | None, rate: str) -> dict:
    """One mp3 per scene in build/tts/, re-made only when the text, voice or rate changes."""
    tts = vd / "build/tts"
    tts.mkdir(parents=True, exist_ok=True)
    voice = voice or sb.get("voice") or "vi-VN-NamMinhNeural"
    durations = {}
    for n, scene in enumerate(sb["scenes"]):
        sid = str(scene.get("id") or f"{n + 1:03d}")
        text = (scene.get("narration") or "").strip()
        if not text:
            continue
        mp3, stamp = tts / f"{sid}.mp3", tts / f"{sid}.key"
        key = hashlib.sha1(f"{voice}|{rate}|{text}".encode()).hexdigest()
        if not (mp3.exists() and stamp.exists() and stamp.read_text() == key):
            try:
                import edge_tts
            except ImportError:
                raise SystemExit("edge-tts is missing: pip install edge-tts")
            for attempt in range(4):          # the free endpoint sometimes returns no audio; retry
                try:
                    asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(mp3)))
                    if mp3.exists() and mp3.stat().st_size > 1000:
                        break
                    raise RuntimeError("empty audio")
                except Exception as err:
                    mp3.unlink(missing_ok=True)
                    if attempt == 3:
                        raise SystemExit(f"edge-tts failed for scene {sid} ({err}). Check the network and the voice '{voice}'.")
                    time.sleep(2 * (attempt + 1))
            stamp.write_text(key)
            print(f"[tts] {sid}", flush=True)
        durations[sid] = round(C.media_seconds(mp3), 3)
    (tts / "durations.json").write_text(json.dumps(durations, indent=1, ensure_ascii=False))
    return durations


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video_dir", help="videos/<slug>, holding storyboard.json")
    ap.add_argument("--facts", action="store_true", help="print the numbers each map scene computes; no audio, no clips")
    ap.add_argument("--still", action="store_true", help="two PNG frames per scene instead of clips")
    ap.add_argument("--only", help="render one scene id")
    ap.add_argument("--voice", help="override the storyboard voice")
    ap.add_argument("--rate", default="+0%", help="edge-tts speaking rate")
    ap.add_argument("--no-tts", action="store_true", help="keep the audio already in build/tts (e.g. recorded by hand)")
    ap.add_argument("--project", help="channel project folder (default: found from the video folder)")
    a = ap.parse_args()

    vd = Path(a.video_dir)
    sb_path = vd / "storyboard.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    if list(sb.get("resolution") or [W, H]) != [W, H]:
        raise SystemExit(f"map_short.py renders {W}x{H} Shorts; this storyboard is {sb.get('resolution')}.")
    project = C.Project(Path(a.project) if a.project else C.find_project(vd))
    st = Stage(project, C.Atlas(project))
    defaults = sb.get("map") or {}
    cache = vd / "assets"

    jobs = []
    for n, scene in enumerate(sb["scenes"]):
        if not scene.get("map"):
            continue
        sid = str(scene.get("id") or f"{n + 1:03d}")
        spec = {**defaults, **scene["map"]}
        kind = spec.get("kind")
        if kind not in SCENES:
            raise SystemExit(f"Scene {sid}: unknown map kind '{kind}'. Kinds: {', '.join(SCENES)}")
        missing = [k for k in REQUIRED[kind] if not spec.get(k)]
        if missing:
            raise SystemExit(f"Scene {sid} ({kind}) needs: {', '.join(missing)}")
        jobs.append((sid, scene, spec))
    if not jobs:
        raise SystemExit("No scene in this storyboard has a \"map\" object.")

    all_facts = {sid: scene_facts(st, spec, cache) for sid, _, spec in jobs}
    if a.facts:
        print(json.dumps({sid: {k.lstrip("_"): v for k, v in f.items() if k.startswith("_") or k.startswith("name")}
                          for sid, f in all_facts.items()}, ensure_ascii=False, indent=1))
        return

    if a.no_tts:
        durations = json.loads((vd / "build/tts/durations.json").read_text())
    else:
        durations = narrate(sb, vd, a.voice, a.rate)

    out = vd / "assets/clips"
    out.mkdir(parents=True, exist_ok=True)
    report, changed = {}, False
    for sid, scene, spec in jobs:
        if a.only and sid != a.only:
            continue
        if sid not in durations:
            raise SystemExit(f"Scene {sid} has a map but no narration, so its length is unknown.")
        dur = durations[sid] + float(scene.get("pause", PAUSE))
        clip = Clip(out / (f"{sid}.png" if a.still else f"{sid}.mp4"), dur + PAD, a.still)
        SCENES[spec["kind"]](st, clip, dur, spec, Fmt(all_facts[sid]), cache)
        clip.close()
        report[sid] = {"kind": spec["kind"], "seconds": round(dur + PAD, 2),
                       **{k.lstrip("_"): v for k, v in all_facts[sid].items() if k.startswith("_")}}
        print(f"[clip] {sid} {spec['kind']} {dur + PAD:.1f}s", flush=True)
        rel = f"assets/clips/{sid}.mp4"
        if not a.still and scene.get("video") != rel:
            scene["video"], changed = rel, True
    (out / "render_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    if changed:
        sb_path.write_text(json.dumps(sb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"[storyboard] set \"video\" on {len(report)} scene(s)")
    print(json.dumps({"scenes": len(report), "seconds": round(sum(durations.values()), 1), "out": str(out)}))


if __name__ == "__main__":
    main()
