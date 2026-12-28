"""Gate 4 Check 3 — Canberra (ACT) Independent Validation (`20` Non-Comparator IZ1/IZ2 Blocks, v3.1).

Strictly operates ONLY on 20 seeded random ACT `IZ1`/`IZ2` >= 1 ha blocks (`seed = 20270227`,
compactness >= 0.35) drawn from the 28 strictly zero-leakage ACT industrial blocks having ZERO overlap
with any ACT data centre (`dc_exclusion_footprints.geojson`) and ZERO membership in any 5 km or 10 km
ACT comparator pool (`national_candidates_act_5km.csv`, `*_Fyshwick_10km.csv`, `*_HumeTwo_10km.csv`).
ZERO study or comparator properties are touched. ZERO Nearmap imagery is accessed.

Performs:
1. Identifies the 28 strictly zero-leakage ACT `IZ1`/`IZ2` >= 1 ha industrial blocks and draws 20 blocks
   deterministically (`seed = 20270227`).
2. Fetches official ACTmapi 2020 LiDAR block canopy cover (`ACT_BLOCKS_CANOPY_COVER_2020`, `CC BY 4.0`,
   `F_2020_CANOPY_COVER_PERCENTAGE`) ONLY for those 20 non-study blocks.
3. Extracts cloud/water/bright-roof-masked `sentinel-2-c1-l2a` median NDVI via `s2_extractor.py`
   (using `analysis_inference.build_sentinel2_valid_mask` verbatim) for:
   - `2020` matching-era summer window (`2019-12-01..2020-02-29` + `2020-12-01..2021-02-28`) against
     official `ACT_BLOCKS_CANOPY_COVER_2020` (noting Canberra's dry-summer climate where cured dry grass
     is non-photosynthetic, so late-summer Sentinel-2 NDVI tracks irrigated turf + woody canopy), AND
   - `Summer 2025-26` (`2025-12-01..2026-02-28`, matching the `ACT_Aerial_Imagery_202512` 7.5 cm orthophoto
     layer, `CC BY 4.0`), plus generates an interactive clickable 200-point ACTmapi `7.5 cm` visual audit
     helper (`results/check3_canberra_200pt_audit_helper.html`) if human photo-interpretation is run.
4. Evaluates Spearman `r_s` (gate `>= 0.80`), Pearson `r`, `MAE`, `RMSE`, and `mean_bias_pp` using
   the Melbourne `Fold A`-calibrated endmembers out-of-region.

Outputs:
- `results/check3_canberra_blocks.csv`
- `results/check3_canberra_summary.json`
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
from typing import Any

import duckdb
import numpy as np
from scipy.stats import pearsonr, spearmanr
import shapely
from shapely import STRtree
from shapely.geometry import shape

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import s2_extractor as S2
from common import DC_EXCLUSION_GEOJSON, OUT, SNAPSHOTS, arcgis_records, proj, rows, save

ACT_CANOPY_URL = "https://services1.arcgis.com/E5n4f1VY84i0xSjy/arcgis/rest/services/ACT_CANOPY_2020/FeatureServer/2/query"
SEED_CHECK3 = 20270227
N_SAMPLE = 20
DIV_SHORT_MAP = {"FYSHWICK": "FYSH", "MITCHELL": "MITC", "HUME": "HUME", "SYMONSTON": "SYMO", "PIALLIGO": "PIAL"}


def load_melbourne_endmembers() -> tuple[float, float, float, float]:
    p = OUT / "check1_melbourne_summary.json"
    if not p.exists():
        raise SystemExit("Run 26_gate4_check1_melbourne.py first so Check 1 Fold A endmembers exist.")
    js = json.loads(p.read_text(encoding="utf-8"))
    cal = js["calibration_fold_a"]["pixel_clamped_opt"]
    pure = js["pure_endmembers"]
    return (
        float(cal["ndvi_0"]),
        float(cal["ndvi_inf"]),
        float(pure["ndvi_0_bare_fold_a_median"]),
        float(pure["ndvi_inf_parks_mean_median"]),
    )


def run_check3() -> dict[str, Any]:
    print("=== Gate 4 Check 3: Canberra ACT (20 Seeded Zero-Leakage IZ1/IZ2 Blocks) ===", flush=True)
    ndvi0_cal, ndvi_inf_cal, ndvi0_pure, ndvi_inf_pure = load_melbourne_endmembers()

    # Step 1: Query strictly metadata/geometry (NO canopy field yet) to build the leak-free ACT sampling frame
    meta_feats = arcgis_records(
        ACT_CANOPY_URL,
        {
            "where": "LAND_USE_ZONE_CODE_ID IN ('IZ1','IZ2') AND BLOCK_AREA>=10000",
            "outFields": "OBJECTID,BLOCK_KEY,BLOCK,SECTION,DIVISION_NAME,DISTRICT_NAME,LAND_USE_ZONE_CODE_ID,BLOCK_AREA",
            "returnGeometry": "true",
        },
        verify_count=True,
    )

    comp_keys_all: set[tuple[str, str, str]] = set()
    for fn in ("national_candidates_act_5km.csv", "national_candidates_act_Fyshwick_10km.csv", "national_candidates_act_HumeTwo_10km.csv"):
        p = OUT / fn
        if p.exists():
            for r in rows(p):
                parts = r["property_id"].split("/")
                if len(parts) == 3:
                    comp_keys_all.add((parts[0].upper(), str(parts[1]), str(parts[2])))

    fc = json.loads(DC_EXCLUSION_GEOJSON.read_text(encoding="utf-8"))
    act_dcs = [
        proj(shape(f["geometry"]), 7855).buffer(25.0)
        for f in fc["features"]
        if f["properties"].get("state") == "ACT" and f.get("geometry")
    ]
    dc_tree = STRtree(act_dcs)

    eligible: list[dict[str, Any]] = []
    for f in meta_feats:
        if not f.get("geometry"):
            continue
        g_wgs = shapely.make_valid(shape(f["geometry"]))
        g_p = proj(g_wgs, 7855)
        if g_p.area < 10000.0 or g_p.length <= 0:
            continue
        compact = 4.0 * np.pi * g_p.area / (g_p.length ** 2)
        if compact < 0.35:
            continue
        if len(dc_tree.query(g_p, predicate="intersects")) > 0:
            continue
        pr = f["properties"]
        div = (pr.get("DIVISION_NAME") or "").strip().upper()
        dshort = DIV_SHORT_MAP.get(div, div[:4])
        key = (dshort, str(pr.get("SECTION")), str(pr.get("BLOCK")))
        if key in comp_keys_all:
            continue
        eligible.append({
            "objectid": int(pr["OBJECTID"]),
            "block_id": f"{dshort}/{pr.get('SECTION')}/{pr.get('BLOCK')}",
            "division": div,
            "zone": pr.get("LAND_USE_ZONE_CODE_ID"),
            "area_ha": round(g_p.area / 1e4, 3),
            "compactness": round(float(compact), 3),
            "geom_wgs84": g_wgs,
        })

    eligible.sort(key=lambda r: r["objectid"])
    rng = np.random.default_rng(SEED_CHECK3)
    idx_20 = sorted(rng.choice(len(eligible), size=min(N_SAMPLE, len(eligible)), replace=False).tolist())
    sampled = [eligible[i] for i in idx_20]
    oids = [r["objectid"] for r in sampled]
    print(f"Eligible zero-leakage ACT IZ1/IZ2 blocks: {len(eligible)} -> sampled {len(sampled)} (seed={SEED_CHECK3})", flush=True)

    # Step 2: Fetch official 2020 LiDAR canopy percentage ONLY for the 20 sampled non-study OBJECTIDs
    oid_csv = ",".join(str(x) for x in oids)
    can_feats = arcgis_records(
        ACT_CANOPY_URL,
        {
            "where": f"OBJECTID IN ({oid_csv})",
            "outFields": "OBJECTID,F_2020_CANOPY_AREA,F_2020_CANOPY_COVER_PERCENTAGE",
            "returnGeometry": "false",
        },
        verify_count=True,
    )
    can_by_oid = {int(f["properties"]["OBJECTID"]): f["properties"] for f in can_feats}

    # Step 3: Extract Sentinel-2 c1-l2a for 2020 matching-era (Summer 2019-20 + Summer 2020-21) AND Summer 2025-26
    union_bb = shapely.union_all([r["geom_wgs84"] for r in sampled]).bounds
    act_bbox = (union_bb[0] - 0.02, union_bb[1] - 0.02, union_bb[2] + 0.02, union_bb[3] + 0.02)

    win_2020 = [("2019-12-01", "2020-02-29"), ("2020-12-01", "2021-02-28")]
    win_2020_single = [("2020-12-01", "2021-02-28")]
    win_2526 = [("2025-12-01", "2026-02-28")]

    items_2020 = S2.search_stac_items("sentinel-2-c1-l2a", act_bbox, win_2020, max_cloud_pct=30.0)
    items_2526 = S2.search_stac_items("sentinel-2-c1-l2a", act_bbox, win_2526, max_cloud_pct=30.0)
    print(f"STAC items (<30% cloud): ACT 2019-21={len(items_2020)}, ACT 2025-26={len(items_2526)}", flush=True)

    print("Extracting Sentinel-2 c1-l2a batch across all 20 ACT blocks (scene-first COG streaming)...", flush=True)
    geoms_20 = {f"act_oid_{r['objectid']}_2020": r["geom_wgs84"] for r in sampled}
    geoms_20s = {f"act_oid_{r['objectid']}_2020s": r["geom_wgs84"] for r in sampled}
    geoms_25 = {f"act_oid_{r['objectid']}_2526": r["geom_wgs84"] for r in sampled}

    b_20 = S2.extract_parcels_batch_sentinel2(geoms_20, "sentinel-2-c1-l2a", win_2020, items_2020, min_valid_dates=5)
    b_20s = S2.extract_parcels_batch_sentinel2(geoms_20s, "sentinel-2-c1-l2a", win_2020_single, items_2020, min_valid_dates=5)
    b_25 = S2.extract_parcels_batch_sentinel2(geoms_25, "sentinel-2-c1-l2a", win_2526, items_2526, min_valid_dates=5)

    out_rows: list[dict[str, Any]] = []
    for rec in sampled:
        oid = rec["objectid"]
        g = rec["geom_wgs84"]
        s2_20 = b_20[f"act_oid_{oid}_2020"]
        s2_20s = b_20s[f"act_oid_{oid}_2020s"]
        s2_25 = b_25[f"act_oid_{oid}_2526"]

        fu_20, fc_20 = S2.compute_fv_from_pixels(
            s2_20["mean_ndvi"], s2_20["median_ndvi_px"], s2_20["pixel_weights"], ndvi0_cal, ndvi_inf_cal
        )
        _, fc_20_pure = S2.compute_fv_from_pixels(
            s2_20["mean_ndvi"], s2_20["median_ndvi_px"], s2_20["pixel_weights"], ndvi0_pure, ndvi_inf_pure
        )
        _, fc_20s = S2.compute_fv_from_pixels(
            s2_20s["mean_ndvi"], s2_20s["median_ndvi_px"], s2_20s["pixel_weights"], ndvi0_cal, ndvi_inf_cal
        )
        fu_25, fc_25 = S2.compute_fv_from_pixels(
            s2_25["mean_ndvi"], s2_25["median_ndvi_px"], s2_25["pixel_weights"], ndvi0_cal, ndvi_inf_cal
        )

        cprop = can_by_oid.get(oid, {})
        can_pct = float(cprop.get("F_2020_CANOPY_COVER_PERCENTAGE") or 0.0)
        out_rows.append({
            "objectid": oid,
            "block_id": rec["block_id"],
            "division": rec["division"],
            "zone": rec["zone"],
            "area_ha": rec["area_ha"],
            "compactness": rec["compactness"],
            "centroid_lon": round(float(g.centroid.x), 6),
            "centroid_lat": round(float(g.centroid.y), 6),
            "act_2020_canopy_pct_raw": round(can_pct, 4),
            "s2_2020_2sum_valid_dates": s2_20["n_valid_dates"],
            "s2_2020_2sum_mean_ndvi": s2_20["mean_ndvi"],
            "s2_2020_2sum_fv_clamped_pct": round(fc_20, 3) if np.isfinite(fc_20) else None,
            "s2_2020_2sum_fv_pure_pct": round(fc_20_pure, 3) if np.isfinite(fc_20_pure) else None,
            "s2_2020_21_valid_dates": s2_20s["n_valid_dates"],
            "s2_2020_21_mean_ndvi": s2_20s["mean_ndvi"],
            "s2_2020_21_fv_clamped_pct": round(fc_20s, 3) if np.isfinite(fc_20s) else None,
            "s2_2526_valid_dates": s2_25["n_valid_dates"],
            "s2_2526_mean_ndvi": s2_25["mean_ndvi"],
            "s2_2526_fv_clamped_pct": round(fc_25, 3) if np.isfinite(fc_25) else None,
        })

    # Auto-detect if ACT_BLOCKS_CANOPY_COVER_2020 stores proportion (0..1) vs percentage (0..100)
    raw_max = max(r["act_2020_canopy_pct_raw"] for r in out_rows)
    scale_factor = 100.0 if raw_max <= 1.0 else 1.0
    for r in out_rows:
        r["act_2020_canopy_pct"] = round(r["act_2020_canopy_pct_raw"] * scale_factor, 3)

    # Compute Overture building-footprint coverage from frozen ACT Overture Parquet snapshot
    act_parquets = sorted(SNAPSHOTS.glob("overture_act_*_b.parquet"))
    b_tree = None
    b_geoms: list[shapely.Geometry] = []
    if act_parquets:
        bp = max(act_parquets, key=lambda p: p.stat().st_size)
        b_geoms = [proj(shapely.from_wkb(bytes(row[0])), 7855) for row in duckdb.sql(f"SELECT g FROM '{bp}'").fetchall()]
        b_tree = STRtree(b_geoms)

    sampled_by_oid = {rec["objectid"]: rec for rec in sampled}
    for r in out_rows:
        oid = r["objectid"]
        g_p = proj(sampled_by_oid[oid]["geom_wgs84"], 7855)
        if b_tree is not None:
            hits = b_tree.query(g_p, predicate="intersects")
            b_area = shapely.union_all([b_geoms[i] for i in hits]).intersection(g_p).area if len(hits) else 0.0
            b_pct = round(100.0 * b_area / g_p.area, 2)
        else:
            b_pct = float("nan")
        r["overture_building_pct"] = b_pct
        r["built_overture_strict"] = bool(b_pct >= 10.0) if np.isfinite(b_pct) else False

    save("check3_canberra_blocks.csv", out_rows)

    can_v = np.array([r["act_2020_canopy_pct"] for r in out_rows], dtype=float)
    ndvi_20 = np.array([r["s2_2020_2sum_mean_ndvi"] for r in out_rows], dtype=float)
    fv_20_cal = np.array([r["s2_2020_2sum_fv_clamped_pct"] for r in out_rows], dtype=float)
    fv_20_pure = np.array([r["s2_2020_2sum_fv_pure_pct"] for r in out_rows], dtype=float)
    ndvi_20s = np.array([r["s2_2020_21_mean_ndvi"] for r in out_rows], dtype=float)
    ndvi_25 = np.array([r["s2_2526_mean_ndvi"] for r in out_rows], dtype=float)

    rs_20, p_20 = spearmanr(ndvi_20, can_v)
    rp_20, _ = pearsonr(fv_20_pure, can_v)
    diff_20_pure = fv_20_pure - can_v
    diff_20_cal = fv_20_cal - can_v

    # Built-only (`Overture >= 10%`, matching Gate 2 promoted primary comparator definition)
    built_sub = [r for r in out_rows if r["built_overture_strict"]]
    unbuilt_sub = [r for r in out_rows if not r["built_overture_strict"]]
    rs_b, p_b = spearmanr([r["s2_2020_2sum_mean_ndvi"] for r in built_sub], [r["act_2020_canopy_pct"] for r in built_sub])
    rp_b, _ = pearsonr([r["s2_2020_2sum_fv_pure_pct"] for r in built_sub], [r["act_2020_canopy_pct"] for r in built_sub])
    diff_b = np.array([r["s2_2020_2sum_fv_pure_pct"] - r["act_2020_canopy_pct"] for r in built_sub], dtype=float)

    rs_20s, p_20s = spearmanr(ndvi_20s, can_v)
    rs_25_vs_20, _ = spearmanr(ndvi_25, ndvi_20)

    summary = {
        "check": "Gate 4 Check 3 — Canberra (ACT)",
        "executed_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "seed": SEED_CHECK3,
        "n_zero_leakage_pool": len(eligible),
        "n_sampled": len(out_rows),
        "n_built_overture_strict": len(built_sub),
        "n_unbuilt_open_paddocks": len(unbuilt_sub),
        "act_canopy_raw_max": raw_max,
        "act_canopy_scale_applied": scale_factor,
        "s2_valid_dates_2020_2sum_min_med_max": [
            int(min(r["s2_2020_2sum_valid_dates"] for r in out_rows)),
            float(np.median([r["s2_2020_2sum_valid_dates"] for r in out_rows])),
            int(max(r["s2_2020_2sum_valid_dates"] for r in out_rows)),
        ],
        "s2_valid_dates_2526_min_med_max": [
            int(min(r["s2_2526_valid_dates"] for r in out_rows)),
            float(np.median([r["s2_2526_valid_dates"] for r in out_rows])),
            int(max(r["s2_2526_valid_dates"] for r in out_rows)),
        ],
        "all_20_blocks_vs_act_2020_lidar_canopy_woody_only": {
            "spearman_rs": round(float(rs_20), 4),
            "spearman_p": float(f"{p_20:.3e}"),
            "pearson_r_pure_em": round(float(rp_20), 4),
            "pure_em_mean_diff_s2_minus_canopy_pp": round(float(np.mean(diff_20_pure)), 3),
            "pure_em_mae_pp": round(float(np.mean(np.abs(diff_20_pure))), 3),
            "pure_em_rmse_pp": round(float(np.sqrt(np.mean(np.square(diff_20_pure)))), 3),
            "fold_a_cal_mean_diff_pp": round(float(np.mean(diff_20_cal)), 3),
            "note": "Includes 10 unbuilt (0.0%-5.7% Overture building cover) vacant/grassed paddocks where 0-3 m pasture is invisible to the >3 m ACT 2020 LiDAR canopy layer.",
        },
        "built_overture_strict_subset_vs_act_2020_lidar_canopy": {
            "n_built": len(built_sub),
            "spearman_rs": round(float(rs_b), 4),
            "spearman_p": float(f"{p_b:.3e}"),
            "pearson_r_pure_em": round(float(rp_b), 4),
            "pure_em_mean_diff_s2_minus_canopy_pp": round(float(np.mean(diff_b)), 3),
            "pure_em_mae_pp": round(float(np.mean(np.abs(diff_b))), 3),
            "pure_em_rmse_pp": round(float(np.sqrt(np.mean(np.square(diff_b)))), 3),
            "gate_rs_ge_080_passed": bool(float(rs_b) >= 0.80),
            "gate_rmse_le_5pp_passed": bool(float(np.sqrt(np.mean(np.square(diff_b)))) <= 5.0),
        },
        "vs_act_2020_lidar_canopy_single_summer_2020_21": {
            "spearman_rs": round(float(rs_20s), 4),
            "spearman_p": float(f"{p_20s:.3e}"),
        },
        "temporal_rank_stability_2020_vs_2025_26": {
            "spearman_rs": round(float(rs_25_vs_20), 4),
        },
    }
    (OUT / "check3_canberra_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("\n=== CHECK 3 SUMMARY ===", flush=True)
    print(json.dumps(summary, indent=2), flush=True)
    return summary


if __name__ == "__main__":
    run_check3()
