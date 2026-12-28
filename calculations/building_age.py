"""When was each property first built on? (Hardened v3.0 — fixes P1-REP-03 and P2-ROB-02).
Two open DLR layers (CC BY 4.0):
- WSF Evolution, 30 m, yearly 1985-2015, tiled in 2°x2° GeoTIFFs named by lower-left corner (lon_even, lat_even).
- WSF Tracker, 10 m, half-yearly steps m=1..20 from July 2016 (2016.5) to January 2026 (2026.0):
  m=1 -> 2016.5 (July 2016; falls back to WSF Evolution median year 1985-2015 if pre-2016 built pixels exist)
  m=2 -> 2017.0 (January 2017)
  ...
  m=18 -> 2025.0 (1 January 2025)
  m=19 -> 2025.5 (1 July 2025 — strictly after 1 January 2025)
  m=20 -> 2026.0 (1 January 2026 — strictly after 1 January 2025)

Fixes over Draft 2:
1. Corrects the 0.5-year shift bug (`2016 + (m-1)/2` -> `2016.5 + (m-1)/2`).
2. Explicitly distinguishes `after_jan_2025_pct` (`b >= 19`: Jul 2025 & Jan 2026) and `from_jan_2025_pct` (`b >= 18`: Jan 2025, Jul 2025 & Jan 2026).
3. Dynamically resolves all intersecting 2°x2° WSF Evolution tiles across polygon bounds so cross-tile polygons (e.g. lat=-38.01 or -34.01) never raise WindowError.
No vegetation is measured.
"""
from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import numpy as np
import rasterio
import shapely
from rasterio.windows import Window, from_bounds
from shapely.geometry import box as sbox

EVO_TEMPLATE = "/vsicurl/https://download.geoservice.dlr.de/WSF_EVO/files/WSFevolution_v1_{lon}_{lat}/WSFevolution_v1_{lon}_{lat}.tif"
TRK = "/vsicurl/https://download.geoservice.dlr.de/WSFTRACKER/files/WSF_Tracker_20160701-20260101.tif"
ENV = dict(
    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
    CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
    GDAL_HTTP_TIMEOUT="45",
    GDAL_HTTP_MAX_RETRY="4",
    GDAL_HTTP_RETRY_DELAY="1",
    GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES",
)


def evo_tile_keys_for_bounds(bounds: tuple[float, float, float, float]) -> list[tuple[int, int]]:
    """Return sorted list of 2°x2° WSF Evolution lower-left (lon_even, lat_even) tile keys overlapping bounds."""
    x0, y0, x1, y1 = bounds
    lon0 = int(math.floor(x0 / 2.0) * 2)
    lon1 = int(math.floor((x1 - 1e-12) / 2.0) * 2)
    lat0 = int(math.floor(y0 / 2.0) * 2)
    lat1 = int(math.floor((y1 - 1e-12) / 2.0) * 2)
    return [(lo, la) for lo in range(lon0, lon1 + 2, 2) for la in range(lat0, lat1 + 2, 2)]


