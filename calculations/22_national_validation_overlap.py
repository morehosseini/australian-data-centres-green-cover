"""Melbourne Check 1 Validation Property Overlap Audit (Hardened v3.0 — fixes F3 / P1-REP-06).
Identifies all Industrial 1-3 and Commercial 2 properties >= 1 ha inside the City of Melbourne that have ZERO overlap
with ANY 3-source Victorian data centre OR ANY potentially eligible Victorian study comparator pool.
Fixes over Draft 2:
1. Excludes ALL Victorian data-centre footprints from `dc_exclusion_footprints.geojson` (not just Barns `TRACKER` pins).
2. Evaluates dominant-area zone eligibility (`>= 50%` of parcel area inside `IN1Z`/`IN2Z`/`IN3Z`/`C2Z`) and deterministic
   `min(prop_pfi)` strata deduplication.
3. Eliminates hardcoded `DROP` leakage risk by defaulting to conservative `all_tested` exclusion (excluding comparators
   of ALL 14 tested VIC sites in `national_candidates_mel*_5km.csv`), while also reporting active-pool counts
   (`likely_or_possible` and `likely_only`) transparently and saving the leak-free validation list to
   `results/melbourne_validation_properties.csv` and `results/22_log.txt`.
Zero imagery and zero vegetation are opened.
"""
from __future__ import annotations

import datetime as dt
import json
from concurrent.futures import ThreadPoolExecutor

import requests
import shapely
from shapely import STRtree
from shapely.geometry import shape

from build_dc_exclusion_register import build_register
from common import (
    DC_EXCLUSION_GEOJSON,
    OUT,
    _read_snap,
    _snap_key,
    _write_snap,
    box,
    m2_per_deg2,
    proj,
    rows,
    save,
    wfs,
)

MELB_BOUNDARY_URL = "https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets/municipal-boundary/exports/geojson"
EXCLUDED_WORKS_SITES = {"NEXTDC M2", "NEXTDC M3", "CDC Brooklyn", "STACK MEL01"}


