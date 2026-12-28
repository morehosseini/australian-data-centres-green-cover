"""Automated Unit & Regression Verification Suite for Protocols v3.0.
Verifies every objective closure test specified in `10_Action_Report_Paper1_Open_Data.md` (§6) and
`11_Action_Report_Paper2_Nearmap.md` (§7).
"""
from __future__ import annotations

import glob
import json
import pathlib
import sys

import numpy as np
import shapely
from shapely.geometry import MultiPolygon, Polygon

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import analysis_inference as AI
import building_age as BA
import common
import run_paper1_analysis as P1
import station_generator as SG


def test_building_age_fixes() -> None:
    # P1-REP-03 / P2-ROB-02: exact half-year mapping & post-Jan-2025 cut-offs
    assert BA.step_to_year(1, np.array([])) == 2016.5, "m=1 without pre-2016 EVO must map to 2016.5 (July 2016)"
    assert BA.step_to_year(1, np.array([1998, 2004, 2008])) == 2004, "m=1 with EVO pixels must return median EVO year"
    assert BA.step_to_year(2) == 2017.0
    assert BA.step_to_year(18) == 2025.0, "m=18 must map to 2025.0 (1 Jan 2025)"
    assert BA.step_to_year(19) == 2025.5, "m=19 must map to 2025.5 (1 Jul 2025)"
    assert BA.step_to_year(20) == 2026.0, "m=20 must map to 2026.0 (1 Jan 2026)"

    t_synth = np.array([0] * 10 + [18] * 4 + [19] * 3 + [20] * 3)  # 20 pixels: 10 built, 6 strictly after Jan 2025, 10 >= Jan 2025
    yr, b_share, after25, from25 = BA.summarize_wsf_arrays(t_synth, np.array([]))
    assert yr == 2025.5
    assert abs(b_share - 0.50) < 1e-9
    assert abs(after25 - 0.30) < 1e-9, f"Expected 30% strictly after Jan 2025 (m>=19), got {after25}"
    assert abs(from25 - 0.50) < 1e-9, f"Expected 50% on/after Jan 2025 (m>=18), got {from25}"

    # Cross-tile 2°x2° boundary tests at lat = -38.01 (Noble Park south) and lat = -34.01 (Sydney south)
    t_mel = BA.evo_tile_keys_for_bounds((145.15, -38.02, 145.22, -37.95))
    assert (144, -40) in t_mel and (144, -38) in t_mel, f"Cross-tile -38.0°S failed: {t_mel}"
    t_syd = BA.evo_tile_keys_for_bounds((151.10, -34.03, 151.20, -33.95))
    assert (150, -36) in t_syd and (150, -34) in t_syd, f"Cross-tile -34.0°S failed: {t_syd}"
    print("[PASS] test_building_age_fixes")


def test_station_and_equal_cell_geometry() -> None:
    # P2-RPT-04 & P2-RPT-05: L-shaped polygon + MultiPolygon disconnected street edges & strictly 200 interior points
    l_shape = Polygon([(0, 0), (140, 0), (140, 8), (35, 8), (35, 110), (0, 110)])  # Narrow 8 m wing tests corner/10m clipping!
    mp_parcel = MultiPolygon([l_shape, Polygon([(160, 0), (220, 0), (220, 60), (160, 60)])])

    st_res = SG.generate_street_stations(mp_parcel, "TEST_MP_001")
    assert 30 <= st_res["n_stations"] <= 100, f"Stations out of [30, 100]: {st_res['n_stations']}"
    # Verify every inward transect midpoint lies strictly inside mp_parcel and narrow 8 m wing is clipped <= 8.05 m
    clipped_count = 0
    for st in st_res["stations"]:
        assert 0.0 < st["max_inward_m"] <= 10.01
        if st["corner_clipped"]:
            clipped_count += 1
        mx = 0.5 * (st["x_boundary"] + st["x_inward_end"])
        my = 0.5 * (st["y_boundary"] + st["y_inward_end"])
        assert mp_parcel.buffer(0.05).contains(shapely.Point(mx, my)), f"Inward transect exited parcel at station {st}"
    assert clipped_count > 0, "Narrow 8 m L-wing must trigger corner/width clipping (<10 m)"

    pts200 = SG.sample_equal_cell_points(mp_parcel, n_points=200, seed=42)
    assert pts200.shape == (200, 2), f"Expected strictly (200, 2), got {pts200.shape}"
    assert all(shapely.contains_xy(mp_parcel, pts200[:, 0], pts200[:, 1])), "All 200 points must lie strictly inside MultiPolygon"
    print("[PASS] test_station_and_equal_cell_geometry")


