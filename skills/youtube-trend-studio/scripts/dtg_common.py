"""Shared pieces for the "Đo Thế Giới" renderers: project paths, palette, fonts, honest map geometry.

Natural Earth 1:50m countries (public domain). Every size comparison goes through an
equal-area projection, so a shape moved across the map keeps its true area.
"""
from __future__ import annotations

import json
import math
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

BG = (11, 16, 32)
PANEL = (22, 30, 52)
LAND = (30, 38, 62)
LAND_EDGE = (46, 58, 92)
TARGET = (58, 74, 112)
TARGET_EDGE = (150, 170, 210)
BLUE = (88, 110, 160)
RED = (218, 37, 29)
DARK_RED = (176, 30, 24)
YELLOW = (255, 205, 0)
ORANGE = (230, 120, 60)
GREEN = (90, 200, 160)
WHITE = (245, 247, 252)
MUTED = (160, 172, 200)
COLORS = {"red": RED, "yellow": YELLOW, "blue": BLUE, "orange": ORANGE, "green": GREEN,
          "white": WHITE, "muted": MUTED, "target": TARGET}

EARTH_R = 6_371_008.8
FAR = 2 * EARTH_R * math.sin(15_000_000 / EARTH_R / 2)   # LAEA radius of a point 15,000 km away


def color(value, default=RED):
    if value is None:
        return default
    if isinstance(value, str):
        if value in COLORS:
            return COLORS[value]
        v = value.lstrip("#")
        return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(value)


# --------------------------------------------------------------------------- project
def find_project(start: Path) -> Path:
    """The channel's project folder: the nearest parent holding the map data and the fonts."""
    here = Path(start).resolve()
    candidates = [here, *here.parents, Path.cwd(), Path.home() / "Documents/projects/yt-faceless"]
    for p in candidates:
        if (p / "data/naturalearth").is_dir() and (p / "assets/fonts").is_dir():
            return p
    raise SystemExit("Cannot find the channel project (a folder with data/naturalearth/ and assets/fonts/). "
                     "Run from inside it or pass --project.")


class Project:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.ne = self.root / "data/naturalearth/ne_50m_admin_0_countries.geojson"
        self.fonts = self.root / "assets/fonts"
        if not self.ne.exists():
            raise SystemExit(f"Missing map data: {self.ne}")

    @lru_cache(maxsize=64)
    def font(self, weight: str, size: int) -> ImageFont.FreeTypeFont:
        return ImageFont.truetype(str(self.fonts / f"BeVietnamPro-{weight}.ttf"), size)


def vn_num(x: float, digits: int = 1) -> str:
    """1234567.8 -> '1.234.567,8' (Vietnamese separators); whole numbers lose the decimals."""
    s = f"{x:,.{digits}f}"
    s = s.replace(",", "§").replace(".", ",").replace("§", ".")
    return s[:-(digits + 1)] if digits and s.endswith("," + "0" * digits) else s


def media_seconds(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                          "default=nk=1:nw=1", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


# --------------------------------------------------------------------------- geometry
class Atlas:
    """Country shapes by ADM0_A3 code, with the fixes the channel's maps need."""

    def __init__(self, project: Project):
        from shapely.geometry import box, shape
        self._shape, self._box = shape, box
        data = json.loads(project.ne.read_text(encoding="utf-8"))
        self.features = {f["properties"]["ADM0_A3"]: f for f in data["features"]}
        # Natural Earth draws Crimea inside Russia; the channel uses internationally recognised borders.
        self.crimea = box(32.2, 44.2, 36.66, 46.25)

    def codes(self):
        return list(self.features)

    def props(self, code: str) -> dict:
        self._check(code)
        return self.features[code]["properties"]

    def name(self, code: str) -> str:
        p = self.props(code)
        return p.get("NAME_VI") or p.get("NAME") or code

    def _check(self, code: str):
        if code not in self.features:
            hint = [c for c, f in self.features.items()
                    if code.lower() in (f["properties"].get("NAME_EN") or "").lower()
                    or code.lower() in (f["properties"].get("NAME_VI") or "").lower()]
            raise SystemExit(f"Unknown country code '{code}'. Use ADM0_A3 codes such as VNM, RUS, FRA."
                             + (f" Did you mean {', '.join(hint[:5])}?" if hint else ""))

    def lonlat(self, code):
        """Geometry in lon/lat. A list of codes is merged into one geometry."""
        from shapely.ops import unary_union
        if isinstance(code, (list, tuple)):
            return unary_union([self.lonlat(c) for c in code])
        self._check(code)
        g = self._shape(self.features[code]["geometry"])
        if code == "RUS":
            g = g.difference(self.crimea)
        elif code == "UKR":
            g = unary_union([g, self._shape(self.features["RUS"]["geometry"]).intersection(self.crimea)])
        return g

    def area_km2(self, code) -> float:
        from pyproj import Geod
        return abs(Geod(ellps="WGS84").geometry_area_perimeter(self.lonlat(code))[0]) / 1e6

    def main_parts(self, code):
        """The parts that define where a country 'is': drops far-flung territories and specks."""
        from pyproj import Geod
        from shapely.ops import unary_union
        ps = polys(self.lonlat(code))
        big = max(ps, key=lambda p: p.area)
        geod = Geod(ellps="WGS84")
        keep = []
        for p in ps:
            d = geod.inv(big.centroid.x, big.centroid.y, p.centroid.x, p.centroid.y)[2]
            if p is big or (p.area >= 0.02 * big.area and d <= 3_500_000):
                keep.append(p)
        return unary_union(keep)

    def centre(self, code) -> tuple[float, float]:
        """Centre of the bounding box of the main parts, in lon/lat."""
        ps = polys(self.main_parts(code))
        big = max(ps, key=lambda p: p.area)
        c0 = big.centroid
        g = project(self.main_parts(code), laea(c0.x, c0.y))
        minx, miny, maxx, maxy = g.bounds
        from pyproj import Transformer
        back = Transformer.from_crs(laea(c0.x, c0.y), "EPSG:4326", always_xy=True)
        return back.transform((minx + maxx) / 2, (miny + maxy) / 2)

    def true_shape(self, code, parts: str = "all", simplify_m: float = 2000):
        """A country in metres, centred on (0, 0), true local shape and area.

        parts="main" drops far-flung territories and specks; parts="mainland" keeps only the
        largest polygon (needed for packing whole shapes).
        """
        from shapely import affinity
        lon, lat = self.centre(code)
        g = project(self.lonlat(code) if parts == "all" else self.main_parts(code), laea(lon, lat))
        if parts == "mainland":
            g = max(polys(g), key=lambda p: p.area)
        g = g.buffer(0)
        c = max(polys(g), key=lambda p: p.area).centroid if parts == "all" else g.centroid
        g = affinity.translate(g, -c.x, -c.y)
        return g.simplify(simplify_m, preserve_topology=True) if simplify_m else g


def laea(lon: float, lat: float) -> str:
    return f"+proj=laea +lat_0={lat:.4f} +lon_0={lon:.4f} +datum=WGS84 +units=m"


def project(geom, proj: str):
    from pyproj import Transformer
    from shapely.ops import transform
    t = Transformer.from_crs("EPSG:4326", proj, always_xy=True)
    return transform(t.transform, geom)


def polys(geom) -> list:
    from shapely.geometry import MultiPolygon, Polygon
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)
    return [p for g in getattr(geom, "geoms", []) for p in polys(g)]


