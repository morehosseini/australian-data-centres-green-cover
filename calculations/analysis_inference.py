"""Pre-Tested Order-Invariant Spatial-Null, Cluster-Robust, & QA Inference Engine (v3.0).
Implements P1-RPT-03, P1-ROB-02, P1-ROB-03, P1-ROB-06, P2-REP-03, P2-RPT-02, P2-ROB-03, and P2-ROB-04.
Tested exclusively on synthetic datasets before OSF registration: zero real study vegetation or Nearmap data touched.
"""
from __future__ import annotations

import itertools
from typing import Any

import numpy as np
from scipy.ndimage import binary_dilation


# ==============================================================================
# 1. PAPER 1: Order-Invariant Simultaneous Bipartite Spatial-Null Rank Test
# ==============================================================================
def sample_unique_comparators_bipartite(
    pools: dict[str, list[str]],
    rng: np.random.Generator,
    n_draws: int = 10000,
) -> dict[str, list[str]]:
    """Draw n_draws simultaneous duplicate-free comparator assignments across overlapping pools (`MEL10`∩`MEL11`, etc.).
    Order-invariance guarantee: Sites are sorted canonically by site ID before random-edge permutation, so passing
    `pools` in ANY dictionary insertion order with the same seed yields byte-identical draws and p-values!
    Uses randomised augmenting-path maximum bipartite matching per draw (guaranteed 100% success whenever Hall's
    marriage condition holds, which holds with huge margin across all national sites: min pool >= 10, max cluster = 3).
    """
    canon_sites = sorted(pools.keys())
    canon_pools = {s: sorted(set(pools[s])) for s in canon_sites}
    draws: dict[str, list[str]] = {s: [] for s in canon_sites}

    for _ in range(n_draws):
        # Randomise edge preferences canonically per site and randomise augmenting-path site visit order
        shuffled_lists: dict[str, list[str]] = {}
        for s in canon_sites:
            arr = list(canon_pools[s])
            perm = rng.permutation(len(arr))
            shuffled_lists[s] = [arr[i] for i in perm]

        visit_order = [canon_sites[i] for i in rng.permutation(len(canon_sites))]
        matched_prop_to_site: dict[str, str] = {}

        def _augment(site_u: str, visited: set[str]) -> bool:
            for pid in shuffled_lists[site_u]:
                if pid in visited:
                    continue
                visited.add(pid)
                if pid not in matched_prop_to_site or _augment(matched_prop_to_site[pid], visited):
                    matched_prop_to_site[pid] = site_u
                    return True
            return False

        for s in visit_order:
            ok = _augment(s, set())
            if not ok:
                raise RuntimeError(f"Hall condition violated for site {s}: pool sizes insufficient for disjoint draw.")

        inv = {s_owner: pid for pid, s_owner in matched_prop_to_site.items()}
        for s in canon_sites:
            draws[s].append(inv[s])

    return draws


