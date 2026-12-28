"""Optimal Bipartite Warehouse Matching Across Competing National Sites (Hardened v3.0 — fixes M4 / P2-ROB-04).
Fixes over Draft 2:
1. Replaces greedy sequential order-dependent allocation with globally optimal minimum-cost bipartite matching
   (`scipy.optimize.linear_sum_assignment`), minimising `|log(area_ratio)| + 0.05 * |age_diff_yr| + fallback_10km_penalty`
   simultaneously across all competing sites (e.g. Deer Park MEL10/MEL11/ME4 and Erskine Park SYD10/SYD11/SYD14).
2. Incorporates 10 km fallback candidate files (`national_candidates_*_10km.csv`) automatically when a site has fewer
   than `m` 5 km candidates (e.g. Equinix SY7, CDC Fyshwick, Vocus Mitcham, CDC Hume Two).
3. Evaluates four pre-registered matching tiers:
   - `similar_10yr` (primary: land first built on within ±10 years, standard built rule)
   - `similar_15yr` (era-relaxed sensitivity: land within ±15 years, addressing pre-2009 dropout bias)
   - `strict_overture_10yr` (hardstand-free sensitivity: Overture building_cover >= 10% AND within ±10 years)
   - `any_age` (upper-bound pool before historical Nearmap rebuild dating)
Outputs `results/national_matching.csv`, `results/national_optimal_pairs_m2.csv`, and `results/21_log.txt`.
"""
from __future__ import annotations

import glob
import math
from typing import Any

import numpy as np
from scipy.optimize import linear_sum_assignment

from common import OUT, rows, save


def load_candidate_pools() -> tuple[dict[str, float | None], dict[str, list[dict[str, Any]]]]:
    dc_ages: dict[str, float | None] = {}
    for f in sorted(glob.glob(str(OUT / "national_*_5km.csv"))):
        if "national_candidates_" in f:
            continue
        for r in rows(f):
            val = r.get("land_first_built_on", "")
            dc_ages[r["site"]] = float(val) if val not in ("", "None", None) else None

    pools: dict[str, dict[str, dict[str, Any]]] = {s: {} for s in dc_ages}
    # Load 5 km primary candidates first
    for f in sorted(glob.glob(str(OUT / "national_candidates_*_5km.csv"))):
        for r in rows(f):
            site = r["site"]
            if site not in pools:
                pools[site] = {}
            if r["built"] != "True" or r["street_edge_m"] == "" or int(r["street_edge_m"]) < 20:
                continue
            pid = r["property_id"]
            c_age = float(r["land_first_built_on"]) if r.get("land_first_built_on") not in ("", "None", None) else None
            pools[site][pid] = dict(
                property_id=pid,
                area_ratio=float(r["area_ratio"]),
                distance_m=int(r["distance_m"]),
                land_age=c_age,
                strict_overture=(r.get("built_overture_strict") == "True"),
                radius_km=5.0,
            )

    # Load 10 km fallback candidates (used only if not already in 5 km pool, carrying fallback penalty so 5 km is always preferred)
    for f in sorted(glob.glob(str(OUT / "national_candidates_*_10km.csv"))):
        for r in rows(f):
            site = r["site"]
            if site not in pools:
                continue
            if r["built"] != "True" or r["street_edge_m"] == "" or int(r["street_edge_m"]) < 20:
                continue
            pid = r["property_id"]
            if pid in pools[site]:
                continue
            c_age = float(r["land_first_built_on"]) if r.get("land_first_built_on") not in ("", "None", None) else None
            pools[site][pid] = dict(
                property_id=pid,
                area_ratio=float(r["area_ratio"]),
                distance_m=int(r["distance_m"]),
                land_age=c_age,
                strict_overture=(r.get("built_overture_strict") == "True"),
                radius_km=10.0,
            )

    sorted_pools = {
        s: sorted(
            d.values(),
            key=lambda x: (x["radius_km"] > 5.0, abs(math.log(x["area_ratio"])), x["property_id"]),
        )
        for s, d in sorted(pools.items())
    }
    return dc_ages, sorted_pools


