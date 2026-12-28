"""Gate 5 Step 3 — Full Pre-Registered Statistical Inference, Sensitivity Matrix & Claim Governance (v3.2).

1. Invokes the OSF-locked `run_paper1_analysis.py --stage gate5 --confirm-osf-registered https://osf.io/8uw7q/overview
   --comparator-mode auto --sentinel2-parcel-csv results/gate5_sentinel2_parcel_medians.csv`
   (automatically enforcing the Gate 2 90-parcel audit promotion of `built_overture_strict`).
2. Executes EVERY remaining pre-registered Tier-1, Tier-2, frame-subset, and secondary structural analysis:
   - Tier-1 `S1`: Multi-season (`Spring 2025`, `Summer 2024-25`)
   - Tier-1 `S2`: Leave-one-operator-out, leave-one-state-out, equal-weight operator-clustered permutation
   - Tier-1 `S3`: Alternate built pool (`Overture OR WSF`)
   - Tier-1 `S4`: Merged contiguous campuses (`MEL10+11`, `SYD10+11`, `n = 17`)
   - Pre-registered frame checks (`05` §2.2): `Likely-only (n = 15)`, `Drop C2Z/E3 pure industrial`,
     `VIC original v1.1 shortlist subset`
   - Tier-2 `D1`: Similar land-age (`±10 yr`, with `10 km` fallback on `CDC Fyshwick` & `Equinix SY7`) +
     Pre-2000 brownfield vs Post-2005 greenfield subgroup analysis
   - Tier-2 `D2`: Large parcels (`>= 2.0 ha`)
   - Tier-2 `D3`: Closest-10 area match, EVI sensitivity, `Fold A` calibrated endmembers (`0.075/0.600`),
     non-roof open-ground green share (`fv_clamped / (1 - building_cover)`), and Overture building-cover contrast
   - Tier-2 `D4` (`RQ3`): Standardised `Spring 2025 - Summer 2025-26` seasonal greening amplitude z-score +
     VIC vs NSW descriptive rank-gap & amplitude-gap with 10,000-draw bootstrap 95% CIs + individual ACT sites
   - Secondary Structural Outcome (§5.2): Open LiDAR `>3 m` woody canopy bipartite permutation test across the
     11 sites with open LiDAR (`8` Greater Sydney + `2` ACT + `1` City of Melbourne `ME1/ME2`)
   - Complete 19-site profile table (`results/gate5_site_profiles.csv`)
   - Complete master JSON (`results/gate5_complete_analysis.json`)
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import pathlib
import subprocess
import sys
from typing import Any

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import analysis_inference as AI
import importlib
g5_s2 = importlib.import_module("30_gate5_extract_s2")
from common import OUT, rows, save, sha256_file

OSF_URL = "https://osf.io/8uw7q/overview"
SEED_MAIN = 20270212
N_DRAWS = 10000


def _extract_dict(
    panel: list[dict[str, str]],
    season: str,
    val_col: str = "fv_unclamped_pct",
    strict_only: bool = True,
    site_filter: set[str] | None = None,
    comp_filter_fn=None,
) -> tuple[dict[str, float], dict[str, dict[str, float]], dict[str, str], dict[str, str]]:
    dc_vals: dict[str, float] = {}
    comp_vals: dict[str, dict[str, float]] = {}
    ops: dict[str, str] = {}
    states: dict[str, str] = {}
    for r in panel:
        if r["season"] != season:
            continue
        s = r["site"]
        if site_filter is not None and s not in site_filter:
            continue
        raw_v = r.get(val_col, "")
        if raw_v in ("", "None", "nan"):
            continue
        val = float(raw_v)
        if not np.isfinite(val):
            continue
        ops[s] = r["operator"]
        states[s] = r["state"]
        if r["role"] == "dc":
            dc_vals[s] = val
        else:
            if strict_only and str(r.get("built_overture_strict", "")).lower() != "true":
                continue
            if comp_filter_fn is not None and not comp_filter_fn(r):
                continue
            comp_vals.setdefault(s, {})[r["property_id"]] = val
    valid = sorted(s for s in dc_vals if s in comp_vals and len(comp_vals[s]) >= 2)
    return (
        {s: dc_vals[s] for s in valid},
        {s: comp_vals[s] for s in valid},
        {s: ops[s] for s in valid},
        {s: states[s] for s in valid},
    )


def _pixel_clamped_diffs(
    panel: list[dict[str, str]],
    season: str,
    strict_only: bool = True,
    val_col: str = "fv_clamped_pure_pct",
    site_filter: set[str] | None = None,
) -> dict[str, dict[str, float]]:
    dc_v, comp_v, _, _ = _extract_dict(panel, season, val_col=val_col, strict_only=strict_only, site_filter=site_filter)
    out = {}
    for s in sorted(dc_v):
        c_arr = np.array(list(comp_v[s].values()), dtype=float)
        med = float(np.median(c_arr))
        iqr_lo, iqr_hi = [float(x) for x in np.quantile(c_arr, [0.25, 0.75])]
        out[s] = {
            "dc_pct": round(dc_v[s], 2),
            "comp_median_pct": round(med, 2),
            "comp_iqr": (round(iqr_lo, 2), round(iqr_hi, 2)),
            "diff_pp": round(dc_v[s] - med, 2),
            "n_comp": len(c_arr),
        }
    return out


def bootstrap_diff_ci(a: list[float], b: list[float], n_boot: int = 10000, seed: int = 20270212) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    aa = np.asarray(a, dtype=float)
    bb = np.asarray(b, dtype=float)
    obs = float(aa.mean() - bb.mean())
    draws = np.array([
        rng.choice(aa, size=len(aa), replace=True).mean() - rng.choice(bb, size=len(bb), replace=True).mean()
        for _ in range(n_boot)
    ])
    lo, hi = [float(x) for x in np.quantile(draws, [0.025, 0.975])]
    return {"mean_a": round(float(aa.mean()), 2), "mean_b": round(float(bb.mean()), 2), "diff_a_minus_b": round(obs, 2), "boot_95ci": [round(lo, 2), round(hi, 2)]}


def run_all_gate5_analyses() -> dict[str, Any]:
    panel_path = OUT / "gate5_sentinel2_parcel_medians.csv"
    if not panel_path.exists():
        raise SystemExit("Run 30_gate5_extract_s2.py first.")

    # 1. Execute locked official OSF-verified Gate 5 runner (`run_paper1_analysis.py --stage gate5`)
    print("=== 1. Running OSF-Locked `run_paper1_analysis.py --stage gate5` ===", flush=True)
    cmd = [
        sys.executable,
        str(HERE / "run_paper1_analysis.py"),
        "--stage", "gate5",
        "--confirm-osf-registered", OSF_URL,
        "--comparator-mode", "auto",
        "--sentinel2-parcel-csv", str(panel_path),
        "--n-draws", str(N_DRAWS),
    ]
    subprocess.run(cmd, check=True)
    official_g5 = json.loads((OUT / "gate5_paper1_results.json").read_text(encoding="utf-8"))

    panel = rows(panel_path)
    merged_s2 = rows(OUT / "gate5_merged_campuses_s2.csv")
    fb_10km = rows(OUT / "gate5_10km_fallback_s2.csv")
    lidar_rows = rows(OUT / "gate5_lidar_woody_canopy.csv") if (OUT / "gate5_lidar_woody_canopy.csv").exists() else []
    lidar_sum = json.loads((OUT / "gate5_lidar_summary.json").read_text(encoding="utf-8")) if (OUT / "gate5_lidar_summary.json").exists() else {}

    # Compute exact pixel-clamped percentage-point summary for Primary (Summer 2025-26, strict Overture)
    px_primary = _pixel_clamped_diffs(panel, "summer_2025_26", strict_only=True, val_col="fv_clamped_pure_pct")
    px_spring = _pixel_clamped_diffs(panel, "spring_2025", strict_only=True, val_col="fv_clamped_pure_pct")
    px_prior = _pixel_clamped_diffs(panel, "summer_2024_25", strict_only=True, val_col="fv_clamped_pure_pct")
    px_folda = _pixel_clamped_diffs(panel, "summer_2025_26", strict_only=True, val_col="fv_clamped_folda_pct")
    px_s3 = _pixel_clamped_diffs(panel, "summer_2025_26", strict_only=False, val_col="fv_clamped_pure_pct")

    # Helper to compute per-site unclamped percentile ranks
    def _site_ranks(season: str, strict_only: bool = True, val_col: str = "fv_unclamped_pct") -> dict[str, float]:
        dc_v, comp_v, _, _ = _extract_dict(panel, season, val_col=val_col, strict_only=strict_only)
        ranks = {}
        for s in sorted(dc_v):
            arr = np.array(list(comp_v[s].values()), dtype=float)
            v = dc_v[s]
            ranks[s] = round(100.0 * (float((arr < v).sum()) + 0.5 * float((arr == v).sum())) / len(arr), 2)
        return ranks

    ranks_sum26 = _site_ranks("summer_2025_26", strict_only=True)
    ranks_spr25 = _site_ranks("spring_2025", strict_only=True)
    ranks_sum25 = _site_ranks("summer_2024_25", strict_only=True)
    ranks_s3 = _site_ranks("summer_2025_26", strict_only=False)

    # ---- 2. Tier-1 S4: Merged Contiguous Campuses (MEL10+11, SYD10+11 -> n = 17) ----
    print("=== 2. Running Tier-1 S4 (Merged Campuses) & Pre-Registered Frame Subsets ===", flush=True)
    dc_p, comp_p, ops_p, states_p = _extract_dict(panel, "summer_2025_26", strict_only=True)
    # Build area map for comparators
    comp_area_map: dict[tuple[str, str], float] = {}
    for r in panel:
        if r["season"] == "summer_2025_26" and r["role"] == "comparator":
            comp_area_map[(r["site"], r["property_id"])] = float(r["area_ha"])

    m_lookup = {r["campus"]: float(r["fv_unclamped_pct"]) for r in merged_s2 if r["season"] == "summer_2025_26"}
    m_clamped = {r["campus"]: float(r["fv_clamped_pure_pct"]) for r in merged_s2 if r["season"] == "summer_2025_26"}
    dc_s4 = {s: v for s, v in dc_p.items() if s not in ("Digital Realty MEL10", "Digital Realty MEL11", "Digital Realty SYD10", "Digital Realty SYD11")}
    comp_s4 = {s: v for s, v in comp_p.items() if s in dc_s4}
    ops_s4 = {s: v for s, v in ops_p.items() if s in dc_s4}

    # MEL10+11 (3.03 ha -> [1.515, 6.06] ha from union of melw strict comparators)
    mel_pool_s4: dict[str, float] = {}
    for src_s in ("Digital Realty MEL10", "Digital Realty MEL11", "Equinix ME4"):
        for pid, val in comp_p.get(src_s, {}).items():
            a = comp_area_map.get((src_s, pid), 0.0)
            if 1.515 <= a <= 6.06:
                mel_pool_s4[pid] = val
    # SYD10+11 (3.48 ha -> [1.74, 6.96] ha from union of Erskine Park strict comparators)
    syd_pool_s4: dict[str, float] = {}
    for src_s in ("Digital Realty SYD10", "Digital Realty SYD11", "Digital Realty SYD14"):
        for pid, val in comp_p.get(src_s, {}).items():
            a = comp_area_map.get((src_s, pid), 0.0)
            if 1.74 <= a <= 6.96:
                syd_pool_s4[pid] = val

    dc_s4["Digital Realty MEL10+11"] = m_lookup["Digital Realty MEL10+11"]
    comp_s4["Digital Realty MEL10+11"] = mel_pool_s4
    ops_s4["Digital Realty MEL10+11"] = "Digital Realty"
    dc_s4["Digital Realty SYD10+11"] = m_lookup["Digital Realty SYD10+11"]
    comp_s4["Digital Realty SYD10+11"] = syd_pool_s4
    ops_s4["Digital Realty SYD10+11"] = "Digital Realty"
    s4_res = AI.paper1_bipartite_rank_test(dc_s4, comp_s4, operators=ops_s4, n_draws=N_DRAWS, seed=SEED_MAIN)
    s4_res["mel10_11_pool_n"] = len(mel_pool_s4)
    s4_res["syd10_11_pool_n"] = len(syd_pool_s4)

    # Pre-registered frame subsets (`05` §2.2)
    def _run_subset(label: str, keep_sites: set[str]) -> dict[str, Any]:
        dc_s, c_s, o_s, _ = _extract_dict(panel, "summer_2025_26", strict_only=True, site_filter=keep_sites)
        res = AI.paper1_bipartite_rank_test(dc_s, c_s, operators=o_s, n_draws=N_DRAWS, seed=SEED_MAIN)
        px_d = [px_primary[s]["diff_pp"] for s in sorted(dc_s)]
        res["pixel_clamped_median_diff_pp"] = round(float(np.median(px_d)), 2)
        res["subset_label"] = label
        return res

    likely_15 = {s for s, m in g5_s2.ACTIVE_19_META.items() if m["tier"] == "likely"}
    pure_ind_15 = {s for s, m in g5_s2.ACTIVE_19_META.items() if m["zone_group"] == "industrial"}
    v11_subset = {s for s, m in g5_s2.ACTIVE_19_META.items() if m["v11_orig"]}
    vic_only = {s for s, m in g5_s2.ACTIVE_19_META.items() if m["state"] == "VIC"}
    nsw_only = {s for s, m in g5_s2.ACTIVE_19_META.items() if m["state"] == "NSW"}

    frame_subsets = {
        "likely_only_n15": _run_subset("Likely-only (drop 4 formerly-possible sites)", likely_15),
        "drop_c2z_e3_pure_industrial_n15": _run_subset("Pure industrial zones only (drop C2Z/E3)", pure_ind_15),
        "vic_original_v11_national_n16": _run_subset("Drop post-v1.1 VIC additions (Clayton, Mitcham, AWS MEL22)", v11_subset),
        "vic_only_n8": _run_subset("Victoria only (n=8)", vic_only),
        "nsw_only_n9": _run_subset("New South Wales only (n=9)", nsw_only),
    }

    # ---- 3. Tier-2 D1: Similar Land-Age (±10 yr, 10 km fallback on Fyshwick & SY7) + Brownfield vs Greenfield ----
    print("=== 3. Running Tier-2 Diagnostics (D1, D2, D3, D4) ===", flush=True)
    greenfield_sites = {s for s, m in g5_s2.ACTIVE_19_META.items() if not m["brownfield"]}
    brownfield_sites = {s for s, m in g5_s2.ACTIVE_19_META.items() if m["brownfield"]}

    # Build D1 similar-age comparator pools (strict Overture, using 10 km fallback for CDC Fyshwick & Equinix SY7 if <10)
    dc_d1, comp_d1, ops_d1, _ = _extract_dict(
        panel, "summer_2025_26", strict_only=True,
        site_filter=greenfield_sites,
        comp_filter_fn=lambda r: str(r.get("similar_age_10yr", "")).lower() == "true",
    )
    # Apply 10 km fallback for CDC Fyshwick and Equinix SY7
    fb_lookup: dict[str, dict[str, float]] = {}
    for r in fb_10km:
        if r["season"] == "summer_2025_26" and str(r.get("built_overture_strict", "")).lower() == "true" and str(r.get("similar_age_10yr", "")).lower() == "true":
            fb_lookup.setdefault(r["site"], {})[r["property_id"]] = float(r["fv_unclamped_pct"])
    for fb_s in ("CDC Fyshwick", "Equinix SY7"):
        if fb_s in dc_d1 and len(comp_d1.get(fb_s, {})) < 10 and fb_s in fb_lookup and len(fb_lookup[fb_s]) > len(comp_d1.get(fb_s, {})):
            comp_d1[fb_s] = fb_lookup[fb_s]

    d1_greenfield_sim_age = AI.paper1_bipartite_rank_test(dc_d1, comp_d1, operators=ops_d1, n_draws=N_DRAWS, seed=SEED_MAIN)
    d1_greenfield_sim_age["site_pool_sizes"] = {s: len(comp_d1[s]) for s in sorted(comp_d1)}
    # Also all-19 similar-age (greenfield + brownfield matched to ±10 yr peers)
    dc_d1_all, comp_d1_all, ops_d1_all, _ = _extract_dict(
        panel, "summer_2025_26", strict_only=True,
        comp_filter_fn=lambda r: str(r.get("similar_age_10yr", "")).lower() == "true",
    )
    for fb_s in ("CDC Fyshwick", "Equinix SY7"):
        if fb_s in dc_d1_all and len(comp_d1_all.get(fb_s, {})) < 10 and fb_s in fb_lookup:
            comp_d1_all[fb_s] = fb_lookup[fb_s]
    d1_all_sim_age = AI.paper1_bipartite_rank_test(dc_d1_all, comp_d1_all, operators=ops_d1_all, n_draws=N_DRAWS, seed=SEED_MAIN)
    d1_greenfield_allcomp = _run_subset("Greenfield post-2005 sites (all built comparators)", greenfield_sites)
    d1_brownfield_allcomp = _run_subset("Brownfield pre-2000 sites (all built comparators)", brownfield_sites)

    # ---- Tier-2 D2: Large parcels (>= 2.0 ha) ----
    large_sites = {
        r["site"] for r in panel
        if r["season"] == "summer_2025_26" and r["role"] == "dc" and float(r["area_ha"]) >= 2.0
    }
    d2_large = _run_subset("Large parcels >= 2.0 ha", large_sites)

    # ---- Tier-2 D3: Closest-10 area match, EVI, Fold-A endmembers, Non-roof open-ground green share, Building cover ----
    # Closest-10 area match
    dc_areas = {r["site"]: float(r["area_ha"]) for r in panel if r["season"] == "summer_2025_26" and r["role"] == "dc"}
    comp_closest10: dict[str, dict[str, float]] = {}
    for s in sorted(dc_p):
        c_items = [
            (abs(float(r["area_ha"]) - dc_areas[s]), r["property_id"], float(r["fv_unclamped_pct"]))
            for r in panel
            if r["season"] == "summer_2025_26" and r["site"] == s and r["role"] == "comparator" and str(r["built_overture_strict"]).lower() == "true"
        ]
        c_items.sort(key=lambda x: (x[0], x[1]))
        comp_closest10[s] = {pid: val for _, pid, val in c_items[:10]}
    d3_closest10 = AI.paper1_bipartite_rank_test(dc_p, comp_closest10, operators=ops_p, n_draws=N_DRAWS, seed=SEED_MAIN)

    # EVI sensitivity
    dc_evi, comp_evi, ops_evi, _ = _extract_dict(panel, "summer_2025_26", val_col="mean_evi", strict_only=True)
    d3_evi = AI.paper1_bipartite_rank_test(dc_evi, comp_evi, operators=ops_evi, n_draws=N_DRAWS, seed=SEED_MAIN)

    # Non-roof open-ground greenness (`fv_clamped_pure_pct / (1 - building_cover)` where building_cover in [0, 0.90])
    dc_og: dict[str, float] = {}
    comp_og: dict[str, dict[str, float]] = {}
    ops_og: dict[str, str] = {}
    dc_bc: dict[str, float] = {}
    comp_bc: dict[str, dict[str, float]] = {}
    for r in panel:
        if r["season"] != "summer_2025_26":
            continue
        if r["role"] == "comparator" and str(r["built_overture_strict"]).lower() != "true":
            continue
        bc_str = r.get("building_cover", "")
        if bc_str in ("", "None", "nan"):
            continue
        bc = float(bc_str)
        fv_c = float(r["fv_clamped_pure_pct"])
        s = r["site"]
        ops_og[s] = r["operator"]
        if r["role"] == "dc":
            dc_bc[s] = 100.0 * bc
            if bc < 0.90:
                dc_og[s] = min(100.0, fv_c / max(1.0 - bc, 0.10))
        else:
            comp_bc.setdefault(s, {})[r["property_id"]] = 100.0 * bc
            if bc < 0.90:
                comp_og.setdefault(s, {})[r["property_id"]] = min(100.0, fv_c / max(1.0 - bc, 0.10))
    valid_og = sorted(s for s in dc_og if s in comp_og and len(comp_og[s]) >= 2)
    d3_open_ground = AI.paper1_bipartite_rank_test(
        {s: dc_og[s] for s in valid_og}, {s: comp_og[s] for s in valid_og},
        operators={s: ops_og[s] for s in valid_og}, n_draws=N_DRAWS, seed=SEED_MAIN,
    )
    # Building coverage contrast (Overture 2026-12-16.0, ODbL 1.0 supplement; note SYD14/SY7 may have low Overture roof completeness)
    valid_bc = sorted(s for s in dc_bc if s in comp_bc and dc_bc[s] >= 10.0)
    d3_building_cover = AI.paper1_bipartite_rank_test(
        {s: dc_bc[s] for s in valid_bc}, {s: comp_bc[s] for s in valid_bc},
        operators={s: ops_og[s] for s in valid_bc}, n_draws=N_DRAWS, seed=SEED_MAIN,
    )
    d3_building_cover["note"] = "Restricted to study DCs with Overture building_cover >= 10% (excludes newer builds absent from Overture)."
    d3_building_cover["excluded_low_overture_dcs"] = sorted(s for s in dc_bc if dc_bc[s] < 10.0)

    # Fold A endmember sensitivity (clamped pp difference)
    d3_folda_median_diff_pp = round(float(np.median([px_folda[s]["diff_pp"] for s in sorted(px_folda)])), 2)

    # ---- Tier-2 D4 (RQ3): Cross-state descriptive comparison (VIC vs NSW + ACT individual) & Seasonal Amplitude ----
    d4_z = official_g5["inference_suite"]["tier2_d4_spring_minus_summer_zscore"]
    vic_ranks = [ranks_sum26[s] for s in sorted(vic_only)]
    nsw_ranks = [ranks_sum26[s] for s in sorted(nsw_only)]
    vic_diffs = [px_primary[s]["diff_pp"] for s in sorted(vic_only)]
    nsw_diffs = [px_primary[s]["diff_pp"] for s in sorted(nsw_only)]
    vic_z = [d4_z[s] for s in sorted(vic_only) if s in d4_z]
    nsw_z = [d4_z[s] for s in sorted(nsw_only) if s in d4_z]

    rq3_state_profile = {
        "vic_n": len(vic_only),
        "nsw_n": len(nsw_only),
        "act_n": 2,
        "rank_gap_vic_minus_nsw": bootstrap_diff_ci(vic_ranks, nsw_ranks),
        "pp_diff_vic_minus_nsw": bootstrap_diff_ci(vic_diffs, nsw_diffs),
        "amplitude_z_vic_minus_nsw": bootstrap_diff_ci(vic_z, nsw_z),
        "vic_median_diff_pp": round(float(np.median(vic_diffs)), 2),
        "nsw_median_diff_pp": round(float(np.median(nsw_diffs)), 2),
        "act_individual": {
            s: {
                "rank_sum26": ranks_sum26[s],
                "dc_pct": px_primary[s]["dc_pct"],
                "comp_median_pct": px_primary[s]["comp_median_pct"],
                "diff_pp": px_primary[s]["diff_pp"],
                "amplitude_z": d4_z.get(s),
            }
            for s in ("CDC Fyshwick", "Equinix CA1")
        },
    }

    # ---- 4. Open LiDAR `>3 m` Woody Canopy Bipartite Spatial-Null Test ----
    lidar_bipartite = None
    if lidar_rows:
        dc_l: dict[str, float] = {}
        comp_l: dict[str, dict[str, float]] = {}
        ops_l: dict[str, str] = {}
        for r in lidar_rows:
            s = r["site"]
            v = float(r["woody_canopy_gt3m_pct"])
            ops_l[s] = r["operator"]
            if r["role"] == "dc":
                dc_l[s] = v
            elif str(r.get("built_overture_strict", "")).lower() == "true":
                comp_l.setdefault(s, {})[r["property_id"]] = v
        valid_l = sorted(s for s in dc_l if s in comp_l and len(comp_l[s]) >= 2)
        if valid_l:
            lidar_bipartite = AI.paper1_bipartite_rank_test(
                {s: dc_l[s] for s in valid_l}, {s: comp_l[s] for s in valid_l},
                operators={s: ops_l[s] for s in valid_l}, n_draws=N_DRAWS, seed=SEED_MAIN,
            )
            # Also NSW 0-3m low veg contrast (8 Greater Sydney sites)
            dc_low: dict[str, float] = {}
            comp_low: dict[str, dict[str, float]] = {}
            ops_low: dict[str, str] = {}
            for r in lidar_rows:
                if r.get("low_veg_0_3m_pct") in ("", "None", None):
                    continue
                s = r["site"]
                v = float(r["low_veg_0_3m_pct"])
                ops_low[s] = r["operator"]
                if r["role"] == "dc":
                    dc_low[s] = v
                elif str(r.get("built_overture_strict", "")).lower() == "true":
                    comp_low.setdefault(s, {})[r["property_id"]] = v
            valid_low = sorted(s for s in dc_low if s in comp_low and len(comp_low[s]) >= 2)
            if valid_low:
                lidar_bipartite["sydney_low_0_3m_veg_bipartite"] = AI.paper1_bipartite_rank_test(
                    {s: dc_low[s] for s in valid_low}, {s: comp_low[s] for s in valid_low},
                    operators={s: ops_low[s] for s in valid_low}, n_draws=N_DRAWS, seed=SEED_MAIN,
                )

    # ---- 5. Build Complete 19-Site Profile Table ----
    lidar_by_site = {x["site"]: x for x in lidar_sum.get("site_summaries", [])}
    dc_ndvi_26 = {r["site"]: float(r["mean_ndvi"]) for r in panel if r["season"] == "summer_2025_26" and r["role"] == "dc"}
    dc_dates_26 = {r["site"]: int(r["n_valid_dates"]) for r in panel if r["season"] == "summer_2025_26" and r["role"] == "dc"}

    site_profiles = []
    for s in sorted(g5_s2.ACTIVE_19_META.keys(), key=lambda k: (g5_s2.ACTIVE_19_META[k]["state"], k)):
        m = g5_s2.ACTIVE_19_META[s]
        p26 = px_primary[s]
        p_sp = px_spring[s]
        p25 = px_prior[s]
        lr = lidar_by_site.get(s, {})
        site_profiles.append({
            "site": s,
            "state": m["state"],
            "operator": m["operator"],
            "zone": m["zone"],
            "tier": m["tier"],
            "area_ha": dc_areas[s],
            "land_first_built_on": m["land_yr"],
            "brownfield": m["brownfield"],
            "open_yr": m["open_yr"],
            "dc_building_cover_pct": round(dc_bc.get(s, float("nan")), 1) if s in dc_bc else None,
            "n_comp_strict_sum26": p26["n_comp"],
            "dc_valid_dates_sum26": dc_dates_26[s],
            "dc_mean_ndvi_sum26": round(dc_ndvi_26[s], 4),
            "dc_fv_sum26_pct": p26["dc_pct"],
            "comp_med_fv_sum26_pct": p26["comp_median_pct"],
            "diff_sum26_pp": p26["diff_pp"],
            "rank_sum26_pct": ranks_sum26[s],
            "dc_fv_spr25_pct": p_sp["dc_pct"],
            "diff_spr25_pp": p_sp["diff_pp"],
            "rank_spr25_pct": ranks_spr25[s],
            "dc_fv_sum25_pct": p25["dc_pct"],
            "diff_sum25_pp": p25["diff_pp"],
            "rank_sum25_pct": ranks_sum25[s],
            "spring_minus_summer_pp": round(p_sp["dc_pct"] - p26["dc_pct"], 2),
            "amplitude_z_d4": d4_z.get(s),
            "rank_s3_all_built": ranks_s3[s],
            "diff_s3_pp": px_s3[s]["diff_pp"],
            "lidar_source": lr.get("lidar_source", ""),
            "dc_woody_canopy_pct": lr.get("dc_woody_canopy_pct"),
            "comp_med_woody_canopy_pct": lr.get("comp_median_woody_canopy_pct"),
            "diff_woody_pp": lr.get("diff_woody_pp"),
            "rank_woody_pct": lr.get("woody_percentile_rank"),
        })
    save("gate5_site_profiles.csv", site_profiles)

    # Re-evaluate complete Tier-1 consistency including S4
    prim = official_g5["inference_suite"]["primary_summer_2025_26"]
    p_sign = 1 if prim["observed_mean_rank"] > 50.0 else (-1 if prim["observed_mean_rank"] < 50.0 else 0)
    s4_same_sign = (s4_res["observed_mean_rank"] > 50.0 and p_sign > 0) or (s4_res["observed_mean_rank"] < 50.0 and p_sign < 0)
    all_tier1_consistent = bool(official_g5["inference_suite"]["tier1_direction_consistent"] and s4_same_sign)

    px_primary_median_diff = round(float(np.median([px_primary[s]["diff_pp"] for s in sorted(px_primary)])), 2)
    px_primary_mean_diff = round(float(np.mean([px_primary[s]["diff_pp"] for s in sorted(px_primary)])), 2)
    px_primary_dc_median = round(float(np.median([px_primary[s]["dc_pct"] for s in sorted(px_primary)])), 2)
    px_primary_comp_median = round(float(np.median([px_primary[s]["comp_median_pct"] for s in sorted(px_primary)])), 2)

    complete = {
        "executed_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "osf_registration": OSF_URL,
        "n_study_sites_primary": len(site_profiles),
        "primary_comparator_pool": official_g5["inference_suite"]["primary_pool"],
        "official_gate5_run_paper1_analysis": official_g5["inference_suite"],
        "pixel_clamped_primary_summary": {
            "dc_median_fv_pct": px_primary_dc_median,
            "comp_median_of_medians_fv_pct": px_primary_comp_median,
            "median_diff_pp": px_primary_median_diff,
            "mean_diff_pp": px_primary_mean_diff,
            "n_sites_below_comp_median": sum(1 for s in px_primary if px_primary[s]["diff_pp"] < 0),
            "n_sites_above_comp_median": sum(1 for s in px_primary if px_primary[s]["diff_pp"] > 0),
            "spring_2025_median_diff_pp": round(float(np.median([px_spring[s]["diff_pp"] for s in sorted(px_spring)])), 2),
            "summer_2024_25_median_diff_pp": round(float(np.median([px_prior[s]["diff_pp"] for s in sorted(px_prior)])), 2),
            "s3_overture_or_wsf_median_diff_pp": round(float(np.median([px_s3[s]["diff_pp"] for s in sorted(px_s3)])), 2),
            "fold_a_endmembers_median_diff_pp": d3_folda_median_diff_pp,
        },
        "tier1_s4_merged_campuses": s4_res,
        "all_tier1_s1_to_s4_direction_consistent": all_tier1_consistent,
        "preregistered_frame_subsets": frame_subsets,
        "tier2_d1_development_era": {
            "greenfield_similar_age_10yr_with_10km_fallback": d1_greenfield_sim_age,
            "all_19_similar_age_10yr_with_10km_fallback": d1_all_sim_age,
            "greenfield_all_built_comparators": d1_greenfield_allcomp,
            "brownfield_pre2000_all_built_comparators": d1_brownfield_allcomp,
        },
        "tier2_d2_large_parcels_ge2ha": d2_large,
        "tier2_d3_structural_and_index_checks": {
            "closest_10_area_match": d3_closest10,
            "evi_index": d3_evi,
            "non_roof_open_ground_green_share": d3_open_ground,
            "overture_building_cover_contrast": d3_building_cover,
            "fold_a_endmembers_median_diff_pp": d3_folda_median_diff_pp,
        },
        "tier2_d4_rq3_state_and_season": rq3_state_profile,
        "secondary_open_lidar_woody_canopy": {
            "bipartite_test": lidar_bipartite,
            "summary": lidar_sum,
        },
        "artifact_checksums_sha256": {
            fn: sha256_file(OUT / fn)
            for fn in (
                "gate5_unique_parcels_s2.csv",
                "gate5_sentinel2_parcel_medians.csv",
                "gate5_merged_campuses_s2.csv",
                "gate5_10km_fallback_s2.csv",
                "gate5_lidar_woody_canopy.csv",
                "gate5_site_profiles.csv",
                "gate5_paper1_results.json",
            )
            if (OUT / fn).exists()
        },
    }
    (OUT / "gate5_complete_analysis.json").write_text(json.dumps(complete, indent=2) + "\n", encoding="utf-8")
    print("\n=== GATE 5 COMPLETE ANALYSIS SUMMARY ===", flush=True)
    print(json.dumps({
        "n_sites": complete["n_study_sites_primary"],
        "primary_pool": complete["primary_comparator_pool"],
        "primary_bipartite": prim,
        "pixel_clamped_primary": complete["pixel_clamped_primary_summary"],
        "all_tier1_s1_to_s4_consistent": all_tier1_consistent,
        "claim_governance_tier": official_g5["inference_suite"]["claim_governance_tier"],
        "s4_merged": s4_res,
        "d1_greenfield_sim_age": d1_greenfield_sim_age,
        "d1_brownfield": d1_brownfield_allcomp,
        "lidar_bipartite": lidar_bipartite,
    }, indent=2), flush=True)
    return complete


if __name__ == "__main__":
    run_all_gate5_analyses()
