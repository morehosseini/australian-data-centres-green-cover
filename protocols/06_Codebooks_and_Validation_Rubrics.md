# Operationalised Validation Rubrics, Codebooks, Alignment Sheets, and Field Protocols (`v3.0`)

**Addresses Action Items:** `P1-RPT-01`, `P1-RPT-04`, `P1-ROB-02`, `P2-RPT-03`, `P2-ROB-03`, and `P2-ROB-05`.  
**Purpose:** Provides reproducible, zero-ambiguity measurement rules and data-entry schemas for every human-coded validation and measurement step across Paper 1 and Paper 2.

---

## Table of Contents

- [1. Paper 1 Check 1 — 20 cm False-Colour Infrared (`CIR`) Classifier & Zero-Leakage 500-Point Olofsson Protocol (`P1-RPT-01`, `P1-ROB-02`)](#1-paper-1-check-1--20-cm-false-colour-infrared-cir-classifier--zero-leakage-500-point-olofsson-protocol-p1-rpt-01-p1-rob-02)
- [2. Paper 1 — 90-Property Stratified Industrial-Use & Hardstand Audit Rubric (`P1-RPT-04`, `P1-ROB-05`)](#2-paper-1--90-property-stratified-industrial-use--hardstand-audit-rubric-p1-rpt-04-p1-rob-05)
- [3. Paper 2 — Rigid Cadastral Alignment (`ΔX, ΔY`) & Shadow/Lean Diagnostics Protocol (`P2-RPT-03`)](#3-paper-2--rigid-cadastral-alignment-δx-δy--shadowlean-diagnostics-protocol-p2-rpt-03)
- [4. Paper 2 — Co-Primary Woody-vs-Total Street-Edge Planting & Roof/Ground Codebook (`P2-ROB-03`)](#4-paper-2--co-primary-woody-vs-total-street-edge-planting--roofground-codebook-p2-rob-03)
- [5. Paper 2 — Continuous Laser/Tape Street-Edge Field Verification Protocol (`P2-ROB-05`)](#5-paper-2--continuous-lasertape-street-edge-field-verification-protocol-p2-rob-05)
- [6. References](#6-references)

---

## 1. Paper 1 Check 1 — 20 cm False-Colour Infrared (`CIR`) Classifier & Zero-Leakage 500-Point Olofsson Protocol (`P1-RPT-01`, `P1-ROB-02`)

### 1.1 Sensor Band Architecture (City of Melbourne 2–3 February 2019 Aerial Layer, `CC BY`)
The City of Melbourne 2019 20 cm orthophoto is a **3-band false-colour infrared (`CIR`) composite** where:
- `Band 1` = Near-Infrared (`NIR`), `Band 2` = `Red`, `Band 3` = `Green` (**no Blue band exists**).

### 1.2 Strict Train / Test Separation (Zero Data Leakage)
1. **Validation Parcel Frame:** All `N_val` leak-free City of Melbourne `≥1 ha` `IN1–3`/`C2Z` parcels identified by `22_national_validation_overlap.py` (`free_strict_all_14_sites == True`), split via seeded stratified randomisation (`seed = 20190203`, stratified by zone `IN` vs `C2Z`) into:
   - **Calibration Half (`Fold A`):** Used *only* to fit classifier thresholds and Sentinel-2 Gutman–Ignatov endmembers;
   - **Held-Out Test Half (`Fold B`):** Used *once* to evaluate out-of-sample MAE, RMSE, and Bland–Altman limits.
2. **Classifier Calibration Sample (`1,000` points — `Fold A` only):**
   - Draw `1,000` preliminary pixels (`500` in high-`NDVI_CIR` candidate strata, `500` in low/medium strata) strictly inside **`Fold A`**, label consensually, and fit an L2-regularised logistic / random-forest pixel classifier on five deterministic 20 cm features:
     $$\text{NIR},\quad \text{Red},\quad \text{Green},\quad \text{NDVI}_{\text{CIR}}=\frac{\text{NIR}-\text{Red}}{\text{NIR}+\text{Red}},\quad \text{GRVI}_{\text{CIR}}=\frac{\text{Green}-\text{Red}}{\text{Green}+\text{Red}}$$
     plus `3×3` local `NIR` standard deviation (separating textured tree crowns from smooth green-painted steel roofs!).
3. **Held-Out 500-Point Olofsson Accuracy Sample (`Fold B` only — Zero Overlap with `Fold A`):**
   - Draw **500 stratified random evaluation points** (`200` mapped-vegetated stratum, `300` mapped-non-vegetated stratum, per Olofsson et al., 2014) strictly inside **`Fold B`** (`0%` spatial or point overlap with `Fold A`).
   - Both authors independently classify all 500 points **before** any Sentinel-2 values are computed using the visual rubric below:

| Edge Case on 20 cm CIR Image | Binding Coding Rule |
|---|---|
| Live red/magenta tree crown, shrub, or irrigated turf (`NIR ≫ Red`) | **`1` (`Vegetated`)** — tag subtype `woody_canopy` (textured crown casting shadow) vs `low_turf` (smooth surface) |
| Cured/dormant yellow-grey dry summer grass (`NIR ≈ Red`, non-photosynthetic) | **`0` (`Not green-vegetated`)** — matches Sentinel-2 photosynthetic greenness target; flag `dry_grass` for audit |
| Green-painted industrial roof or synthetic astroturf (`Green > Red` but low `NIR`, smooth roof plane) | **`0` (`Not green-vegetated`)** — flag `green_roof_paint_or_synthetic` |
| Deep building shadow falling across tree crown vs bitumen | Inspect local CIR stretch (`CLAHE`): code **`1`** only if magenta/red foliar texture is visible inside shadow; if indistinguishable black shadow, code **`9` (`Occluded shadow`, `<3%` target; report sensitivity bounds)** |
| Street-tree crown overhanging across property boundary | Code **`1`** if the sampled `20 cm` pixel centre lies strictly inside the cadastral polygon (`seen from above` definition matching Sentinel-2 nadir view) |

- **Mandatory Inter-Rater & Accuracy Gate (`Gate 4A`):**
  - Inter-rater **Cohen's $\kappa \ge 0.85$** on the 500 held-out points (any discordant point resolved by pre-registered consensus rule *before* viewing Sentinel-2);
  - Area-weighted **Olofsson overall accuracy $\ge 90\%$** (reporting area-adjusted user's accuracy, producer's accuracy, and 95% confidence intervals).
- **Pure-Endmember vs Bounded-Regression Sensitivity (`P1-ROB-02`):**
  - Because industrial parcels cluster at `0–25%` vegetation cover (giving high leverage to the extrapolated `100%` `NDVI_∞` endpoint), compute `NDVI_0` (bare concrete/bitumen) and `NDVI_∞` (closed green canopy/turf) **both** via `Fold A` parcel regression **and** via pure `10 m × 10 m` interior CIR endmember patches (`100%` vegetated vs `0%` impervious within `Fold A` / adjoining City of Melbourne park & roof targets), verifying test-half **`MAE ≤ 3.0 pp` and `RMSE ≤ 5.0 pp`**, plus `2019–20` `l2a` vs `c1-l2a` per-property **`MAE ≤ 1.5 pp`, `RMSE ≤ 2.5 pp`, and 95% Bland–Altman limits within `±4.0 pp`**.

---

## 2. Paper 1 — 90-Property Stratified Industrial-Use & Hardstand Audit Rubric (`P1-RPT-04`, `P1-ROB-05`)

Draw **90 comparator properties** (`30` VIC, `30` NSW, `30` ACT) using stratified random sampling: in each jurisdiction, draw **`15` from `Overture ≥ 10%` (`built_overture_strict == True`)** and **`15` from `WSF-only` (`building_cover < 0.10` and `built_up_share ≥ 0.50`, or all available if `<15` exist in ACT)**. Both authors independently code each parcel using open public planning/street-address/open-aerial records (never Nearmap):

| Code | Category | Definition | Pass / Fail for Comparator Eligibility |
|---:|---|---|---|
| **`1`** | **Active Enclosed Industrial / Warehouse / Logistics Facility** | Contains one or more enclosed roofed industrial, manufacturing, freight, utility, or warehouse buildings actively occupying the site | **PASS (Valid comparator)** |
| **`0-H`** | **Unbuilt Hardstand / Open Container or Truck Yard** | Sealed bitumen/concrete/gravel yard used for open storage or parking without a substantial (`≥10%` or `≥1,000 m²`) enclosed industrial building | **FAIL (WSF false-positive)** |
| **`0-Q`** | **Extractive Quarry / Earthworks / Vacant Cleared Lot** | Bare rock/quarry bench (e.g. Greystanes quarry footprint), demolition slab, or active civil construction site | **FAIL (WSF false-positive)** |
| **`0-N`** | **Non-Industrial Institutional / Recreation / Parkland** | Sports field, reserve, cemetery, or non-industrial civic use inside a broad zone | **FAIL (Use mismatch)** |

- **Binding Decision Rule (`P1-RPT-04`):** Require inter-rater $\kappa \ge 0.80$. Compute survey-weighted error rates separately for `Overture ≥ 10%` and `WSF-only`:
  - If `WSF-only` fail rate exceeds **`10%`** in any jurisdiction while `Overture ≥ 10%` fail rate is **`≤ 10%`**, **promote `built_overture_strict` (`Overture ≥ 10%`) to the primary comparator pool** (retaining verified operating study DCs whose newer roofs were missed by Overture, such as `SYD14` and `SY7`, via their two-source operating records) and report `Overture OR WSF` as a secondary sensitivity run!

---

## 3. Paper 2 — Rigid Cadastral Alignment (`ΔX, ΔY`) & Shadow/Lean Diagnostics Protocol (`P2-RPT-03`)

Before generating or reading stations on any exported tile (`Step 5`):

1. **4-Corner Rigid Offset Measurement (`alignment_offsets.csv`):**
   - On each georeferenced tile (`EPSG:7855` or `EPSG:7856`), measure perpendicular/vector offsets $(\Delta X_k, \Delta Y_k)$ at **at least 4 well-defined ground boundary control features** (kerb-line intersections, front boundary masonry walls/fences on flat ground—never tall roof eaves, which suffer perspective lean!).
   - Compute median shift $(\widetilde{\Delta X}, \widetilde{\Delta Y})$ and Euclidean magnitude $\Delta R = \sqrt{\widetilde{\Delta X}^2 + \widetilde{\Delta Y}^2}$.
2. **Active Shift Rule (`≥ 0.50 m` threshold):**
   - If $\Delta R \ge 0.50\text{ m}$ (or $> 3\times$ pixel GSD), apply the rigid translation $(-\widetilde{\Delta X}, -\widetilde{\Delta Y})$ to align the cadastral polygon to the true ground fence/kerb line **prior to generating Pass 1 masked tiles**, and archive **both** the shifted (primary) and raw unshifted (`±1 m` boundary-shift sensitivity) polygons!
3. **Building Lean & Shadow Diagnostics:**
   - Record capture date, local solar/flight time (where exposed in MapBrowser metadata), shadow azimuth, and whether building wall lean encroaches onto any `0–10 m` street-edge transect (`lean_flag`).
   - Test differential `unknown` station rates between data centres and matched warehouses (`Mann–Whitney / permutation check`) and report worst-case bounds (`unknown = 0 m`, `unknown = 10 m`, and local-neighbour interpolation as simulated in `18_planting_depth.py`).

---

## 4. Paper 2 — Co-Primary Woody-vs-Total Street-Edge Planting & Roof/Ground Codebook (`P2-ROB-03`)

To prevent mown ornamental turfgrass from being conflated with three-dimensional shade/screening trees and shrubs (`M3`), Paper 2 v3 records **two co-primary depth metrics** and **total planted metres** at every `0–10 m` street-edge station (`Part 1`, coded during **Pass 1 with interior roofs masked**):

### 4.1 Part 1 — Street-Edge Transect Fields (Every Station `1..N`, `0.0–10.0 m` Inward Clip)

| Field | Allowed Values / Precision | Exact Operational Definition |
|---|---|---|
| `max_inward_m` | Auto-populated (`≤ 10.0 m`) | Clipped parcel-interior length of the `10 m` inward normal from `station_generator.py` |
| `widest_strip_start_m` | `0.0` to `10.0` (nearest `0.5 m`), or `NA` | Distance from street property boundary where the **widest unbroken planted strip** begins (`≤ 1.0 m` defines front-verge-adjacent setback planting) |
| `widest_strip_end_m` | `0.5` to `max_inward_m` (nearest `0.5 m`), or `NA` | Distance where that widest unbroken planted strip ends (`depth_widest_m = end − start`, `0.0` if unplanted) |
| `total_planted_m` | `0.0` to `max_inward_m` (nearest `0.5 m`) | **Sum of all planted segments** along the `0–10 m` transect (captures split planting beds separated by a footpath or security swale!) |
| `woody_canopy_m` | `0.0` to `max_inward_m` (nearest `0.5 m`) | **Co-Primary Outcome 2:** Metres along the `0–10 m` transect covered by **woody tree crowns or shrubs (`≥ 0.5 m` crown diameter / structured shrub mass)**, excluding mown lawn/groundcover |
| `canopy_origin` | `internal_rooted` · `boundary_hedgerow` · `street_tree_excluded` · `none` | Count tree/shrub canopy rooted inside the property (or straddling the boundary hedge). **Exclude** canopy whose trunk clearly stands outside in the public nature strip (`street_tree_excluded`, flagged separately) |
| `non_planted_obstacle` | `driveway_gate` · `car_parking` · `building_wall` · `hardstand_paving` · `bare_gravel_soil` · `NA` | Recorded whenever `depth_widest_m < 3.0 m` |
| `visibility_status` | `clear` · `unknown_shadow` · `unknown_lean_or_blur` | Reason if station cannot be read |

### 4.2 Part 2 — Interior 200-Cell Equal-Area Points (Coded During Pass 2 After Pass 1 Lock)

- Generated by `station_generator.sample_equal_cell_points(g, n_points=200)` (`strictly 200` interior points per property; `400` points optional if trial timing is `< 35 min/property`).
- **Domain (`surface_domain`):** `roof` (enclosed building roof plane) vs `open_ground` (all non-roof area inside parcel).
- **Sub-class (`surface_class`):**
  - If `roof`: `mechanical_equipment` (chillers, cooling towers, generators, AHU ducts) · `solar_pv` · `plain_roof` · `green_roof` · `unknown_roof`.
  - If `open_ground`: `woody_trees_shrubs` · `grass_low_planting` · `impervious_paving_hardstand` · `bare_soil_gravel` · `water_basin` · `unknown_ground`.
- **Precision reporting rule (`P2-RPT-04`):** Because `~35%` roof cover yields `~70` roof points per property (`SE ≈ 4.3–5.2 pp` at `25%` prevalence in `08_point_sampling.py`), report exact Clopper–Pearson 95% binomial intervals for every property's roof sub-denominator and treat roof/paving shares strictly as descriptive morphology metrics (no under-powered hypothesis tests).

---

## 5. Paper 2 — Continuous Laser/Tape Street-Edge Field Verification Protocol (`P2-ROB-05`)

Upgrades Draft 2's binary `≥3 m` footpath walk (`Mod1`) so field verification directly validates Paper 2's **continuous depth metric (in metres)**:

1. **Sample:** Stratified random draw of **3 data centres and 3 matched warehouses in Greater Melbourne** (and **2 sets in Greater Sydney** if normal conference/academic travel coincides with Step 7; otherwise explicitly scoped as the *Melbourne Ground-Truth Calibration Sub-Study*).
2. **Safety & Ethics Compliance:** Complete University of Melbourne Fieldwork Risk Assessment prior to travel; remain **100% on public footpaths/road reserves**; carry university ID; **take zero photographs of security gates, guards, cameras, licence plates, or mechanical compounds**.
3. **Continuous Measurement (`20` pre-selected visible stations per property):**
   - Locate each GPS/kerb-referenced station from the public footpath.
   - Measure **continuous planted strip start and end distance (`nearest 0.25 m`)** perpendicular from the front title boundary/fence line using a handheld eye-safe laser rangefinder (or steel tape across open frontage landscaping) and record `woody_present (Y/N)` vs `turf_only (Y/N)`, or `opaque_fence_occluded` where solid masonry/sheet-metal security fencing blocks view past the boundary.
4. **Validation Agreement Gate:**
   - Across non-occluded stations, require **Lin's Concordance Correlation Coefficient ($CCC \ge 0.80$) and field-vs-aerial `MAE ≤ 0.60 m`** (alongside `≥ 80%` binary `≥3 m` agreement), and report the percentage of data-centre vs warehouse frontages occluded from pedestrian view by opaque security walls!

---

## 6. References

- Booth, D. T., Cox, S. E., & Berryman, R. D. (2006). Point sampling digital imagery with 'SamplePoint'. *Environmental Monitoring and Assessment*, *123*(1–3), 97–108. https://doi.org/10.1007/s10661-005-9164-7
- Lin, L. I.-K. (1989). A concordance correlation coefficient to evaluate reproducibility. *Biometrics*, *45*(1), 255–268. https://doi.org/10.2307/2532051
- Olofsson, P., Foody, G. M., Herold, M., Stehman, S. V., Woodcock, C. E., & Wulder, M. A. (2014). Good practices for estimating area and assessing accuracy of land change. *Remote Sensing of Environment*, *148*, 42–57. https://doi.org/10.1016/j.rse.2014.02.015
