"""Deterministic QGIS Position Generator for Paper 2 (Nearmap Street-Edge, Roof, and Paving Study) — v3.0.
Implements P2-REP-03, P2-RPT-04, and P2-RPT-05:
1. Street-edge stations (Part 1):
   - Evaluates ALL constituent polygons of Polygon and MultiPolygon parcels in deterministic clockwise exterior order.
   - Identifies public street-facing segments (8 m outward normal inside official public road-reserve polygon AND within
     40 m of an eligible non-freeway public road centreline).
   - Concatenates disconnected street-edge segments along cumulative street-frontage arclength L_total with ONE continuous
     seeded random start u0 in [0, spacing), adjusting spacing = clip_spacing(L_total) so station count is STRICTLY in
     [30, 100] whenever L_total >= 20 m (2.0 m nominal spacing for 60..200 m; L/30 for 20..60 m; L/100 for >200 m).
   - Computes vertex-bisector smoothed inward unit normals (+/- 1.0 m chord bisector) and clips each 10.0 m inward
     transect against the property polygon so narrow corners never invert or cross outside the parcel.
2. Roof & open-ground points (Part 2):
   - Partitions the property interior into STRICTLY n_points (default 200) equal-area spatial cells via recursive
     balanced KD-partitioning on a fine interior lattice, placing exactly one seeded random interior point per cell.
Zero imagery is opened.
"""
from __future__ import annotations

import hashlib
import math
from typing import Any

import numpy as np
import shapely
from shapely.geometry import LineString, MultiPolygon, Point, Polygon


def seed_for_property(property_id: str, salt: str = "paper2_v3_positions") -> int:
    digest = hashlib.sha256(f"{salt}:{property_id}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


def exterior_rings_clockwise(g: shapely.Geometry) -> list[shapely.LinearRing]:
    """Return all constituent exterior rings oriented clockwise, sorted deterministically by (-area, minx, miny)."""
    g_valid = shapely.make_valid(g)
    polys: list[Polygon] = []
    if isinstance(g_valid, Polygon):
        polys = [g_valid]
    elif isinstance(g_valid, MultiPolygon):
        polys = list(g_valid.geoms)
    elif hasattr(g_valid, "geoms"):
        polys = [p for p in g_valid.geoms if isinstance(p, Polygon)]
    polys = [p for p in polys if not p.is_empty and p.area > 1.0]
    polys.sort(key=lambda p: (-round(p.area, 3), round(p.bounds[0], 3), round(p.bounds[1], 3)))
    rings: list[shapely.LinearRing] = []
    for p in polys:
        # orient(p, sign=-1.0) makes exterior ring clockwise
        p_cw = shapely.ops.orient(p, sign=-1.0) if hasattr(shapely, "ops") else Polygon(
            list(p.exterior.coords)[::-1] if p.exterior.is_ccw else list(p.exterior.coords)
        )
        rings.append(p_cw.exterior)
    return rings


def _bisector_outward_normal(
    g: shapely.Geometry, ring: shapely.LinearRing, s_pos: float, delta: float = 1.0
) -> tuple[np.ndarray, np.ndarray]:
    """Return boundary point a=(x,y) and smoothed outward unit normal n_out=(nx,ny) using +/- delta bisector."""
    L = ring.length
    p0 = shapely.get_coordinates(ring.interpolate((s_pos - delta) % L))[0]
    pa = shapely.get_coordinates(ring.interpolate(s_pos % L))[0]
    p1 = shapely.get_coordinates(ring.interpolate((s_pos + delta) % L))[0]

    t1 = pa - p0
    t2 = p1 - pa
    n1 = np.linalg.norm(t1)
    n2 = np.linalg.norm(t2)
    t1 = t1 / n1 if n1 > 1e-9 else np.array([1.0, 0.0])
    t2 = t2 / n2 if n2 > 1e-9 else t1
    t_avg = t1 + t2
    nt = np.linalg.norm(t_avg)
    if nt < 1e-9:
        # Hairpin 180-deg turn fallback: use t2 normal
        t_unit = t2
    else:
        t_unit = t_avg / nt

    # For a clockwise ring, outward normal is (-ty, tx); verify empirically against g interior
    n_cand = np.array([-t_unit[1], t_unit[0]], dtype=float)
    eps = 0.25
    out_test = shapely.contains_xy(g, pa[0] + eps * n_cand[0], pa[1] + eps * n_cand[1])
    in_test = shapely.contains_xy(g, pa[0] - eps * n_cand[0], pa[1] - eps * n_cand[1])
    if out_test and not in_test:
        n_cand = -n_cand
    return pa, n_cand


def extract_street_segments(
    g: shapely.Geometry,
    road_reserve_tree: shapely.STRtree | None,
    road_line_tree: shapely.STRtree | None,
    probe_Step: float = 1.0,
    outward_probe_m: float = 8.0,
    max_road_dist_m: float = 40.0,
) -> tuple[float, list[tuple[shapely.LinearRing, float, float]]]:
    """Identify street-facing intervals (ring, s_start, s_end) across all constituent exterior rings of g.
    If road_reserve_tree is None (unit-test geometry mode where specified rings/edges face street), all exterior
    segments not facing another part of g are returned unless filtered.
    """
    rings = exterior_rings_clockwise(g)
    segments: list[tuple[shapely.LinearRing, float, float]] = []
    total_len = 0.0

    for ring in rings:
        L = ring.length
        if L < 2.0:
            continue
        n_steps = max(1, int(round(L / probe_Step)))
        step = L / n_steps
        mids = (np.arange(n_steps) + 0.5) * step
        a = shapely.get_coordinates(shapely.line_interpolate_point(ring, mids))
        p_prev = shapely.get_coordinates(shapely.line_interpolate_point(ring, (mids - 0.5) % L))
        p_next = shapely.get_coordinates(shapely.line_interpolate_point(ring, (mids + 0.5) % L))
        v = p_next - p_prev
        v /= np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]
        n_out = np.column_stack([-v[:, 1], v[:, 0]])
        # Ensure n_out points outside g
        flip = shapely.contains_xy(g, a[:, 0] + 0.25 * n_out[:, 0], a[:, 1] + 0.25 * n_out[:, 1])
        n_out[flip] *= -1.0

        o_pts = shapely.points(a + outward_probe_m * n_out)
        ok = ~shapely.contains(g, o_pts)

        if road_reserve_tree is not None:
            hit_res = np.zeros(n_steps, dtype=bool)
            q_idx = road_reserve_tree.query(o_pts, predicate="intersects")
            if q_idx.shape[1] > 0:
                hit_res[q_idx[0]] = True
            ok &= hit_res

        if road_line_tree is not None:
            hit_rd = np.zeros(n_steps, dtype=bool)
            near_idx, _ = road_line_tree.query_nearest(o_pts, max_distance=max_road_dist_m, all_matches=False)
            if len(near_idx) > 0:
                hit_rd[near_idx] = True
            ok &= hit_rd

        # Merge contiguous True probe intervals
        in_run = False
        s0 = 0.0
        for idx, flag in enumerate(ok):
            if flag and not in_run:
                s0 = idx * step
                in_run = True
            elif not flag and in_run:
                s1 = idx * step
                segments.append((ring, s0, s1))
                total_len += s1 - s0
                in_run = False
        if in_run:
            segments.append((ring, s0, L))
            total_len += L - s0

    return total_len, segments