def load_melbourne_boundary() -> shapely.Geometry:
    s_path = _snap_key("melb_muni", {"url": MELB_BOUNDARY_URL})
    cached = _read_snap(s_path)
    if cached is None:
        resp = requests.get(MELB_BOUNDARY_URL, timeout=45)
        resp.raise_for_status()
        js = resp.json()
        _write_snap(
            s_path,
            {"url": MELB_BOUNDARY_URL, "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "features": js["features"]},
        )
        feats = js["features"]
    else:
        feats = cached["features"]
    return shapely.make_valid(shapely.union_all([shape(f["geometry"]) for f in feats]))


def run_validation_overlap() -> list[dict]:
    if not DC_EXCLUSION_GEOJSON.exists():
        build_register()
    fc = json.loads(DC_EXCLUSION_GEOJSON.read_text(encoding="utf-8"))
    vic_dc_polys = [
        proj(shape(f["geometry"]), 7855).buffer(25.0)
        for f in fc["features"]
        if f["properties"].get("state") == "VIC" and f.get("geometry")
    ]
    dc_tree = STRtree(vic_dc_polys)

    M_wgs = load_melbourne_boundary()
    M_proj = proj(M_wgs, 7855)
    x0, y0, x1, y1 = M_wgs.bounds
    n_grid = 5
    dx, dy = (x1 - x0) / n_grid, (y1 - y0) / n_grid
    B = [box(y0 + i * dy, x0 + k * dx, dy, dx) for i in range(n_grid) for k in range(n_grid)]
    local_m2 = m2_per_deg2(0.5 * (y0 + y1))

    with ThreadPoolExecutor(8) as ex:
        P_batches = list(
            ex.map(
                lambda b: wfs(
                    "v_property_mp",
                    b + f" AND area(geom)>{8500.0 / local_m2:.4e} AND prop_status='A'",
                    "prop_pfi",
                    "prop_pfi,geom",
                ),
                B,
            )
        )
        Z_batches = list(
            ex.map(
                lambda b: wfs("plan_zone", b + " AND (zone_code LIKE 'IN%' OR zone_code='C2Z')", "pfi", "pfi,zone_code,geom"),
                B,
            )
        )

    Z_proj_map = {}
    for F in Z_batches:
        for f in F:
            zpfi = str(f["properties"]["pfi"])
            if zpfi not in Z_proj_map and f.get("geometry"):
                Z_proj_map[zpfi] = (f["properties"]["zone_code"], proj(shape(f["geometry"]), 7855))
    Z_list = list(Z_proj_map.values())
    z_tree = STRtree([g for _, g in Z_list])

    # Deduplicate strata properties deterministically by projected centroid + area
    U: dict[tuple[int, int, int], dict] = {}
    for F in P_batches:
        for f in F:
            if not f.get("geometry"):
                continue
            pfi = str(f["properties"]["prop_pfi"])
            g_wgs = shapely.make_valid(shape(f["geometry"]))
            g_p = proj(g_wgs, 7855)
            if g_p.area < 10000.0:
                continue
            if g_p.intersection(M_proj).area < 0.50 * g_p.area:
                continue
            z_hits = z_tree.query(g_p, predicate="intersects")
            if len(z_hits) == 0:
                continue
            z_union = shapely.union_all([Z_list[idx][1] for idx in z_hits])
            if z_union.intersection(g_p).area < 0.50 * g_p.area:
                continue
            # Dominant zone label
            dom_zone = max((Z_list[idx] for idx in z_hits), key=lambda item: item[1].intersection(g_p).area)[0]
            key = (round(g_p.centroid.x), round(g_p.centroid.y), round(g_p.area))
            if key not in U:
                U[key] = dict(pfis={pfi}, min_pfi=pfi, geom_proj=g_p, area_ha=round(g_p.area / 1e4, 3), zone=dom_zone)
            else:
                U[key]["pfis"].add(pfi)
                if pfi < U[key]["min_pfi"]:
                    U[key]["min_pfi"] = pfi

    # Build comparator lookup across ALL tested VIC sites (zero hardcoded DROP)
    comp_all: dict[str, set[str]] = {}
    for part in ("melw", "melc", "mele"):
        c_path = OUT / f"national_candidates_{part}_5km.csv"
        if not c_path.exists():
            continue
        for c in rows(c_path):
            if c["built"] == "True":
                comp_all.setdefault(str(c["property_id"]), set()).add(c["site"])

    out_rows = []
    n_is_dc = 0
    n_hit_all = 0
    n_hit_active = 0
    for key in sorted(U.keys(), key=lambda k: U[k]["min_pfi"]):
        rec = U[key]
        g_p = rec["geom_proj"]
        is_dc = len(dc_tree.query(g_p, predicate="intersects")) > 0
        hit_sites_all = set().union(*(comp_all.get(p, set()) for p in rec["pfis"]))
        hit_sites_active = hit_sites_all - EXCLUDED_WORKS_SITES
        hit_without_cawley = hit_sites_active - {"Microsoft Cawley Road"}

        if is_dc:
            n_is_dc += 1
        if hit_sites_all:
            n_hit_all += 1
        if hit_sites_active:
            n_hit_active += 1

        out_rows.append(
            dict(
                property_pfi=rec["min_pfi"],
                all_strata_pfis=";".join(sorted(rec["pfis"])),
                zone=rec["zone"],
                area_ha=rec["area_ha"],
                is_registered_dc=is_dc,
                in_any_tested_comparator_pool=bool(hit_sites_all),
                in_active_comparator_pool=bool(hit_sites_active),
                overlapping_sites=";".join(sorted(hit_sites_all)),
                free_strict_all_14_sites=(not is_dc and not hit_sites_all),
                free_active_10_sites=(not is_dc and not hit_sites_active),
                free_if_cawley_excluded=(not is_dc and not hit_without_cawley),
            )
        )

    save("melbourne_validation_properties.csv", out_rows)
    strict_free = sum(r["free_strict_all_14_sites"] for r in out_rows)
    active_free = sum(r["free_active_10_sites"] for r in out_rows)
    no_cawley_free = sum(r["free_if_cawley_excluded"] for r in out_rows)

    lines = [
        f"City of Melbourne IN1-3/C2Z properties >= 1 ha (deduplicated): {len(out_rows)}",
        f"Excluded as 3-source registered Data Centres (25 m parcel buffer): {n_is_dc}",
        f"Overlapping ANY of 14 tested VIC comparator pools: {n_hit_all} -> STRICT zero-leakage validation properties: {strict_free}",
        f"Overlapping active (likely+possible) VIC comparator pools: {n_hit_active} -> Active-pool free validation properties: {active_free}",
        f"Free validation properties if Microsoft Cawley Road also drops out: {no_cawley_free}",
    ]
    txt = "\n".join(lines)
    print(txt, flush=True)
    (OUT / "22_log.txt").write_text(txt + "\n", encoding="utf-8")
    return out_rows


if __name__ == "__main__":
    run_validation_overlap()
