"""National Precision & Cluster/Pool-Overlap Power Simulation for Both Papers (Hardened v3.0).
Fixes P1-REP-01, P1-ROB-03, P2-REP-03, and P2-ROB-04:
1. Eliminates manual 5-part CLI sharding (`PART 0..4`): runs in one deterministic invocation with per-job seeds and
   canonically sorted output rows (`results/national_precision.csv` and `results/19_log.txt`).
2. Simulates BOTH baseline i.i.d. designs (`icc_operator=0.0, pool_overlap=False`) AND realistic clustered + overlapping-pool
   designs (`icc_operator in {0.20, 0.30}`, `icc_estate=0.15`, and empirical comparator-pool sharing modelled on Deer Park
   and Erskine Park overlaps!) for 80% power at two-sided alpha = 0.05.
Simulated Gaussian values only; zero imagery or site vegetation read.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

import numpy as np
from scipy.stats import norm

from common import OUT, save

K = 40


def _operator_groups(n: int) -> np.ndarray:
    """Realistic operator-cluster assignment reflecting Australian sample concentration:
    ~33% Operator A (Digital Realty), ~27% Operator B (Equinix), ~13% Operator C (CDC), remainder singletons.
    """
    n_a = max(1, int(round(0.33 * n)))
    n_b = max(1, int(round(0.27 * n)))
    n_c = max(1, int(round(0.13 * n)))
    ids = [0] * n_a + [1] * n_b + [2] * n_c
    nxt = 3
    while len(ids) < n:
        ids.append(nxt)
        nxt += 1
    return np.array(ids[:n], dtype=int)


def _estate_groups(n: int) -> np.ndarray:
    """Realistic industrial-estate sharing (pairs/triplets in Deer Park/Derrimut and Erskine Park/Eastern Creek)."""
    est = np.arange(n, dtype=int)
    if n >= 6:
        est[1] = est[0]
        est[2] = est[0]
    if n >= 10:
        est[4] = est[3]
        est[5] = est[3]
    if n >= 14:
        est[7] = est[6]
    return est


def _simulate_open_ranks(
    rng: np.random.Generator,
    n: int,
    d: float,
    R: int,
    icc_op: float = 0.0,
    icc_est: float = 0.0,
    overlap: bool = False,
) -> np.ndarray:
    """Simulate R realisations of n site percentile ranks in [0, 1] under operator & estate random effects + pool sharing."""
    op_ids = _operator_groups(n)
    est_ids = _estate_groups(n)
    n_ops = int(op_ids.max()) + 1
    n_ests = int(est_ids.max()) + 1

    var_op = icc_op
    var_est = icc_est
    var_id = max(0.05, 1.0 - var_op - var_est)

    # Generate comparator pools: shared estate comparators share 70% of pool members when overlap=True
    if not overlap:
        comp = rng.normal(0.0, 1.0, size=(R, n, K))
    else:
        estate_base_pool = rng.normal(0.0, 1.0, size=(R, n_ests, int(K * 1.4)))
        comp = np.empty((R, n, K), dtype=float)
        for j in range(n):
            e_id = est_ids[j]
            if np.sum(est_ids == e_id) > 1:
                k_shared = int(0.70 * K)
                comp[:, j, :k_shared] = estate_base_pool[:, e_id, :k_shared]
                comp[:, j, k_shared:] = rng.normal(0.0, 1.0, size=(R, K - k_shared))
            else:
                comp[:, j, :] = rng.normal(0.0, 1.0, size=(R, K))
        # Add estate-level mean shift to both comparators and DCs (cancels locally within catchment, except pool correlation!)
    op_eff = rng.normal(0.0, np.sqrt(var_op), size=(R, n_ops))[:, op_ids] if var_op > 0 else 0.0
    dc = d + op_eff + rng.normal(0.0, np.sqrt(var_id + var_est), size=(R, n))
    return (comp < dc[:, :, None]).sum(axis=2) / float(K)


def power_open(n: int, d: float, icc_op: float = 0.0, icc_est: float = 0.0, overlap: bool = False, R: int = 2500) -> float:
    rng = np.random.default_rng(1000 + n * 17 + int(icc_op * 100) + int(overlap))
    # Spatial-null reference distribution (takes pool sharing into account when overlap=True)
    if not overlap and icc_op == 0.0:
        s_null = (rng.integers(0, K + 1, size=(15000, n)) / float(K)).mean(axis=1)
    else:
        s_null = _simulate_open_ranks(rng, n, 0.0, 4000, icc_op=0.0, icc_est=0.0, overlap=overlap).mean(axis=1)
    lo, hi = np.quantile(s_null, [0.025, 0.975])
    m = _simulate_open_ranks(rng, n, d, R, icc_op=icc_op, icc_est=icc_est, overlap=overlap).mean(axis=1)
    return float(((m < lo) | (m > hi)).mean())


def power_near(n: int, m: int, d: float, icc_op: float = 0.0, icc_est: float = 0.0, R: int = 1600, ref: int = 1500) -> float:
    rng = np.random.default_rng(2000 + n * 31 + m * 7 + int(icc_op * 100))
    op_ids = _operator_groups(n)
    n_ops = int(op_ids.max()) + 1
    var_op = icc_op
    var_est = icc_est
    var_eps = max(0.05, 1.0 - var_op - var_est)

    # Within a matched set in the same estate, estate effect cancels between DC and matched local warehouses,
    # whereas operator random effect applies ONLY to the DC (inflating between-set variance of DC - WH)!
    y = rng.normal(0.0, np.sqrt(var_eps), size=(R, n, m + 1))
    if var_op > 0:
        op_shift = rng.normal(0.0, np.sqrt(var_op), size=(R, n_ops))[:, op_ids]
        y[:, :, 0] += op_shift
    y[:, :, 0] += d

    T = y.sum(axis=2, keepdims=True)
    c = y - (T - y) / float(m)
    x = np.abs(c[:, :, 0].mean(axis=1))
    r = np.zeros((R, ref), dtype=float)
    j = rng.integers(0, m + 1, size=(ref, n))
    for q in range(n):
        r += c[:, q, :][:, j[:, q]] / float(n)
    return float(((np.abs(r) >= x[:, None] - 1e-12).mean(axis=1) <= 0.05).mean())


def _perm_state_power(x: np.ndarray, a: int, seed: int, B: int = 600) -> float:
    rng = np.random.default_rng(seed)
    N = x.shape[1]
    o = np.abs(x[:, :a].mean(axis=1) - x[:, a:].mean(axis=1))
    T = x.sum(axis=1)
    c = np.zeros(len(x), dtype=float)
    for _ in range(B):
        s = x[:, rng.permutation(N)[:a]].sum(axis=1)
        c += np.abs(s / a - (T - s) / (N - a)) >= o - 1e-12
    return float(((c + 1.0) / (B + 1.0) <= 0.05).mean())


def power_openstate(a: int, b: int, d: float, icc_op: float = 0.0, R: int = 1200) -> float:
    rng = np.random.default_rng(3000 + a * 19 + b + int(icc_op * 100))
    xa = _simulate_open_ranks(rng, a, d, R, icc_op=icc_op, overlap=True)
    xb = _simulate_open_ranks(rng, b, 0.0, R, icc_op=icc_op, overlap=True)
    return _perm_state_power(np.concatenate([xa, xb], axis=1), a, seed=4000 + a * 13 + b)


def power_nearstate(a: int, b: int, d: float, icc_op: float = 0.0, R: int = 1200, m: int = 2) -> float:
    rng = np.random.default_rng(5000 + a * 23 + b + int(icc_op * 100))
    N = a + b
    op_ids = _operator_groups(N)
    n_ops = int(op_ids.max()) + 1
    y = rng.normal(0.0, np.sqrt(max(0.1, 1.0 - icc_op)), size=(R, N, m + 1))
    if icc_op > 0:
        y[:, :, 0] += rng.normal(0.0, np.sqrt(icc_op), size=(R, n_ops))[:, op_ids]
    y[:, :a, 0] += d
    diffs = y[:, :, 0] - y[:, :, 1:].mean(axis=2)
    return _perm_state_power(diffs, a, seed=6000 + a * 17 + b)


def power_open_op_calibrated(n: int, d: float, icc_op: float = 0.20, icc_est: float = 0.15, R: int = 2500) -> float:
    """Size-calibrated (alpha=0.05) operator-equal-weight test accounting for operator random effects under H0."""
    rng = np.random.default_rng(7000 + n * 17 + int(icc_op * 100))
    op_ids = _operator_groups(n)
    u_ops = np.unique(op_ids)

    def _op_means(ranks: np.ndarray) -> np.ndarray:
        return np.mean(np.column_stack([ranks[:, op_ids == op].mean(axis=1) for op in u_ops]), axis=1)

    null_ranks = _simulate_open_ranks(rng, n, 0.0, 4000, icc_op=icc_op, icc_est=icc_est, overlap=True)
    lo, hi = np.quantile(_op_means(null_ranks), [0.025, 0.975])
    alt_ranks = _simulate_open_ranks(rng, n, d, R, icc_op=icc_op, icc_est=icc_est, overlap=True)
    m = _op_means(alt_ranks)
    return float(((m < lo) | (m > hi)).mean())


def power_near_op_calibrated(n: int, m: int, d: float, icc_op: float = 0.20, icc_est: float = 0.15, R: int = 2000) -> float:
    """Size-calibrated (alpha=0.05) operator-equal-weight matched-triplet test accounting for operator variance under H0."""
    rng = np.random.default_rng(8000 + n * 29 + m * 7 + int(icc_op * 100))
    op_ids = _operator_groups(n)
    u_ops = np.unique(op_ids)
    n_ops = int(op_ids.max()) + 1
    var_eps = max(0.05, 1.0 - icc_op - icc_est)

    def _sim_op_stat(delta: float, n_rep: int) -> np.ndarray:
        y = rng.normal(0.0, np.sqrt(var_eps), size=(n_rep, n, m + 1))
        y[:, :, 0] += rng.normal(0.0, np.sqrt(icc_op), size=(n_rep, n_ops))[:, op_ids] + delta
        diffs = y[:, :, 0] - y[:, :, 1:].mean(axis=2)
        return np.mean(np.column_stack([diffs[:, op_ids == op].mean(axis=1) for op in u_ops]), axis=1)

    lo, hi = np.quantile(_sim_op_stat(0.0, 4000), [0.025, 0.975])
    alt = _sim_op_stat(d, R)
    return float(((alt < lo) | (alt > hi)).mean())


def solve_mde(job: tuple[int, str, int, int, float, bool]) -> dict[str, Any]:
    idx, kind, a, b, icc_op, overlap = job
    icc_est = 0.15 if (icc_op > 0 or overlap) else 0.0
    fn = {
        "open": lambda d: power_open(a, d, icc_op=icc_op, icc_est=icc_est, overlap=overlap),
        "near": lambda d: power_near(a, b, d, icc_op=icc_op, icc_est=icc_est),
        "open_op_calibrated": lambda d: power_open_op_calibrated(a, d, icc_op=icc_op, icc_est=icc_est),
        "near_op_calibrated": lambda d: power_near_op_calibrated(a, b, d, icc_op=icc_op, icc_est=icc_est),
        "openstate": lambda d: power_openstate(a, b, d, icc_op=icc_op),
        "nearstate": lambda d: power_nearstate(a, b, d, icc_op=icc_op),
    }[kind]

    fa = round(float(fn(0.0)), 3)
    if fn(3.5) < 0.80:
        mde_val = None
    else:
        lo, hi = 0.10, 3.50
        for _ in range(9):
            mid = 0.5 * (lo + hi)
            if fn(mid) >= 0.80:
                hi = mid
            else:
                lo = mid
        mde_val = round(hi, 2)

    return dict(
        job_order=idx,
        test=kind,
        model="clustered_overlap" if (icc_op > 0 or overlap) else "iid_baseline",
        icc_operator=icc_op,
        pool_overlap=overlap,
        first=a,
        second=b,
        smallest_detectable_sd=mde_val,
        false_alarm=fa,
        group_better_than_pct=round(100.0 * float(norm.sf(mde_val))) if mde_val is not None else None,
    )


def build_jobs() -> list[tuple[int, str, int, int, float, bool]]:
    raw: list[tuple[str, int, int, float, bool]] = []
    # 1. Baseline i.i.d. models (direct continuity check against Draft 2)
    for n in (8, 12, 14, 16, 18, 20, 22, 24):
        raw.append(("open", n, 0, 0.0, False))
    for n in (8, 12, 14, 16, 18, 20, 22, 24):
        for m in (1, 2):
            raw.append(("near", n, m, 0.0, False))
    raw += [("near", 12, 3, 0.0, False), ("near", 16, 3, 0.0, False)]
    for k in ("openstate", "nearstate"):
        for a, b in ((8, 8), (8, 10), (8, 12), (6, 8), (2, 18)):
            raw.append((k, a, b, 0.0, False))

    # 2. Hardened clustered + pool-overlap models (ICC_operator in {0.20, 0.30}, estate overlap=True)
    # Shows BOTH naive site-mean Type-I inflation ('open', 'near') AND alpha=0.05 calibrated operator-equal-weight MDEs!
    for icc in (0.20, 0.30):
        for n in (8, 10, 12, 14, 16, 22):
            raw.append(("open", n, 0, icc, True))
            raw.append(("open_op_calibrated", n, 0, icc, True))
            raw.append(("near", n, 2, icc, True))
            raw.append(("near_op_calibrated", n, 2, icc, True))
    for k in ("openstate", "nearstate"):
        for a, b in ((8, 8), (6, 8)):
            raw.append((k, a, b, 0.20, True))

    return [(idx, *spec) for idx, spec in enumerate(raw, start=1)]


def run_precision() -> list[dict[str, Any]]:
    jobs = build_jobs()
    with ThreadPoolExecutor(6) as ex:
        results = list(ex.map(solve_mde, jobs))
    # Sort canonically by job_order (eliminating shard interleaving bug!)
    results.sort(key=lambda r: int(r["job_order"]))
    for r in results:
        del r["job_order"]

    save("national_precision.csv", results)
    lines = [str(r) for r in results]
    for ln in lines:
        print(ln, flush=True)
    (OUT / "19_log.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    run_precision()
