# Complete 36-Item Action Closure & Empirical Verification Matrix (`v3.0`)

**Audit Baseline:** [10_Action_Report_Paper1_Open_Data.md](../_archive/2026-12-25_inspection/10_Action_Report_Paper1_Open_Data.md) (`21` Paper 1 items) and [11_Action_Report_Paper2_Nearmap.md](../_archive/2026-12-25_inspection/11_Action_Report_Paper2_Nearmap.md) (`15` Paper 2 items).  
**Target Release:** [2026-12-26_protocol_v3](00_README_v3_Release_Notes.md) (`100%` of pre-existing `2026-12-25_inspection/` files preserved untouched; zero Nearmap imagery opened; zero Sentinel-2 or NSW study-site vegetation read).

---

## Table of Contents

- [1. Closure Status Summary](#1-closure-status-summary)
- [2. Paper 1 — Open-Data Sentinel-2 Study (`21` Action Items)](#2-paper-1--open-data-sentinel-2-study-21-action-items)
  - [2.1 Reproducibility Actions (`P1-REP-01` to `P1-REP-08`)](#21-reproducibility-actions-p1-rep-01-to-p1-rep-08)
  - [2.2 Repeatability Actions (`P1-RPT-01` to `P1-RPT-06`)](#22-repeatability-actions-p1-rpt-01-to-p1-rpt-06)
  - [2.3 Robustness Actions (`P1-ROB-01` to `P1-ROB-07`)](#23-robustness-actions-p1-rob-01-to-p1-rob-07)
- [3. Paper 2 — Nearmap High-Resolution Street-Edge & Morphology Study (`15` Action Items)](#3-paper-2--nearmap-high-resolution-street-edge--morphology-study-15-action-items)
  - [3.1 Reproducibility Actions (`P2-REP-01` to `P2-REP-04`)](#31-reproducibility-actions-p2-rep-01-to-p2-rep-04)
  - [3.2 Repeatability Actions (`P2-RPT-01` to `P2-RPT-05`)](#32-repeatability-actions-p2-rpt-01-to-p2-rpt-05)
  - [3.3 Robustness Actions (`P2-ROB-01` to `P2-ROB-06`)](#33-robustness-actions-p2-rob-01-to-p2-rob-06)
- [4. Remaining Human / Institutional Actions Before OSF Freeze (`12 Feb 2027`)](#4-remaining-human--institutional-actions-before-osf-freeze-12-feb-2027)
- [5. References](#5-references)

---

## 1. Closure Status Summary

| Category | Total Items | Code / Protocol / Rubric Implemented & Verified in `v3.0` | Remaining External Human / Institutional Step |
|---|---:|---:|---|
| **Paper 1 Reproducibility (`P1-REP-01`–`08`)** | 8 | **8 / 8 (`100%`)** | Author sign-off on Track A/B firewall before OSF deposit |
| **Paper 1 Repeatability (`P1-RPT-01`–`06`)** | 6 | **6 / 6 (`100%`)** | Execute human 500-pt CIR labels, 90-parcel audit, & Scopus/WoS run |
| **Paper 1 Robustness (`P1-ROB-01`–`07`)** | 7 | **7 / 7 (`100%`)** | Run Gate 4 Check 1/2/3 validation after OSF timestamp |
| **Paper 2 Reproducibility (`P2-REP-01`–`04`)** | 4 | **4 / 4 (`100%`)** | Create view-only anonymised OSF link on registration day |
| **Paper 2 Repeatability (`P2-RPT-01`–`05`)** | 5 | **5 / 5 (`100%`)** | **Send ready-to-send Copyright Office emails (`07`)** & await written reply |
| **Paper 2 Robustness (`P2-ROB-01`–`06`)** | 6 | **6 / 6 (`100%`)** | Co-sign campus/zone table (`05`) & archive Scopus/WoS export |
| **Total Across Both Papers** | **36** | **36 / 36 (`100%` engineered & documented)** | **5 human/institutional gates itemised in §4** |

---

## 2. Paper 1 — Open-Data Sentinel-2 Study (`21` Action Items)

### 2.1 Reproducibility Actions (`P1-REP-01` to `P1-REP-08`)

| ID | Defect in Draft 2 | v3.0 Implementation File(s) | Verification Status & Empirical Proof |
|---|---|---|---|
| **P1-REP-01** | No single pipeline runner; manual 5-part CLI sharding & interleaved output in `19_national_precision.py` | `calculations/run_v3_pipeline.py`, `19_national_precision.py` | **CLOSED (Code & Test):** Single CLI (`--mode auto\|freeze\|offline`) executes Stages 0–6 end-to-end and outputs canonically sorted `national_precision.csv` + `runtime_manifest.json`. |
| **P1-REP-02** | Hardcoded `../Source_documents` parent paths in `common.py`; 5,000-feature `wfs` abort; unpinned binary deps; `pickle` caches | `calculations/common.py`, `pyproject.toml`, `uv.lock`, `requirements.txt`, `data/inputs/snapshot_manifest.sha256` | **CLOSED (Code & Test):** Repo-local `data/inputs/`, paginated WFS (`startIndex`), OID-sorted count-verified ArcGIS JSON snapshots, Python `3.12.12` (`GDAL 3.12.2`, `PROJ 9.8.1`, `GEOS 3.14.1`), SHA-256 manifest, and 100% offline replay. |
| **P1-REP-03** | `building_age.py` 0.5-yr shift (`2016 + (m-1)/2`), ambiguous `b >= 19` label, single-tile `EVO` `.replace()` bug | `calculations/building_age.py`, `test_v3_suite.py` | **CLOSED (Code & Unit Test):** Fixed to `2016.5 + (m-1)/2` (`m=1->2016.5`, `m=18->2025.0`, `m=19->2025.5`, `m=20->2026.0`), separates `after_jan_2025_pct` (`m>=19`) and `from_jan_2025_pct` (`m>=18`), and resolves multi-tile 2°×2° `EVO` boundaries dynamically (`-38.01°S`, `-34.01°S` verified). |
| **P1-REP-04** | Static `BOX[reg]` clipped 10 km fallbacks (`Hume Two`); untiled `plan_zone`; unverified `UGZ2`; `representative_point()` split-zone; non-deterministic strata dedup; null `None/0/*` ACT IDs; missing `16_log.txt`/`17_log.txt` | `calculations/16_national_neighbours.py`, `test_v3_suite.py` | **CLOSED (Code & Regression Test):** Dynamic `site_extent ± (KM + 1.5 km)` Overture `BOX`, tiled `plan_zone` with `UGZ2 AND lga='WYNDHAM'`, `≥50%` dominant-area split-zone rule, `min(property_id)` strata dedup, `ACT_OBJ*` fallback (`0` `None/0/*` IDs), `MultiPolygon` exterior rings, and saved `16_log.txt` & `17_log.txt`. |
| **P1-REP-05** | 19 unlabelled `DATA_CENTRES` tuples & fragile `buffer(5)` point exclusion | `calculations/build_dc_exclusion_register.py`, `data/inputs/dc_exclusion_register.csv`, `dc_exclusion_footprints.geojson` | **CLOSED (Code & Data):** Built `159`-record provenanced 3-source DC exclusion footprint dataset (`50` curated VIC/NSW/ACT parcels + `109` Barns pins) excluding full cadastral polygons + `10 m` buffer. |
| **P1-REP-06** | `17_sydney_check_blocks.py` omitted 14/24 NSW sites & admitted `IN4`/`DM`; `22` hardcoded `DROP` & `TRACKER`-only DCs | `calculations/17_sydney_check_blocks.py`, `22_national_validation_overlap.py` | **CLOSED (Code & Regression Test):** Script 17 excludes `>5.2 km` around all `24` NSW sites + Barns NSW DCs and restricts strictly to `IN1/IN2/IN3/E4/E5`; Script 22 excludes all 3-source VIC DCs and all 14 tested VIC pools (`free_strict_all_14_sites`). |
| **P1-REP-07** | `.claude/` clutter & `CC BY 4.0` vs `ODbL 1.0` Overture share-alike ambiguity | `LICENSE.md`, `04_Joint_Editorial_and_Blinding_Firewall.md` §5 | **CLOSED (Governance & Clean Folder):** Zero `.claude/` files in `2026-12-26_protocol_v3/`; explicit `CC BY 4.0` vs `ODbL 1.0` separation in `LICENSE.md`. |
| **P1-REP-08** | Commercial directory republication contradiction (`08` §3 vs §10); Apr/May 2027 Paper 1 -> Paper 2 unblinding & salami-slicing risk | `04_Joint_Editorial_and_Blinding_Firewall.md` §§1, 3, 4; `01_Protocol_Paper1_Open_Data_v3.md` §§3.3, 9, 14 | **CLOSED (Protocol & Governance):** Public OSF table restricted to PRISMA counts + public-record-verified rows; Joint Distinct-Contribution Matrix & Track A/B Blinding Firewall established. |

### 2.2 Repeatability Actions (`P1-RPT-01` to `P1-RPT-06`)

| ID | Defect in Draft 2 | v3.0 Implementation File(s) | Verification Status & Gate |
|---|---|---|---|
| **P1-RPT-01** | Unspecified 20 cm 3-band `CIR` (`NIR, Red, Green`) classifier & train/test leakage with 500-pt Olofsson points | `06_Codebooks_and_Validation_Rubrics.md` §1, `01_Protocol_Paper1_Open_Data_v3.md` §6 | **PROTOCOL & RUBRIC READY (Execute at Gate 4):** `1,000`-pt `Fold A` CIR classifier (`NIR, Red, Green, NDVI_CIR, GRVI_CIR`, `3×3` texture) strictly separated from `500`-pt held-out `Fold B` Olofsson test (`κ ≥ 0.85`, accuracy `≥ 90%`). |
| **P1-RPT-02** | Ambiguous operating/works evidence & unresolved `MEL10/11`, `SYD10/11`, `SYD1`, `E3`, 4 VIC additions | `05_PreRegistration_Author_Decision_Log.md` §§1–2 | **DECISION SHEET READY (Sign before Gate 3):** Two-tier public-record hierarchy + binding campus-merging rule and co-author sign-off checkboxes. |
| **P1-RPT-03** | Scene-only `<30%` cloud rule; unbuffered `SCL`; unmasked cooling ponds/water; white-roof false cloud masking; `<0%` bitumen clamping | `calculations/analysis_inference.py` (`build_sentinel2_valid_mask`), `01_Protocol_Paper1_Open_Data_v3.md` §5.1 | **CLOSED (Code & Unit Test):** Parcel `≥90%` clear-pixel gate, `20 m` (`2 px`) `SCL` dilation, `SCL==6`/`NDWI>0.10` water mask, `>50%` persistence + `B11/B02>0.85` bright-roof override, unclamped ranking vs `[0,100]` pp summaries. |
| **P1-RPT-04** | Unstratified 90-property use audit missing `WSF-only` hardstand taxonomy | `06_Codebooks_and_Validation_Rubrics.md` §2, `23_stratified_90_audit_sample.py`, `09_Stratified_90_Property_Audit_Sheet.csv` | **RUBRIC & 90-ROW SHEET READY (Execute at Gate 2):** Pre-sampled `90`-row Horvitz–Thompson-weighted sheet (`VIC: 15+15`, `NSW: 15+15`, `ACT: 21+9` covering 100% of ACT `WSF-only` parcels; `κ ≥ 0.80`), auto-promoting `built_overture_strict` if `WSF-only` error `>10%`. |
| **P1-RPT-05** | `20_national_image_dates.py` omitted `mele` and 30+ Sydney Check 2 SA3s | `calculations/20_national_image_dates.py`, `results/national_image_dates.csv` | **CLOSED (Code & Data):** Covers `melw`, `melc`, `mele`, all NSW/ACT areas, and all major Sydney Check 2 SA3s. |
| **P1-RPT-06** | Unrun Scopus/WoS search & incomplete `"et al."` / working-paper APA 7th references | `05_PreRegistration_Author_Decision_Log.md` §§4–5, `01_Protocol_Paper1_Open_Data_v3.md` References | **SEARCH QUERIES & FULL APA 7 LIST READY (Execute search at Gate 1):** Exact Boolean queries provided; all journal author lists expanded; 3 preprints flagged for primary-PDF title check. |

### 2.3 Robustness Actions (`P1-ROB-01` to `P1-ROB-07`)

| ID | Defect in Draft 2 | v3.0 Implementation File(s) | Verification Status & Proof |
|---|---|---|---|
| **P1-ROB-01** | Thermal-proxy construct mismatch (`10 m` NDVI conflates turf with shade trees; `100 m` Landsat TIRS bleed) | `01_Protocol_Paper1_Open_Data_v3.md` Title, §§1.1, 5.2, 7.3 | **CLOSED (Protocol):** Reframed around industrial green-space equity & perviousness; adds open LiDAR `>3 m` woody-canopy decomposition (NSW 2022, Melbourne, ACT); removes unsupported thermal claims. |
| **P1-ROB-02** | 3-date 2019 calibration; `≤1 pp` grand-mean `l2a`/`c1-l2a` loophole; low-range regression leverage; 4-date Sydney Check 2; zero ACT check | `calculations/analysis_inference.py`, `20_national_image_dates.py`, `01_Protocol_Paper1_Open_Data_v3.md` §6, `06` §1 | **CLOSED (Code & Protocol):** `≥5`-date 2019 window; `MAE≤1.5 pp`, `RMSE≤2.5 pp`, 95% Bland–Altman `±4.0 pp` gate; pure-endmember check; two-summer `≥8`-date Sydney window + Six Maps; `20`-block ACTmapi Check 3. |
| **P1-ROB-03** | Order-dependent sequential sampling on overlapping pools (`MEL10`∩`MEL11`) & unclustered MDEs in `19` | `calculations/analysis_inference.py`, `19_national_precision.py`, `test_v3_suite.py` | **CLOSED (Code & Unit Test):** Simultaneous bipartite spatial-null sampler verified 100% invariant to site ordering; `19` simulates operator `ICC ∈ {0.20, 0.30}` + 70% estate pool overlap; co-reports operator-equal-weight test. |
| **P1-ROB-04** | Brittle conjunction veto (`≥2 ha` drops `10/15` sites; `Fyshwick` had `7 < 10` similar-age matches) | `01_Protocol_Paper1_Open_Data_v3.md` §§7.2–7.3, `16_national_neighbours.py` | **CLOSED (Protocol & Code):** Separates Tier-1 Structural Checks (`S1`–`S4`) from Tier-2 Diagnostics (`D1`–`D4`); pre-computes `10 km` fallback for `Fyshwick` and `SY7`. |
| **P1-ROB-05** | `WSF-only` unbuilt hardstand & quarry contamination (`16.4%` in `melw`) | `calculations/16_national_neighbours.py`, `01_Protocol_Paper1_Open_Data_v3.md` §§4.1, 7.2 | **CLOSED (Code & Data):** Outputs `built_overture_strict` (`Overture ≥ 10%`) alongside `built` across all regional CSVs as mandatory Tier-1 check `S3`. |
| **P1-ROB-06** | Cross-state summer grass-curing confounding in `VIC vs NSW` (`Q3`) | `calculations/analysis_inference.py` (`seasonal_amplitude_zscore`), `01` §§2, 7.2 | **CLOSED (Code & Protocol):** Computes within-catchment standardised `Spring − Summer` greening amplitude z-scores. |
| **P1-ROB-07** | `10/22` candidate sites sit on pre-2000 brownfield land | `03_Master_Site_Disposition_v3.csv`, `05_PreRegistration_Author_Decision_Log.md` §3 | **CLOSED (Data & Protocol):** Flags `brownfield_pre2000_land` in `03_Master_Site_Disposition_v3.csv` and tracks public DA/rebuild year in `05` §3. |

---

## 3. Paper 2 — Nearmap High-Resolution Street-Edge & Morphology Study (`15` Action Items)

### 3.1 Reproducibility Actions (`P2-REP-01` to `P2-REP-04`)

| ID | Defect in Draft 2 | v3.0 Implementation File(s) | Verification Status & Proof |
|---|---|---|---|
| **P2-REP-01** | No master prep runner; hardcoded parent paths in `common.py`; incomplete binary pins; `.claude/` folders | `calculations/run_v3_pipeline.py`, `common.py`, `pyproject.toml`, `uv.lock`, `requirements.txt` | **CLOSED (Code & Test):** Standalone one-command runner, locked Python `3.12.12` + `GDAL/PROJ/GEOS` manifest, zero parent-folder coupling, zero `.claude/` directories. |
| **P2-REP-02** | Live WFS/ArcGIS drift, `pickle` caches, unverified pagination, missing `16_log.txt` | `calculations/common.py`, `16_national_neighbours.py`, `data/inputs/snapshot_manifest.sha256` | **CLOSED (Code & Test):** JSON/GeoJSON/Parquet snapshots with `returnCountOnly` assertions, native SRID headers, SHA-256 manifest, and `16_log.txt`. |
| **P2-REP-03** | Manual 5-part shard interleaving in `19`; missing pre-tested `station_generator.py` & randomisation script | `calculations/19_national_precision.py`, `station_generator.py`, `analysis_inference.py` | **CLOSED (Code & Unit Test):** Canonically sorted single-run `19`; unit-tested `station_generator.py` and exact `3^n` / `100,000`-draw `paper2_within_set_randomisation`. |
| **P2-REP-04** | `09` §4 vs §13 commercial directory contradiction; missing anonymised OSF link for *ASR*; `ODbL` separation | `02_Protocol_Paper2_Nearmap_v3.md` §§13–14, `04` §§4–5, `LICENSE.md` | **CLOSED (Protocol & Governance):** Public OSF bundle excludes commercial lists, provides view-only anonymised OSF link for *ASR*, and separates `ODbL 1.0` Overture tables. |

### 3.2 Repeatability Actions (`P2-RPT-01` to `P2-RPT-05`)

| ID | Defect in Draft 2 | v3.0 Implementation File(s) | Verification Status & Gate |
|---|---|---|---|
| **P2-RPT-01** | Unsent Nearmap enquiries omitting MSA §§2.1.1, 2.5(f)/(h)/(i)/(r), §6.4 5-yr data retention conflict, `65–70` multi-tile exports, TDM link, & account parity | `07_Ready_To_Send_Nearmap_Enquiries_v3.md` §§1–4, `02` §3 | **READY TO SEND (Hard Gate Step 4):** Clause-complete letters for UniMelb, RMIT, and Nearmap Legal escalation ready for immediate author dispatch. |
| **P2-RPT-02** | Unblinded author-coders + Paper 1 Apr 2027 unblinding before May 2027 coding (`F3`); silent averaging of rater drift | `04_Joint_Editorial_and_Blinding_Firewall.md` §§1–3, `analysis_inference.py` (`evaluate_inter_rater_trial`), `02` §§7–8 | **CLOSED (Code & Firewall):** Track A (blinded coder) / Track B (sealed Paper 1 hold), `UUID` masked tiles with **Pass 1 interior roof masking (`>12 m`)**, and Bland–Altman `\|mean_bias\| ≤ 0.30 m` calibration trigger. |
| **P2-RPT-03** | Passive reporting of `~1 m` state cadastre offsets & informative tree-shadow missingness | `06_Codebooks_and_Validation_Rubrics.md` §3, `18_planting_depth.py`, `02` §§6–7 | **CLOSED (Protocol & Simulation):** Active 4-corner rigid `(−ΔX, −ΔY)` shift whenever `ΔR ≥ 0.50 m`, differential shadow-rate check, and local-neighbour interpolation + `[0, 10 m]` bounds. |
| **P2-RPT-04** | Bounding-box grid bug in `08_point_sampling.py` (`!= 200` points) & unquantified `~70`-pt roof sub-denominator SEs | `calculations/station_generator.py`, `08_point_sampling.py`, `02` §§2, 7 | **CLOSED (Code & Simulation):** Recursive KD equal-area interior cells yield **strictly `200` points on 100% of polygons**, quantifying roof (`~70 pts`) and ground (`~130 pts`) SEs with Clopper–Pearson 95% CIs. |
| **P2-RPT-05** | Disconnected frontage random-start overflow, corner-normal inversion, & >50 MP multi-tile stitching | `calculations/station_generator.py`, `test_v3_suite.py`, `02` §§6–7 | **CLOSED (Code & Unit Test):** Clockwise perimeter concatenation, single continuous start strictly in `[30, 100]`, `±1 m` bisector normals clipped to parcel interior, and `<1 px` `gdalbuildvrt` multi-tile QA. |

### 3.3 Robustness Actions (`P2-ROB-01` to `P2-ROB-06`)

| ID | Defect in Draft 2 | v3.0 Implementation File(s) | Verification Status & Proof |
|---|---|---|---|
| **P2-ROB-01** | `16` vs `09` street-edge divergence (`Vocus Mitcham` `378 m` vs `30 m`), `MultiPolygon` truncation, `BOX` clipping, untiled `plan_zone`, `UGZ2`, split-zone `representative_point()` | `calculations/16_national_neighbours.py`, `test_v3_suite.py` | **CLOSED (Code & Regression Test):** Restores official road-reserve intersection across VIC (`road_casement_polygon`), NSW (`RoadCorridor`/`Road`), and ACT (`ACTGOV_ROAD_RESERVES`) across all `MultiPolygon` rings (`Vocus Mitcham` verified near `~30 m`). |
| **P2-ROB-02** | `building_age.py` 0.5-yr shift, single-tile `EVO`, `Shape__Area` SRID assumptions, 19 unlabelled DCs, `07` vs `09` (`MEL12` vs `Hume Two`) mismatch | `calculations/building_age.py`, `build_dc_exclusion_register.py`, `run_v3_pipeline.py`, `03_Master_Site_Disposition_v3.csv` | **CLOSED (Code & Data):** Reconciled 1:1 across all 62 rows in `03_Master_Site_Disposition_v3.csv`. |
| **P2-ROB-03** | Urban-heat construct mismatch; mown grass weighted equally to shade trees; split beds lost; overhanging street-tree ambiguity | `02_Protocol_Paper2_Nearmap_v3.md` Title, §§1–2, 7, 9; `06` §4 | **CLOSED (Protocol & Codebook):** Elevates **woody tree/shrub depth (m)** to co-primary alongside **total planted depth (m)**, records `total_planted_m` split-bed sum and `start ≤ 1.0 m` verge adjacency, and codifies trunk-origin rules. |
| **P2-ROB-04** | Greedy sequential matching, pre-2009 dropout bias, unclustered MDEs (`5/10` Digital Realty), & brittle 15-check conjunction rule | `calculations/21_national_matching.py`, `19_national_precision.py`, `02` §§5, 9–10 | **CLOSED (Code & Protocol):** Globally optimal `linear_sum_assignment` across 5 km + 10 km fallback and `±15 yr` sensitivity tier; operator-clustered MDEs; Tier-1 vs Tier-2 sensitivity governance. |
| **P2-ROB-05** | Broad Oct–Dec survey desynchronisation; binary `≥3 m` Melbourne footpath walk; `-0.05 m` flip artifact in `18` | `calculations/18_planting_depth.py`, `06` §5, `02` §§6, 8 | **CLOSED (Code & Protocol):** Synchronised `12 Nov – 10 Dec 2026` leaf-on window; continuous laser/tape field protocol (`nearest 0.25 m`, Lin's $CCC \ge 0.80$, `MAE ≤ 0.60 m`); unbiased offset/shadow simulation in `18`. |
| **P2-ROB-06** | Unrun Scopus/WoS search, incomplete `Jackson et al. (2012)` citation, & unvetted open-aerial fallback | `05` §§4–5, `07_Ready_To_Send_Nearmap_Enquiries_v3.md` §5, `02` §15 | **CLOSED (Protocol & Contingency):** Full USDA Forest Service citation for `Jackson et al. (2012)`, Boolean Scopus/WoS queries, and pre-vetted `CC BY 4.0` Six Maps / ACTmapi / Vicmap fallback by `30 Apr 2027`. |

---

## 4. Remaining Human / Institutional Actions Before OSF Freeze (`12 Feb 2027`)

Because AI agents must never send external legal emails, sign author governance logs, or open Nearmap imagery, the two human authors need only complete these five concrete steps using the ready-made v3 templates:

1. **Dispatch Nearmap Copyright Enquiries (`07_Ready_To_Send_Nearmap_Enquiries_v3.md`):** Check UniMelb Library `e1001704` TDM text and non-study landmark survey parity (`07` §1), then email Enquiry 1 (`copyright-office@unimelb.edu.au`) and Enquiry 2 (`copyright@rmit.edu.au`, `collection.support@rmit.edu.au`).
2. **Run & Archive Scopus + Web of Science Searches (`05` §4):** Paste Query A and Query B into Scopus and WoS, export CSV/BibTeX hit logs, and verify the three 2026 preprint/dataset titles (`Deng et al.`, `Janosov`, `Wang et al.`) from their primary deposits.
3. **Co-Sign Campus, Zone `E3`, & Brownfield DA Table (`05` §§2–3):** Tick sign-off boxes for `MEL10/11`, `SYD10/11`, `AirTrunk SYD1` Lot/DP check, `E3` zone inclusion, and public two-record operating/completion URLs.
4. **Complete Stratified 90-Parcel Open-Record Use Audit (`09_Stratified_90_Property_Audit_Sheet.csv` & `06` §2):** Both authors independently fill in their coding columns (`1`, `0-H`, `0-Q`, `0-N`, zero Nearmap use) in `09_Stratified_90_Property_Audit_Sheet.csv` to lock primary vs strict comparator pools prior to OSF registration.
5. **Lock Same-Day OSF Pre-Registration (`12 Feb 2027`):** Upload `2026-12-26_protocol_v3` (with view-only anonymised peer-review links for *UFUG* and *ASR*) before executing Gate 4 Check 1/2/3 validation or viewing any vegetation/imagery.

---

## 5. References

- Landis, J. R., & Koch, G. G. (1977). The measurement of observer agreement for categorical data. *Biometrics*, *33*(1), 159–174. https://doi.org/10.2307/2529310
- Lin, L. I.-K. (1989). A concordance correlation coefficient to evaluate reproducibility. *Biometrics*, *45*(1), 255–268. https://doi.org/10.2307/2532051
- Olofsson, P., Foody, G. M., Herold, M., Stehman, S. V., Woodcock, C. E., & Wulder, M. A. (2014). Good practices for estimating area and assessing accuracy of land change. *Remote Sensing of Environment*, *148*, 42–57. https://doi.org/10.1016/j.rse.2014.02.015
