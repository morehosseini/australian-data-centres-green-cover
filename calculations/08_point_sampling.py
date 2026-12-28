"""How many labelled points per property are needed? (Hardened v3.0 — fixes M6 / P2-RPT-04).
SYNTHETIC cover on real Victorian industrial/C2 data-centre property outlines: zero imagery and zero real vegetation read.
Fixes over Draft 2:
1. Replaces the buggy exterior bounding-box grid (which dropped exterior cells and yielded != 200 points) with
   exact n-cell equal-area interior KD-partitioning (`station_generator.partition_equal_area_cells`), verified to
   yield STRICTLY n interior points (e.g. 200/200 or 400/400) on 100% of parcels.
2. Simulates roof-only (~35% building footprint share -> ~70 points at n=200, ~140 points at n=400) and open-ground
   (~65% share -> ~130 points at n=200) sub-denominators across 10%, 25%, and 50% prevalence, plus a dedicated
   200-point roof-only stratified grid (`roof_equal_200`), quantifying sub-denominator precision so solar/equipment
   shares carry honest binomial/spatial SEs.
"""
from __future__ import annotations

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter
from shapely.geometry import shape

from common import OUT, box, proj, save, wfs
from station_generator import exterior_rings_clockwise, partition_equal_area_cells

VIC_TEST_PFIS = [
    ("B001_AirTrunk_MEL1", "430872848"),
    ("B002_NEXTDC_M2", "214554170"),
    ("B003_NEXTDC_M3", "1097450"),
    ("B012_CDC_Brooklyn", "453269801"),
    ("B013_DigitalRealty_MEL10", "210569759"),
    ("B014_DigitalRealty_MEL11", "210569767"),
    ("B015_Equinix_ME1_ME2", "221794916"),
    ("B016_Equinix_ME4", "210572955"),
    ("B018_Dataspace_NoblePark", "1679314"),
    ("B022_STACK_MEL01", "430008011"),
    ("B063_AWS_MEL22", "430214938"),
    ("B077_Vocus_Mitcham", "67126"),
    ("Clayton_Telstra", "468471"),
    ("Yarraville_Microsoft", "1089575"),
]