def paper1_bipartite_rank_test(
    dc_values: dict[str, float],
    comparator_values: dict[str, dict[str, float]],
    operators: dict[str, str] | None = None,
    n_draws: int = 10000,
    seed: int = 20270212,
) -> dict[str, Any]:
    """Order-invariant spatial-null rank test & operator-clustered summary for Paper 1.
    - `dc_values`: site -> unclamped vegetation fraction (or NDVI)
    - `comparator_values`: site -> {property_id -> unclamped vegetation fraction}
    - `operators`: optional site -> operator_name (computes equal-weight operator-averaged rank alongside site mean)
    """
    canon_sites = sorted(dc_values.keys())
    rng = np.random.default_rng(seed)

    # Observed percentile rank of each DC within its own comparator pool (mid-rank convention in [0, 100])
    obs_ranks: dict[str, float] = {}
    obs_diffs_pp: dict[str, float] = {}
    pools: dict[str, list[str]] = {}
    all_comp_Arrays: dict[str, np.ndarray] = {}

    for s in canon_sites:
        c_dict = comparator_values[s]
        pids = sorted(c_dict.keys())
        pools[s] = pids
        c_arr = np.array([c_dict[p] for p in pids], dtype=float)
        all_comp_Arrays[s] = c_arr
        v = float(dc_values[s])
        # Unclamped mid-rank percentage among K comparators
        rank_pct = 100.0 * (float((c_arr < v).sum()) + 0.5 * float((c_arr == v).sum())) / len(c_arr)
        obs_ranks[s] = rank_pct
        # Clamped [0, 100] difference in percentage points against comparator median
        v_clamp = float(np.clip(v, 0.0, 100.0))
        c_clamp = np.clip(c_arr, 0.0, 100.0)
        obs_diffs_pp[s] = v_clamp - float(np.median(c_clamp))

    obs_mean_rank = float(np.mean([obs_ranks[s] for s in canon_sites]))
    obs_median_diff_pp = float(np.median([obs_diffs_pp[s] for s in canon_sites]))

    # Simultaneous duplicate-free bipartite spatial-null draws
    drawn_pids = sample_unique_comparators_bipartite(pools, rng, n_draws=n_draws)
    null_site_ranks = np.zeros((n_draws, len(canon_sites)), dtype=float)

    for j, s in enumerate(canon_sites):
        c_dict = comparator_values[s]
        c_arr = all_comp_Arrays[s]
        K_minus_1 = max(1, len(c_arr) - 1)
        vals_drawn = np.array([c_dict[pid] for pid in drawn_pids[s]], dtype=float)
        # Rank each drawn pseudo-DC against the remaining K-1 comparators in pool s
        less = (c_arr[None, :] < vals_drawn[:, None]).sum(axis=1)
        eq = (c_arr[None, :] == vals_drawn[:, None]).sum(axis=1) - 1  # subtract self
        null_site_ranks[:, j] = 100.0 * (less + 0.5 * np.maximum(0, eq)) / K_minus_1

    null_means = null_site_ranks.mean(axis=1)
    ci_lo, ci_hi = [float(x) for x in np.quantile(null_means, [0.025, 0.975])]
    p_two_sided = float((np.abs(null_means - 50.0) >= abs(obs_mean_rank - 50.0) - 1e-12).mean())

    op_result: dict[str, Any] = {}
    if operators:
        unique_ops = sorted(set(operators[s] for s in canon_sites))
        op_obs = float(
            np.mean([np.mean([obs_ranks[s] for s in canon_sites if operators[s] == op]) for op in unique_ops])
        )
        op_null = np.zeros(n_draws, dtype=float)
        for op in unique_ops:
            idxs = [j for j, s in enumerate(canon_sites) if operators[s] == op]
            op_null += null_site_ranks[:, idxs].mean(axis=1) / len(unique_ops)
        op_lo, op_hi = [float(x) for x in np.quantile(op_null, [0.025, 0.975])]
        op_p = float((np.abs(op_null - 50.0) >= abs(op_obs - 50.0) - 1e-12).mean())
        op_result = dict(
            operator_equal_weight_rank=round(op_obs, 3),
            operator_null_95ci=(round(op_lo, 3), round(op_hi, 3)),
            operator_p_two_sided=round(op_p, 4),
        )

    return {
        "n_sites": len(canon_sites),
        "n_draws": n_draws,
        "observed_mean_rank": round(obs_mean_rank, 4),
        "observed_median_diff_pp": round(obs_median_diff_pp, 3),
        "null_95ci": (round(ci_lo, 4), round(ci_hi, 4)),
        "p_two_sided": round(p_two_sided, 4),
        "outside_95_null": bool(obs_mean_rank < ci_lo or obs_mean_rank > ci_hi),
        **op_result,
    }


def seasonal_amplitude_zscore(
    spring_dc: dict[str, float],
    summer_dc: dict[str, float],
    spring_comp: dict[str, dict[str, float]],
    summer_comp: dict[str, dict[str, float]],
) -> dict[str, float]:
    """Within-catchment standardised seasonal greening amplitude (`Spring - Summer`) z-score (`P1-ROB-06`)."""
    z_scores: dict[str, float] = {}
    for s in sorted(spring_dc.keys()):
        dc_amp = float(spring_dc[s] - summer_dc[s])
        common_pids = sorted(set(spring_comp[s]).intersection(summer_comp[s]))
        c_amps = np.array([spring_comp[s][p] - summer_comp[s][p] for p in common_pids], dtype=float)
        sd = max(float(np.std(c_amps, ddof=1)), 1e-6)
        z_scores[s] = round((dc_amp - float(np.mean(c_amps))) / sd, 3)
    return z_scores