def filter_tier(
    site: str,
    cands: list[dict[str, Any]],
    dc_ages: dict[str, float | None],
    tier: str,
    allow_10km: bool = True,
) -> list[dict[str, Any]]:
    y_dc = dc_ages.get(site)
    out = []
    for c in cands:
        if not allow_10km and c["radius_km"] > 5.0:
            continue
        if tier == "similar_10yr":
            if y_dc is None or c["land_age"] is None or abs(c["land_age"] - y_dc) > 10.0:
                continue
        elif tier == "similar_15yr":
            if y_dc is None or c["land_age"] is None or abs(c["land_age"] - y_dc) > 15.0:
                continue
        elif tier == "strict_overture_10yr":
            if not c["strict_overture"] or y_dc is None or c["land_age"] is None or abs(c["land_age"] - y_dc) > 10.0:
                continue
        elif tier == "any_age":
            pass
        else:
            raise ValueError(f"Unknown tier: {tier}")
        out.append(c)
    return out


def optimal_bipartite_allocation(
    sites: list[str],
    pools: dict[str, list[dict[str, Any]]],
    dc_ages: dict[str, float | None],
    tier: str,
    m_slots: int,
    allow_10km_if_short: bool = True,
) -> tuple[dict[str, list[dict[str, Any]]], float]:
    """Globally optimal minimum-cost unique warehouse allocation across all sites (`m_slots` per site).
    Guarantees maximum cardinality first (via large dummy-unmatched penalty BIG_M), and minimum total
    (|log(area_ratio)| + 0.02 * age_gap + 2.0 * is_10km_fallback) second. Completely order-invariant.
    """
    site_cands: dict[str, list[dict[str, Any]]] = {}
    all_pids_set: set[str] = set()
    for s in sorted(sites):
        c5 = filter_tier(s, pools[s], dc_ages, tier, allow_10km=False)
        if allow_10km_if_short and len(c5) < m_slots * 2:
            c_use = filter_tier(s, pools[s], dc_ages, tier, allow_10km=True)
        else:
            c_use = c5
        site_cands[s] = c_use
        for c in c_use:
            all_pids_set.add(c["property_id"])

    all_pids = sorted(all_pids_set)
    pid_to_col = {pid: idx for idx, pid in enumerate(all_pids)}

    slot_labels: list[tuple[str, int]] = [(s, k) for s in sorted(sites) for k in range(m_slots)]
    n_rows = len(slot_labels)
    n_real_cols = len(all_pids)
    # Add n_rows dummy columns so every slot can always be matched (unfillable slots take dummy column at cost BIG_M)
    BIG_M = 1e5
    INF = 1e9
    cost = np.full((n_rows, n_real_cols + n_rows), INF, dtype=float)

    for r_idx, (s, k_slot) in enumerate(slot_labels):
        cost[r_idx, n_real_cols + r_idx] = BIG_M + k_slot * 10.0
        y_dc = dc_ages.get(s)
        for c in site_cands[s]:
            col = pid_to_col[c["property_id"]]
            age_pen = 0.02 * abs(c["land_age"] - y_dc) if (y_dc is not None and c["land_age"] is not None) else 0.5
            rad_pen = 2.5 if c["radius_km"] > 5.0 else 0.0
            cost[r_idx, col] = abs(math.log(c["area_ratio"])) + age_pen + rad_pen

    row_ind, col_ind = linear_sum_assignment(cost)
    alloc: dict[str, list[dict[str, Any]]] = {s: [] for s in sites}
    total_real_cost = 0.0
    cand_lookup = {s: {c["property_id"]: c for c in site_cands[s]} for s in sites}

    for r_idx, c_idx in zip(row_ind, col_ind):
        if c_idx < n_real_cols and cost[r_idx, c_idx] < BIG_M:
            s, _ = slot_labels[r_idx]
            pid = all_pids[c_idx]
            alloc[s].append(cand_lookup[s][pid])
            total_real_cost += float(cost[r_idx, c_idx])

    for s in alloc:
        alloc[s].sort(key=lambda c: (c["radius_km"], abs(math.log(c["area_ratio"])), c["property_id"]))
    return alloc, round(total_real_cost, 4)


