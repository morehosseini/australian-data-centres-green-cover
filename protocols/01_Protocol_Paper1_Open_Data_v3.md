# Vegetated Pervious Cover and Tree Canopy on Australian Data Centre Land: A Reproducible Open-Data Comparison with Neighbouring Industrial Properties

**Protocol for Paper 1 (Open-Data Study) · Version 3.0 (Hardened National Pre-Registration Draft), 26 December 2026**  
**Authors:** Dr M. Reza Hosseini (The University of Melbourne) and Dr Say Yen Teoh (RMIT University)  
**Status:** Hardened v3.0 addressing all 21 audit action items (`P1-REP-01`–`08`, `P1-RPT-01`–`06`, `P1-ROB-01`–`07`). Awaiting co-author sign-off in `05_PreRegistration_Author_Decision_Log.md` prior to OSF registration.  
**Pre-Registration Integrity:** Zero vegetation or canopy values have been queried or viewed at any study or comparison property.

---

## Table of Contents

- [At a Glance](#at-a-glance)
- [1. Rationale, Construct Framing, and Literature Gap](#1-rationale-construct-framing-and-literature-gap)
- [2. Research Questions and Scope](#2-research-questions-and-scope)
- [3. Data Centre Eligibility, Evidence Hierarchy, and National Site Frame](#3-data-centre-eligibility-evidence-hierarchy-and-national-site-frame)
- [4. Comparison Properties and Stratified Hardstand Audit](#4-comparison-properties-and-stratified-hardstand-audit)
- [5. Measuring Photosynthetic Green Cover and Woody Canopy](#5-measuring-photosynthetic-green-cover-and-woody-canopy)
- [6. Multi-City Accuracy Gates (Melbourne, Greater Sydney, and Canberra)](#6-multi-city-accuracy-gates-melbourne-greater-sydney-and-canberra)
- [7. Order-Invariant Spatial-Null Inference, Cluster Sensitivity, and Claim Rules](#7-order-invariant-spatial-null-inference-cluster-sensitivity-and-claim-rules)
- [8. Feasibility and Realistic Cluster-Adjusted Statistical Power](#8-feasibility-and-realistic-cluster-adjusted-statistical-power)
- [9. Pre-Registration Sequence and Blinding Gates](#9-pre-registration-sequence-and-blinding-gates)
- [10. Reproducibility, Snapshot Locking, and Licence Separation](#10-reproducibility-snapshot-locking-and-licence-separation)
- [11. Resource and Person-Day Budget](#11-resource-and-person-day-budget)
- [12. Target Venues](#12-target-venues)
- [13. Methodological Limitations](#13-methodological-limitations)
- [14. Ethics, AI Governance, and Companion-Paper Firewall](#14-ethics-ai-governance-and-companion-paper-firewall)
- [15. Summary of v3.0 Hardening Changes](#15-summary-of-v30-hardening-changes)
- [References](#references)

---

## At a Glance

| Study Parameter | Hardened v3.0 Specification |
|---|---|
| **Primary Construct** | Industrial green-space equity and parcel vegetated cover (photosynthetic green fraction from 10 m Sentinel-2 + woody `>3 m` canopy decomposition where open LiDAR exists; **not** unmeasured microclimatic cooling) |
| **Primary Question** | Do operating data centre properties on industrial land in Australia carry a different share of green vegetation from built industrial properties of comparable size within 5 km? |
| **Geographic Scope** | National 3-source census across all Australian states/territories; eligible open-cadastre sites located in **Victoria, New South Wales, and the ACT** |
| **Study Facilities** | `15` likely, `7` possible (`22` candidates; full comparative study at `n ≥ 12`, pooled-only at `8–11`) |
| **Comparator Pool** | All built industrial / commercial-industrial properties (`0.5×–2.0×` parcel area, compactness `≥0.35`, dominant zone `≥50%` area) within `5 km` (`10 km` fallback if `<10`), paired with a strict **`Overture ≥ 10%` building-footprint** sensitivity pool |
| **Compulsory Seasons** | `Summer 2025–26` (primary), `Spring 2025` (unwatered-grass check + `Spring − Summer` amplitude z-score), and `Summer 2024–25` (inter-annual stability) |
| **Validation Gates** | **Check 1 (Melbourne):** 20 cm CIR classifier (`Fold A`) vs held-out 500-point Olofsson test (`Fold B`, `κ ≥ 0.85`, accuracy `≥90%`), `≥5` 2019 S2 scenes, and `2019–20` `l2a` vs `c1-l2a` `MAE ≤ 1.5 pp`, `RMSE ≤ 2.5 pp`, 95% Bland–Altman within `±4.0 pp`. **Check 2 (Sydney):** `60` blocks (`>5.2 km` from all 24 NSW sites), two-summer `≥8`-date window against NSW 2022 Canopy + Six Maps (`r_s ≥ 0.80`). **Check 3 (Canberra):** `20`-block ACTmapi open-aerial check |
| **Primary Inference** | Order-invariant **10,000-draw simultaneous bipartite spatial-null permutation** of mean within-catchment percentile rank + **equal-weight operator-averaged cluster check** |
| **Target Submission** | ***Smart and Sustainable Built Environment* (SASBE, Emerald Publishing; ISSN 2046-6099)** — double-anonymised, ≤250-word structured abstract, Emerald Harvard style at submission *(alternate Q1 venue: *Urban Forestry & Urban Greening*; cross-paper firewall: `04_Joint_Editorial_and_Blinding_Firewall.md`; SASBE methods draft: `11_Paper1_SASBE_Manuscript_Methods_Draft.md`)* |

---

## 1. Rationale, Construct Framing, and Literature Gap

### 1.1 Construct Validity: Urban Greening Equity on Industrial Land (`P1-ROB-01`)
Recent public and scholarly debates examine the local environmental footprint of hyperscale and colocation data centres (Chakraborty, 2026; Molla, 2026; Pinto et al., 2026). However, two construct errors undermine existing satellite assessments:
1. **Unbuilt-baseline confounding:** Comparing industrial data centres against surrounding rural/parkland buffers or city-wide averages conflates the effect of *industrial zoning* with *data-centre land use* (Gibson et al., 2026).
2. **Multispectral thermal-proxy overclaiming:** At `10 m` resolution, optical greenness indices (`NDVI`) measure **nadir photosynthetic vegetation cover** (combining transpiring shade trees, shrubs, and irrigated ornamental lawn), whereas Landsat 8/9 TIRS thermal bands have a **`100 m` native spatial resolution** (`1.0 ha` per native pixel) and static ASTER emissivity climatologies that confound industrial roof finishes with cooling or warming (Jing, 2026), causing severe roof-and-road thermal bleed across typical `1.15–2.50 ha` Australian colocation lots.

Accordingly, this study frames its construct explicitly around **industrial landscape perviousness, green-space equity, and urban-greening governance**—testing whether data centres seal industrial land more heavily or retain more vegetated cover than neighbouring industrial facilities of comparable scale—and pairs `10 m` multispectral green cover with **open government LiDAR / `>3 m` tree-canopy datasets** (NSW 2022 Greater Sydney Urban Tree Canopy, City of Melbourne LiDAR canopy, and ACT open canopy layers) to separate woody tree canopy from seasonal turfgrass where open data permit. **No unmeasured microclimatic cooling or air-temperature mitigation claim is made.**

### 1.2 Empirical Precedents and Pre-Registration Literature Audit (`P1-RPT-06`)

| Precedent Study | Spatial Unit & Sensor | Comparison Baseline | Gap Addressed Here |
|---|---|---|---|
| Chakraborty (2026) [EarthArXiv preprint] | ~8,300 global pins; coarse buffer satellite greenness & LST | Nearby unbuilt/non-urban land (`94.6%` less green) | Controls for industrial zoning by comparing parcel-to-parcel against same-zone built industrial neighbours |
| Molla (2026), Phoenix (*Clim. Phys. Atmos. Sci.*) | 46 facility locations | City-wide municipal baseline | Uses exact cadastral title boundaries and local `5 km` industrial catchments |
| Janosov (2026) [ResearchGate preprint] & Deng et al. (2026) [SSRN] | 42 US campuses (Sentinel-2 NDVI) / 15 km buffers | Pre-construction rural/peri-urban baseline | Separates greenfield vs pre-2000 brownfield industrial redevelopment (`P1-ROB-07`) |
| Jing (2026), Japan (*Environ. Res. Lett.*) & Wang et al. (2026) [Mendeley] | 12 Japanese facilities (matched roofs, LST) / 161 Chinese campuses (1 km MODIS LST) | Matched development / roofs, thermal outcome | Evaluates `10 m` multi-season parcel vegetation fraction + woody canopy share across Australian planning regimes |

**Policy timeliness:** Victoria's *Sustainable Data Centre Action Plan* and *Minister's Statement of Expectations* (State of Victoria, 2026) and New South Wales's *Data Centre Guidelines* (Infrastructure NSW, 2026; 17 performance metrics) contain **zero performance standards for site tree canopy, green cover, or pervious landscaping**. The pre-registration Boolean **Scopus** (`355` hits) and **Web of Science Core Collection** (`249` hits) Query A search was executed and archived on **27 December 2026** (`calculations/24_literature_screening.py` → `385` unique screened, `8` directly relevant peer-reviewed studies including D’Silva, 2026; Jing, 2026; Sailor et al., 2026; Mattioli et al., 2026; Grochulska-Salak et al., 2025; Pinto et al., 2026; Zhang, 2025; Smith et al., 2026; **`0` prior parcel-level Australian industrial comparisons**); both authors will read every cited reference in full prior to manuscript submission.

---

## 2. Research Questions and Scope

1. **Primary Question (Q1 — Industrial Green-Cover Contrast):** Do operating data centre properties on industrial and commercial-industrial land in Australia have a different share of green vegetation (`Summer 2025–26`) from built industrial properties of comparable size within `5 km`?
2. **Development-Era Question (Q2 — Similar Land-Age Diagnostic):** Does the direction of contrast persist when comparisons are restricted to greenfield facilities (`opened within 5 years of first land development`) matched against neighbours whose land was first built on within `±10 years`?
3. **Cross-Jurisdiction Descriptive Question (Q3 — State & Seasonal Amplitude Description):** How do the within-catchment data-centre-minus-neighbour rank gap and the standardised **`Spring 2025 − Summer 2025–26` seasonal greening amplitude** (`P1-ROB-06`) compare descriptively between Victoria and New South Wales (with ACT sites reported individually)?

---

## 3. Data Centre Eligibility, Evidence Hierarchy, and National Site Frame

### 3.1 Unit of Analysis and Deterministic Campus Rule (`P1-RPT-02`)
The baseline unit is **one registered cadastral property** (`v_property_mp` in VIC, `Property` `FeatureServer/12` in NSW, `ACTGOV_BLOCKS` in ACT). Adjacent same-operator parcels are merged into a single campus observation **if and only if** contiguous and governed by a single master planning consent or unified campus perimeter specification (`05_PreRegistration_Author_Decision_Log.md` §2.1), with the alternate parcel-vs-campus representation always run as a pre-registered sensitivity check.

### 3.2 Five Mandatory Inclusion Criteria
A property qualifies if **all five** criteria hold on public primary records (never judged from greenness imagery):
1. **Operating by 1 September 2025:** Established by **one Tier-A dated operator record** (investor filing, RFS announcement, energisation record) **plus one Tier-B independent public record** (Occupation Certificate, building/planning completion record, EPA/utility register, or statutory REIT schedule) (`05` §1.1). *(For the `Summer 2024–25` check, operating cut-off is 1 December 2024.)*
2. **Complete Externally (`1 Sep 2025 – 28 Feb 2026`):** Zero external building shell, substation, carpark, civil earthworks, or landscaping construction during the window (`05` §1.2; internal hall fit-out within a finished shell requires explicit documentary proof and `after_jan_2025_pct ≤ 1.0%`).
3. **Eligible Industrial / Commercial-Industrial Zone (`≥50%` dominant parcel area):**
   - **Industrial Group:** VIC `IN1Z`, `IN2Z`, `IN3Z`, plus `UGZ2` **strictly inside Wyndham LGA** (`Truganina Employment Area PSP`); NSW `E4`, `E5`, `IN1`, `IN2`, `IN3`; ACT `IZ1`, `IZ2`.
   - **Commercial-Industrial Group:** VIC `C2Z`; NSW `E3 Productivity Support` (subject to final sign-off in `05` §2.2, paired with a `"drop C2Z/E3"` sensitivity check).
4. **Parcel Area:** `≥ 1.00 ha` (`10,000 m²` in `EPSG:7855` for VIC/ACT or `EPSG:7856` for NSW).
5. **Whole-Property Data Centre Use:** Single-operator or dedicated data-centre campus occupying the cadastral property (excluding multi-tenant CBD office towers and undivided `>50 ha` airport/parent super-lots).

### 3.3 National Site Frame (`03_Master_Site_Disposition_v3.csv`)
All counts, corrected WSF half-year land dates (`2016.5 + (m-1)/2`), strict-Overture neighbour counts, and reconciled exclusions (`MEL12`, `CDC Hume Two`, `B020/B021`, `STACK Perth`) are generated deterministically by `calculations/run_v3_pipeline.py` into `03_Master_Site_Disposition_v3.csv`:

**Likely Eligible Sites (`15`) — Verified `v3.0` Counts (`5 km` primary; `[10 km]` fallback in brackets where pre-tested)**

| Site | State, Zone | Area (ha) | Built Comparators (`5 km`) | Strict Overture `≥10%` (`5 km`) | Similar Land Age `±10 yr` (`5 km` / `[10 km]`) | WSF Land First Built On | Pre-OSF Public Record Gate |
|---|---|---:|---:|---:|---:|---:|---|
| Digital Realty MEL10, Deer Park (`B013`) | VIC, `IN1Z` | 1.37 | 398 | 313 | 208 | 2008 | Campus merge check (`MEL10/11`) |
| Digital Realty MEL11, Deer Park (`B014`) | VIC, `IN1Z` | 1.66 | 339 | 278 | 158 | 2010 | Campus merge check (`MEL10/11`) |
| Equinix ME1/ME2, Port Melbourne (`B015`) | VIC, `C2Z` | 2.49 | 14 | 14 | Brownfield | 1985 | Tier-B independent record + no works |
| Equinix ME4, Derrimut (`B016`) | VIC, `IN1Z` | 2.44 | 332 | 283 | 131 | 2010 | Tier-B independent record + no works |
| Dataspace Noble Park North (`B018`) | VIC, `C2Z` | 1.84 | 38 | 37 | Brownfield | 1987 | Whole-parcel occupation check |
| Telstra, Clayton (`468471`) | VIC, `IN1Z` | 3.19 | 74 | 65 | Brownfield | 1985 | Co-author sign-off + main-use check |
| Vocus, Mitcham (`B077`) | VIC, `C2Z` | 1.47 | 10 `[42]` | 10 | Brownfield | 1985 | Co-author sign-off + operating check |
| AirTrunk SYD1, Huntingwood | NSW, `E4` | 7.45 | 48 | 45 | 17 | 2018.0 | Adjoining Lot/DP campus check |
| Digital Realty SYD10, Erskine Park | NSW, `IN1` | 1.83 | 64 | 57 | 29 | 2006 | Campus merge check (`SYD10/11`) |
| Digital Realty SYD11, Erskine Park | NSW, `IN1` | 1.65 | 60 | 53 | 31 | 2018.5 | Campus merge check (`SYD10/11`) |
| Digital Realty SYD14, Erskine Park | NSW, `IN1` | 1.42 | 58 | 49 | 15 | 2021.5 | Two-source operating record by 1 Sep 2025 |
| Equinix SY7, Unanderra (Wollongong) | NSW, `E5` | 1.86 | 59 | 49 | 3 `[4]` | 2006 | Tier-B independent record + no works |
| Dataspace, Greystanes | NSW, `IN2` | 3.85 | 144 | 137 | Brownfield | 1985 | Whole-parcel occupation + quarry filter |
| CDC Fyshwick, Canberra | ACT, `IZ2` | 1.23 | 67 | 61 | 6 `[26]` | 2013 | Second-building completion date check |
| Equinix CA1, Mitchell, Canberra | ACT, `IZ1` | 1.15 | 23 | 20 | Brownfield | 1997 | Tier-B independent record + no works |

**Possible Sites (`7`) — Pending Single Pre-OSF Public-Record Resolution**

| Site | State, Zone | Area (ha) | Built Comparators (`5 km`) | Strict Overture `≥10%` | WSF Land Date (`Post-Jan-2025 %`) | Open Point to Resolve Before OSF |
|---|---|---:|---:|---:|---|
| AirTrunk MEL1, Derrimut (`B001`) | VIC, `IN2Z` | 8.69 | 122 | 103 | `2021.0` (`3.7%` post-Jan-2025) | Verify whether `3.7%` WSF flag reflects works in window |
| AWS MEL22, Truganina (`B063`) | VIC, `UGZ2` | 3.96 | 258 | 225 | `2021.0` (`0.6%`) | Co-author sign-off + check reported 2025 extension |
| Microsoft, Cawley Road, Yarraville | VIC, `IN3Z` | 2.24 | 215 | 179 | `1985` (`0.0%`, brownfield) | Co-author sign-off + verify internal vs external 2025 works |
| Equinix SY6, Silverwater | NSW, `E4` | 1.68 | 74 | 62 | `1985` (`0.0%`, brownfield) | Verify whether expansion involved external works |
| Equinix SY9x, Rosehill | NSW, `E5` | 2.39 | 60 | 55 | `2022.0` (`0.0%`) | Verify Phase 2 (2026) was purely internal fit-out |
| Equinix SY4/SY5, Alexandria | NSW, `E4` | 1.32 | 71 | 59 | `1985` (`0.0%`, brownfield) | Verify `SY5` expansion timing |
| Equinix SY3, Alexandria | NSW, `E3` | 1.84 | 58 | 55 | `1985` (`0.0%`, brownfield) | Co-author sign-off on `E3` commercial-industrial equivalence |

- **Conservative Zero-Concurrent-Expansion Exclusion (Locked 27 Dec 2026, pending Say Yen co-sign):** `AirTrunk MEL1` (`3.7%` post-Jan-2025 WSF + active AU\$1B 2025–26 expansion), `Equinix SY9x` (Grand Ave 2025–26 expansion), and `Microsoft Cawley Road` (staged `MEL05` 2025–26 works) are retained in the data-collection screening flow for transparency and excluded conservatively prior to satellite measurement to avoid confounding operational green cover with transient construction disturbance (`11` §3.3), leaving `15` likely + `4` remaining possible candidates (`15–19` sites).
- **Public vs Internal Deposit Rule (`P1-REP-08`):** The dated 3-source search (*Barns 2026* `CC BY 4.0`, *Data Center Map*, *Certified Strategic*) is executed once prior to OSF registration. Raw commercial directory extracts remain strictly internal; the public citable OSF deposit reports aggregated PRISMA flow counts plus property-level rows verified from open public records (`04` §4).

### 3.4 Sample-Size Decision Rules

| Final Qualified Data Centres | Study Execution Mode |
|---|---|
| `≥ 12` sites total, with `≥ 5` in VIC and `≥ 5` in NSW | Full national comparative paper + descriptive VIC vs NSW gap & seasonal amplitude comparison |
| `≥ 12` without `5/5` state balance, or `8–11` sites | Pooled national comparative paper (state breakdown tabulated without cross-state gap interval) |
| `< 8` sites | Short open-dataset & validation methods note (*Environment and Planning B*, 3,000 words), or stop |

---

## 4. Comparison Properties and Stratified Hardstand Audit

### 4.1 Automated Comparator Eligibility (`16_national_neighbours.py`)
For each qualified data centre `s`, include every registered cadastral property `u` in the same jurisdiction and zone group satisfying **all** of:
1. **Catchment distance:** Centroid distance `≤ 5,000 m` in projected MGA2020 (`EPSG:7855` / `EPSG:7856`), extending to `10,000 m` once if `< 10` comparators qualify (`Vocus Mitcham` and Q2 similar-age pools for `CDC Fyshwick` and `Equinix SY7` are pre-computed at both `5 km` and `10 km` with unclipped dynamic Overture bounding boxes).
2. **Scale & Compactness:** Area ratio `0.50 ≤ area(u) / area(s) ≤ 2.00` and Polsby–Popper compactness $4\pi A / P^2 \ge 0.35$.
3. **Dominant Zone Coverage (`P1-REP-04`):** Eligible zone polygons cover `≥ 50%` of `area(u)` (replacing fragile point-in-polygon assignment on split-zoned lots).
4. **Zero Study/Facility Overlap (`P1-REP-05`):** `< 1%` area overlap with `s`, and zero intersection within `10 m` of **any** of the `159` three-source data-centre cadastral footprints (`dc_exclusion_footprints.geojson`, covering operating, under-construction, planned, and locked Study B campuses) or Check 1/2/3 validation parcels.
5. **Deterministic Strata Deduplication:** Coincident multi-strata outlines share `(round(cx), round(cy), round(area))` and retain strictly `min(property_id)`.
6. **Built-Status Tiers (`P1-ROB-05`):**
   - **Standard Pool (`built`):** Overture `2026-12-16.0` building footprint cover `≥ 10%` **OR** January 2026 WSF Tracker `built_up_share ≥ 50%` (rescuing newly built NSW roofs absent from Overture).
   - **Strict Building-Footprint Sensitivity Pool (`built_overture_strict`):** Strictly Overture `building_cover ≥ 10%` (eliminating unbuilt concrete hardstands, truck parks, and quarry benches).

### 4.2 Stratified 90-Property Use & Hardstand Audit (`P1-RPT-04`)
Before measuring vegetation, both authors independently audit **90 stratified random comparators** (`30` each in VIC, NSW, and ACT: `15` `Overture ≥ 10%` and `15` `WSF-only` per jurisdiction) using open public records and `06_Codebooks_and_Validation_Rubrics.md` (§2, requiring inter-rater $\kappa \ge 0.80$). **Binding rule:** If the `WSF-only` non-building/hardstand/quarry error rate exceeds `10%` while `Overture ≥ 10%` is `≤ 10%`, `built_overture_strict` becomes the **primary** comparator definition (retaining verified two-record study DCs) and `Overture OR WSF` becomes a secondary sensitivity run. Known quarry artifacts (e.g. adjacent to `Dataspace Greystanes`) are flagged and excluded prior to `Gate 3`.

---

## 5. Measuring Photosynthetic Green Cover and Woody Canopy

### 5.1 Compulsory Three-Season Sentinel-2 Specification (`P1-RPT-03`, `P1-RPT-05`)
Verified `<30%` scene-cloud pass counts from `20_national_image_dates.py` (`results/national_image_dates.csv`) confirm `7–22` usable scenes across **all seven** study sub-regions in all three compulsory windows:

| Compulsory Window | `melw` | `melc` | `mele` | `wsyd` | `esyd` | `wol` | `act` |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Summer 2025–26 (`Dec–Feb`, Primary)** | 13 | 13 | 14 | 11 | 15 | 12 | 14 |
| **Spring 2025 (`Sep–Nov`, Phenology Check)** | 9 | 7 | 9 | 10 | 16 | 10 | 15 |
| **Summer 2024–25 (`Dec–Feb`, Prior-Year Check)** | 21 | 19 | 22 | 11 | 20 | 13 | 14 |

Processing follows `analysis_inference.build_sentinel2_valid_mask`:
1. **Collection & Radiometric Scaling:** Read `sentinel-2-c1-l2a` via Element 84 Earth Search, applying per-asset `scale` and `offset` metadata dynamically (`I14`).
2. **Dilated Cloud, Water, and Bright-Roof Masking (`P1-RPT-03`):**
   - Mask defective/nodata pixels (`SCL ∈ {0, 1}`) and standing water / cooling ponds (`SCL == 6` or $\text{NDWI} = (B03 - B08)/(B03 + B08) > 0.10$).
   - Dilate cloud, cloud-shadow, cirrus, and snow classes (`SCL ∈ {3, 8, 9, 10, 11}`) by **`2` pixels (`20 m`)**, **except** where the **static bright-roof override** confirms a persistent high-albedo industrial roof (`SCL ∈ {8, 9}` on `>50%` of dates with $B02 > 0.22$ and $B11 / B02 > 0.85$).
   - **Parcel-level clear-coverage gate:** Retain a date for a property **only if `≥ 90%` of the property's interior pixel area is unmasked** on that date.
3. **Temporal Compositing & Missingness Rule:** Compute per-pixel median `NDVI` across valid dates within each season, requiring **`≥ 5` valid parcel-clear dates in each summer and `≥ 3` in spring**. Any comparator falling below threshold is dropped and logged; per-catchment valid-date medians are reported.
4. **Fractional Green Cover & Unclamped Ranking:**
   - Convert median pixel `NDVI` linearly via $f_v = (\text{NDVI} - \text{NDVI}_0) / (\text{NDVI}_\infty - \text{NDVI}_0)$ (Gutman & Ignatov, 1998) calibrated solely on Check 1 (`Fold A`), area-weighting boundary pixels by exact parcel-polygon intersection fraction.
   - **Ranking invariance:** Compute within-catchment percentile ranks on **unclamped** $f_v$ (equivalent to area-weighted parcel mean `NDVI`); clamp pixel $f_v \in [0, 100]\%$ **only** when computing percentage-point summaries so negative dark-bitumen/water `NDVI` values cannot drag parcel means below zero.

### 5.2 Secondary Structural Outcomes (`P1-ROB-01`)
1. **Woody Tree Canopy (`>3 m`) vs Low Green Cover Decomposition:** For Greater Sydney sites (`NSW 2022 Urban Tree Canopy`, `CC BY`), City of Melbourne sites (`LiDAR canopy`, `CC BY`), and ACT sites (`ACTmapi open LiDAR canopy`), report woody canopy share alongside total Sentinel-2 green cover so readers can distinguish shade-tree canopy from irrigated lawn.
2. **Building Footprint Coverage:** Reported for Victoria and the ACT (`Overture 2026-12-16.0`, `ODbL 1.0` supplement).

---

## 6. Multi-City Accuracy Gates (Melbourne, Greater Sydney, and Canberra)

All three accuracy checks run **after OSF registration (`Gate 3`) and strictly before any study or comparator property is measured (`Gate 4`)**, following `06_Codebooks_and_Validation_Rubrics.md` (§1):

1. **Check 1 — City of Melbourne (`20 cm CIR` Calibration, 500-Point Held-Out Olofsson, & Collection Agreement; `P1-RPT-01`, `P1-ROB-02`):**
   - **Zero-leakage frame (`37` strict parcels / `45` active-pool parcels):** Uses the **`37` strictly zero-leakage** City of Melbourne `≥1 ha` `IN1–3`/`C2Z` parcels verified by `22_national_validation_overlap.py` (`free_strict_all_14_sites == True`, excluding all `5` three-source City of Melbourne DCs and all `23` parcels intersecting any of the 14 tested VIC comparator pools; `45` parcels if the 4 construction-excluded VIC sites remain excluded), split randomly 50:50 into calibration `Fold A` and held-out test `Fold B`.
   - **20 cm 3-band CIR classifier:** Fit on `1,000` points inside `Fold A` (`NIR, Red, Green, NDVI_CIR, GRVI_CIR`, local `3×3` texture); validated on **`500` held-out stratified points inside `Fold B`** labelled independently by both authors (**gate:** $\kappa \ge 0.85$, Olofsson area-adjusted accuracy $\ge 90\%$).
   - **Sentinel-2 calibration & pure-endmember check:** Match against the **`19` usable (`<30%` cloud; `11` `<10%` cloud) `sentinel-2-l2a` passes between `1 Jan 2019` and `15 Mar 2019`**, comparing `Fold A` regression endmembers against pure `100%` vegetated / `0%` bare-roof/bitumen endmember patches. **Pass gate on `Fold B`:** `|mean bias| ≤ 3.0 pp` and `RMSE ≤ 5.0 pp`.
   - **Baseline collection-agreement gate (`2019–20` summer overlap, `13` clear `c1-l2a` dates):** Comparing `sentinel-2-l2a` vs `sentinel-2-c1-l2a` across all validation parcels must satisfy **per-property `MAE ≤ 1.5 pp`, `RMSE ≤ 2.5 pp`, and 95% Bland–Altman limits within `±4.0 pp`** (`analysis_inference.evaluate_collection_agreement_gate`). If percentage gates fail but Spearman $r_s \ge 0.80$, report within-catchment ranks only; if $r_s < 0.80$, stop.
2. **Check 2 — Greater Sydney (`60` Industrial Blocks from `337` Clean Blocks, Two-Summer `11–20`-Date Window; `P1-REP-06`, `P1-ROB-02`):**
   - Sample `60` blocks at random from the **`337` clean industrial blocks** in `sydney_check_blocks.csv` (`min distance = 5.22 km` from **all `58` NSW DC footprints across all 24 curated NSW sites + Barns NSW DCs**; strictly `IN1: 209, IN2: 107, IN3: 21`, zero `IN4` or `DM`).
   - Composite Sentinel-2 `sentinel-2-c1-l2a` across the **two-summer window (`Oct 2021–Feb 2022` + `Oct 2022–Feb 2023`)**, verified by `20_national_image_dates.py` to supply **`11–20` usable `<30%` cloud scenes across every major Sydney SA3** (`Bankstown/Liverpool: 13`, `Penrith: 12`, `Blacktown North: 13`, `Campbelltown: 13`, `Warringah: 20`, `Parramatta/Guildford: 11`).
   - Test Spearman rank correlation against (a) NSW 2022 Urban Tree Canopy (`CC BY`) **and** (b) `200`-point human photo-interpretation on `CC BY 4.0` NSW Spatial Services Six Maps orthophotos across a `20`-block grass-inclusive sub-sample (**pass gate:** $r_s \ge 0.80$).
3. **Check 3 — Canberra (`20`-Block Open-Aerial Spot-Check; `P1-ROB-02`):**
   - Draw `20` non-comparator ACT `IZ1/IZ2` blocks (`≥1 ha`), score green cover via `200`-point stratification on `CC BY 4.0` ACTmapi `7.5–10 cm` orthophotos, and verify $r_s \ge 0.80$ and `RMSE ≤ 5.0 pp` against matching-summer Sentinel-2 fractions.

---

## 7. Order-Invariant Spatial-Null Inference, Cluster Sensitivity, and Claim Rules

### 7.1 Primary Test & Operator-Clustered Inference (`P1-ROB-03`)
Because nearby facilities share industrial comparators (e.g. `MEL10` ∩ `MEL11`, `SYD10` ∩ `SYD11` ∩ `SYD14`), sequential sampling without replacement depends on site order. Paper 1 v3 uses `analysis_inference.paper1_bipartite_rank_test`:
1. Compute each data centre's observed within-catchment percentile rank $R_i \in [0, 100]$ (unclamped mid-rank) and clamped percentage-point difference $\Delta_i = f_{v,i} - \text{median}(f_{v,\text{comp}(i)})$.
2. **Order-Invariant Reference Null (`10,000` draws):** In each draw, select **one unique pseudo-data-centre per catchment simultaneously via randomised augmenting-path maximum bipartite matching** over canonically sorted site/property keys (verified 100% invariant to input ordering in `test_v3_suite.py`), ranking each pseudo-DC against the remaining $K_i - 1$ comparators.
3. **Co-Reported Cluster Inference:** Because Digital Realty and Equinix operate `9/15` likely sites, report the **equal-weight operator-averaged rank permutation p-value and 95% null interval** alongside the site-level mean rank.

### 7.2 Pre-Specified Sensitivity & Diagnostic Matrix (`P1-ROB-04`–`07`)

| Tier | Check Name | Specification & Role |
|---|---|---|
| **Tier 1 (Core Structural — Must Preserve Direction for Unqualified Claim)** | **S1. Multi-season stability** | `Spring 2025` and `Summer 2024–25` preserve sign of primary contrast |
| **Tier 1** | **S2. Operator & state leave-one-out + operator equal-weight** | Leaving out any single operator or state, and averaging within operators first, preserves direction |
| **Tier 1** | **S3. Strict Overture building-footprint pool (`≥10%` building cover)** | Excludes all `WSF-only` unbuilt hardstands/yards (`P1-ROB-05`) |
| **Tier 1** | **S4. Merged contiguous campuses (`MEL10+11`, `SYD10+11`)** | Tests campus vs title-parcel unit definition |
| **Tier 2 (Diagnostic — Reported with CIs, Never Used as Brittle Small-`n` Veto)** | **D1. Similar land-age (`±10 yr`, `10 km` fallback on `Fyshwick`/`SY7`)** | Tests development-era confounding (`n ≈ 7–9`; reported alongside pre-2000 brownfield vs post-2010 greenfield subgroup means, `P1-ROB-07`) |
| **Tier 2** | **D2. Large parcels (`≥ 2.0 ha`, `n ≈ 5` likely)** | Evaluates `10 m` edge-pixel dilution without vetoing `15`-site primary inference (`P1-ROB-04`) |
| **Tier 2** | **D3. Closest-10 area match, external `10 m` verge band, roof-zeroing (VIC/ACT), & local EVI/endmembers** | Diagnoses comparator breadth, street-tree bleed, coloured roofs, and regional soil background (`P1-ROB-02`) |
| **Tier 2** | **D4. `Spring − Summer` greening amplitude z-score (`Q3`)** | Separates irrigation/woody persistence from regional summer grass curing across VIC vs NSW (`P1-ROB-06`) |

### 7.3 Tiered Claim Governance (`P1-ROB-04`)

| Empirical Outcome | Permitted Manuscript Claim |
|---|---|
| Primary bipartite test outside 95% null (`p < 0.05`), median `|Δ| ≥ 5.0 pp` (or mean rank `<35` / `>65` if rank-only), **and all Tier-1 checks (`S1`–`S4`) preserve direction** | *"Operating data centre parcels in this national sample carried [less/more] photosynthetic green cover than comparable nearby built industrial properties."* (Qualify explicitly if Tier-2 `D1` similar-age attenuates effect.) |
| Primary test outside 95% null and Tier-1 consistent, but Tier-2 `D1` (similar-age / greenfield subset) reverses or halves the contrast | *"Data centre parcels differed from surrounding industrial stock overall, but development era / brownfield siting partially accounts for the gap."* |
| Outside 95% null, but `|Δ| < 5.0 pp` or unstable across Tier-1 checks | *"A small or structurally sensitive difference close to satellite measurement uncertainty."* |
| Inside 95% null | *"No statistically detectable difference at national sample precision (report exact MDE boundaries; never claim equivalence)."* |

---

## 8. Feasibility and Realistic Cluster-Adjusted Statistical Power

Script `19_national_precision.py` (`results/national_precision.csv`) quantifies Minimum Detectable Effect sizes (`80%` power, two-sided $\alpha = 0.05$) and proves empirically why **equal-weight operator-calibrated inference** is mandatory: when operator random effects (`ICC_operator = 0.20–0.30`) and 70% within-estate comparator overlap are present, a naive unclustered site-mean rank test suffers **Type-I false-alarm inflation (`8.1%–15.4%` at $\alpha = 0.05$)**, whereas the size-calibrated operator-equal-weight test (`open_op_calibrated`) maintains nominal Type-I control (`3.4%–5.7%`):

| Qualified Sites ($n$) | Baseline i.i.d. MDE (SD) | Naive Site-Mean False Alarm (`ICC=0.20 / 0.30`) | Calibrated Operator-Clustered MDE (`ICC=0.20`, SD) | Calibrated Operator-Clustered MDE (`ICC=0.30`, SD) | Typical DC Percentile at `ICC=0.30` MDE |
|---:|---:|---:|---:|---:|---:|
| **8** | 1.08 | 7.2% / 9.5% | 1.16 | 1.21 | 11th (or 89th) |
| **12** | 0.88 | 8.1% / 10.5% | 1.06 | 1.05 | 15th (or 85th) |
| **14** | 0.78 | 10.8% / 12.2% | 1.06 | 1.08 | 14th (or 86th) |
| **16** | 0.74 | 8.2% / 11.5% | 0.94 | 0.94 | 17th (or 83th) |
| **22** | 0.64 | 11.2% / 15.4% | 0.86 | 0.90 | 18th (or 82nd) |

Cross-state (`8 vs 8`) MDEs remain `1.67–1.69 SD`, confirming that state comparisons must remain descriptive with bootstrap intervals.

---

## 9. Pre-Registration Sequence and Blinding Gates

| Gate | Target Date (2027) | Deliverable & Hard Pass Criterion | Cross-Paper Blinding Rule |
|---|---|---|---|
| **Gate 1** | Fri 8 Jan 2027 | Co-author sign-off on `05_PreRegistration_Author_Decision_Log.md`; Scopus & WoS searches archived; all cited papers read in full | Zero study vegetation read |
| **Gate 2** | Fri 5 Feb 2027 | Dated 3-source national site census; public-record eligibility & brownfield DA table finalised; stratified 90-property use audit (`κ ≥ 0.80`) completed | Zero study vegetation read |
| **Gate 3** | **Fri 12 Feb 2027** | **Same-day OSF Time-Stamped Registration** of Paper 1 v3 + Paper 2 v3, `run_v3_pipeline.py`, `snapshot_manifest.sha256`, and prior-exposure disclosure | Locks both designs simultaneously |
| **Gate 4** | Fri 26 Feb 2027 | Execute Check 1 (Melbourne CIR + 500-pt Olofsson + Bland–Altman), Check 2 (Sydney 2-summer `≥8`-date + Six Maps), and Check 3 (Canberra ACTmapi) | Study/comparator parcels remain untouched during Gate 4 |
| **Gate 5** | Mar–May 2027 (per Firewall Track A/B) | Execute single-run study-site Sentinel-2 measurement & sensitivity suite (`Track A`: immediately if Paper 2 uses blinded non-author coder + firewall; `Track B`: sealed until Paper 2 manual ratings lock; `04` §1) | **Prevents Paper 1 results from contaminating Paper 2 manual coders** |
| **Gate 6** | Apr / Jun 2027 | Submit to ***Smart and Sustainable Built Environment* (SASBE)** (alternate: *Urban Forestry & Urban Greening*) using `11_Paper1_SASBE_Manuscript_Methods_Draft.md`, view-only anonymised OSF link, and Joint Distinct-Contribution Matrix (`04` §3) | Disclose companion paper to Editor |

---

## 10. Reproducibility, Snapshot Locking, and Licence Separation

- **One-Command Deterministic Pipeline (`P1-REP-01`, `P1-REP-02`):** `python run_v3_pipeline.py --mode offline` reproduces all pre-registration tables from SHA-256-verified JSON/GeoJSON/Parquet snapshots (`data/inputs/snapshot_manifest.sha256`) inside Python `3.12.x` (`pyproject.toml`, `uv.lock`, `runtime_manifest.json`) with zero parent-directory coupling and zero `.claude/` artifacts (`P1-REP-07`).
- **Geodetic Standard:** All area, distance, and pixel-intersection calculations run in **GDA2020 / MGA Zone 55 (`EPSG:7855`)** for VIC/ACT and **MGA Zone 56 (`EPSG:7856`)** for NSW, recording native server SpatialReferences (`EPSG:7855`, `EPSG:3857`, `EPSG:4283`/`4326`).
- **Licence Separation (`LICENSE.md`):** Code, protocol text, and Sentinel-2/cadastral/WSF outputs are released under **`CC BY 4.0`**; Overture-derived `building_cover` tables are isolated in a dedicated **`ODbL 1.0`** supplement.

---

## 11. Resource and Person-Day Budget

| Work Package | Optimistic | Likely | Adverse (person-days) |
|---|---:|---:|---:|
| Gate 1: Literature search, full-text verification, & decision sign-off | 1.5 | 2.5 | 4.0 |
| Gate 2: 3-source public-record verification, brownfield DA check, & 90-parcel audit | 4.5 | 6.5 | 9.5 |
| Gate 3: Snapshot freeze, unit-test verification, & OSF registration | 2.0 | 3.0 | 4.5 |
| Gate 4: Melbourne Check 1 (500-pt CIR), Sydney Check 2 (+Six Maps), & ACT Check 3 | 3.0 | 5.0 | 8.0 |
| Gate 5: Single-command Sentinel-2 & LiDAR canopy analysis + sensitivity suite | 2.0 | 3.5 | 5.5 |
| Gate 6: Manuscript drafting, figures, internal review, & anonymised OSF deposit | 6.0 | 8.5 | 12.5 |
| **Total (Cash Cost: A\$0)** | **19.0** | **29.0** | **44.0** |

---

## 12. Target Venues

- **Primary Choice (Updated 27 Dec 2026):** ***Smart and Sustainable Built Environment* (SASBE, Emerald Publishing; ISSN `2046-6099`)** — double-anonymised peer review; **≤250-word structured abstract** (*Purpose*, *Design/methodology/approach*, *Findings*, *Originality/value*); **Emerald Harvard** referencing at submission; typical 6,000–8,500 words inclusive of table/figure allowances; mandatory Funding, Competing Interests, Ethics, Data Availability, and AI-Use statements. Methods shell ready in `11_Paper1_SASBE_Manuscript_Methods_Draft.md`.
- **Alternate Q1 Venue:** *Urban Forestry & Urban Greening* (Elsevier; up to 8,000 words, double-anonymised; multi-season design satisfies seasonal replication norms).
- **Fallback (`< 8` eligible sites):** *Environment and Planning B: Urban Analytics and City Science* (3,000-word Urban Data/Code paper presenting the validated national open-data parcel pipeline and multi-city Sentinel-2 industrial calibration benchmark).

---

## 13. Methodological Limitations

1. **Observational & non-random geographic concentration:** Reflects all verifiable Australian industrial sites `≥1 ha` in open-cadastre jurisdictions (Melbourne, Sydney, Wollongong, Canberra); South Australia lacks open digital cadastre (`CC BY` unavailable).
2. **Operator concentration:** Digital Realty and Equinix account for `9/15` likely sites; addressed analytically via equal-weight operator-averaged permutation and leave-one-operator-out checks.
3. **Nadir optical sensing vs vertical structure:** Sentinel-2 `10 m` `NDVI` measures horizontal green cover from above and cannot evaluate shading geometry beneath canopies or microclimatic air-temperature reduction; partially mitigated via open LiDAR `>3 m` woody-canopy sub-analysis.
4. **Land-first-built-on vs building rebuild date:** WSF Evolution/Tracker dates initial imperviousness on pre-2000 industrial land; mitigated via public DA/opening-year brownfield sub-classification (`05` §3) and Paper 2's high-resolution historical build dating.

---

## 14. Ethics, AI Governance, and Companion-Paper Firewall

- **Human Research Ethics:** Uses exclusively public open earth-observation and cadastral records with zero human participants or personal data (confirm institutional exemption note on file).
- **AI Tool Disclosure:** AI coding assistance is restricted to open-data software engineering, formatting, and verification testing; all 500-point CIR validation labels, 90-property industrial use audits, and public-record eligibility checks are performed independently by the two human authors (who verify all facts, claims, and references) and disclosed transparently per Emerald Publishing (SASBE) policy (and Elsevier policy if submitted to *UFUG*).
- **Companion Paper (`02_Protocol_Paper2_Nearmap_v3.md`):** Examines micro-scale `0–10 m` street-edge planted setback depth (`total` and `woody`), rooftop plant/solar PV, and yard paving on `7.5 cm` aerial photography against 1:2 matched warehouses for *Architectural Science Review*. Governed by the **Cross-Paper Blinding Firewall** and **Joint Distinct-Contribution Matrix** (`04_Joint_Editorial_and_Blinding_Firewall.md`).

---

## 15. Summary of v3.0 Hardening Changes

Every weakness identified in `10_Action_Report_Paper1_Open_Data.md` has been resolved across `01`–`08` and `calculations/*.py` (full 21-item verification cross-walk in `08_Action_Item_Closure_Matrix_v3.md`).

- **OSF Pre-Registration Status (28 Dec 2026):** Registered on OSF at `https://osf.io/8uw7q/overview` (12-month embargo to 28 Dec 2027; Foreknowledge Option 3: *"Data exists but the authors have not observed it yet"*; `Paper1_Australian_DC_GreenCover_OSF_v3.1.zip`, SHA-256 `5cc6308716a54576b453f7665d995e152d5c63cb6d06cffdb8646dbb68e744dc`; SASBE View-Only Anonymised Link: `https://osf.io/8uw7q/overview?view_only=82c2575aaf974f7eb7c5d82f2f9ac7bd`).
- **Pre-OSF Gate Update (27 Dec 2026):** Target journal updated to *Smart and Sustainable Built Environment* (SASBE); automated checks passed (`test_v3_suite.py`: EXIT 0; `32/32` CSV SHA-256 checksums verified); turnkey locked Gate 4/5 runner created (`calculations/run_paper1_analysis.py`); Gate 1/2 public-record evidence logged in `10_Paper1_Gate1_Gate2_Evidence_and_Methods_Log.md`; and double-anonymised SASBE methods draft shell created in `11_Paper1_SASBE_Manuscript_Methods_Draft.md`. Zero study-site vegetation queried.

---

## References

- Australian Capital Territory Government. (2026). *ACTmapi open data: Registered blocks (`ACTGOV_BLOCKS`), Territory Plan land use zones (`ACTGOV_TP_LAND_USE_ZONE`), and aerial orthophotos* [Datasets; CC BY 4.0]. https://actmapi-actgov.opendata.arcgis.com/
- Barns, S. (2026). *Australian data centres tracker* [Dataset; CC BY 4.0]. Zenodo. https://doi.org/10.5281/zenodo.24575072
- Chakraborty, T. C. (2026). *Local heat islands and vegetation losses are microclimatic consequences of global data centers* [Preprint]. EarthArXiv. https://doi.org/10.31223/X59J47
- City of Melbourne. (2019). *2019 false colour composite aerial imagery (20 cm)* [Dataset; CC BY 4.0]. https://data.melbourne.vic.gov.au/explore/dataset/2019-false-colour-composite-aerial-imagery/
- Deng, Z., Liu, Y., & Zhang, F. (2026, December 16). *The thirsty digital infrastructure: Hyperscale data centers and the vanishing green* [Working paper; verified from primary PDF, 92 pp., archived in `Source_documents/Background/Deng_et_al_SSRN_7729740.pdf`]. SSRN. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7729740
- Department of Transport and Planning (Victoria). (2026). *Vicmap Property (`v_property_mp`), Vicmap Planning (`plan_zone`), and Road Casement (`road_casement_polygon`)* [Datasets; CC BY 4.0]. https://opendata.maps.vic.gov.au/geoserver/ows
- Drusch, M., Del Bello, U., Carlier, S., Colin, O., Fernandez, V., Gascon, F., Hoersch, B., Isola, C., Laberinti, P., Martimort, P., Meygret, A., Spoto, F., Sy, O., Marchese, F., & Bargellini, P. (2012). Sentinel-2: ESA's optical high-resolution mission for GMES operational services. *Remote Sensing of Environment*, *120*, 25–36. https://doi.org/10.1016/j.rse.2011.11.026
- German Aerospace Center (DLR). (2026). *World Settlement Footprint Tracker, 2016–2026* [Dataset; CC BY 4.0]. https://doi.org/10.15489/3fa4d2j0tk78
- Gibson, C., Madden, B., Dougall, S. D., Larkin, N., Dufty-Jones, R., Alizadeh, T., & Padman, E. (2026, September). *Data centres: Their unfolding geography and scale in Australia*. The University of Sydney.
- Gutman, G., & Ignatov, A. (1998). The derivation of the green vegetation fraction from NOAA/AVHRR data for use in numerical weather prediction models. *International Journal of Remote Sensing*, *19*(8), 1533–1543. https://doi.org/10.1080/014311698215333
- Infrastructure NSW. (2026, August). *NSW data centre guidelines* (Publication No. ID0073). State of New South Wales. https://www.infrastructure.nsw.gov.au/media/4jlictae/id0073_nsw-data-centre_guidelines.pdf
- Janosov, M. (2026). *Quantifying vegetation loss around the largest U.S. data centers with season-controlled Sentinel-2 NDVI* [Preprint]. ResearchGate. https://doi.org/10.13140/RG.2.2.33354.12483
- Jing, J. (2026). Satellite observations and energy balance constrain the thermal footprint of a hyperscale data-centre cluster. *Environmental Research Letters*, *21*(20), 204030. https://doi.org/10.1088/1748-9326/aead02
- Kiyono, T., Fujiwara, K., & Tsurumi, R. (2022). Development and evaluation of an open dataset for vegetation cover fraction in each town block across Japan using Google Earth Engine. *AIJ Journal of Technology and Design*, *28*(68), 521–526. https://doi.org/10.3130/aijt.28.521
- Marconcini, M., Metz-Marconcini, A., Esch, T., & Gorelick, N. (2021). Understanding current trends in global urbanisation: The World Settlement Footprint suite. *GI_Forum*, *9*(1), 33–38. https://doi.org/10.1553/giscience2021_01_s33
- Molla, A. (2026). In my backyard? Digital heat islands and the environmental justice of AI infrastructure in Phoenix. *Climate Physics and Atmospheric Science*, *3–4*, 100016. https://doi.org/10.1016/j.cpas.2026.100016
- NSW Department of Planning, Housing and Infrastructure. (2022). *Urban tree canopy cover for Greater Sydney 2022* [Dataset; CC BY 4.0]. https://www.planningportal.nsw.gov.au/opendata/dataset/urban-tree-canopy-cover-for-greater-sydney-2022
- NSW Spatial Services. (2026). *NSW Land Parcel Property Theme and Six Maps Orthophoto Web Services* [Datasets; CC BY 4.0]. https://data.nsw.gov.au/
- Olofsson, P., Foody, G. M., Herold, M., Stehman, S. V., Woodcock, C. E., & Wulder, M. A. (2014). Good practices for estimating area and assessing accuracy of land change. *Remote Sensing of Environment*, *148*, 42–57. https://doi.org/10.1016/j.rse.2014.02.015
- Overture Maps Foundation. (2026). *Overture Maps Release 2026-12-16.0 (`buildings` and `transportation` themes)* [Dataset; ODbL 1.0]. https://overturemaps.org/
- Pinto, A., D'Alterio, G., Borlini, S., Signorelli, C., & Pennisi, F. (2026). Environmental pressures and modelled health pathways of data centers in the AI era. *Environments*, *13*(10), 568. https://doi.org/10.3390/environments13100568
- State of Victoria (Department of Transport and Planning). (2026, October). *Sustainable data centre action plan* and *Minister for Planning statement of expectation for use and development of data centres in Victoria*. https://www.planning.vic.gov.au/guides-and-resources/guides/sustainable-data-centre-action-plan
- Tucker, C. J. (1979). Red and photographic infrared linear combinations for monitoring vegetation. *Remote Sensing of Environment*, *8*(2), 127–150. https://doi.org/10.1016/0034-4257(79)90013-0
- Wang, F., Sun, K., Yuan, X., & Qin, Z. (2026). *Data and code for: Do data centers create heat islands? Evidence from 161 campuses in China matched on development intensity* (Version 1) [Dataset]. Mendeley Data. https://doi.org/10.17632/4cs56bvh4m.1