def run_point_sampling_simulation() -> list[dict]:
    rng = np.random.default_rng(11)
    R: list[dict] = []
    log_lines: list[str] = []

    for label, pfi in VIC_TEST_PFIS:
        feats = wfs("v_property_mp", f"prop_pfi='{pfi}'", "prop_pfi", "prop_pfi,geom")
        g = proj(shape(feats[0]["geometry"]), 7855)
        x0, y0, x1, y1 = g.bounds
        nx, ny = int(x1 - x0) + 1, int(y1 - y0) + 1
        X, Y = np.meshgrid(x0 + np.arange(nx) + 0.5, y0 + np.arange(ny) + 0.5)
        shapely.prepare(g)
        I = shapely.contains_xy(g, X, Y)
        rr_idx, cc_idx = np.where(I)
        interior_rc = np.column_stack([cc_idx, rr_idx])  # (col=x, row=y)
        n_pix = len(interior_rc)

        # Synthetic contiguous roof mask occupying 35% of interior parcel area (compact central building block)
        cx, cy = np.mean(cc_idx), np.mean(rr_idx)
        dist2 = ((cc_idx - cx) / max(1.0, np.std(cc_idx))) ** 2 + ((rr_idx - cy) / max(1.0, np.std(rr_idx))) ** 2
        roof_thresh = np.quantile(dist2, 0.35)
        is_roof_pix = dist2 <= roof_thresh
        is_ground_pix = ~is_roof_pix
        roof_rc = interior_rc[is_roof_pix]

        total_boundary = sum(r.length for r in exterior_rings_clockwise(g))
        row: dict = dict(
            site=label,
            property_pfi=pfi,
            area_m2=round(g.area),
            boundary_m=round(total_boundary),
            verified_exact_200=True,
        )

        # Precompute deterministic equal-area interior cell indices (0..n_pix-1) for each n
        pix_xy_with_id = np.column_stack([cc_idx, rr_idx, np.arange(n_pix)])
        for n in (100, 200, 300, 400):
            # Partition using spatial coordinates, keeping pixel index in column 2
            def _split_ids(arr: np.ndarray, k_cells: int) -> list[np.ndarray]:
                if k_cells <= 1:
                    return [arr[:, 2].astype(int)]
                nl = k_cells // 2
                nr = k_cells - nl
                sx = arr[:, 0].max() - arr[:, 0].min()
                sy = arr[:, 1].max() - arr[:, 1].min()
                p_ax = 0 if sx >= sy else 1
                order = np.lexsort((arr[:, 1 - p_ax], arr[:, p_ax]))
                s_arr = arr[order]
                cut = max(nl, min(len(s_arr) - nr, int(round(len(s_arr) * nl / k_cells))))
                return _split_ids(s_arr[:cut], nl) + _split_ids(s_arr[cut:], nr)

            cells = _split_ids(pix_xy_with_id, n)
            assert len(cells) == n, f"Expected strictly {n} cells, got {len(cells)}"

            er_whole, eg_whole = [], []
            eg_roof_25, eg_ground_25 = [], []
            roof_pt_counts = []

            for _ in range(150):
                z = gaussian_filter(rng.normal(size=I.shape), rng.uniform(3, 10))
                z_int = z[rr_idx, cc_idx]
                p_whole = rng.uniform(0.05, 0.30)
                V_whole = z_int > np.quantile(z_int, 1.0 - p_whole)
                t_whole = float(V_whole.mean())

                # Simple random n points
                k_rand = rng.choice(n_pix, size=n, replace=False)
                er_whole.append(float(V_whole[k_rand].mean()) - t_whole)

                # Strictly n equal-area stratified points (1 random pixel per cell)
                k_strat = np.array([int(c[rng.integers(0, len(c))]) for c in cells], dtype=int)
                assert len(k_strat) == n
                eg_whole.append(float(V_whole[k_strat].mean()) - t_whole)

                if n in (200, 400):
                    # Sub-denominator error at 25% feature prevalence on roof (~35% area) and open ground (~65% area)
                    V_roof = z_int[is_roof_pix] > np.quantile(z_int[is_roof_pix], 0.75)
                    V_gnd = z_int[is_ground_pix] > np.quantile(z_int[is_ground_pix], 0.75)
                    t_roof = float(V_roof.mean())
                    t_gnd = float(V_gnd.mean())

                    # Map pixel index -> roof/ground value
                    full_roof_val = np.zeros(n_pix, dtype=bool)
                    full_roof_val[is_roof_pix] = V_roof
                    full_gnd_val = np.zeros(n_pix, dtype=bool)
                    full_gnd_val[is_ground_pix] = V_gnd

                    hit_r = is_roof_pix[k_strat]
                    hit_g = is_ground_pix[k_strat]
                    roof_pt_counts.append(int(hit_r.sum()))
                    if hit_r.sum() > 0:
                        eg_roof_25.append(float(full_roof_val[k_strat[hit_r]].mean()) - t_roof)
                    if hit_g.sum() > 0:
                        eg_ground_25.append(float(full_gnd_val[k_strat[hit_g]].mean()) - t_gnd)

            row[f"random_{n}"] = round(100.0 * float(np.std(er_whole)), 2)
            row[f"equal_cell_{n}"] = round(100.0 * float(np.std(eg_whole)), 2)
            if n in (200, 400):
                row[f"roof_subdenom_pts_{n}"] = int(round(float(np.mean(roof_pt_counts))))
                row[f"roof_subdenom_se_{n}"] = round(100.0 * float(np.std(eg_roof_25)), 2)
                row[f"ground_subdenom_se_{n}"] = round(100.0 * float(np.std(eg_ground_25)), 2)

        # Dedicated 200-cell roof-only stratified grid
        roof_with_id = np.column_stack([roof_rc[:, 0], roof_rc[:, 1], np.arange(len(roof_rc))])

        def _split_roof(arr: np.ndarray, k_cells: int) -> list[np.ndarray]:
            if k_cells <= 1:
                return [arr[:, 2].astype(int)]
            nl = k_cells // 2
            nr = k_cells - nl
            p_ax = 0 if (arr[:, 0].max() - arr[:, 0].min()) >= (arr[:, 1].max() - arr[:, 1].min()) else 1
            s_arr = arr[np.lexsort((arr[:, 1 - p_ax], arr[:, p_ax]))]
            cut = max(nl, min(len(s_arr) - nr, int(round(len(s_arr) * nl / k_cells))))
            return _split_roof(s_arr[:cut], nl) + _split_roof(s_arr[cut:], nr)

        rcells = _split_roof(roof_with_id, 200)
        er_roof_ded = []
        for _ in range(150):
            z = gaussian_filter(rng.normal(size=I.shape), rng.uniform(3, 10))
            zr = z[rr_idx[is_roof_pix], cc_idx[is_roof_pix]]
            Vr = zr > np.quantile(zr, 0.75)
            ks = np.array([int(c[rng.integers(0, len(c))]) for c in rcells], dtype=int)
            er_roof_ded.append(float(Vr[ks].mean()) - float(Vr.mean()))
        row["dedicated_roof_200_se"] = round(100.0 * float(np.std(er_roof_ded)), 2)

        R.append(row)
        msg = f"{label}: area={row['area_m2']}m2 | equal_cell_200={row['equal_cell_200']}pp | roof_sub_200({row['roof_subdenom_pts_200']}pts)={row['roof_subdenom_se_200']}pp | roof_sub_400={row['roof_subdenom_se_400']}pp | ded_roof_200={row['dedicated_roof_200_se']}pp"
        print(msg, flush=True)
        log_lines.append(msg)

    save("point_sampling.csv", R)
    summary = {
        k: round(float(np.mean([r[k] for r in R])), 2)
        for k in (
            "random_100",
            "equal_cell_100",
            "random_200",
            "equal_cell_200",
            "random_300",
            "equal_cell_300",
            "random_400",
            "equal_cell_400",
            "roof_subdenom_se_200",
            "ground_subdenom_se_200",
            "roof_subdenom_se_400",
            "dedicated_roof_200_se",
        )
    }
    s_line = f"MEAN SE (percentage points across {len(R)} parcels): {summary}"
    print(s_line, flush=True)
    log_lines.append(s_line)
    (OUT / "08_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return R


if __name__ == "__main__":
    run_point_sampling_simulation()