def generate_street_stations(
    g: shapely.Geometry,
    property_id: str,
    road_reserve_tree: shapely.STRtree | None = None,
    road_line_tree: shapely.STRtree | None = None,
    transect_depth_m: float = 10.0,
) -> dict[str, Any]:
    """Generate concatenated clockwise street-edge stations (strictly 30..100 when street_edge_m >= 20 m)
    and clipped inward 10 m transects.
    """
    L_total, segments = extract_street_segments(g, road_reserve_tree, road_line_tree)
    if L_total < 20.0:
        return {"property_id": property_id, "street_edge_m": round(L_total, 1), "n_stations": 0, "stations": []}

    # Target station count: round(L_total / 2.0) clamped strictly to [30, 100]
    n_target = int(np.clip(int(round(L_total / 2.0)), 30, 100))
    spacing = L_total / n_target
    rng = np.random.default_rng(seed_for_property(property_id, "street_stations_v3"))
    u0 = float(rng.uniform(0.0, spacing))
    arclengths = sorted(((u0 + k * spacing) % L_total) for k in range(n_target))

    # Map cumulative arclength -> (ring, local_s)
    cum = 0.0
    seg_table = []
    for ring, s0, s1 in segments:
        seg_len = s1 - s0
        seg_table.append((cum, cum + seg_len, ring, s0))
        cum += seg_len

    stations: list[dict[str, Any]] = []
    seg_idx = 0
    for st_num, u in enumerate(arclengths, start=1):
        while seg_idx < len(seg_table) - 1 and u >= seg_table[seg_idx][1]:
            seg_idx += 1
        c0, _c1, ring, s0 = seg_table[seg_idx]
        local_s = s0 + (u - c0)
        pa, n_out = _bisector_outward_normal(g, ring, local_s, delta=1.0)
        n_in = -n_out
        p_end_raw = pa + transect_depth_m * n_in
        raw_line = LineString([tuple(pa), tuple(p_end_raw)])
        clipped = raw_line.intersection(g)

        # Extract the continuous inward segment starting at boundary point pa
        eff_len = 0.0
        end_pt = pa
        if not clipped.is_empty:
            parts = [clipped] if isinstance(clipped, LineString) else [
                ln for ln in getattr(clipped, "geoms", []) if isinstance(ln, LineString)
            ]
            pt_a = Point(pa[0], pa[1])
            touching = [ln for ln in parts if ln.distance(pt_a) < 0.05]
            chosen = max(touching or parts, key=lambda ln: ln.length) if (touching or parts) else None
            if chosen is not None and chosen.length > 0:
                eff_len = float(chosen.length)
                coords = list(chosen.coords)
                end_pt = np.array(coords[-1] if Point(coords[0]).distance(pt_a) <= Point(coords[-1]).distance(pt_a) else coords[0])

        stations.append(
            dict(
                station_id=st_num,
                cum_frontage_m=round(u, 2),
                x_boundary=round(float(pa[0]), 3),
                y_boundary=round(float(pa[1]), 3),
                nx_inward=round(float(n_in[0]), 5),
                ny_inward=round(float(n_in[1]), 5),
                x_inward_end=round(float(end_pt[0]), 3),
                y_inward_end=round(float(end_pt[1]), 3),
                max_inward_m=round(eff_len, 2),
                corner_clipped=eff_len < (transect_depth_m - 0.05),
            )
        )

    assert 30 <= len(stations) <= 100, f"Station count out of [30, 100] bounds: {len(stations)}"
    return {
        "property_id": property_id,
        "street_edge_m": round(L_total, 1),
        "spacing_m": round(spacing, 3),
        "n_stations": len(stations),
        "stations": stations,
    }