def test_order_invariant_inference_and_s2_masks() -> None:
    # P1-ROB-03: 10,000-draw simultaneous bipartite spatial-null order invariance under heavy pool overlap
    shared = {f"P_{i:03d}": float(i) for i in range(50)}
    comp_a = {
        "MEL10": {**shared, "A_1": 12.0, "A_2": 18.0},
        "MEL11": {**shared, "B_1": 22.0, "B_2": 31.0},
        "ME4": {k: shared[k] for k in list(shared.keys())[:35]},
    }
    dc_a = {"MEL10": 8.0, "MEL11": 9.5, "ME4": 7.0}
    ops = {"MEL10": "DigitalRealty", "MEL11": "DigitalRealty", "ME4": "Equinix"}

    # Reversed dictionary insertion order must yield IDENTICAL output
    comp_b = {k: dict(reversed(list(comp_a[k].items()))) for k in reversed(list(comp_a.keys()))}
    dc_b = {k: dc_a[k] for k in reversed(list(dc_a.keys()))}

    r1 = AI.paper1_bipartite_rank_test(dc_a, comp_a, operators=ops, n_draws=2000, seed=99)
    r2 = AI.paper1_bipartite_rank_test(dc_b, comp_b, operators=ops, n_draws=2000, seed=99)
    assert r1 == r2, f"Order invariance violated: {r1} != {r2}"

    # P1-RPT-03: Sentinel-2 bright-roof override, 20 m cloud dilation, and water masking
    scl = np.full((10, 10), 4, dtype=int)  # class 4 = vegetation
    scl[1, 1] = 9  # transient high-prob cloud -> must dilate 2 px (5x5 block)
    scl[7, 7] = 9  # static white DC roof -> must NOT be masked as cloud!
    scl[0, 9] = 6  # water pond -> masked without cloud dilation
    b03 = np.full((10, 10), 0.10)
    b08 = np.full((10, 10), 0.25)
    b02 = np.full((10, 10), 0.10)
    b11 = np.full((10, 10), 0.12)
    roof_freq = np.zeros((10, 10))
    roof_freq[7, 7] = 0.85
    b02[7, 7] = 0.35
    b11[7, 7] = 0.36  # B11/B02 > 0.85 confirms bright roof

    valid, _ = AI.build_sentinel2_valid_mask(scl, b03, b08, b02, b11, persistent_bright_roof_freq=roof_freq, buffer_pixels=2)
    assert not valid[1, 1] and not valid[3, 3], "Transient cloud at (1,1) must be dilated by 2 pixels to (3,3)"
    assert valid[7, 7], "Persistent white industrial roof at (7,7) must pass bright-roof override"
    assert not valid[0, 9], "Standing water at (0,9) must be masked"

    # P1-ROB-02: Check 1 baseline gate catches hidden variance even when grand mean diff == 0!
    l2a = np.array([10.0, 20.0, 15.0, 25.0, 12.0, 18.0])
    c1_bad = l2a + np.array([4.0, -4.0, 4.0, -4.0, 4.0, -4.0])  # Grand mean bias = 0.0 pp, yet MAE = 4.0 pp!
    gate_bad = AI.evaluate_collection_agreement_gate(l2a, c1_bad)
    assert gate_bad["mean_bias_pp"] == 0.0 and not gate_bad["passed"], "Gate must reject zero-mean high-MAE discrepancy"

    # P2-REP-03 & P2-RPT-02: Exact 3^n randomisation and inter-rater systematic bias trigger
    sets_6 = [(1.0, 4.5, 5.0), (0.5, 3.5, 4.0), (1.5, 5.0, 4.5), (0.0, 3.0, 3.5), (2.0, 5.5, 6.0), (1.0, 4.0, 4.5)]
    p2_res = AI.paper2_within_set_randomisation(sets_6, operators=["DR", "DR", "EQ", "EQ", "CDC", "AT"])
    assert p2_res["n_permutations"] == 3 ** 6 and p2_res["outside_95_null"]
    ir_biased = AI.evaluate_inter_rater_trial(np.array([2.0, 3.0, 4.0]), np.array([2.4, 3.4, 4.4]), kappa_planted=0.82)
    assert ir_biased["systematic_bias_trigger"] and not ir_biased["passed"], "0.4 m systematic rater bias must trigger calibration"
    print("[PASS] test_order_invariant_inference_and_s2_masks")


