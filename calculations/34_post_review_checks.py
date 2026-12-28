"""Checks added after registration, in response to the 28 Dec 2026 review (not pre-registered).

Reads saved tables only and writes results/gate5_post_review_checks.json. Overwrites nothing else.
1. Sentinel-2 green cover on the same 11 sites that have canopy data, and on the 8 that do not.
2. Canopy result for the 8 NSW sites alone.
3. Effect of within-operator correlation on the primary p-values (simulated null).
4. 90-parcel audit fail rates if retail complexes are counted as non-industrial.
5. Greenfield result under the registered definition (opened within 5 years of first land development).
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analysis_inference as AI  # noqa: E402

RES = HERE / "results"
DRAWS, SEED = 10_000, 20270212
# Land date to opening (file 10, section 5.1): SYD10 2006 to Nov 2012; SY7 2006 to Aug 2013. Both exceed 5 years.
NOT_REGISTERED_GREENFIELD = {"Digital Realty SYD10", "Equinix SY7"}
RETAIL = {"AUD_05", "AUD_13", "AUD_40", "AUD_54"}


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def extract(rows, col, sites, season=None):
    dc, comp, ops = {}, {}, {}
    for r in rows:
        if (season and r["season"] != season) or r["site"] not in sites or r[col] in ("", "None"):
            continue
        if r["role"] == "dc":
            dc[r["site"]], ops[r["site"]] = float(r[col]), r["operator"]
        elif r["built_overture_strict"].lower() == "true":
            comp.setdefault(r["site"], {})[r["property_id"]] = float(r[col])
    return dc, comp, ops


def run(rows, col, sites, season=None):
    dc, comp, ops = extract(rows, col, sites, season)
    r = AI.paper1_bipartite_rank_test(dc, comp, operators=ops, n_draws=DRAWS, seed=SEED)
    keep = ("n_sites", "observed_mean_rank", "null_95ci", "p_two_sided", "operator_equal_weight_rank",
            "operator_null_95ci", "operator_p_two_sided", "observed_median_diff_pp")
    return {k: r[k] for k in keep}


def greenfield(rows, fallback, sites):
    """Similar-age comparison as in script 32 (10 km fallback for CDC Fyshwick and Equinix SY7)."""
    similar = [r for r in rows if r["role"] == "dc" or r["similar_age_10yr"].lower() == "true"]
    dc, comp, ops = extract(similar, "fv_unclamped_pct", sites, "summer_2025_26")
    wide = {}
    for r in fallback:
        if (r["season"] == "summer_2025_26" and r["built_overture_strict"].lower() == "true"
                and r["similar_age_10yr"].lower() == "true"):
            wide.setdefault(r["site"], {})[r["property_id"]] = float(r["fv_unclamped_pct"])
    for s in ("CDC Fyshwick", "Equinix SY7"):
        if s in dc and len(comp.get(s, {})) < 10 and len(wide.get(s, {})) > len(comp.get(s, {})):
            comp[s] = wide[s]
    r = AI.paper1_bipartite_rank_test(dc, comp, operators=ops, n_draws=DRAWS, seed=SEED)
    return {k: r[k] for k in ("n_sites", "observed_mean_rank", "null_95ci", "p_two_sided",
                              "operator_equal_weight_rank", "operator_p_two_sided", "observed_median_diff_pp")}


def clustered_null(rows, sites):
    dc, comp, ops = extract(rows, "fv_unclamped_pct", sites, "summer_2025_26")
    names = sorted(dc)
    k = [len(comp[s]) for s in names]
    rank = np.array([100 * np.mean([(v < dc[s]) + 0.5 * (v == dc[s]) for v in comp[s].values()]) for s in names])
    op_names = sorted(set(ops.values()))
    groups = [[i for i, s in enumerate(names) if ops[s] == o] for o in op_names]
    idx = [op_names.index(ops[s]) for s in names]
    site_obs, op_obs = rank.mean(), np.mean([rank[g].mean() for g in groups])
    rng, out = np.random.default_rng(SEED), {}
    for icc in (0.0, 0.1, 0.2, 0.3, 0.5):
        z = np.sqrt(icc) * rng.normal(size=(DRAWS, len(op_names)))[:, idx] + np.sqrt(1 - icc) * rng.normal(size=(DRAWS, len(names)))
        sim = 100 * np.column_stack([rng.binomial(n, norm.cdf(z[:, j])) / n for j, n in enumerate(k)])
        op_sim = np.mean([sim[:, g].mean(1) for g in groups], axis=0)
        out[str(icc)] = {"site_p": round(float((abs(sim.mean(1) - 50) >= abs(site_obs - 50)).mean()), 4),
                         "operator_weighted_p": round(float((abs(op_sim - 50) >= abs(op_obs - 50)).mean()), 4)}
    return out


def audit(rows, retail_fails):
    out = {}
    for stratum in ("overture_ge_10pct", "wsf_only_lt_10pct_overture"):
        sel = [r for r in rows if r["stratum"] == stratum]
        bad = [r["reza_code_1_0H_0Q_0N"] != "1" or (retail_fails and r["audit_id"] in RETAIL) for r in sel]
        w = [float(r["sampling_weight"]) for r in sel]
        out[stratum] = {"weighted_fail_pct": round(100 * sum(a for a, b in zip(w, bad) if b) / sum(w), 1)}
        for j in ("VIC", "NSW", "ACT"):
            b = [x for x, r in zip(bad, sel) if r["jurisdiction"] == j]
            out[stratum][j] = f"{sum(b)}/{len(b)}"
    return out


def main():
    s2, can = read(RES / "gate5_sentinel2_parcel_medians.csv"), read(RES / "gate5_lidar_woody_canopy.csv")
    aud = read(HERE.parent / "09_Stratified_90_Property_Audit_Sheet.csv")
    all19 = {r["site"] for r in s2 if r["role"] == "dc" and r["season"] == "summer_2025_26" and "+" not in r["site"]}
    with_can = {r["site"] for r in can if r["role"] == "dc"}
    nsw = {r["site"] for r in can if r["role"] == "dc" and r["state"] == "NSW"}
    fallback = read(RES / "gate5_10km_fallback_s2.csv")
    gf = {r["site"] for r in s2 if r["site"] in all19 and r["role"] == "dc" and r["brownfield"].lower() == "false"}
    out = {
        "status": "Added after registration; exploratory",
        "sites_with_canopy_data": sorted(with_can),
        "sites_without_canopy_data": sorted(all19 - with_can),
        "green_cover_all_19_summer_2025_26": run(s2, "fv_unclamped_pct", all19, "summer_2025_26"),
        **{f"green_cover_canopy_sites_{s}": run(s2, "fv_unclamped_pct", with_can, s)
           for s in ("summer_2025_26", "spring_2025", "summer_2024_25")},
        "green_cover_sites_without_canopy_summer_2025_26": run(s2, "fv_unclamped_pct", all19 - with_can, "summer_2025_26"),
        "canopy_gt3m_all_11": run(can, "woody_canopy_gt3m_pct", with_can),
        "canopy_gt3m_nsw_8": run(can, "woody_canopy_gt3m_pct", nsw),
        "primary_p_under_within_operator_correlation": clustered_null(s2, all19),
        "greenfield_land_date_definition": greenfield(s2, fallback, gf),
        "greenfield_registered_definition": greenfield(s2, fallback, gf - NOT_REGISTERED_GREENFIELD),
        "audit_as_coded": audit(aud, False),
        "audit_retail_counted_as_fail": audit(aud, True),
    }
    (RES / "gate5_post_review_checks.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
