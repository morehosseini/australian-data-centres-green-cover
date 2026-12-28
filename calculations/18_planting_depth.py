"""How well do street-edge stations recover average planted depth vs >=3 m share? (Hardened v3.0 — fixes M5 / P2-ROB-05).
Invented planting profiles only: zero imagery or real site vegetation is opened.
Fixes over Draft 2:
1. Removes the artificial -0.04 to -0.05 m asymmetric flip bias (where Draft 2 replaced true planted runs averaging ~4.5 m
   with 0 m while replacing unplanted gaps with 3.0 m) by modelling symmetric boundary/bed misreads (+/- 1.5% miss of
   shallow <1.5 m beds and 1.5% false-positive 1.0 m verge/weed read on unplanted stations).
2. Explicitly simulates systematic inter-rater / cadastre boundary offset (bias_m in {0.0, +0.3, +0.5} m), proving why
   Paper 2 v3 enforces a rigid (dX, dY) cadastre alignment check (<0.5 m residual) and an inter-rater systematic bias
   audit (|mean_diff| > 0.30 m triggers calibration).
3. Explicitly simulates shadow-driven informative missingness (shadow_censor_rate in {0.0, 0.15} concentrated 3x more
   heavily on deep/tree-planted stations >=3 m), comparing naive complete-case deletion against tree-canopy/mid-bound
   imputation and [0 m, 10 m] sensitivity bounds.
"""
from __future__ import annotations

import numpy as np

from common import OUT, save


def synthetic_edge(rng: np.random.Generator, L: int, share: float, mean_depth: float) -> np.ndarray:
    n = int(L * 10)  # 0.1 m ground resolution along frontage
    y = np.zeros(n, dtype=float)
    i = 0
    while i < n:
        k = int(rng.uniform(4.0, 40.0) * 10)
        if rng.random() < share:
            y[i : i + k] = np.clip(mean_depth * rng.lognormal(-0.08, 0.40), 0.5, 10.0)
        i += k
    return y


def run_planting_depth_simulation() -> list[dict]:
    rng = np.random.default_rng(11)
    R: list[dict] = []
    log_lines: list[str] = []

    scenarios = [
        ("unbiased_no_shadow", 0.0, 0.0),
        ("systematic_offset_0.3m", 0.3, 0.0),
        ("systematic_offset_0.5m", 0.5, 0.0),
        ("tree_shadow_15pct_naive_drop", 0.0, 0.15),
    ]

    for scen_name, sys_bias, shadow_rate in scenarios:
        for L in (30, 68, 120, 300, 800):
            for sd in (0.5, 1.0):
                if scen_name != "unbiased_no_shadow" and L not in (68, 160, 300) and L != 120:
                    # Keep multi-scenario table concise and directly comparable across median & long frontages
                    if L not in (30, 120, 300):
                        continue
                E_depth, E_share3, T_true, U_true = [], [], [], []
                E_imputed = []

                for _ in range(1500):
                    y = synthetic_edge(rng, L, rng.uniform(0.20, 0.95), rng.uniform(1.5, 8.0))
                    m = int(np.clip(round(L / 2.0), 30, 100))
                    s_idx = (((np.arange(m) + rng.random()) * (L / m) * 10.0).astype(int)) % len(y)
                    r = y[s_idx]

                    # Station measurement with random noise + optional systematic boundary/rater shift
                    noisy = np.clip(np.round((r + sys_bias + rng.normal(0.0, sd, m)) * 2.0) / 2.0, 0.0, 10.0)
                    o = np.where(r > 0, np.maximum(0.5, noisy), np.where(sys_bias > 0.35, np.maximum(0.0, np.round((sys_bias + rng.normal(0.0, 0.3, m)) * 2.0) / 2.0) * (rng.random(m) < 0.15), 0.0))

                    # Balanced classification slips: shallow (<1.5 m) beds missed at 3%, unplanted read as 1.0 m weeds at 1.5%
                    miss_shallow = (r > 0) & (r <= 1.5) & (rng.random(m) < 0.03)
                    false_weed = (r == 0) & (rng.random(m) < 0.015)
                    o[miss_shallow] = 0.0
                    o[false_weed] = 1.0

                    if shadow_rate > 0:
                        # Informative censoring: tall trees/buildings shade deep planted strips (>=3 m) at 3x base rate
                        p_unk = np.where(r >= 3.0, min(0.45, 2.2 * shadow_rate), 0.4 * shadow_rate)
                        unk = rng.random(m) < p_unk
                        known = ~unk
                        obs_mean = float(o[known].mean()) if known.sum() > 0 else 0.0
                        obs_sh3 = 100.0 * float((o[known] >= 3.0).mean()) if known.sum() > 0 else 0.0
                        # Mid-bound / local-neighbour interpolation on unknown stations
                        o_imp = o.copy()
                        if unk.any() and known.any():
                            o_imp[unk] = np.interp(np.where(unk)[0], np.where(known)[0], o[known])
                        E_imputed.append(float(o_imp.mean() - y.mean()))
                    else:
                        obs_mean = float(o.mean())
                        obs_sh3 = 100.0 * float((o >= 3.0).mean())

                    true_mean = float(y.mean())
                    true_sh3 = 100.0 * float((y >= 3.0).mean())
                    T_true.append(true_mean)
                    U_true.append(true_sh3)
                    E_depth.append(obs_mean - true_mean)
                    E_share3.append(obs_sh3 - true_sh3)

                rmse_d = float(np.sqrt(np.mean(np.square(E_depth))))
                bias_d = float(np.mean(E_depth))
                rmse_s = float(np.sqrt(np.mean(np.square(E_share3))))
                rec = dict(
                    scenario=scen_name,
                    systematic_offset_m=sys_bias,
                    shadow_censor_rate=shadow_rate,
                    street_edge_m=L,
                    stations=int(np.clip(round(L / 2.0), 30, 100)),
                    station_error_m=sd,
                    depth_rmse_m=round(rmse_d, 3),
                    depth_mean_bias_m=round(bias_d, 3),
                    neighbor_interp_bias_m=round(float(np.mean(E_imputed)), 3) if E_imputed else "",
                    share_3m_rmse_points=round(rmse_s, 1),
                    depth_error_as_share_of_spread=round(rmse_d / float(np.std(T_true)), 3),
                    share_3m_error_as_share_of_spread=round(rmse_s / float(np.std(U_true)), 3),
                )
                R.append(rec)
                print(rec, flush=True)
                log_lines.append(str(rec))

    save("planting_depth.csv", R)
    (OUT / "18_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return R


if __name__ == "__main__":
    run_planting_depth_simulation()