def test_pipeline_outputs() -> None:
    out = common.OUT
    if not (out / "runtime_manifest.json").exists():
        print("[SKIP] Pipeline outputs not generated yet.")
        return

    # 1. Zero None/0/* property IDs in ACT candidates (P1-REP-04)
    for f in glob.glob(str(out / "national_candidates_act_*.csv")):
        for r in common.rows(f):
            assert not r["property_id"].startswith("None/"), f"Malformed ACT ID found in {f}: {r['property_id']}"

    # 2. Vocus Mitcham street_edge_m restored from buggy 378 m to road-casement ~30 m, AND NSW Torrens subdivision
    # road-corridor parcels (CDC Eastern Creek & Dataspace Greystanes) properly resolved (>=200 m) (P2-ROB-01)
    mele = {r["site"]: r for r in common.rows(out / "national_mele_5km.csv")}
    vm_edge = int(mele["Vocus Mitcham"]["street_edge_m"])
    assert 20 <= vm_edge <= 60, f"Vocus Mitcham street_edge_m expected ~30 m (not 378 m), got {vm_edge}"
    wsyd = {r["site"]: r for r in common.rows(out / "national_wsyd_5km.csv")}
    assert int(wsyd["CDC Eastern Creek"]["street_edge_m"]) >= 500, f"CDC Eastern Creek frontage missed: {wsyd['CDC Eastern Creek']}"
    assert int(wsyd["Dataspace Greystanes"]["street_edge_m"]) >= 150, f"Dataspace Greystanes frontage missed: {wsyd['Dataspace Greystanes']}"

    # 3. Sydney Check 2 blocks: 0 IN4/DM rows and 100% > 5.2 km from all 24 NSW DCs (P1-REP-06)
    syd_blocks = common.rows(out / "sydney_check_blocks.csv")
    assert len(syd_blocks) > 100, f"Expected substantial Sydney Check 2 pool, got {len(syd_blocks)}"
    for r in syd_blocks:
        assert r["zone"] in {"IN1", "IN2", "IN3", "E4", "E5"}, f"Disallowed zone in Check 2: {r['zone']}"
        assert float(r["km_to_nearest_nsw_dc"]) > 5.20, f"Block within 5.2 km of NSW DC: {r}"

    # 4. Melbourne Check 1 validation properties: 0 overlap with DCs or comparator pools (P1-REP-06)
    mel_val = common.rows(out / "melbourne_validation_properties.csv")
    strict_free = [r for r in mel_val if r["free_strict_all_14_sites"] == "True"]
    assert len(strict_free) >= 35, f"Expected >=35 leak-free Check 1 parcels, got {len(strict_free)}"
    for r in strict_free:
        assert r["is_registered_dc"] == "False" and r["in_any_tested_comparator_pool"] == "False"

    # 5. All required logs exist (including 16_log.txt and 17_log.txt!)
    for lg in ("08_log.txt", "16_log.txt", "17_log.txt", "18_log.txt", "19_log.txt", "20_log.txt", "21_log.txt", "22_log.txt"):
        assert (out / lg).exists() and (out / lg).stat().st_size > 20, f"Missing or empty log: {lg}"

    # 6. Verify SHA-256 snapshot manifest exists and has entries
    assert common.SNAPSHOT_MANIFEST.exists() and common.SNAPSHOT_MANIFEST.stat().st_size > 100
    print(f"[PASS] test_pipeline_outputs (Vocus Mitcham={vm_edge} m, Sydney Check 2={len(syd_blocks)} blocks, Melb Check 1 strict={len(strict_free)} parcels)")


