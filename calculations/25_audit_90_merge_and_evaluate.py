"""Deterministic Merge & Horvitz-Thompson Evaluation of the 90-Parcel Comparator Audit (Gate 2).

Merges Author 1's exported coding (`../data/09_Audit_90_Reza_Coded.csv`) into
`../09_Stratified_90_Property_Audit_Sheet.csv` (preserving `say_yen_code_1_0H_0Q_0N` blank
until co-author manuscript review), computes unweighted and Horvitz-Thompson survey-weighted
fail rates across VIC, NSW, and ACT, and executes the pre-registered binding comparator-pool
rule (`run_paper1_analysis.evaluate_audit_90_decision`).

Outputs:
  - `../09_Stratified_90_Property_Audit_Sheet.csv` (updated with Author 1 codes & notes)
  - `results/audit_90_summary.json` (complete audit statistics & binding pool decision)
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import pathlib
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import run_paper1_analysis as P1


def sha256_file(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run_merge_and_evaluate() -> dict:
    raw_export = ROOT / "data" / "09_Audit_90_Reza_Coded.csv"
    sheet_path = ROOT / "09_Stratified_90_Property_Audit_Sheet.csv"

    with open(raw_export, encoding="utf-8-sig", newline="") as f:
        coded_map = {r["audit_id"].strip(): (r["reza_code_1_0H_0Q_0N"].strip(), r.get("notes", "").strip()) for r in csv.DictReader(f)}

    with open(sheet_path, encoding="utf-8", newline="") as f:
        sheet_rows = list(csv.DictReader(f))
        fieldnames = list(sheet_rows[0].keys())

    assert len(sheet_rows) == 90, f"Expected 90 audit rows, got {len(sheet_rows)}"
    valid_codes = {"1", "0-H", "0-Q", "0-N"}

    for r in sheet_rows:
        aid = r["audit_id"]
        assert aid in coded_map, f"Missing audit_id in export: {aid}"
        code, note = coded_map[aid]
        assert code in valid_codes, f"Invalid code '{code}' for {aid}"
        r["reza_code_1_0H_0Q_0N"] = code
        r["consensus_code"] = code  # Single-author primary coding (Say Yen reviews with manuscript draft)
        r["notes"] = note

    with open(sheet_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(sheet_rows)

    # Binding comparator-pool decision rule (P1-RPT-04)
    decision = P1.evaluate_audit_90_decision(sheet_rows)

    # Detailed breakdown by jurisdiction, stratum, and Horvitz-Thompson survey weights
    breakdown = {}
    overall_ov_fail = overall_ov_n = 0
    overall_wsf_fail = overall_wsf_n = 0
    ht_ov_fail_num = ht_ov_pop = 0.0
    ht_wsf_fail_num = ht_wsf_pop = 0.0
    ht_comb_fail_num = ht_comb_pop = 0.0
    fail_types_by_stratum = {"overture_ge_10pct": Counter(), "wsf_only_lt_10pct_overture": Counter()}

    for jur in ("VIC", "NSW", "ACT"):
        j_rows = [r for r in sheet_rows if r["jurisdiction"] == jur]
        j_entry = {}
        j_ht_fail = j_ht_pop = 0.0
        for st in ("overture_ge_10pct", "wsf_only_lt_10pct_overture"):
            s_rows = [r for r in j_rows if r["stratum"] == st]
            n = len(s_rows)
            pop_N = int(s_rows[0]["stratum_pop_N"])
            wt = float(s_rows[0]["sampling_weight"])
            counts = Counter(r["consensus_code"] for r in s_rows)
            fails = n - counts["1"]
            fail_rate = fails / n
            ht_fails = fails * wt
            j_ht_fail += ht_fails
            j_ht_pop += pop_N
            for c_key in ("0-H", "0-Q", "0-N"):
                fail_types_by_stratum[st][c_key] += counts[c_key]
            if st == "overture_ge_10pct":
                overall_ov_fail += fails
                overall_ov_n += n
                ht_ov_fail_num += ht_fails
                ht_ov_pop += pop_N
            else:
                overall_wsf_fail += fails
                overall_wsf_n += n
                ht_wsf_fail_num += ht_fails
                ht_wsf_pop += pop_N
            j_entry[st] = {
                "sample_n": n,
                "stratum_pop_N": pop_N,
                "pass_1": counts["1"],
                "fail_total": fails,
                "fail_rate_pct": round(100.0 * fail_rate, 2),
                "code_counts": dict(counts),
            }
        ht_comb_fail_num += j_ht_fail
        ht_comb_pop += j_ht_pop
        j_entry["ht_weighted_combined_fail_pct"] = round(100.0 * j_ht_fail / j_ht_pop, 2)
        breakdown[jur] = j_entry

    summary = {
        "evaluated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "coder_status": "Author 1 (M. Reza Hosseini) completed 90/90; Author 2 (Say Yen Teoh) reviews with manuscript draft (say_yen_code left blank honestly).",
        "raw_export_sha256": sha256_file(raw_export),
        "updated_audit_sheet_sha256": sha256_file(sheet_path),
        "binding_decision": decision,
        "pooled_unweighted": {
            "overture_ge_10pct": {
                "fail": overall_ov_fail,
                "n": overall_ov_n,
                "fail_rate_pct": round(100.0 * overall_ov_fail / overall_ov_n, 2),
                "fail_types": dict(fail_types_by_stratum["overture_ge_10pct"]),
            },
            "wsf_only_lt_10pct_overture": {
                "fail": overall_wsf_fail,
                "n": overall_wsf_n,
                "fail_rate_pct": round(100.0 * overall_wsf_fail / overall_wsf_n, 2),
                "fail_types": dict(fail_types_by_stratum["wsf_only_lt_10pct_overture"]),
            },
        },
        "pooled_horvitz_thompson_weighted": {
            "overture_ge_10pct_pop_N": int(ht_ov_pop),
            "overture_ge_10pct_fail_pct": round(100.0 * ht_ov_fail_num / ht_ov_pop, 2),
            "wsf_only_pop_N": int(ht_wsf_pop),
            "wsf_only_fail_pct": round(100.0 * ht_wsf_fail_num / ht_wsf_pop, 2),
            "combined_all_1629_pop_N": int(ht_comb_pop),
            "combined_all_1629_fail_pct": round(100.0 * ht_comb_fail_num / ht_comb_pop, 2),
        },
        "by_jurisdiction": breakdown,
    }
    out_path = HERE / "results" / "audit_90_summary.json"
    out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    run_merge_and_evaluate()
