"""Deterministic Stratified 90-Property Open-Record Industrial Use Audit Sampler (`P1-RPT-04`, `P1-ROB-05`).
Draws 90 unique comparator properties (30 in VIC, 30 in NSW, 30 in ACT) from the active v3 5 km candidate pools,
stratified 50:50 across:
- `overture_ge_10pct` (`building_cover >= 0.10`)
- `wsf_only_lt_10pct_overture` (`building_cover < 0.10` and `built_up_share >= 0.50`; if a jurisdiction has fewer
  than 15 `wsf_only` properties, takes all available `wsf_only` properties and fills the remainder of the 30 from
  `overture_ge_10pct`, recording exact stratum sampling weights `stratum_N / sample_n` for Horvitz-Thompson error
  estimation!).
Writes `../09_Stratified_90_Property_Audit_Sheet.csv` and `results/23_log.txt`.
Zero imagery and zero vegetation read.
"""
from __future__ import annotations

import csv
import glob
from typing import Any

import numpy as np

from common import HERE, OUT, rows

EXCLUDED_WORKS_SITES = {"NEXTDC M2", "NEXTDC M3", "CDC Brooklyn", "STACK MEL01", "CDC Hume Two"}


def build_audit_sheet(seed: int = 20261226) -> list[dict[str, Any]]:
    rng = np.random.default_rng(seed)
    reg_to_state = {
        "melw": "VIC",
        "melc": "VIC",
        "mele": "VIC",
        "wsyd": "NSW",
        "esyd": "NSW",
        "wol": "NSW",
        "act": "ACT",
    }

    # Deduplicate candidate properties per state across active (likely + possible) sites
    by_state: dict[str, dict[str, dict[str, Any]]] = {"VIC": {}, "NSW": {}, "ACT": {}}
    for f in sorted(glob.glob(str(OUT / "national_candidates_*_5km.csv"))):
        fname = f.split("/")[-1]
        reg = fname.replace("national_candidates_", "").replace("_5km.csv", "")
        if reg not in reg_to_state:
            continue
        st = reg_to_state[reg]
        for r in rows(f):
            if r["built"] != "True" or r["site"] in EXCLUDED_WORKS_SITES:
                continue
            pid = r["property_id"]
            if pid not in by_state[st]:
                by_state[st][pid] = dict(
                    jurisdiction=st,
                    region=reg,
                    property_id=pid,
                    first_parent_site=r["site"],
                    area_ratio=float(r["area_ratio"]),
                    building_cover=float(r["building_cover"]),
                    wsf_built_up_share=float(r["built_up_share"]),
                    land_first_built_on=r["land_first_built_on"],
                    stratum="overture_ge_10pct" if r["built_overture_strict"] == "True" else "wsf_only_lt_10pct_overture",
                )

    audit_rows: list[dict[str, Any]] = []
    log_lines: list[str] = []
    audit_num = 0

    for st in ("VIC", "NSW", "ACT"):
        pool = list(by_state[st].values())
        ov_list = sorted([p for p in pool if p["stratum"] == "overture_ge_10pct"], key=lambda x: x["property_id"])
        wsf_list = sorted([p for p in pool if p["stratum"] == "wsf_only_lt_10pct_overture"], key=lambda x: x["property_id"])

        n_wsf = min(15, len(wsf_list))
        n_ov = 30 - n_wsf

        idx_wsf = sorted(rng.choice(len(wsf_list), size=n_wsf, replace=False).tolist()) if n_wsf > 0 else []
        idx_ov = sorted(rng.choice(len(ov_list), size=n_ov, replace=False).tolist())

        chosen_wsf = [wsf_list[i] for i in idx_wsf]
        chosen_ov = [ov_list[i] for i in idx_ov]

        log_lines.append(
            f"{st}: unique active built comparators={len(pool)} (Overture>=10%={len(ov_list)}, WSF-only={len(wsf_list)}) "
            f"-> sampled {n_ov} Overture>=10% + {n_wsf} WSF-only = {n_ov + n_wsf}"
        )

        for item, N_pop, n_samp in (
            *[(x, len(ov_list), n_ov) for x in chosen_ov],
            *[(x, len(wsf_list), n_wsf) for x in chosen_wsf],
        ):
            audit_num += 1
            audit_rows.append(
                dict(
                    audit_id=f"AUD_{audit_num:02d}",
                    jurisdiction=st,
                    region=item["region"],
                    stratum=item["stratum"],
                    stratum_pop_N=N_pop,
                    stratum_sample_n=n_samp,
                    sampling_weight=round(N_pop / max(1, n_samp), 3),
                    property_id=item["property_id"],
                    example_parent_site=item["first_parent_site"],
                    building_cover_overture=item["building_cover"],
                    wsf_built_up_share=item["wsf_built_up_share"],
                    land_first_built_on=item["land_first_built_on"],
                    reza_code_1_0H_0Q_0N="",
                    say_yen_code_1_0H_0Q_0N="",
                    consensus_code="",
                    open_public_record_url="",
                    notes="",
                )
            )

    dest = HERE.parent / "09_Stratified_90_Property_Audit_Sheet.csv"
    with open(dest, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(audit_rows[0].keys()))
        w.writeheader()
        w.writerows(audit_rows)

    txt = "\n".join(log_lines) + f"\nTotal stratified audit rows written: {len(audit_rows)}"
    print(txt, flush=True)
    (OUT / "23_log.txt").write_text(txt + "\n", encoding="utf-8")
    return audit_rows


if __name__ == "__main__":
    build_audit_sheet()