def partition_equal_area_cells(interior_xy: np.ndarray, n_cells: int) -> list[np.ndarray]:
    """Recursively partition M interior lattice coordinates (M, 2) into strictly n_cells equal-size spatial cells."""
    if n_cells <= 1:
        return [interior_xy]
    if len(interior_xy) < n_cells:
        raise ValueError(f"Lattice too coarse ({len(interior_xy)} pixels) for {n_cells} cells.")
    n_left = n_cells // 2
    n_right = n_cells - n_left
    spread_x = float(interior_xy[:, 0].max() - interior_xy[:, 0].min())
    spread_y = float(interior_xy[:, 1].max() - interior_xy[:, 1].min())
    primary = 0 if spread_x >= spread_y else 1
    secondary = 1 - primary
    order = np.lexsort((interior_xy[:, secondary], interior_xy[:, primary]))
    sorted_xy = interior_xy[order]
    cut = int(round(len(sorted_xy) * n_left / n_cells))
    cut = max(n_left, min(len(sorted_xy) - n_right, cut))
    return partition_equal_area_cells(sorted_xy[:cut], n_left) + partition_equal_area_cells(sorted_xy[cut:], n_right)


def build_interior_lattice(g: shapely.Geometry, min_pixels_per_cell: int = 25, max_cells: int = 400) -> tuple[np.ndarray, float]:
    """Create an interior square lattice inside projected polygon g with guaranteed >= min_pixels_per_cell * max_cells points."""
    x0, y0, x1, y1 = g.bounds
    target_pixels = max(12000, min_pixels_per_cell * max_cells)
    step = min(1.0, math.sqrt(max(g.area, 1.0) / target_pixels))
    xs = np.arange(x0 + 0.5 * step, x1, step)
    ys = np.arange(y0 + 0.5 * step, y1, step)
    X, Y = np.meshgrid(xs, ys)
    shapely.prepare(g)
    mask = shapely.contains_xy(g, X, Y)
    xy = np.column_stack([X[mask], Y[mask]])
    return xy, step


def sample_equal_cell_points(
    g: shapely.Geometry,
    n_points: int = 200,
    seed: int = 11,
    precomputed_cells: list[np.ndarray] | None = None,
    cell_step: float = 1.0,
) -> np.ndarray:
    """Draw strictly n_points stratified random interior points (one per equal-area cell), guaranteed 100% inside g."""
    rng = np.random.default_rng(seed)
    if precomputed_cells is None:
        xy, cell_step = build_interior_lattice(g, max_cells=n_points)
        precomputed_cells = partition_equal_area_cells(xy, n_points)
    assert len(precomputed_cells) == n_points

    chosen = np.empty((n_points, 2), dtype=float)
    for idx, cell_xy in enumerate(precomputed_cells):
        base = cell_xy[int(rng.integers(0, len(cell_xy)))]
        jitter = rng.uniform(-0.45 * cell_step, 0.45 * cell_step, size=2)
        cand = base + jitter
        if shapely.contains_xy(g, cand[0], cand[1]):
            chosen[idx] = cand
        else:
            chosen[idx] = base
    return chosen