class View:
    """An equal-area map window fitted to a focus geometry inside a pixel box."""

    def __init__(self, atlas: Atlas, focus, size=(1080, 1920), frame=(40, 590, 1040, 1270),
                 center=None, span_km: float | None = None, margin: float = 0.04):
        from pyproj import Transformer
        from shapely.geometry import box
        from shapely.ops import unary_union
        self.atlas, self.size, self.frame = atlas, size, frame
        codes = [focus] if isinstance(focus, str) else list(focus)
        self.focus_codes = codes
        main = unary_union([atlas.main_parts(c) for c in codes])
        if center is None:
            big = max(polys(main), key=lambda p: p.area).centroid
            g = project(main, laea(big.x, big.y))
            back = Transformer.from_crs(laea(big.x, big.y), "EPSG:4326", always_xy=True)
            b = g.bounds
            center = back.transform((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        self.center = tuple(center)
        self.proj = laea(*self.center)
        self.fwd = Transformer.from_crs("EPSG:4326", self.proj, always_xy=True)
        self.focus = project(unary_union([atlas.lonlat(c) for c in codes]), self.proj).buffer(0)
        fx0, fy0, fx1, fy1 = frame
        if span_km:
            half = span_km * 500
            minx, maxx, miny, maxy = -half, half, -half * (fy1 - fy0) / (fx1 - fx0), half * (fy1 - fy0) / (fx1 - fx0)
        else:
            minx, miny, maxx, maxy = project(main, self.proj).bounds
        w, h = (maxx - minx) * (1 + 2 * margin), (maxy - miny) * (1 + 2 * margin)
        self.scale = min((fx1 - fx0) / w, (fy1 - fy0) / h)                 # px per metre
        self.cx, self.cy = (minx + maxx) / 2, (miny + maxy) / 2
        self.ox, self.oy = (fx0 + fx1) / 2, (fy0 + fy1) / 2
        # Everything drawn is clipped to the visible window plus a little slack.
        self.window = box(*self.unpx(-60, size[1] + 60), *self.unpx(size[0] + 60, -60))
        self._land = None

    def px(self, x: float, y: float) -> tuple[float, float]:
        return (self.ox + (x - self.cx) * self.scale, self.oy - (y - self.cy) * self.scale)

    def unpx(self, px: float, py: float) -> tuple[float, float]:
        return (self.cx + (px - self.ox) / self.scale, self.cy - (py - self.oy) / self.scale)

    def ll(self, lon: float, lat: float) -> tuple[float, float]:
        return self.fwd.transform(lon, lat)

    def country(self, code):
        """A country projected into this view, clipped to the window."""
        g = project(self.atlas.lonlat(code), self.proj)
        return self._clip(g)

    def _clip(self, g):
        from shapely.ops import unary_union
        keep = []
        for p in polys(g):
            xs, ys = p.exterior.xy
            if max(math.hypot(x, y) for x, y in zip(xs, ys)) > FAR:   # near the antipode: garbage
                continue
            p = p if p.is_valid else p.buffer(0)
            if p.intersects(self.window):
                keep.append(p.intersection(self.window))
        from shapely.geometry import Polygon
        return unary_union(keep) if keep else Polygon()

    def land(self):
        """Every country outside the focus, as one geometry."""
        if self._land is None:
            from shapely.ops import unary_union
            parts = [self.country(c) for c in self.atlas.codes() if c not in self.focus_codes and c != "ATA"]
            self._land = unary_union([p for p in parts if not p.is_empty])
        return self._land

    def place(self, shape, lon: float, lat: float, angle: float = 0.0, k: float = 1.0, mirror: bool = False):
        """Put a true_shape() at a lon/lat in this view. Area stays true: both planes are equal-area."""
        from shapely import affinity
        g = affinity.scale(shape, xfact=(-k if mirror else k), yfact=k, origin=(0, 0))
        if angle:
            g = affinity.rotate(g, angle, origin=(0, 0))
        x, y = self.ll(lon, lat)
        return affinity.translate(g, x, y)
