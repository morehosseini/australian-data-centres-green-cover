"""Gate 5 Step 1 — Automated 3-Season Sentinel-2 Extraction for Study Data Centres & Comparators (v3.2).

Prerequisites (Verified):
- Gate 2 90-parcel audit completed (`audit_90_summary.json`: `promote_strict_triggered = True`)
- Gate 3 OSF pre-registration locked (`https://osf.io/8uw7q/overview`)
- Gate 4 multi-city non-study validation passed (`gate4_check_report.json`: `gate5_unlocked = True`)

Strictly uses:
- Frozen cadastral parcel geometries reconstructed offline from `SNAPSHOTS` (0 missing parcels).
- `s2_extractor.extract_parcels_batch_sentinel2` (authoritative embedded GeoTIFF `scales`/`offsets`,
  `analysis_inference.build_sentinel2_valid_mask` with 20 m cloud dilation, water mask, static
  bright-roof override, exact polygon-pixel intersection weights, and >= 90% parcel clear-area gate).
- Locked Gate 4 pure physical Gutman-Ignatov endmembers (`NDVI_0 = 0.03760`, `NDVI_inf = 0.84535`),
  plus `Fold A` pixel-clamped opt (`0.07500 / 0.60000`) for sensitivity checks.
- All 3 compulsory seasons:
  1. `summer_2025_26` (`2025-12-01..2026-02-28`, min 5 valid dates) — Primary
  2. `spring_2025` (`2025-09-01..2025-11-30`, min 3 valid dates) — Phenology / D4 check
  3. `summer_2024_25` (`2024-12-01..2025-02-28`, min 5 valid dates) — Prior-year stability

Also extracts:
- Merged contiguous campuses `Digital Realty MEL10+11` and `Digital Realty SYD10+11` (for Tier-1 `S4`).
- All 10 km fallback comparators (`Vocus Mitcham`, `CDC Fyshwick`, `Equinix SY7`) for `D1` similar-age checks.

Outputs:
- `results/gate5_unique_parcels_s2.csv`
- `results/gate5_sentinel2_parcel_medians.csv` (exact input schema for `run_paper1_analysis.py --stage gate5`)
- `results/gate5_merged_campuses_s2.csv` (for `S4`)
- `results/gate5_10km_fallback_s2.csv` (for `D1` 10 km fallbacks)
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import pathlib
import sys
from typing import Any

import numpy as np
import shapely
from shapely.geometry import Point, shape

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import importlib
n16 = importlib.import_module("16_national_neighbours")
import s2_extractor as S2
from common import OUT, SNAPSHOTS, proj, rows, save

# Locked 19 clean operating study data centres (15 likely + 4 clean possible;
# AirTrunk MEL1, Equinix SY9x, Microsoft Cawley Rd excluded conservatively per Decision Log §2.2)
ACTIVE_19_META: dict[str, dict[str, Any]] = {
    # VIC (8)
    "Digital Realty MEL10":     {"reg": "melw", "state": "VIC", "operator": "Digital Realty", "zone": "IN1Z", "zone_group": "industrial", "tier": "likely",   "v11_orig": True,  "land_yr": 2008.0, "brownfield": False, "open_yr": 2012},
    "Digital Realty MEL11":     {"reg": "melw", "state": "VIC", "operator": "Digital Realty", "zone": "IN1Z", "zone_group": "industrial", "tier": "likely",   "v11_orig": True,  "land_yr": 2010.0, "brownfield": False, "open_yr": 2013},
    "Equinix ME1/ME2":          {"reg": "melc", "state": "VIC", "operator": "Equinix",        "zone": "C2Z",  "zone_group": "commercial", "tier": "likely",   "v11_orig": True,  "land_yr": 1985.0, "brownfield": True,  "open_yr": 2015},
    "Equinix ME4":              {"reg": "melw", "state": "VIC", "operator": "Equinix",        "zone": "IN1Z", "zone_group": "industrial", "tier": "likely",   "v11_orig": True,  "land_yr": 2010.0, "brownfield": False, "open_yr": 2012},
    "Fujitsu Noble Park North": {"reg": "mele", "state": "VIC", "operator": "Dataspace",      "zone": "C2Z",  "zone_group": "commercial", "tier": "likely",   "v11_orig": True,  "land_yr": 1987.0, "brownfield": True,  "open_yr": 1988},
    "Telstra Clayton":          {"reg": "mele", "state": "VIC", "operator": "Telstra",        "zone": "IN1Z", "zone_group": "industrial", "tier": "likely",   "v11_orig": False, "land_yr": 1985.0, "brownfield": True,  "open_yr": 2000},
    "Vocus Mitcham":            {"reg": "mele", "state": "VIC", "operator": "Vocus",          "zone": "C2Z",  "zone_group": "commercial", "tier": "likely",   "v11_orig": False, "land_yr": 1985.0, "brownfield": True,  "open_yr": 2015},
    "AWS MEL22":                {"reg": "melw", "state": "VIC", "operator": "AWS",            "zone": "UGZ2", "zone_group": "industrial", "tier": "possible", "v11_orig": False, "land_yr": 2021.0, "brownfield": False, "open_yr": 2023},
    # NSW (9)
    "AirTrunk SYD1":            {"reg": "wsyd", "state": "NSW", "operator": "AirTrunk",       "zone": "E4",   "zone_group": "industrial", "tier": "likely",   "v11_orig": True,  "land_yr": 2018.0, "brownfield": False, "open_yr": 2017},
    "Digital Realty SYD10":     {"reg": "wsyd", "state": "NSW", "operator": "Digital Realty", "zone": "IN1",  "zone_group": "industrial", "tier": "likely",   "v11_orig": True,  "land_yr": 2006.0, "brownfield": False, "open_yr": 2012},
    "Digital Realty SYD11":     {"reg": "wsyd", "state": "NSW", "operator": "Digital Realty", "zone": "IN1",  "zone_group": "industrial", "tier": "likely",   "v11_orig": True,  "land_yr": 2018.5, "brownfield": False, "open_yr": 2018},
    "Digital Realty SYD14":     {"reg": "wsyd", "state": "NSW", "operator": "Digital Realty", "zone": "IN1",  "zone_group": "industrial", "tier": "likely",   "v11_orig": True,  "land_yr": 2021.5, "brownfield": False, "open_yr": 2021},
    "Equinix SY7":              {"reg": "wol",  "state": "NSW", "operator": "Equinix",        "zone": "E5",   "zone_group": "industrial", "tier": "likely",   "v11_orig": True,  "land_yr": 2006.0, "brownfield": False, "open_yr": 2013},
    "Dataspace Greystanes":     {"reg": "wsyd", "state": "NSW", "operator": "Dataspace",      "zone": "IN2",  "zone_group": "industrial", "tier": "likely",   "v11_orig": True,  "land_yr": 1985.0, "brownfield": True,  "open_yr": 2011},
    "Equinix SY4/SY5":          {"reg": "esyd", "state": "NSW", "operator": "Equinix",        "zone": "E4",   "zone_group": "industrial", "tier": "possible", "v11_orig": True,  "land_yr": 1985.0, "brownfield": True,  "open_yr": 2016},
    "Equinix SY6":              {"reg": "wsyd", "state": "NSW", "operator": "Equinix",        "zone": "E4",   "zone_group": "industrial", "tier": "possible", "v11_orig": True,  "land_yr": 1985.0, "brownfield": True,  "open_yr": 2013},
    "Equinix SY3":              {"reg": "esyd", "state": "NSW", "operator": "Equinix",        "zone": "E3",   "zone_group": "commercial", "tier": "possible", "v11_orig": True,  "land_yr": 1985.0, "brownfield": True,  "open_yr": 2011},
    # ACT (2)
    "CDC Fyshwick":             {"reg": "act",  "state": "ACT", "operator": "CDC",            "zone": "IZ2",  "zone_group": "industrial", "tier": "likely",   "v11_orig": True,  "land_yr": 2013.0, "brownfield": False, "open_yr": 2014},
    "Equinix CA1":              {"reg": "act",  "state": "ACT", "operator": "Equinix",        "zone": "IZ1",  "zone_group": "industrial", "tier": "likely",   "v11_orig": True,  "land_yr": 1997.0, "brownfield": True,  "open_yr": 2015},
}

SEASONS = [
    ("summer_2025_26", [("2025-12-01", "2026-02-28")], 5),
    ("spring_2025",    [("2025-09-01", "2025-11-30")], 3),
    ("summer_2024_25", [("2024-12-01", "2025-02-28")], 5),
]


def verify_gate4_unlocked() -> tuple[float, float, float, float]:
    g4_path = OUT / "gate4_check_report.json"
    if not g4_path.exists():
        raise SystemExit("LOCKED: gate4_check_report.json not found.")
    g4 = json.loads(g4_path.read_text(encoding="utf-8"))
    if not g4.get("gate4_pass_summary", {}).get("gate5_unlocked"):
        raise SystemExit("LOCKED: Gate 4 did not unlock Gate 5.")
    em_p = g4["locked_gate5_gutman_ignatov_endmembers"]["primary_pure_physical_endmembers"]
    em_s = g4["locked_gate5_gutman_ignatov_endmembers"]["sensitivity_fold_a_pixel_clamped_opt"]
    return float(em_p["ndvi_0"]), float(em_p["ndvi_inf"]), float(em_s["ndvi_0"]), float(em_s["ndvi_inf"])


def index_all_snapshot_geometries() -> tuple[dict[str, shapely.Geometry], dict[str, shapely.Geometry], dict[str, shapely.Geometry], dict[str, tuple[str, shapely.Geometry]]]:
    """Reconstruct all VIC, NSW, ACT parcel polygons + 19 study DC polygons strictly from frozen snapshots."""
    vic_g: dict[str, shapely.Geometry] = {}
    nsw_g: dict[str, shapely.Geometry] = {}
    act_g: dict[str, shapely.Geometry] = {}
    nsw_by_addr: dict[str, list[tuple[str, shapely.Geometry]]] = {}
    act_by_sb: dict[tuple[int, int], list[tuple[str, shapely.Geometry]]] = {}

    for sp in sorted(SNAPSHOTS.glob("*.json")):
        name = sp.name
        if name.startswith("wfs_"):
            d = json.loads(sp.read_text(encoding="utf-8"))
            if d.get("layer") == "v_property_mp":
                for f in d.get("features", []):
                    pfi = str(f.get("properties", {}).get("prop_pfi", ""))
                    if pfi and pfi not in vic_g and f.get("geometry"):
                        vic_g[pfi] = shapely.make_valid(shape(f["geometry"]))
        elif name.startswith("arcgis_") and not name.startswith("arcgis_meta_"):
            d = json.loads(sp.read_text(encoding="utf-8"))
            url = d.get("url", "")
            if "NSW_Land_Parcel_Property_Theme/FeatureServer/12" in url:
                for f in d.get("features", []):
                    pr = f.get("properties", {})
                    pid = str(pr.get("propid") or pr.get("RID") or "")
                    if not pid or not f.get("geometry"):
                        continue
                    g = shapely.make_valid(shape(f["geometry"]))
                    if pid not in nsw_g:
                        nsw_g[pid] = g
                    addr = str(pr.get("address") or "").strip().upper()
                    if addr:
                        nsw_by_addr.setdefault(addr, []).append((pid, g))
            elif "ACTGOV_BLOCKS/FeatureServer/0" in url:
                for f in d.get("features", []):
                    pr = f.get("properties", {})
                    if not f.get("geometry"):
                        continue
                    div = pr.get("DIVISION_SHORT") or pr.get("DIVISION_CODE") or f"ACT_OBJ{pr.get('OBJECTID')}"
                    sec = pr.get("SECTION_NUMBER") if pr.get("SECTION_NUMBER") is not None else 0
                    blk = pr.get("BLOCK_NUMBER") if pr.get("BLOCK_NUMBER") is not None else pr.get("OBJECTID")
                    pid = f"{div}/{sec}/{blk}"
                    g = shapely.make_valid(shape(f["geometry"]))
                    if pid not in act_g:
                        act_g[pid] = g
                    if pr.get("BLOCK_NUMBER") is not None and pr.get("SECTION_NUMBER") is not None:
                        act_by_sb.setdefault((int(pr["BLOCK_NUMBER"]), int(pr["SECTION_NUMBER"])), []).append((pid, g))

    # Resolve exact 19 study DC geometries matching 16_national_neighbours.py REGION_SITES
    dc_geoms: dict[str, tuple[str, shapely.Geometry]] = {}
    for site, meta in ACTIVE_19_META.items():
        reg = meta["reg"]
        spec = n16.REGION_SITES[reg][site]
        if reg.startswith("mel"):
            pfi = str(spec[0])
            dc_geoms[site] = (pfi, vic_g[pfi])
        elif reg == "act":
            blk, sec, lon, lat = spec
            cands = act_by_sb[(int(blk), int(sec))]
            q = Point(lon, lat)
            pid, g = min(cands, key=lambda item: item[1].distance(q))
            dc_geoms[site] = (pid, g)
        else:
            addr, lon, lat = spec
            cands = nsw_by_addr.get(addr.upper(), [])
            if cands:
                pid, g = max(cands, key=lambda item: item[1].area)
            else:
                q = Point(lon, lat)
                # Nearest polygon in nsw_g within ~100 m
                best = min(nsw_g.items(), key=lambda item: item[1].distance(q))
                pid, g = best
            dc_geoms[site] = (pid, g)

    return vic_g, nsw_g, act_g, dc_geoms


def run_gate5_extraction() -> None:
    n0_pure, ninf_pure, n0_fa, ninf_fa = verify_gate4_unlocked()
    print(f"=== Gate 5: 3-Season Sentinel-2 Extraction (19 Study DCs + All Comparators) ===", flush=True)
    print(f"Locked Gate 4 pure endmembers: NDVI_0={n0_pure:.5f}, NDVI_inf={ninf_pure:.5f} "
          f"(Fold A opt sensitivity: {n0_fa:.5f}, {ninf_fa:.5f})", flush=True)

    print("1. Reconstructing parcel geometries strictly from frozen snapshots...", flush=True)
    vic_g, nsw_g, act_g, dc_geoms = index_all_snapshot_geometries()
    print(f"   Indexed VIC={len(vic_g)}, NSW={len(nsw_g)}, ACT={len(act_g)}; resolved {len(dc_geoms)}/19 study DCs.", flush=True)

    # Load all 5 km and 10 km candidate tables for the 19 active sites
    cand_5km: list[dict[str, Any]] = []
    for p in sorted(OUT.glob("national_candidates_*_5km.csv")):
        reg = p.name.replace("national_candidates_", "").replace("_5km.csv", "")
        for r in rows(p):
            if r["site"] in ACTIVE_19_META and r["built"] == "True":
                cand_5km.append({**r, "_reg": reg, "_radius_km": 5.0})

    cand_10km: list[dict[str, Any]] = []
    for fn in ("national_candidates_mele_VocusMitcham_10km.csv",
               "national_candidates_act_Fyshwick_10km.csv",
               "national_candidates_wol_SY7_10km.csv"):
        reg = fn.split("_")[2]
        for r in rows(OUT / fn):
            if r["site"] in ACTIVE_19_META and r["built"] == "True":
                cand_10km.append({**r, "_reg": reg, "_radius_km": 10.0})

    # Build region -> {unique_key -> geom_wgs84} across study DCs, merged campuses, 5km, and 10km comparators
    by_reg: dict[str, dict[str, shapely.Geometry]] = {}
    for site, (pid, g) in dc_geoms.items():
        reg = ACTIVE_19_META[site]["reg"]
        by_reg.setdefault(reg, {})[f"DC::{site}"] = g

    # Add merged contiguous campuses for Tier-1 S4
    mel_merged = shapely.make_valid(shapely.union_all([dc_geoms["Digital Realty MEL10"][1], dc_geoms["Digital Realty MEL11"][1]]))
    syd_merged = shapely.make_valid(shapely.union_all([dc_geoms["Digital Realty SYD10"][1], dc_geoms["Digital Realty SYD11"][1]]))
    by_reg["melw"]["MERGED::Digital Realty MEL10+11"] = mel_merged
    by_reg["wsyd"]["MERGED::Digital Realty SYD10+11"] = syd_merged

    for r in cand_5km + cand_10km:
        reg = r["_reg"]
        pid = r["property_id"]
        lookup = vic_g if reg.startswith("mel") else (act_g if reg == "act" else nsw_g)
        if pid not in lookup:
            raise RuntimeError(f"Missing geometry for {reg}/{pid}")
        by_reg.setdefault(reg, {})[f"COMP::{reg}::{pid}"] = lookup[pid]

    total_unique = sum(len(v) for v in by_reg.values())
    print(f"2. Unique parcels to extract across 7 sub-regions: {total_unique} "
          f"({', '.join(f'{k}:{len(v)}' for k, v in sorted(by_reg.items()))})", flush=True)

    # Extract all 3 compulsory seasons per sub-region using fast cluster-bbox COG streaming
    extracted: dict[tuple[str, str], dict[str, Any]] = {}  # (season_key, ukey) -> meta
    unique_rows: list[dict[str, Any]] = []

    for reg in sorted(by_reg.keys()):
        reg_geoms = by_reg[reg]
        ub = shapely.union_all(list(reg_geoms.values())).bounds
        bbox = (ub[0] - 0.015, ub[1] - 0.015, ub[2] + 0.015, ub[3] + 0.015)
        print(f"\n--- Region `{reg}` ({len(reg_geoms)} unique parcels, bbox={[round(x,3) for x in bbox]}) ---", flush=True)
        for s_key, s_win, min_d in SEASONS:
            items = S2.search_stac_items("sentinel-2-c1-l2a", bbox, s_win, max_cloud_pct=30.0)
            print(f"   Season `{s_key}`: {len(items)} STAC items (<30% cloud) -> extracting...", flush=True)
            batch = S2.extract_parcels_batch_sentinel2(
                reg_geoms,
                "sentinel-2-c1-l2a",
                s_win,
                items,
                min_valid_dates=min_d,
                max_scene_workers=8,
            )
            ok_cnt = sum(1 for v in batch.values() if v["status"] == "OK")
            low_cnt = sum(1 for v in batch.values() if v["status"] != "OK")
            med_dates = float(np.median([v["n_valid_dates"] for v in batch.values()]))
            print(f"   Season `{s_key}` done: OK={ok_cnt}, below_min/fail={low_cnt}, median_valid_dates={med_dates:.1f}", flush=True)

            for ukey, res in sorted(batch.items()):
                fu_p, fc_p = S2.compute_fv_from_pixels(
                    res["mean_ndvi"] if res["mean_ndvi"] is not None else float("nan"),
                    res["median_ndvi_px"], res["pixel_weights"], n0_pure, ninf_pure,
                )
                _, fc_fa = S2.compute_fv_from_pixels(
                    res["mean_ndvi"] if res["mean_ndvi"] is not None else float("nan"),
                    res["median_ndvi_px"], res["pixel_weights"], n0_fa, ninf_fa,
                )
                rec = {
                    "region": reg,
                    "season": s_key,
                    "ukey": ukey,
                    "area_m2": res.get("area_m2"),
                    "n_pixels_touching": res.get("n_pixels_touching"),
                    "n_candidate_dates": res.get("n_candidate_dates"),
                    "n_valid_dates": res.get("n_valid_dates"),
                    "median_clear_frac": res.get("median_clear_frac"),
                    "roof_override_px_dates": res.get("roof_override_px_dates"),
                    "status": res.get("status"),
                    "mean_ndvi": res.get("mean_ndvi"),
                    "mean_evi": res.get("mean_evi"),
                    "fv_unclamped_pct": round(fu_p, 4) if np.isfinite(fu_p) else None,
                    "fv_clamped_pure_pct": round(fc_p, 4) if np.isfinite(fc_p) else None,
                    "fv_clamped_folda_pct": round(fc_fa, 4) if np.isfinite(fc_fa) else None,
                }
                extracted[(s_key, ukey)] = rec
                unique_rows.append(rec)

    save("gate5_unique_parcels_s2.csv", unique_rows)

    # Load DC building_cover and area_ha from national_*_5km.csv summaries
    dc_summary_meta: dict[str, dict[str, str]] = {}
    for p in sorted(OUT.glob("national_*_5km.csv")):
        if "candidates" in p.name:
            continue
        for r in rows(p):
            if r.get("site") in ACTIVE_19_META:
                dc_summary_meta[r["site"]] = r

    # Build primary 5 km `gate5_sentinel2_parcel_medians.csv` (exact schema for run_paper1_analysis.py)
    # Apply pre-registered missingness rule (Protocol §5.1): retain ONLY parcels meeting min_valid_dates (`status == "OK"`),
    # logging any dropped comparators cleanly!
    panel_rows: list[dict[str, Any]] = []
    dropped_log: list[dict[str, Any]] = []

    for s_key, _, _ in SEASONS:
        for site in sorted(ACTIVE_19_META.keys()):
            meta = ACTIVE_19_META[site]
            reg = meta["reg"]
            dc_pid, _ = dc_geoms[site]
            dc_rec = extracted[(s_key, f"DC::{site}")]
            dc_sum = dc_summary_meta.get(site, {})
            if dc_rec["status"] != "OK":
                dropped_log.append({"season": s_key, "site": site, "role": "dc", "property_id": dc_pid, "n_valid_dates": dc_rec["n_valid_dates"], "status": dc_rec["status"]})
            else:
                panel_rows.append({
                    "season": s_key,
                    "site": site,
                    "state": meta["state"],
                    "operator": meta["operator"],
                    "role": "dc",
                    "property_id": dc_pid,
                    "built_overture_strict": "True",
                    "fv_unclamped_pct": dc_rec["fv_unclamped_pct"],
                    "fv_clamped_pure_pct": dc_rec["fv_clamped_pure_pct"],
                    "fv_clamped_folda_pct": dc_rec["fv_clamped_folda_pct"],
                    "mean_ndvi": dc_rec["mean_ndvi"],
                    "mean_evi": dc_rec["mean_evi"],
                    "n_valid_dates": dc_rec["n_valid_dates"],
                    "area_ha": round(float(dc_rec["area_m2"]) / 1e4, 3),
                    "building_cover": dc_sum.get("building_cover_open_data", ""),
                    "land_first_built_on": meta["land_yr"],
                    "similar_age_10yr": "True",
                    "zone": meta["zone"],
                    "zone_group": meta["zone_group"],
                    "tier": meta["tier"],
                    "v11_orig": str(meta["v11_orig"]),
                    "brownfield": str(meta["brownfield"]),
                })

            for cr in cand_5km:
                if cr["site"] != site:
                    continue
                pid = cr["property_id"]
                crec = extracted[(s_key, f"COMP::{reg}::{pid}")]
                if crec["status"] != "OK":
                    dropped_log.append({"season": s_key, "site": site, "role": "comparator", "property_id": pid, "n_valid_dates": crec["n_valid_dates"], "status": crec["status"]})
                    continue
                panel_rows.append({
                    "season": s_key,
                    "site": site,
                    "state": meta["state"],
                    "operator": meta["operator"],
                    "role": "comparator",
                    "property_id": pid,
                    "built_overture_strict": cr["built_overture_strict"],
                    "fv_unclamped_pct": crec["fv_unclamped_pct"],
                    "fv_clamped_pure_pct": crec["fv_clamped_pure_pct"],
                    "fv_clamped_folda_pct": crec["fv_clamped_folda_pct"],
                    "mean_ndvi": crec["mean_ndvi"],
                    "mean_evi": crec["mean_evi"],
                    "n_valid_dates": crec["n_valid_dates"],
                    "area_ha": round(float(crec["area_m2"]) / 1e4, 3),
                    "building_cover": cr["building_cover"],
                    "land_first_built_on": cr["land_first_built_on"],
                    "similar_age_10yr": cr["similar_age"],
                    "zone": meta["zone"],
                    "zone_group": meta["zone_group"],
                    "tier": meta["tier"],
                    "v11_orig": str(meta["v11_orig"]),
                    "brownfield": str(meta["brownfield"]),
                })

    save("gate5_sentinel2_parcel_medians.csv", panel_rows)
    save("gate5_dropped_low_date_parcels.csv", dropped_log)

    # Save merged campus S2 values (S4)
    merged_rows = []
    for s_key, _, _ in SEASONS:
        for m_name, reg, st, op in [
            ("Digital Realty MEL10+11", "melw", "VIC", "Digital Realty"),
            ("Digital Realty SYD10+11", "wsyd", "NSW", "Digital Realty"),
        ]:
            rec = extracted[(s_key, f"MERGED::{m_name}")]
            merged_rows.append({"season": s_key, "campus": m_name, "state": st, "operator": op, **rec})
    save("gate5_merged_campuses_s2.csv", merged_rows)

    # Save 10 km fallback panel (D1 similar-age & Vocus Mitcham)
    fb_rows = []
    for s_key, _, _ in SEASONS:
        for cr in cand_10km:
            reg = cr["_reg"]
            pid = cr["property_id"]
            crec = extracted[(s_key, f"COMP::{reg}::{pid}")]
            if crec["status"] != "OK":
                continue
            fb_rows.append({
                "season": s_key,
                "site": cr["site"],
                "property_id": pid,
                "built_overture_strict": cr["built_overture_strict"],
                "similar_age_10yr": cr["similar_age"],
                "area_ha": round(float(crec["area_m2"]) / 1e4, 3),
                "fv_unclamped_pct": crec["fv_unclamped_pct"],
                "fv_clamped_pure_pct": crec["fv_clamped_pure_pct"],
                "mean_ndvi": crec["mean_ndvi"],
                "n_valid_dates": crec["n_valid_dates"],
            })
    save("gate5_10km_fallback_s2.csv", fb_rows)

    print(f"\n=== GATE 5 SENTINEL-2 EXTRACTION COMPLETE ===", flush=True)
    print(f"Panel rows saved: {len(panel_rows)} | Dropped below min_valid_dates: {len(dropped_log)}", flush=True)


if __name__ == "__main__":
    run_gate5_extraction()