def run_matching() -> list[dict[str, Any]]:
    dc_ages, pools = load_candidate_pools()
    sites = sorted(pools.keys())

    alloc_sim2, _ = optimal_bipartite_allocation(sites, pools, dc_ages, "similar_10yr", 2)
    alloc_sim4, _ = optimal_bipartite_allocation(sites, pools, dc_ages, "similar_10yr", 4)
    alloc_sim6, _ = optimal_bipartite_allocation(sites, pools, dc_ages, "similar_10yr", 6)
    alloc_15yr2, _ = optimal_bipartite_allocation(sites, pools, dc_ages, "similar_15yr", 2)
    alloc_strict2, _ = optimal_bipartite_allocation(sites, pools, dc_ages, "strict_overture_10yr", 2)
    alloc_any6, _ = optimal_bipartite_allocation(sites, pools, dc_ages, "any_age", 6)

    R: list[dict[str, Any]] = []
    pair_rows: list[dict[str, Any]] = []
    log_lines: list[str] = []

    for s in sites:
        c5_any = filter_tier(s, pools[s], dc_ages, "any_age", allow_10km=False)
        c5_sim = filter_tier(s, pools[s], dc_ages, "similar_10yr", allow_10km=False)
        c10_sim = filter_tier(s, pools[s], dc_ages, "similar_10yr", allow_10km=True)
        rec = dict(
            site=s,
            dc_land_age=dc_ages.get(s),
            candidates_5km=len(c5_any),
            similar_10yr_5km=len(c5_sim),
            similar_10yr_with_10km_fallback=len(c10_sim),
            opt_own_similar_10yr_m2=len(alloc_sim2[s]),
            opt_own_similar_10yr_m4=len(alloc_sim4[s]),
            opt_own_similar_10yr_m6=len(alloc_sim6[s]),
            opt_own_similar_15yr_m2=len(alloc_15yr2[s]),
            opt_own_strict_overture_10yr_m2=len(alloc_strict2[s]),
            opt_own_any_age_m6=len(alloc_any6[s]),
        )
        R.append(rec)
        print(rec, flush=True)
        log_lines.append(str(rec))

        for slot_i, c in enumerate(alloc_sim2[s], start=1):
            pair_rows.append(
                dict(
                    site=s,
                    slot=slot_i,
                    property_id=c["property_id"],
                    radius_km=c["radius_km"],
                    area_ratio=c["area_ratio"],
                    distance_m=c["distance_m"],
                    candidate_land_age=c["land_age"],
                    strict_overture=c["strict_overture"],
                )
            )

    save("national_matching.csv", R)
    save("national_optimal_pairs_m2.csv", pair_rows)
    summary = (
        f"Optimal bipartite matching summary across {len(sites)} sites: "
        f"{sum(r['opt_own_similar_10yr_m2'] == 2 for r in R)}/{len(sites)} fill 2 similar_10yr slots; "
        f"{sum(r['opt_own_similar_15yr_m2'] == 2 for r in R)}/{len(sites)} fill 2 similar_15yr slots; "
        f"{sum(r['opt_own_strict_overture_10yr_m2'] == 2 for r in R)}/{len(sites)} fill 2 strict_overture_10yr slots."
    )
    print(summary, flush=True)
    log_lines.append(summary)
    (OUT / "21_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return R


if __name__ == "__main__":
    run_matching()
