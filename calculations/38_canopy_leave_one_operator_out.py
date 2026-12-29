"""Tree canopy result without each operator in turn (added after registration, not pre-registered).

Reads results/gate5_lidar_woody_canopy.csv and writes results/gate5_canopy_leave_one_operator_out.json only.
Same test, seed and number of draws as the main test.
"""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("post_review_checks", HERE / "34_post_review_checks.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


def main():
    rows = P.read(P.RES / "gate5_lidar_woody_canopy.csv")
    ops = {r["site"]: r["operator"] for r in rows if r["role"] == "dc"}
    col, out = "woody_canopy_gt3m_pct", {"status": "Added after registration; exploratory", "n_draws": P.DRAWS, "seed": P.SEED}
    out["all_11_sites"] = P.run(rows, col, set(ops))
    for o in sorted(set(ops.values())):
        out[f"without_{o}"] = P.run(rows, col, {s for s, v in ops.items() if v != o})
    (P.RES / "gate5_canopy_leave_one_operator_out.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    for k, v in out.items():
        if isinstance(v, dict):
            print(f"{k:28s} n={v['n_sites']:2d} rank={v['observed_mean_rank']:.1f} range={v['null_95ci']} p={v['p_two_sided']} "
                  f"operator rank={v['operator_equal_weight_rank']} p={v['operator_p_two_sided']} median={v['observed_median_diff_pp']}")


if __name__ == "__main__":
    main()
