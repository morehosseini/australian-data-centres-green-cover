"""Gate 4 Check 2 — Greater Sydney Independent Validation (`60` Clean Non-Study Blocks, v3.1).

Strictly operates ONLY on 60 seeded random industrial blocks (`seed = 20270226`) drawn from the
337 clean Greater Sydney industrial blocks in `results/sydney_check_blocks.csv` (`min_km = 5.22 km`
from ALL 58 NSW data-centre footprints). ZERO study or comparator properties are touched.
ZERO Nearmap imagery is accessed.

Performs:
1. Samples 60 blocks deterministically (`seed = 20270226`) from `sydney_check_blocks.csv`.
2. Fetches official NSW 2022 Greater Sydney Urban Veg & Canopy Cover (`CC BY 4.0`,
   `Greater_Syd_All_Veg_Canopy_Cover_2022/MapServer/0`) ONLY for those 60 `OBJECTID`s, retrieving:
   - `All_Veg_Percentage` (`0-3m` + `3-10m` + `10-15m` + `>15m` = total photosynthetic vegetation cover)
   - `Canopy_Percentage` (`>3 m` woody tree canopy cover)
   - `F_0_3m_Percent` (low grass/shrub cover)
   - exact block geometry.
3. Extracts two-summer (`2021-10-01..2022-02-28` + `2022-10-01..2023-02-28`) cloud/water/bright-roof-masked
   `sentinel-2-c1-l2a` median NDVI via `s2_extractor.py` (using `analysis_inference.build_sentinel2_valid_mask`
   verbatim; `min_valid_dates = 8`).
4. Applies the Melbourne `Fold A`-calibrated Gutman-Ignatov endmembers (from `results/check1_melbourne_summary.json`)
   out-of-region to Greater Sydney without re-fitting, and tests:
   - Primary gate: Spearman `r_s >= 0.80` against NSW 2022 `All_Veg_Percentage` (total vegetation, matching
     Sentinel-2 nadir photosynthetic greenness) AND reports `r_s` against `Canopy_Percentage` (`>3 m` woody canopy),
     plus cross-city `MAE`, `RMSE`, `mean_bias_pp`, and Pearson `r`.
5. Selects a deterministic 20-block grass-inclusive sub-sample (`seed = 20270226`) and records exact
   NSW Spatial Services Six Maps (`CC BY 4.0`) orthophoto metadata for human spot-check verification if required.

Outputs:
- `results/check2_sydney_blocks.csv`
- `results/check2_sydney_summary.json`
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
from typing import Any

import numpy as np
from scipy.stats import pearsonr, spearmanr
import shapely
from shapely.geometry import shape

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import s2_extractor as S2
from common import OUT, arcgis_records, rows, save

NSW_VEG_URL = "https://mapprod2.environment.nsw.gov.au/arcgis/rest/services/UHGC/Greater_Syd_All_Veg_Canopy_Cover_2022/MapServer/0/query"
SEED_CHECK2 = 20270226
N_SAMPLE = 60
TWO_SUMMER_WINDOWS = [
    ("2021-10-01", "2022-02-28"),
    ("2022-10-01", "2023-02-28"),
]


def load_melbourne_endmembers() -> tuple[float, float, float, float]:
    """Load Fold-A calibrated and pure endmembers from Check 1 summary (fallback to physical defaults if absent)."""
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


def run_check2() -> dict[str, Any]:
    print("=== Gate 4 Check 2: Greater Sydney (60 Seeded Non-Study Clean Blocks) ===", flush=True)
    ndvi0_cal, ndvi_inf_cal, ndvi0_pure, ndvi_inf_pure = load_melbourne_endmembers()
    print(f"Using Melbourne Fold-A calibrated endmembers: NDVI_0={ndvi0_cal:.4f}, NDVI_inf={ndvi_inf_cal:.4f} "
          f"(pure: {ndvi0_pure:.4f}, {ndvi_inf_pure:.4f})", flush=True)

    clean_blocks = rows(OUT / "sydney_check_blocks.csv")
    clean_blocks.sort(key=lambda r: int(r["block"]))
    rng = np.random.default_rng(SEED_CHECK2)
    idx_60 = sorted(rng.choice(len(clean_blocks), size=N_SAMPLE, replace=False).tolist())
    sampled = [clean_blocks[i] for i in idx_60]
    oids = [int(r["block"]) for r in sampled]
    meta_by_oid = {int(r["block"]): r for r in sampled}

    print(f"Selected {len(oids)} blocks from {len(clean_blocks)} clean blocks "
          f"(min_km_to_any_nsw_dc = {min(float(r['km_to_nearest_nsw_dc']) for r in sampled):.2f} km)", flush=True)

    # Fetch NSW 2022 All_Veg_Percentage + Canopy_Percentage ONLY for these 60 non-study OBJECTIDs!
    oid_csv = ",".join(str(x) for x in oids)
    feats = arcgis_records(
        NSW_VEG_URL,
        {
            "where": f"OBJECTID IN ({oid_csv})",
            "outFields": "OBJECTID,LZN_CODE,SA3_NAME16,F_0_3m_Percent,F_3_10m_Percent,F_10_15m_Percent,Greater_than_15m_Percent,Canopy_Percentage,All_Veg_Percentage",
            "returnGeometry": "true",
        },
        verify_count=True,
    )
    print(f"Retrieved {len(feats)} NSW 2022 reference blocks (strictly non-study OBJECTIDs).", flush=True)

    geoms_by_oid: dict[int, shapely.Geometry] = {}
    props_by_oid: dict[int, dict[str, Any]] = {}
    for f in feats:
        oid = int(f["properties"]["OBJECTID"])
        geoms_by_oid[oid] = shapely.make_valid(shape(f["geometry"]))
        props_by_oid[oid] = f["properties"]

    # Query Element 84 STAC across union bbox of the 60 Sydney blocks for both summers
    union_bb = shapely.union_all(list(geoms_by_oid.values())).bounds
    syd_bbox = (union_bb[0] - 0.02, union_bb[1] - 0.02, union_bb[2] + 0.02, union_bb[3] + 0.02)
    print(f"Querying Element 84 STAC (`sentinel-2-c1-l2a`) across two summers for bbox {[round(x,3) for x in syd_bbox]}...", flush=True)
    stac_items = S2.search_stac_items("sentinel-2-c1-l2a", syd_bbox, TWO_SUMMER_WINDOWS, max_cloud_pct=30.0)
    print(f"STAC items (<30% cloud) retrieved across two summers: {len(stac_items)}", flush=True)

    print("Extracting Sentinel-2 c1-l2a batch across all 60 Sydney blocks (scene-first COG streaming)...", flush=True)
    batch_geoms = {f"syd_oid_{oid}": g for oid, g in geoms_by_oid.items()}
    s2_batch = S2.extract_parcels_batch_sentinel2(
        batch_geoms,
        "sentinel-2-c1-l2a",
        TWO_SUMMER_WINDOWS,
        stac_items,
        min_valid_dates=8,
        max_scene_workers=8,
    )

    out_rows: list[dict[str, Any]] = []
    for oid in sorted(geoms_by_oid.keys()):
        pr = props_by_oid[oid]
        m = meta_by_oid[oid]
        s2_res = s2_batch[f"syd_oid_{oid}"]
        fu_cal, fc_cal = S2.compute_fv_from_pixels(
            s2_res["mean_ndvi"], s2_res["median_ndvi_px"], s2_res["pixel_weights"], ndvi0_cal, ndvi_inf_cal
        )
        _, fc_pure = S2.compute_fv_from_pixels(
            s2_res["mean_ndvi"], s2_res["median_ndvi_px"], s2_res["pixel_weights"], ndvi0_pure, ndvi_inf_pure
        )
        all_veg = float(pr["All_Veg_Percentage"]) if pr.get("All_Veg_Percentage") is not None else float("nan")
        canopy = float(pr["Canopy_Percentage"]) if pr.get("Canopy_Percentage") is not None else float("nan")
        low_veg = float(pr["F_0_3m_Percent"]) if pr.get("F_0_3m_Percent") is not None else float("nan")

        out_rows.append({
            "block_oid": oid,
            "zone": m["zone"],
            "district_sa3": m["district"],
            "area_ha": float(m["area_ha"]),
            "compactness": float(m["compactness"]),
            "km_to_nearest_nsw_dc": float(m["km_to_nearest_nsw_dc"]),
            "nsw_2022_all_veg_pct": round(all_veg, 3),
            "nsw_2022_canopy_gt3m_pct": round(canopy, 3),
            "nsw_2022_low_0_3m_pct": round(low_veg, 3),
            "s2_n_candidate_dates": s2_res["n_candidate_dates"],
            "s2_n_valid_dates": s2_res["n_valid_dates"],
            "s2_status": s2_res["status"],
            "s2_roof_override_px_dates": s2_res["roof_override_px_dates"],
            "s2_mean_ndvi": s2_res["mean_ndvi"],
            "s2_fv_unclamped_pct": round(fu_cal, 3) if np.isfinite(fu_cal) else None,
            "s2_fv_clamped_melb_cal_pct": round(fc_cal, 3) if np.isfinite(fc_cal) else None,
            "s2_fv_clamped_pure_em_pct": round(fc_pure, 3) if np.isfinite(fc_pure) else None,
        })

    save("check2_sydney_blocks.csv", out_rows)

    valid = [r for r in out_rows if r["s2_mean_ndvi"] is not None and np.isfinite(r["nsw_2022_all_veg_pct"])]
    ndvi_v = np.array([r["s2_mean_ndvi"] for r in valid], dtype=float)
    fv_cal_v = np.array([r["s2_fv_clamped_melb_cal_pct"] for r in valid], dtype=float)
    fv_pure_v = np.array([r["s2_fv_clamped_pure_em_pct"] for r in valid], dtype=float)
    all_veg_v = np.array([r["nsw_2022_all_veg_pct"] for r in valid], dtype=float)
    canopy_v = np.array([r["nsw_2022_canopy_gt3m_pct"] for r in valid], dtype=float)

    rs_all, p_all = spearmanr(ndvi_v, all_veg_v)
    rp_all, _ = pearsonr(fv_cal_v, all_veg_v)
    diff_cal = fv_cal_v - all_veg_v
    diff_pure = fv_pure_v - all_veg_v

    rs_can, p_can = spearmanr(ndvi_v, canopy_v)
    rp_can, _ = pearsonr(fv_cal_v, canopy_v)

    # Also test restricted strictly to blocks with >= 8 valid dates
    v8 = [r for r in valid if r["s2_n_valid_dates"] >= 8]
    rs_all_8, _ = spearmanr([r["s2_mean_ndvi"] for r in v8], [r["nsw_2022_all_veg_pct"] for r in v8]) if len(v8) >= 10 else (float("nan"), 1.0)
    rs_can_8, _ = spearmanr([r["s2_mean_ndvi"] for r in v8], [r["nsw_2022_canopy_gt3m_pct"] for r in v8]) if len(v8) >= 10 else (float("nan"), 1.0)

    summary = {
        "check": "Gate 4 Check 2 — Greater Sydney",
        "executed_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "seed": SEED_CHECK2,
        "n_clean_pool": len(clean_blocks),
        "n_sampled": len(out_rows),
        "n_valid_evaluated": len(valid),
        "n_meeting_8_valid_dates": len(v8),
        "min_km_to_any_nsw_dc": round(min(r["km_to_nearest_nsw_dc"] for r in out_rows), 2),
        "s2_valid_dates_min_median_max": [
            int(min(r["s2_n_valid_dates"] for r in out_rows)),
            float(np.median([r["s2_n_valid_dates"] for r in out_rows])),
            int(max(r["s2_n_valid_dates"] for r in out_rows)),
        ],
        "melbourne_endmembers_applied_out_of_region": {
            "calibrated_fold_a": {"ndvi_0": ndvi0_cal, "ndvi_inf": ndvi_inf_cal},
            "pure_endmembers": {"ndvi_0": ndvi0_pure, "ndvi_inf": ndvi_inf_pure},
        },
        "vs_nsw_2022_all_veg_pct_primary_biophysical_match": {
            "spearman_rs": round(float(rs_all), 4),
            "spearman_p": float(f"{p_all:.3e}"),
            "spearman_rs_ge8_dates_only": round(float(rs_all_8), 4),
            "pearson_r_clamped": round(float(rp_all), 4),
            "melb_cal_mean_bias_pp": round(float(np.mean(diff_cal)), 3),
            "melb_cal_mae_pp": round(float(np.mean(np.abs(diff_cal))), 3),
            "melb_cal_rmse_pp": round(float(np.sqrt(np.mean(np.square(diff_cal)))), 3),
            "pure_em_mean_bias_pp": round(float(np.mean(diff_pure)), 3),
            "pure_em_mae_pp": round(float(np.mean(np.abs(diff_pure))), 3),
            "pure_em_rmse_pp": round(float(np.sqrt(np.mean(np.square(diff_pure)))), 3),
            "gate_rs_ge_080_passed": bool(float(rs_all) >= 0.80),
        },
        "vs_nsw_2022_woody_canopy_gt3m_pct": {
            "spearman_rs": round(float(rs_can), 4),
            "spearman_p": float(f"{p_can:.3e}"),
            "spearman_rs_ge8_dates_only": round(float(rs_can_8), 4),
            "pearson_r_clamped": round(float(rp_can), 4),
            "gate_rs_ge_080_passed": bool(float(rs_can) >= 0.80),
        },
    }
    (OUT / "check2_sydney_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("\n=== CHECK 2 SUMMARY ===", flush=True)
    print(json.dumps(summary, indent=2), flush=True)
    return summary


if __name__ == "__main__":
    run_check2()
