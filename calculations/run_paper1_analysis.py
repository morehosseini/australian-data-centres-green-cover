"""Pre-Registration-Locked Execution Orchestrator for Paper 1 (Gates 4 & 5).

Target venue: Smart and Sustainable Built Environment (SASBE, Emerald Publishing; ISSN 2046-6099)
Alternate venue: Urban Forestry & Urban Greening (Elsevier)

Design & Integrity Safeguard:
- Refuses to execute Gate 4 or Gate 5 unless `--confirm-osf-registered <OSF_DOI_OR_URL>`
  is explicitly supplied AFTER Gate 1 sign-off, Gate 2 eligibility & 90-parcel dual-author audit,
  and Gate 3 time-stamped OSF pre-registration.
- Supports `--dry-run` (default safe mode) to verify pre-OSF inputs and output exact
  execution metadata with ZERO Sentinel-2 pixel reads.
- When unlocked post-OSF with extracted seasonal Sentinel-2 parcel values (`--sentinel2-parcel-csv`),
  executes the complete pre-registered Paper 1 inference and sensitivity suite (`S1`, `S2`, `S3`,
  `D4`, and Tiered Claim Governance from Protocol Section 7.3) deterministically.

Usage:
  # Safe pre-OSF verification (zero imagery read):
  python run_paper1_analysis.py --dry-run

  # Post-OSF Gate 4 validation check gate:
  python run_paper1_analysis.py --stage gate4 --confirm-osf-registered https://osf.io/<ID> \
      --check1-collection-csv results/check1_l2a_vs_c1.csv

  # Post-Gate-4 Gate 5 study-site statistical inference & sensitivity suite:
  python run_paper1_analysis.py --stage gate5 --confirm-osf-registered https://osf.io/<ID> \
      --sentinel2-parcel-csv results/sentinel2_parcel_medians.csv --comparator-mode auto
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import pathlib
import sys
from typing import Any

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import analysis_inference as AI
import common

COMPULSORY_SEASONS: list[dict[str, str]] = [
    {"key": "summer_2025_26", "label": "Summer 2025-26 (Primary)", "start": "2025-12-01", "end": "2026-02-28", "min_valid_dates": "5"},
    {"key": "spring_2025", "label": "Spring 2025 (Phenology Check)", "start": "2025-09-01", "end": "2025-11-30", "min_valid_dates": "3"},
    {"key": "summer_2024_25", "label": "Summer 2024-25 (Prior-Year Check)", "start": "2024-12-01", "end": "2025-02-28", "min_valid_dates": "5"},
]

MASK_PARAMETERS: dict[str, Any] = {
    "collection": "sentinel-2-c1-l2a",
    "stac_endpoint": "https://earth-search.aws.element84.com/v1",
    "cloud_scene_max_pct": 30.0,
    "scl_dilated_classes": [3, 8, 9, 10, 11],
    "cloud_dilation_pixels": 2,
    "cloud_dilation_metres": 20,
    "bright_roof_override": {
        "scl_classes": [8, 9],
        "min_persistence_freq": 0.50,
        "min_b02": 0.22,
        "min_b11_to_b02_ratio": 0.85,
    },
    "water_mask": {"scl_water_class": 6, "ndwi_threshold": 0.10},
    "bad_sensor_scl_classes": [0, 1],
    "parcel_min_clear_fraction": 0.90,
    "rank_on_unclamped_fv": True,
    "clamp_pp_summaries_to": [0.0, 100.0],
}

CHECK1_GATES: dict[str, Any] = {
    "cir_olofsson_min_kappa": 0.85,
    "cir_olofsson_min_overall_acc": 0.90,
    "fold_b_max_abs_bias_pp": 3.0,
    "fold_b_max_rmse_pp": 5.0,
    "l2a_vs_c1_max_mae_pp": 1.5,
    "l2a_vs_c1_max_rmse_pp": 2.5,
    "l2a_vs_c1_bland_altman_95_loa_pp": [-4.0, 4.0],
}

CHECK2_GATES: dict[str, Any] = {
    "sample_blocks": 60,
    "seed": 20270226,
    "two_summer_window": "2021-10-01..2022-02-28 + 2022-10-01..2023-02-28",
    "min_spearman_rs": 0.80,
}

CHECK3_GATES: dict[str, Any] = {
    "sample_blocks": 20,
    "seed": 20270227,
    "min_spearman_rs": 0.80,
    "max_rmse_pp": 5.0,
}


def load_pre_osf_inventory() -> dict[str, Any]:
    """Read strictly pre-registered geometry/metadata counts (zero vegetation values)."""
    v3_root = HERE.parent
    disp_path = v3_root / "03_Master_Site_Disposition_v3.csv"
    audit_path = v3_root / "09_Stratified_90_Property_Audit_Sheet.csv"
    mel_val_path = common.OUT / "melbourne_validation_properties.csv"
    syd_val_path = common.OUT / "sydney_check_blocks.csv"

    with open(disp_path, encoding="utf-8", newline="") as f:
        disp_rows = list(csv.DictReader(f))
    likely = [r for r in disp_rows if r["paper1_open_data_status"] == "likely"]
    possible = [r for r in disp_rows if r["paper1_open_data_status"] == "possible"]

    with open(mel_val_path, encoding="utf-8", newline="") as f:
        mel_rows = list(csv.DictReader(f))
    mel_strict = [r for r in mel_rows if r.get("free_strict_all_14_sites") == "True"]

    with open(syd_val_path, encoding="utf-8", newline="") as f:
        syd_rows = list(csv.DictReader(f))

    with open(audit_path, encoding="utf-8", newline="") as f:
        audit_rows = list(csv.DictReader(f))
    coded_audit = sum(1 for r in audit_rows if r.get("consensus_code", "").strip() != "")

    return {
        "total_disposition_rows": len(disp_rows),
        "likely_sites": len(likely),
        "possible_sites": len(possible),
        "likely_site_names": [r["site"] for r in likely],
        "possible_site_names": [r["site"] for r in possible],
        "melb_check1_strict_parcels": len(mel_strict),
        "syd_check2_clean_blocks": len(syd_rows),
        "audit_90_rows_total": len(audit_rows),
        "audit_90_rows_coded": coded_audit,
        "disposition_sha256": hashlib.sha256(disp_path.read_bytes()).hexdigest(),
        "audit_90_sha256": hashlib.sha256(audit_path.read_bytes()).hexdigest(),
    }


def evaluate_audit_90_decision(audit_rows: list[dict[str, str]]) -> dict[str, Any]:
    """Compute stratum fail rates from completed dual-author 90-parcel audit (`P1-RPT-04`).
    Promotes `built_overture_strict` to primary if any jurisdiction's WSF-only fail rate > 10%
    while Overture >= 10% fail rate <= 10%.
    """
    incomplete = [r["audit_id"] for r in audit_rows if not r.get("consensus_code", "").strip()]
    if incomplete:
        raise RuntimeError(
            f"Gate 2 90-parcel audit is incomplete ({len(incomplete)}/{len(audit_rows)} uncoded). "
            "Both human authors must complete `09_Stratified_90_Property_Audit_Sheet.csv` first."
        )

    summary: dict[str, dict[str, float]] = {}
    promote_strict = False
    for jur in ("VIC", "NSW", "ACT"):
        jur_rows = [r for r in audit_rows if r["jurisdiction"] == jur]
        ov_rows = [r for r in jur_rows if r["stratum"] == "overture_ge_10pct"]
        wsf_rows = [r for r in jur_rows if r["stratum"] == "wsf_only_lt_10pct_overture"]
        ov_fail = sum(1 for r in ov_rows if r["consensus_code"].strip() != "1") / max(1, len(ov_rows))
        wsf_fail = sum(1 for r in wsf_rows if r["consensus_code"].strip() != "1") / max(1, len(wsf_rows))
        summary[jur] = {"overture_fail_rate": round(ov_fail, 4), "wsf_only_fail_rate": round(wsf_fail, 4)}
        if wsf_fail > 0.10 and ov_fail <= 0.10:
            promote_strict = True

    return {
        "jurisdiction_fail_rates": summary,
        "recommended_primary_comparator_pool": "built_overture_strict" if promote_strict else "built_overture_or_wsf",
        "promote_strict_triggered": promote_strict,
    }


def run_gate5_inference_suite(
    parcel_rows: list[dict[str, str]],
    primary_pool: str = "built_overture_or_wsf",
    n_draws: int = 10000,
    seed: int = 20270212,
) -> dict[str, Any]:
    """Execute full pre-registered Paper 1 Gate 5 inference & Tier-1/Tier-2 sensitivity suite.

    Expected CSV columns in `parcel_rows`:
      season (`summer_2025_26` | `spring_2025` | `summer_2024_25`),
      site, state, operator, role (`dc` | `comparator`), property_id,
      built_overture_strict (`True` | `False`), fv_unclamped_pct (float).
    """
    def _extract_season(season_key: str, strict_only: bool) -> tuple[dict[str, float], dict[str, dict[str, float]], dict[str, str], dict[str, str]]:
        dc_vals: dict[str, float] = {}
        comp_vals: dict[str, dict[str, float]] = {}
        ops: dict[str, str] = {}
        states: dict[str, str] = {}
        for r in parcel_rows:
            if r["season"] != season_key:
                continue
            s = r["site"]
            ops[s] = r["operator"]
            states[s] = r["state"]
            val = float(r["fv_unclamped_pct"])
            if r["role"] == "dc":
                dc_vals[s] = val
            else:
                if strict_only and str(r.get("built_overture_strict", "")).lower() != "true":
                    continue
                comp_vals.setdefault(s, {})[r["property_id"]] = val
        valid_sites = sorted(s for s in dc_vals if s in comp_vals and len(comp_vals[s]) >= 2)
        return (
            {s: dc_vals[s] for s in valid_sites},
            {s: comp_vals[s] for s in valid_sites},
            {s: ops[s] for s in valid_sites},
            {s: states[s] for s in valid_sites},
        )

    strict_primary = primary_pool == "built_overture_strict"
    dc_p, comp_p, ops_p, states_p = _extract_season("summer_2025_26", strict_only=strict_primary)
    primary = AI.paper1_bipartite_rank_test(dc_p, comp_p, operators=ops_p, n_draws=n_draws, seed=seed)
    primary_sign = 1 if primary["observed_mean_rank"] > 50.0 else (-1 if primary["observed_mean_rank"] < 50.0 else 0)

    # S1: Multi-season stability (Spring 2025 & Summer 2024-25)
    s1_results: dict[str, Any] = {}
    for sk in ("spring_2025", "summer_2024_25"):
        dc_s, comp_s, ops_s, _ = _extract_season(sk, strict_only=strict_primary)
        if dc_s:
            s1_results[sk] = AI.paper1_bipartite_rank_test(dc_s, comp_s, operators=ops_s, n_draws=n_draws, seed=seed)

    # S2: Leave-one-operator-out & leave-one-state-out
    loo_operator: dict[str, Any] = {}
    for op_drop in sorted(set(ops_p.values())):
        keep = [s for s in dc_p if ops_p[s] != op_drop]
        if len(keep) >= 2:
            loo_operator[op_drop] = AI.paper1_bipartite_rank_test(
                {s: dc_p[s] for s in keep}, {s: comp_p[s] for s in keep},
                operators={s: ops_p[s] for s in keep}, n_draws=min(2000, n_draws), seed=seed,
            )

    loo_state: dict[str, Any] = {}
    for st_drop in sorted(set(states_p.values())):
        keep = [s for s in dc_p if states_p[s] != st_drop]
        if len(keep) >= 2:
            loo_state[st_drop] = AI.paper1_bipartite_rank_test(
                {s: dc_p[s] for s in keep}, {s: comp_p[s] for s in keep},
                operators={s: ops_p[s] for s in keep}, n_draws=min(2000, n_draws), seed=seed,
            )

    # S3: Alternate built-status pool (strict Overture vs Overture OR WSF)
    dc_alt, comp_alt, ops_alt, _ = _extract_season("summer_2025_26", strict_only=not strict_primary)
    s3_alt = AI.paper1_bipartite_rank_test(dc_alt, comp_alt, operators=ops_alt, n_draws=n_draws, seed=seed) if dc_alt else None

    # D4: Seasonal Spring - Summer amplitude z-score (RQ3)
    dc_sp, comp_sp, _, _ = _extract_season("spring_2025", strict_only=strict_primary)
    common_sp = sorted(set(dc_sp).intersection(dc_p))
    d4_z = (
        AI.seasonal_amplitude_zscore(
            {s: dc_sp[s] for s in common_sp}, {s: dc_p[s] for s in common_sp},
            {s: comp_sp[s] for s in common_sp}, {s: comp_p[s] for s in common_sp},
        )
        if common_sp
        else {}
    )

    # Evaluate Tier-1 directional consistency (Protocol Section 7.3)
    def _same_sign(rank_val: float) -> bool:
        return (rank_val > 50.0 and primary_sign > 0) or (rank_val < 50.0 and primary_sign < 0)

    tier1_checks = [
        _same_sign(primary["operator_equal_weight_rank"]),
        all(_same_sign(v["observed_mean_rank"]) for v in s1_results.values()),
        all(_same_sign(v["observed_mean_rank"]) for v in loo_operator.values()),
        all(_same_sign(v["observed_mean_rank"]) for v in loo_state.values()),
        (_same_sign(s3_alt["observed_mean_rank"]) if s3_alt else True),
    ]
    tier1_consistent = all(tier1_checks)

    if not primary["outside_95_null"]:
        claim_tier = "INSIDE_95_NULL_NO_DETECTABLE_DIFFERENCE"
    elif abs(primary["observed_median_diff_pp"]) >= 5.0 and tier1_consistent:
        claim_tier = "PRIMARY_UNQUALIFIED_CONTRAST_CHECK_D1_BEFORE_FINAL_CLAIM"
    else:
        claim_tier = "SMALL_OR_STRUCTURALLY_SENSITIVE_DIFFERENCE"

    return {
        "primary_pool": primary_pool,
        "primary_summer_2025_26": primary,
        "tier1_s1_seasons": s1_results,
        "tier1_s2_leave_one_operator_out": loo_operator,
        "tier1_s2_leave_one_state_out": loo_state,
        "tier1_s3_alternate_built_pool": s3_alt,
        "tier2_d4_spring_minus_summer_zscore": d4_z,
        "tier1_direction_consistent": tier1_consistent,
        "claim_governance_tier": claim_tier,
    }


def run_gate4_checks(osf_ref: str, check1_collection_csv: pathlib.Path | None) -> dict[str, Any]:
    """Verify Gate 4 prerequisites & execute pre-registered Check 1 collection-agreement gate."""
    report: dict[str, Any] = {
        "stage": "gate4",
        "osf_registration": osf_ref,
        "executed_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "check1_gates": CHECK1_GATES,
        "check2_gates": CHECK2_GATES,
        "check3_gates": CHECK3_GATES,
    }
    if check1_collection_csv and check1_collection_csv.exists():
        with open(check1_collection_csv, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        l2a = [float(r["l2a_pct"]) for r in rows]
        c1 = [float(r["c1_l2a_pct"]) for r in rows]
        report["check1_collection_agreement"] = AI.evaluate_collection_agreement_gate(l2a, c1)
    else:
        report["status"] = "READY_FOR_RASTER_EXTRACTION"
        report["note"] = (
            "Supply Check 1 Fold A/B 20 cm CIR outputs and 2019-20 l2a/c1-l2a CSV "
            "via --check1-collection-csv to evaluate the Bland-Altman pass gate."
        )
    return report


def run_dry_run_manifest() -> dict[str, Any]:
    inv = load_pre_osf_inventory()
    return {
        "script": "run_paper1_analysis.py",
        "version": "3.1.1-sasbe",
        "mode": "dry_run_locked",
        "vegetation_pixels_read": 0,
        "pre_registration_lock": "ENFORCED — requires --confirm-osf-registered <OSF_DOI_OR_URL> to execute Gate 4 or Gate 5.",
        "inventory": inv,
        "compulsory_seasons": COMPULSORY_SEASONS,
        "mask_parameters": MASK_PARAMETERS,
        "validation_gates": {"check1": CHECK1_GATES, "check2": CHECK2_GATES, "check3": CHECK3_GATES},
        "inference": {
            "primary_test": "analysis_inference.paper1_bipartite_rank_test",
            "n_draws": 10000,
            "seed": 20270212,
            "co_reported_cluster_test": "equal_weight_operator_averaged_rank_permutation",
            "seasonal_amplitude": "analysis_inference.seasonal_amplitude_zscore",
            "claim_governance": "Protocol v3.0 Section 7.3",
        },
        "audit_90_status": "PENDING_DUAL_AUTHOR_CODING" if inv["audit_90_rows_coded"] < inv["audit_90_rows_total"] else "COMPLETE",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Pre-registration-locked Paper 1 Gate 4 & Gate 5 orchestrator.")
    parser.add_argument("--dry-run", action="store_true", help="Print locked plan & verify pre-OSF inputs (zero imagery read).")
    parser.add_argument("--stage", choices=("gate4", "gate5"), help="Execution stage (requires --confirm-osf-registered).")
    parser.add_argument("--confirm-osf-registered", type=str, default="", help="Time-stamped OSF DOI or URL unlocking Gate 4/5.")
    parser.add_argument("--check1-collection-csv", type=pathlib.Path, default=None, help="Gate 4 Check 1 l2a vs c1-l2a CSV.")
    parser.add_argument("--sentinel2-parcel-csv", type=pathlib.Path, default=None, help="Gate 5 extracted multi-season parcel CSV.")
    parser.add_argument("--comparator-mode", choices=("auto", "standard", "strict_overture"), default="auto")
    parser.add_argument("--n-draws", type=int, default=10000)
    parser.add_argument("--out", type=pathlib.Path, default=common.OUT / "paper1_execution_plan.json")
    args = parser.parse_args()

    if args.dry_run or not args.stage:
        manifest = run_dry_run_manifest()
        args.out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(manifest, indent=2))
        return

    osf_ref = args.confirm_osf_registered.strip()
    if not osf_ref or "<" in osf_ref or not (osf_ref.startswith("https://osf.io/") or osf_ref.startswith("https://doi.org/10.17605/")):
        raise SystemExit(
            "LOCKED: Refusing to execute Gate 4/5 without a valid time-stamped OSF registration URL/DOI "
            "(https://osf.io/... or https://doi.org/10.17605/...). Zero Sentinel-2 pixels were queried."
        )

    if args.stage == "gate4":
        res = run_gate4_checks(osf_ref, args.check1_collection_csv)
        out_path = common.OUT / "gate4_check_report.json"
        out_path.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(res, indent=2))
        return

    if args.stage == "gate5":
        with open(HERE.parent / "09_Stratified_90_Property_Audit_Sheet.csv", encoding="utf-8", newline="") as f:
            audit_rows = list(csv.DictReader(f))
        audit_decision = evaluate_audit_90_decision(audit_rows)
        gate4_path = common.OUT / "gate4_check_report.json"
        if not gate4_path.exists():
            raise SystemExit("LOCKED: Gate 4 report (`results/gate4_check_report.json`) missing. Pass Gate 4 checks first.")
        if not args.sentinel2_parcel_csv or not args.sentinel2_parcel_csv.exists():
            raise SystemExit("Provide extracted multi-season parcel values via --sentinel2-parcel-csv to run Gate 5 inference.")

        primary_pool = (
            audit_decision["recommended_primary_comparator_pool"]
            if args.comparator_mode == "auto"
            else ("built_overture_strict" if args.comparator_mode == "strict_overture" else "built_overture_or_wsf")
        )
        with open(args.sentinel2_parcel_csv, encoding="utf-8", newline="") as f:
            parcel_rows = list(csv.DictReader(f))

        suite = run_gate5_inference_suite(parcel_rows, primary_pool=primary_pool, n_draws=args.n_draws)
        out_payload = {
            "stage": "gate5",
            "osf_registration": osf_ref,
            "executed_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "audit_90_decision": audit_decision,
            "inference_suite": suite,
        }
        out_path = common.OUT / "gate5_paper1_results.json"
        out_path.write_text(json.dumps(out_payload, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(out_payload, indent=2))


if __name__ == "__main__":
    main()