# ==============================================================================
# 2. PAPER 1: Hardened Sentinel-2 Masking & Check-1 Agreement Specification
# ==============================================================================
def build_sentinel2_valid_mask(
    scl: np.ndarray,
    green_b03: np.ndarray,
    nir_b08: np.ndarray,
    blue_b02: np.ndarray,
    swir_b11: np.ndarray,
    persistent_bright_roof_freq: np.ndarray | None = None,
    buffer_pixels: int = 2,
) -> tuple[np.ndarray, float]:
    """Hardened Sentinel-2 10 m clear-land pixel mask (`P1-RPT-03`):
    - Dilates SCL cloud/shadow/cirrus/snow classes {3, 8, 9, 10, 11} by `buffer_pixels` (2 px = 20 m),
      EXCEPT static high-albedo industrial roofs where `persistent_bright_roof_freq > 0.50` AND SWIR/Blue ratio
      confirms dry bright roof surface (`B02 > 0.22` and `B11 / max(B02, 1e-4) > 0.85`, not cold ice cirrus).
    - Masks standing water / cooling ponds (`SCL == 6` or `NDWI = (B03 - B08)/(B03 + B08) > 0.10`).
    - Masks defective/saturated/nodata (`SCL in {0, 1}`).
    Returns `(valid_mask, clear_fraction)`. Parcel date passes only when `clear_fraction >= 0.90`.
    """
    raw_cloud = np.isin(scl, [3, 8, 9, 10, 11])
    if persistent_bright_roof_freq is not None:
        is_static_roof = (
            np.isin(scl, [8, 9])
            & (persistent_bright_roof_freq > 0.50)
            & (blue_b02 > 0.22)
            & ((swir_b11 / np.maximum(blue_b02, 1e-4)) > 0.85)
        )
        raw_cloud = raw_cloud & (~is_static_roof)

    struct = np.ones((2 * buffer_pixels + 1, 2 * buffer_pixels + 1), dtype=bool)
    dilated_cloud = binary_dilation(raw_cloud, structure=struct) if raw_cloud.any() else raw_cloud

    ndwi = (green_b03 - nir_b08) / np.maximum(green_b03 + nir_b08, 1e-6)
    water = (scl == 6) | (ndwi > 0.10)
    bad_sensor = np.isin(scl, [0, 1])

    valid = ~(dilated_cloud | water | bad_sensor)
    return valid, float(valid.mean())


def evaluate_collection_agreement_gate(l2a_pct: np.ndarray, c1_l2a_pct: np.ndarray) -> dict[str, Any]:
    """Per-property Sentinel-2 `l2a` vs `c1-l2a` baseline-agreement gate (`P1-ROB-02`, replacing <=1 pp grand-mean loophole).
    Requires: MAE <= 1.5 pp, RMSE <= 2.5 pp, AND 95% Bland-Altman limits of agreement within [-4.0, +4.0] pp.
    """
    diff = np.asarray(c1_l2a_pct, dtype=float) - np.asarray(l2a_pct, dtype=float)
    mean_bias = float(np.mean(diff))
    mae = float(np.mean(np.abs(diff)))
    rmse = float(np.sqrt(np.mean(np.square(diff))))
    sd_diff = float(np.std(diff, ddof=1)) if len(diff) > 1 else 0.0
    loa_lo = mean_bias - 1.96 * sd_diff
    loa_hi = mean_bias + 1.96 * sd_diff
    passed = (mae <= 1.5) and (rmse <= 2.5) and (loa_lo >= -4.0) and (loa_hi <= 4.0)
    return dict(
        n_properties=len(diff),
        mean_bias_pp=round(mean_bias, 3),
        mae_pp=round(mae, 3),
        rmse_pp=round(rmse, 3),
        bland_altman_95_loa=(round(loa_lo, 3), round(loa_hi, 3)),
        passed=bool(passed),
    )


