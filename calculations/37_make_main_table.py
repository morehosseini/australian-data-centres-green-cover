"""Table III of the article: reads the saved result files, computes nothing new except two medians, and writes
`results/main_table_III.csv`. Median differences use one definition throughout: the median over sites of
(data centre green cover) minus (median green cover of its neighbours), pixel values limited to 0-100%."""
from __future__ import annotations
import csv, json, pathlib, statistics as st

RES = pathlib.Path(__file__).resolve().parent / "results"
rows = lambda n: list(csv.DictReader(open(RES / n, encoding="utf-8")))
full = json.loads((RES / "gate5_complete_analysis.json").read_text())
post = json.loads((RES / "gate5_post_review_checks.json").read_text())
site = rows("gate5_site_profiles.csv")
num = lambda rs, k: [float(r[k]) for r in rs if r[k] not in ("", "nan")]
canopy = [r for r in site if r["rank_woody_pct"] not in ("", "nan")]


def similar_age_median() -> float:
    """Newer sites against neighbours of similar land age (10 km neighbours where fewer than 10 within 5 km)."""
    main = [r for r in rows("gate5_sentinel2_parcel_medians.csv") if r["season"] == "summer_2025_26"]
    wide = [r for r in rows("gate5_10km_fallback_s2.csv") if r["season"] == "summer_2025_26"]
    ok = lambda r: r["built_overture_strict"].lower() == "true" and r["similar_age_10yr"].lower() == "true"
    newer = {r["site"] for r in site if r["brownfield"].lower() == "false"}
    out = []
    for s in newer:
        near = {r["property_id"]: float(r["fv_clamped_pure_pct"]) for r in main if r["site"] == s and r["role"] != "dc" and ok(r)}
        far = {r["property_id"]: float(r["fv_clamped_pure_pct"]) for r in wide if r["site"] == s and ok(r)}
        pool = far if len(near) < 10 and len(far) > len(near) else near
        dc = next(float(r["dc_fv_sum26_pct"]) for r in site if r["site"] == s)
        out.append(dc - st.median(pool.values()))
    return st.median(out)


g = full["official_gate5_run_paper1_analysis"]; d1 = full["tier2_d1_development_era"]; fr = full["preregistered_frame_subsets"]
older = [r for r in site if r["brownfield"].lower() == "true"]
state = lambda s: [r for r in site if r["state"] == s]
T = [
    ("All sites, summer 2025–26 (main result)", g["primary_summer_2025_26"], st.median(num(site, "diff_sum26_pp"))),
    ("All sites, spring 2025", g["tier1_s1_seasons"]["spring_2025"], st.median(num(site, "diff_spr25_pp"))),
    ("All sites, summer 2024–25", g["tier1_s1_seasons"]["summer_2024_25"], st.median(num(site, "diff_sum25_pp"))),
    ("Newer land, neighbours of similar land age", d1["greenfield_similar_age_10yr_with_10km_fallback"], similar_age_median()),
    ("Older industrial land", d1["brownfield_pre2000_all_built_comparators"], st.median(num(older, "diff_sum26_pp"))),
    ("Victoria", fr["vic_only_n8"], st.median(num(state("VIC"), "diff_sum26_pp"))),
    ("New South Wales", fr["nsw_only_n9"], st.median(num(state("NSW"), "diff_sum26_pp"))),
    ("Sites with canopy maps: green cover", post["green_cover_canopy_sites_summer_2025_26"], st.median(num(canopy, "diff_sum26_pp"))),
    ("Sites with canopy maps: tree canopy", full["secondary_open_lidar_woody_canopy"]["bipartite_test"], st.median(num(canopy, "diff_woody_pp"))),
]
with open(RES / "main_table_III.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["comparison", "sites", "mean_rank", "chance_low", "chance_high", "p", "operator_rank", "operator_p", "median_diff_pp"])
    for name, r, med in T:
        lo, hi = r["null_95ci"]
        w.writerow([name, r["n_sites"], round(r["observed_mean_rank"], 1), round(lo, 1), round(hi, 1), r["p_two_sided"],
                    round(r["operator_equal_weight_rank"], 1), r["operator_p_two_sided"], round(med, 4)])
print((RES / "main_table_III.csv").read_text())
print("neighbour median canopy range", min(num(canopy, "comp_med_woody_canopy_pct")), max(num(canopy, "comp_med_woody_canopy_pct")))