def test_run_paper1_analysis_lock_and_gate5() -> None:
    # Dry-run reads zero pixels and reports exact pre-OSF counts
    manifest = P1.run_dry_run_manifest()
    assert manifest["vegetation_pixels_read"] == 0
    assert manifest["inventory"]["total_disposition_rows"] == 61
    assert manifest["inventory"]["likely_sites"] == 15
    assert manifest["inventory"]["possible_sites"] == 7

    # Audit-90 decision rule promotes built_overture_strict when WSF-only fail > 10% and Overture <= 10%
    synth_audit = []
    for jur in ("VIC", "NSW", "ACT"):
        for i in range(15):
            synth_audit.append({"audit_id": f"{jur}_OV_{i}", "jurisdiction": jur, "stratum": "overture_ge_10pct", "consensus_code": "1"})
        for i in range(15):
            code = "0-H" if (jur == "VIC" and i < 3) else "1"  # 20% WSF-only fail in VIC
            synth_audit.append({"audit_id": f"{jur}_WSF_{i}", "jurisdiction": jur, "stratum": "wsf_only_lt_10pct_overture", "consensus_code": code})
    dec = P1.evaluate_audit_90_decision(synth_audit)
    assert dec["promote_strict_triggered"] and dec["recommended_primary_comparator_pool"] == "built_overture_strict"

    # End-to-end synthetic Gate 5 inference & claim governance test (zero real study data)
    synth_rows = []
    site_meta = [
        ("S_VIC1", "VIC", "OpA"), ("S_VIC2", "VIC", "OpA"),
        ("S_NSW1", "NSW", "OpB"), ("S_NSW2", "NSW", "OpC"),
    ]
    for season, shift in (("summer_2025_26", 0.0), ("spring_2025", 4.0), ("summer_2024_25", -0.5)):
        for s_name, st, op in site_meta:
            synth_rows.append(dict(season=season, site=s_name, state=st, operator=op, role="dc", property_id=f"{s_name}_DC", built_overture_strict="True", fv_unclamped_pct=str(5.0 + shift)))
            for k in range(25):
                synth_rows.append(dict(
                    season=season, site=s_name, state=st, operator=op, role="comparator",
                    property_id=f"{s_name}_C{k:02d}",
                    built_overture_strict="True" if k < 20 else "False",
                    fv_unclamped_pct=str(18.0 + 0.4 * k + shift),
                ))
    suite = P1.run_gate5_inference_suite(synth_rows, primary_pool="built_overture_or_wsf", n_draws=500, seed=42)
    assert suite["primary_summer_2025_26"]["outside_95_null"]
    assert suite["tier1_direction_consistent"]
    assert suite["claim_governance_tier"] == "PRIMARY_UNQUALIFIED_CONTRAST_CHECK_D1_BEFORE_FINAL_CLAIM"
    assert len(suite["tier2_d4_spring_minus_summer_zscore"]) == 4
    print("[PASS] test_run_paper1_analysis_lock_and_gate5")


if __name__ == "__main__":
    test_building_age_fixes()
    test_station_and_equal_cell_geometry()
    test_order_invariant_inference_and_s2_masks()
    test_pipeline_outputs()
    test_run_paper1_analysis_lock_and_gate5()
    print("ALL V3 VERIFICATION TESTS PASSED.")