# ==============================================================================
# 3. PAPER 2: Exact / Monte-Carlo Within-Set Randomisation & Inter-Rater Gate
# ==============================================================================
def paper2_within_set_randomisation(
    sets_values: list[tuple[float, float, float]],
    operators: list[str] | None = None,
    mc_draws: int = 100000,
    seed: int = 20270528,
) -> dict[str, Any]:
    """Within-set randomisation test for 1:2 matched sets `(dc_val, wh1_val, wh2_val)` (`P2-REP-03`, `P2-ROB-04`).
    Uses exact 3^n enumeration for n <= 12 (up to 531,441 combinations) and seeded 100,000-draw Monte Carlo for n > 12.
    """
    arr = np.asarray(sets_values, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 3:
        raise ValueError("sets_values must have shape (n_sets, 3) = [(dc, wh1, wh2), ...]")
    n = arr.shape[0]
    # Contrast c[i, j] = value if member j is treated as DC minus average of the other 2 members in set i
    tot = arr.sum(axis=1, keepdims=True)
    contrasts = arr - (tot - arr) / 2.0
    obs_diffs = contrasts[:, 0]
    obs_mean = float(obs_diffs.mean())
    obs_median = float(np.median(obs_diffs))

    if n <= 12:
        mode = f"exact_3^{n}"
        idx_grid = np.array(list(itertools.product((0, 1, 2), repeat=n)), dtype=int)
        null_dist = contrasts[np.arange(n)[None, :], idx_grid].mean(axis=1)
    else:
        mode = f"monte_carlo_{mc_draws}"
        rng = np.random.default_rng(seed)
        idx_grid = rng.integers(0, 3, size=(mc_draws, n))
        null_dist = contrasts[np.arange(n)[None, :], idx_grid].mean(axis=1)

    p_two_sided = float((np.abs(null_dist) >= abs(obs_mean) - 1e-12).mean())
    ci_lo, ci_hi = [float(x) for x in np.quantile(null_dist, [0.025, 0.975])]

    op_summary: dict[str, Any] = {}
    if operators and len(operators) == n:
        u_ops = sorted(set(operators))
        op_obs = float(np.mean([np.mean([obs_diffs[i] for i in range(n) if operators[i] == op]) for op in u_ops]))
        op_null = np.zeros(len(null_dist), dtype=float)
        for op in u_ops:
            cols = [i for i in range(n) if operators[i] == op]
            op_null += contrasts[np.array(cols)[None, :], idx_grid[:, cols]].mean(axis=1) / len(u_ops)
        op_p = float((np.abs(op_null) >= abs(op_obs) - 1e-12).mean())
        op_summary = dict(operator_equal_weight_diff_m=round(op_obs, 3), operator_p_two_sided=round(op_p, 4))

    return {
        "n_sets": n,
        "mode": mode,
        "n_permutations": int(len(null_dist)),
        "observed_mean_diff_m": round(obs_mean, 4),
        "observed_median_diff_m": round(obs_median, 4),
        "null_95ci_m": (round(ci_lo, 4), round(ci_hi, 4)),
        "p_two_sided": round(p_two_sided, 4),
        "outside_95_null": bool(obs_mean < ci_lo or obs_mean > ci_hi),
        **op_summary,
    }


def evaluate_inter_rater_trial(rater1_depths: np.ndarray, rater2_depths: np.ndarray, kappa_planted: float) -> dict[str, Any]:
    """Pre-registered inter-rater trial & systematic-bias adjudication gate (`P2-RPT-02`).
    Requires:
    - Cohen's kappa >= 0.70 on planted vs unplanted
    - Median absolute property difference <= 0.50 m and max absolute difference <= 1.00 m
    - Systematic signed inter-rater offset |mean(R1 - R2)| <= 0.30 m (otherwise triggers mandatory codebook calibration
      audit before averaging, preventing silent bias dilution).
    """
    d1 = np.asarray(rater1_depths, dtype=float)
    d2 = np.asarray(rater2_depths, dtype=float)
    signed = d1 - d2
    abs_d = np.abs(signed)
    mean_signed = float(np.mean(signed))
    med_abs = float(np.median(abs_d))
    max_abs = float(np.max(abs_d))
    needs_calibration = abs(mean_signed) > 0.30
    passed = (kappa_planted >= 0.70) and (med_abs <= 0.50) and (max_abs <= 1.00) and (not needs_calibration)
    return dict(
        kappa_planted=round(kappa_planted, 3),
        mean_signed_bias_m=round(mean_signed, 3),
        median_abs_diff_m=round(med_abs, 3),
        max_abs_diff_m=round(max_abs, 3),
        systematic_bias_trigger=bool(needs_calibration),
        passed=bool(passed),
    )
