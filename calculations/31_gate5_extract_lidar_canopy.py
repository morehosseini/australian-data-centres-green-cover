"""Gate 5 Step 2 — Open Government LiDAR `>3 m` Woody Tree Canopy Extraction (v3.2).

Implements Protocol v3.0 Section 5.2 (Woody Tree Canopy `>3 m` vs Low Green Cover Decomposition):
1. Greater Sydney (`8` NSW study DCs in `wsyd` + `esyd` and all their `5 km` built comparators):
   Area-weighted intersection against NSW DPHI (2022) `Greater_Syd_All_Veg_Canopy_Cover_2022/MapServer/0`
   (`CC BY 4.0`), extracting `Canopy_Percentage` (`>3 m` woody tree canopy), `F_0_3m_Percent` (`0-3 m`
   low vegetation), and `All_Veg_Percentage`.
2. Canberra (`2` ACT study DCs and all `90` `5 km` built comparators):
   Exact cadastral-block spatial match against ACTmapi `ACT_BLOCKS_CANOPY_COVER_2020`
   (`ACT_CANOPY_2020/FeatureServer/2`, `CC BY 4.0`), extracting `F_2020_CANOPY_COVER_PERCENTAGE`.
3. City of Melbourne (`Equinix ME1/ME2` + `14` `melc` `C2Z` comparators inside City of Melbourne):
   Exact polygon-union intersection against City of Melbourne `tree-canopies-2021-urban-forest`
   (`CC BY 4.0`) tree-crown polygons.

All remote queries are snapshotted via `common.py` for offline reproducibility.
Zero Nearmap imagery is ever accessed.

Outputs:
- `results/gate5_lidar_woody_canopy.csv`
- `results/gate5_lidar_summary.json`
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import numpy as np
import requests
import shapely
from shapely import STRtree
from shapely.geometry import mapping, shape

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import importlib
g5_s2 = importlib.import_module("30_gate5_extract_s2")
from common import (
    OUT,
    _read_snap,
    _snap_key,
    _write_snap,
    arcgis_records,
    proj,
    rows,
    save,
)

NSW_UTC_URL = "https://mapprod2.environment.nsw.gov.au/arcgis/rest/services/UHGC/Greater_Syd_All_Veg_Canopy_Cover_2022/MapServer/0/query"
ACT_CAN_URL = "https://services1.arcgis.com/E5n4f1VY84i0xSjy/arcgis/rest/services/ACT_CANOPY_2020/FeatureServer/2/query"
COM_CAN_2021_URL = "https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets/tree-canopies-2021-urban-forest/records"
MELB_BOUNDARY_URL = "https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets/municipal-boundary/exports/geojson"


def fetch_com_canopy_2021_parcel(key: str, geom_wgs84: shapely.Geometry) -> float:
    minx, miny, maxx, maxy = geom_wgs84.bounds
    pad = 0.0001
    poly_wkt = (
        f"POLYGON(({minx-pad:.6f} {miny-pad:.6f},{maxx+pad:.6f} {miny-pad:.6f},"
        f"{maxx+pad:.6f} {maxy+pad:.6f},{minx-pad:.6f} {maxy+pad:.6f},{minx-pad:.6f} {miny-pad:.6f}))"
    )
    where = f"intersects(geo_shape, geom'{poly_wkt}')"
    s_path = _snap_key("com_canopy_2021_g5", {"key": key, "where": where})
    cached = _read_snap(s_path)
    if cached is not None:
        c_geoms = [shape(g) for g in cached["geoms"]]
    else:
        c_geoms = []
        offset = 0
        limit = 100
        while True:
            resp = requests.get(
                COM_CAN_2021_URL,
                params={"where": where, "limit": limit, "offset": offset, "select": "geo_shape"},
                timeout=30,
            )
            resp.raise_for_status()
            js = resp.json()
            res = js.get("results", [])
            for rec in res:
                gs = rec.get("geo_shape")
                if gs and gs.get("geometry"):
                    c_geoms.append(shape(gs["geometry"]))
            if len(res) < limit or offset + limit >= js.get("total_count", 0):
                break
            offset += limit
        _write_snap(
            s_path,
            {"key": key, "url": COM_CAN_2021_URL, "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "geoms": [mapping(g) for g in c_geoms]},
        )
    g_p = proj(geom_wgs84, 7855)
    if not c_geoms:
        return 0.0
    c_u = shapely.make_valid(shapely.union_all([proj(g, 7855) for g in c_geoms]))
    return round(100.0 * g_p.intersection(c_u).area / g_p.area, 3)


def run_lidar_extraction() -> dict[str, Any]:
    print("=== Gate 5 Step 2: Open Government LiDAR `>3 m` Woody Canopy Extraction ===", flush=True)
    vic_g, nsw_g, act_g, dc_geoms = g5_s2.index_all_snapshot_geometries()

    # Load 5 km candidates for active 19 sites
    cands_by_site: dict[str, list[dict[str, Any]]] = {}
    for p in sorted(OUT.glob("national_candidates_*_5km.csv")):
        reg = p.name.replace("national_candidates_", "").replace("_5km.csv", "")
        for r in rows(p):
            if r["site"] in g5_s2.ACTIVE_19_META and r["built"] == "True":
                cands_by_site.setdefault(r["site"], []).append({**r, "_reg": reg})

    lidar_rows: list[dict[str, Any]] = []

    # ---- 1. GREATER SYDNEY (wsyd + esyd: 8 NSW study DCs + comparators) ----
    syd_sites = [s for s, m in g5_s2.ACTIVE_19_META.items() if m["reg"] in ("wsyd", "esyd")]
    syd_unique: dict[str, shapely.Geometry] = {}
    for s in syd_sites:
        syd_unique[f"DC::{s}"] = dc_geoms[s][1]
        for cr in cands_by_site.get(s, []):
            pid = cr["property_id"]
            syd_unique[f"COMP::nsw::{pid}"] = nsw_g[pid]

    # Query NSW 2022 polygons per sub-region (`wsyd` and `esyd`) using tight bbox envelopes
    nsw_mmb_polys: list[tuple[shapely.Geometry, float, float, float]] = []
    seen_oids: set[int] = set()
    for reg_key in ("wsyd", "esyd"):
        r_sites = [s for s in syd_sites if g5_s2.ACTIVE_19_META[s]["reg"] == reg_key]
        r_geoms = [dc_geoms[s][1] for s in r_sites] + [
            nsw_g[cr["property_id"]] for s in r_sites for cr in cands_by_site.get(s, [])
        ]
        minx, miny, maxx, maxy = shapely.union_all(r_geoms).bounds
        env = f"{minx - 0.005:.5f},{miny - 0.005:.5f},{maxx + 0.005:.5f},{maxy + 0.005:.5f}"
        print(f"1. Querying NSW 2022 Greater Sydney Canopy/All_Veg for `{reg_key}` (bbox={env})...", flush=True)
        feats = arcgis_records(
            NSW_UTC_URL,
            {
                "geometry": env,
                "geometryType": "esriGeometryEnvelope",
                "inSR": 4326,
                "spatialRel": "esriSpatialRelIntersects",
                "where": "MMB_CAT IN ('Industrial','Commercial','Other') OR LZN_CODE IN ('IN1','IN2','IN3','E3','E4','E5','B5','B6','B7')",
                "outFields": "OBJECTID,Canopy_Percentage,F_0_3m_Percent,All_Veg_Percentage",
                "returnGeometry": "true",
            },
            verify_count=True,
        )
        print(f"   Retrieved {len(feats)} NSW 2022 meshblock polygons for `{reg_key}`.", flush=True)
        for f in feats:
            oid = int(f["properties"]["OBJECTID"])
            if oid in seen_oids or not f.get("geometry"):
                continue
            seen_oids.add(oid)
            pr = f["properties"]
            can = float(pr["Canopy_Percentage"]) if pr.get("Canopy_Percentage") is not None else float("nan")
            low = float(pr["F_0_3m_Percent"]) if pr.get("F_0_3m_Percent") is not None else float("nan")
            allv = float(pr["All_Veg_Percentage"]) if pr.get("All_Veg_Percentage") is not None else float("nan")
            if np.isfinite(can):
                nsw_mmb_polys.append((proj(shape(f["geometry"]), 7856), can, low, allv))

    nsw_tree = STRtree([g for g, _, _, _ in nsw_mmb_polys])
    syd_vals: dict[str, dict[str, Any]] = {}
    for ukey, gwgs in syd_unique.items():
        gp = proj(gwgs, 7856)
        hits = nsw_tree.query(gp, predicate="intersects")
        w_tot = 0.0
        can_acc = 0.0
        low_acc = 0.0
        all_acc = 0.0
        for idx in hits:
            mg, c_v, l_v, a_v = nsw_mmb_polys[int(idx)]
            ia = gp.intersection(mg).area
            if ia > 0:
                w_tot += ia
                can_acc += ia * c_v
                low_acc += ia * (l_v if np.isfinite(l_v) else 0.0)
                all_acc += ia * (a_v if np.isfinite(a_v) else c_v)
        cov = w_tot / gp.area if gp.area > 0 else 0.0
        if cov >= 0.70 and w_tot > 0:
            syd_vals[ukey] = {
                "lidar_source": "NSW_DPHI_2022_MMB",
                "coverage_frac": round(cov, 4),
                "woody_canopy_gt3m_pct": round(can_acc / w_tot, 3),
                "low_veg_0_3m_pct": round(low_acc / w_tot, 3),
                "all_veg_lidar_pct": round(all_acc / w_tot, 3),
            }

    for s in sorted(syd_sites):
        m = g5_s2.ACTIVE_19_META[s]
        dc_pid = dc_geoms[s][0]
        dv = syd_vals.get(f"DC::{s}")
        if dv:
            lidar_rows.append({"site": s, "state": m["state"], "operator": m["operator"], "role": "dc", "property_id": dc_pid, "built_overture_strict": "True", **dv})
        for cr in cands_by_site.get(s, []):
            pid = cr["property_id"]
            cv = syd_vals.get(f"COMP::nsw::{pid}")
            if cv:
                lidar_rows.append({"site": s, "state": m["state"], "operator": m["operator"], "role": "comparator", "property_id": pid, "built_overture_strict": cr["built_overture_strict"], **cv})

    # ---- 2. CANBERRA ACT (CDC Fyshwick + Equinix CA1 + comparators) ----
    print("2. Querying ACTmapi `ACT_BLOCKS_CANOPY_COVER_2020` for Canberra study DCs & comparators...", flush=True)
    act_feats = arcgis_records(
        ACT_CAN_URL,
        {
            "where": "LAND_USE_ZONE_CODE_ID IN ('IZ1','IZ2')",
            "outFields": "OBJECTID,DIVISION_NAME,SECTION,BLOCK,F_2020_CANOPY_COVER_PERCENTAGE",
            "returnGeometry": "true",
        },
        verify_count=True,
    )
    act_can_polys: list[tuple[shapely.Geometry, float]] = []
    for f in act_feats:
        if not f.get("geometry"):
            continue
        v = f["properties"].get("F_2020_CANOPY_COVER_PERCENTAGE")
        if v is not None:
            act_can_polys.append((proj(shape(f["geometry"]), 7855), float(v)))
    raw_max_act = max((v for _, v in act_can_polys), default=100.0)
    act_scale = 100.0 if raw_max_act <= 1.0 else 1.0
    act_tree = STRtree([g for g, _ in act_can_polys])

    def _act_canopy_for_geom(gwgs: shapely.Geometry) -> dict[str, Any] | None:
        gp = proj(gwgs, 7855)
        hits = act_tree.query(gp, predicate="intersects")
        w_tot = 0.0
        acc = 0.0
        for idx in hits:
            bg, cv = act_can_polys[int(idx)]
            ia = gp.intersection(bg).area
            if ia > 0:
                w_tot += ia
                acc += ia * (cv * act_scale)
        cov = w_tot / gp.area if gp.area > 0 else 0.0
        if cov >= 0.70 and w_tot > 0:
            return {
                "lidar_source": "ACT_2020_Block_LiDAR",
                "coverage_frac": round(cov, 4),
                "woody_canopy_gt3m_pct": round(acc / w_tot, 3),
                "low_veg_0_3m_pct": None,
                "all_veg_lidar_pct": None,
            }
        return None

    for s in ("CDC Fyshwick", "Equinix CA1"):
        m = g5_s2.ACTIVE_19_META[s]
        dc_pid, dc_g = dc_geoms[s]
        dv = _act_canopy_for_geom(dc_g)
        if dv:
            lidar_rows.append({"site": s, "state": m["state"], "operator": m["operator"], "role": "dc", "property_id": dc_pid, "built_overture_strict": "True", **dv})
        for cr in cands_by_site.get(s, []):
            pid = cr["property_id"]
            cv = _act_canopy_for_geom(act_g[pid])
            if cv:
                lidar_rows.append({"site": s, "state": m["state"], "operator": m["operator"], "role": "comparator", "property_id": pid, "built_overture_strict": cr["built_overture_strict"], **cv})

    # ---- 3. CITY OF MELBOURNE (`Equinix ME1/ME2` + City of Melbourne comparators) ----
    print("3. Querying City of Melbourne `tree-canopies-2021-urban-forest` for `Equinix ME1/ME2` catchment...", flush=True)
    s_muni = _snap_key("melb_muni", {"url": MELB_BOUNDARY_URL})
    muni_cached = _read_snap(s_muni)
    muni_proj = proj(shapely.make_valid(shapely.union_all([shape(f["geometry"]) for f in muni_cached["features"]])), 7855)

    me_tasks: list[tuple[str, str, str, shapely.Geometry]] = []  # (role, pid, strict, gwgs)
    me_pid, me_g = dc_geoms["Equinix ME1/ME2"]
    me_tasks.append(("dc", me_pid, "True", me_g))
    for cr in cands_by_site.get("Equinix ME1/ME2", []):
        pid = cr["property_id"]
        cg = vic_g[pid]
        cp = proj(cg, 7855)
        # Only query parcels predominantly inside City of Melbourne boundary (where CoM canopy coverage exists)
        if cp.intersection(muni_proj).area >= 0.80 * cp.area:
            me_tasks.append(("comparator", pid, cr["built_overture_strict"], cg))

    with ThreadPoolExecutor(6) as ex:
        futs = [(role, pid, st, ex.submit(fetch_com_canopy_2021_parcel, f"melc_{pid}", g)) for role, pid, st, g in me_tasks]
        for role, pid, st, fut in futs:
            val = fut.result()
            lidar_rows.append({
                "site": "Equinix ME1/ME2",
                "state": "VIC",
                "operator": "Equinix",
                "role": role,
                "property_id": pid,
                "built_overture_strict": st,
                "lidar_source": "CoM_Tree_Canopies_2021",
                "coverage_frac": 1.0,
                "woody_canopy_gt3m_pct": val,
                "low_veg_0_3m_pct": None,
                "all_veg_lidar_pct": None,
            })

    save("gate5_lidar_woody_canopy.csv", lidar_rows)

    # Summarise per-site LiDAR woody canopy (strict Overture primary pool)
    site_summaries = []
    for s in sorted(set(r["site"] for r in lidar_rows)):
        dc_r = [r for r in lidar_rows if r["site"] == s and r["role"] == "dc"]
        comp_strict = [r for r in lidar_rows if r["site"] == s and r["role"] == "comparator" and r["built_overture_strict"] == "True"]
        if not dc_r or not comp_strict:
            continue
        dc_c = float(dc_r[0]["woody_canopy_gt3m_pct"])
        c_arr = np.array([float(r["woody_canopy_gt3m_pct"]) for r in comp_strict], dtype=float)
        rank = 100.0 * (float((c_arr < dc_c).sum()) + 0.5 * float((c_arr == dc_c).sum())) / len(c_arr)
        row_sum: dict[str, Any] = {
            "site": s,
            "state": dc_r[0]["state"],
            "operator": dc_r[0]["operator"],
            "lidar_source": dc_r[0]["lidar_source"],
            "n_comp_strict": len(comp_strict),
            "dc_woody_canopy_pct": round(dc_c, 2),
            "comp_median_woody_canopy_pct": round(float(np.median(c_arr)), 2),
            "diff_woody_pp": round(dc_c - float(np.median(c_arr)), 2),
            "woody_percentile_rank": round(rank, 1),
        }
        if dc_r[0]["low_veg_0_3m_pct"] is not None:
            dc_l = float(dc_r[0]["low_veg_0_3m_pct"])
            l_arr = np.array([float(r["low_veg_0_3m_pct"]) for r in comp_strict if r["low_veg_0_3m_pct"] is not None], dtype=float)
            row_sum["dc_low_0_3m_pct"] = round(dc_l, 2)
            row_sum["comp_median_low_0_3m_pct"] = round(float(np.median(l_arr)), 2)
            row_sum["diff_low_0_3m_pp"] = round(dc_l - float(np.median(l_arr)), 2)
        site_summaries.append(row_sum)

    out_sum = {
        "executed_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "n_sites_with_open_lidar": len(site_summaries),
        "n_rows_saved": len(lidar_rows),
        "site_summaries": site_summaries,
        "pooled_median_diff_woody_pp": round(float(np.median([x["diff_woody_pp"] for x in site_summaries])), 2) if site_summaries else None,
        "pooled_mean_woody_rank": round(float(np.mean([x["woody_percentile_rank"] for x in site_summaries])), 2) if site_summaries else None,
    }
    (OUT / "gate5_lidar_summary.json").write_text(json.dumps(out_sum, indent=2) + "\n", encoding="utf-8")
    print("\n=== GATE 5 LIDAR WOODY CANOPY SUMMARY ===", flush=True)
    print(json.dumps(out_sum, indent=2), flush=True)
    return out_sum


if __name__ == "__main__":
    run_lidar_extraction()