def step_to_year(m: int, evo_positive_vals: np.ndarray | None = None) -> float | int:
    """Convert WSF Tracker half-year step m (1..20) and optional WSF Evolution pixels (1985..2015) to land date."""
    m_int = int(m)
    if m_int < 1 or m_int > 20:
        raise ValueError(f"WSF Tracker step out of expected [1, 20] range: {m_int}")
    if m_int == 1 and evo_positive_vals is not None and len(evo_positive_vals) > 0:
        ev = np.sort(evo_positive_vals)
        return int(ev[len(ev) // 2])
    return round(2016.5 + (m_int - 1) / 2.0, 1)


def summarize_wsf_arrays(
    t_vals: np.ndarray, e_vals: np.ndarray
) -> tuple[float | int | None, float, float, float]:
    """Pure array-level age & built-share summary (directly unit-testable on synthetic arrays).
    Returns: (land_first_built_on, built_up_share, after_jan_2025_pct, from_jan_2025_pct)
    where percentages are proportions in [0.0, 1.0].
    """
    n_total = len(t_vals)
    if n_total == 0:
        return (None, 0.0, 0.0, 0.0)
    b = t_vals[t_vals > 0]
    e_pos = e_vals[(e_vals >= 1985) & (e_vals <= 2015)] if len(e_vals) else np.array([], dtype=int)
    built_share = float(len(b) / n_total)
    if len(b) < max(5, 0.1 * n_total):
        return (None, built_share, 0.0, 0.0)
    b_sorted = np.sort(b)
    m = int(b_sorted[len(b_sorted) // 2])
    after_jan_2025 = float((b >= 19).sum() / n_total)  # m=19 (Jul 2025), m=20 (Jan 2026)
    from_jan_2025 = float((b >= 18).sum() / n_total)   # m=18 (Jan 2025), m=19, m=20
    return (step_to_year(m, e_pos), built_share, after_jan_2025, from_jan_2025)


def _fetch_tiles(src: str, boxes: list[tuple[float, float, float, float]], step: int = 512):
    with rasterio.Env(**ENV), rasterio.open(src) as d:
        tr = d.transform
        nrows, ncols = d.height, d.width
        ds_bounds = d.bounds
        W: set[tuple[int, int]] = set()
        for b in boxes:
            # Clip box strictly to dataset bounds so cross-tile polygons never request out-of-range windows
            ix0 = max(b[0], ds_bounds.left + 1e-9)
            iy0 = max(b[1], ds_bounds.bottom + 1e-9)
            ix1 = min(b[2], ds_bounds.right - 1e-9)
            iy1 = min(b[3], ds_bounds.top - 1e-9)
            if ix0 >= ix1 or iy0 >= iy1:
                continue
            w = from_bounds(ix0, iy0, ix1, iy1, tr)
            r0 = max(0, int(math.floor(w.row_off)) // step)
            c0 = max(0, int(math.floor(w.col_off)) // step)
            r1 = min((nrows - 1) // step, int(math.floor(w.row_off + w.height)) // step)
            c1 = min((ncols - 1) // step, int(math.floor(w.col_off + w.width)) // step)
            for r in range(r0, r1 + 1):
                for c in range(c0, c1 + 1):
                    W.add((r, c))

    def rd(k: tuple[int, int]):
        with rasterio.Env(**ENV), rasterio.open(src) as d:
            h = min(step, d.height - k[0] * step)
            w = min(step, d.width - k[1] * step)
            arr = d.read(1, window=Window(k[1] * step, k[0] * step, w, h), boundless=False)
            if arr.shape != (step, step):
                pad = np.zeros((step, step), dtype=arr.dtype)
                pad[: arr.shape[0], : arr.shape[1]] = arr
                arr = pad
            return k, arr

    with ThreadPoolExecutor(8) as ex:
        return tr, ds_bounds, dict(ex.map(rd, sorted(W)))


def _sample_vals(g: shapely.Geometry, tr, ds_bounds, D: dict[tuple[int, int], np.ndarray], step: int = 512) -> np.ndarray:
    tile_poly = sbox(ds_bounds.left, ds_bounds.bottom, ds_bounds.right, ds_bounds.top)
    if not g.intersects(tile_poly):
        return np.array([], dtype=np.int32)
    gc = g.intersection(tile_poly)
    if gc.is_empty:
        return np.array([], dtype=np.int32)
    x0, y0, x1, y1 = gc.bounds
    c0 = max(0, int((x0 - tr.c) / tr.a))
    c1 = int((x1 - tr.c) / tr.a)
    r0 = max(0, int((y1 - tr.f) / tr.e))
    r1 = int((y0 - tr.f) / tr.e)
    c = np.arange(c0, c1 + 1)
    r = np.arange(r0, r1 + 1)
    if len(c) == 0 or len(r) == 0:
        return np.array([], dtype=np.int32)
    cc, rr = np.meshgrid(c, r)
    k = shapely.contains_xy(gc, tr.c + (cc + 0.5) * tr.a, tr.f + (rr + 0.5) * tr.e)
    out = []
    for i, j in zip(rr[k], cc[k]):
        blk = D.get((int(i) // step, int(j) // step))
        if blk is not None:
            out.append(int(blk[int(i) % step, int(j) % step]))
    return np.array(out, dtype=np.int32)


def date_properties(
    G: dict[Any, shapely.Geometry], return_extended: bool = False
) -> dict[Any, tuple]:
    """G: property key -> geometry in EPSG:4326 degrees.
    By default returns key -> (land_first_built_on, built_up_share, after_jan_2025_pct).
    When return_extended=True, returns key -> (land_first_built_on, built_up_share, after_jan_2025_pct, from_jan_2025_pct).
    """
    if not G:
        return {}
    all_boxes = [g.bounds for g in G.values()]
    # Determine all required 2°x2° WSF Evolution tiles dynamically across all geometries
    tile_to_boxes: dict[tuple[int, int], list[tuple[float, float, float, float]]] = {}
    poly_tiles: dict[Any, list[tuple[int, int]]] = {}
    for key, g in G.items():
        tkeys = evo_tile_keys_for_bounds(g.bounds)
        poly_tiles[key] = tkeys
        for tk in tkeys:
            tile_to_boxes.setdefault(tk, []).append(g.bounds)

    evo_caches: dict[tuple[int, int], tuple] = {}
    for tk, tboxes in sorted(tile_to_boxes.items()):
        url = EVO_TEMPLATE.format(lon=tk[0], lat=tk[1])
        evo_caches[tk] = _fetch_tiles(url, tboxes, 512)

    tt, tb_trk, Dt = _fetch_tiles(TRK, all_boxes, 512)

    A: dict[Any, tuple] = {}
    for p, g in G.items():
        t_vals = _sample_vals(g, tt, tb_trk, Dt, 512)
        e_parts = [
            _sample_vals(g, evo_caches[tk][0], evo_caches[tk][1], evo_caches[tk][2], 512)
            for tk in poly_tiles[p]
        ]
        e_vals = np.concatenate(e_parts) if e_parts else np.array([], dtype=np.int32)
        yr, share, after25, from25 = summarize_wsf_arrays(t_vals, e_vals)
        A[p] = (yr, share, after25, from25) if return_extended else (yr, share, after25)
    return A
