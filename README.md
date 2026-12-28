# Vegetated Pervious Cover and Tree Canopy on Australian Data Centre Land

[![Pre-Registration](https://img.shields.io/badge/OSF-Pre--Registered-blue)](https://osf.io/8uw7q/overview)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](LICENSE.md)
[![Overture Supplement: ODbL 1.0](https://img.shields.io/badge/Overture%20Derived-ODbL%201.0-orange.svg)](odbl_overture_supplement/README.md)

Reproducible open-data pipeline, pre-registered protocols, multi-city Sentinel-2 validation benchmarks, and empirical results comparing operating Australian industrial data centres (`N = 19` across Victoria, New South Wales, and the ACT) against comparable built industrial neighbours (`1,202` unique `Overture >= 10%` comparators within `5 km`).

- **Authors:** Dr M. Reza Hosseini (The University of Melbourne) & Dr Say Yen Teoh (RMIT University)
- **OSF Pre-Registration (Permanent URL):** https://osf.io/8uw7q/overview (registered 28 December 2026 AEDT; 12-month embargo)
- **OSF view-only link:** https://osf.io/8uw7q/overview?view_only=82c2575aaf974f7eb7c5d82f2f9ac7bd (the registered files name the authors, so this link is not anonymous)
- **Cash Cost:** A$0 (100% open public earth-observation, canopy and cadastral data; zero proprietary imagery)

---

## Key Findings

| Analysis | Sample | Primary Statistic | 95% Spatial-Null CI | Two-Sided *p* | Median Diff (pp) | Interpretation |
|---|---:|---:|---|---:|---:|---|
| **Primary Whole-Parcel Green Cover (`Summer 2025–26`, `10 m` Sentinel-2)** | `19` DCs vs `1,202` comparators | **`65.8th` pct** (Op. `78.1st`) | `[36.3, 63.2]` (Op. `[32.6, 67.7]`) | `0.0221` (Op. `0.0008`) | `+1.64 pp` (`+2.55` parcel-clamped) | Modestly higher total optical green cover (below `5.0 pp` substantive threshold; consistent across all Tier-1 `S1–S4`) |
| **Green cover, only the 11 sites with canopy data** (added after registration) | `11` DCs | **`54.7th` pct** (Op. `69.3rd`) | `[32.4, 67.3]` | `0.59` (Op. `0.08`) | `+0.48 pp` | Not detectably different from neighbours |
| **Greenfield Similar Land-Age (`±10 yr`, `D1`)** | `10` greenfield DCs | **`74.9th` pct** (Op. `82.6th`) | `[31.0, 69.6]` | `0.0093` (Op. `0.0036`) | `+4.03 pp` | Contrast strongest on post-2005 greenfield campuses (`9` brownfield sites null: `60.1st`, `p = 0.322`) |
| **Open government `>3 m` tree canopy** (exploratory) | `11` DCs (Sydney, ACT, Melbourne) | **`26.8th` pct** (Op. `32.7th`) | `[32.9, 67.0]` | **`0.0064`** (Op. `0.118`) | **`−2.27 pp`** | Lower than neighbours (`8/11` below median; `7` in bottom `11%`); not detectable under operator weighting. LiDAR for the `2` ACT sites only; the other layers come from aerial imagery |

The green-cover result across all `19` sites comes mainly from the `8` sites without canopy data, so it should not be read against the canopy result as a same-site contrast. One reviewer (not the two registered) coded the 90-parcel comparator audit, and not every registered validation threshold was met. The departures are listed in the accompanying manuscript.

---

## Repository Structure

```text
.
├── README.md                                  # Overview & step-by-step reproduction guide
├── LICENSE.md                                 # CC BY 4.0 (code/data) & ODbL 1.0 (Overture derived)
├── CITATION.cff                               # Standard machine-readable citation metadata
├── odbl_overture_supplement/                  # ODbL 1.0 attribution & column map for Overture-derived fields
├── protocols/                                 # Locked v3.0 pre-registration protocol, site register, codebooks, 90-parcel audit
├── data/                                      # PRISMA deduplicated literature audit & coded 90-parcel audit
└── calculations/                              # Complete Python 3.12 reproducible pipeline (Stages 0–6 & Gates 1–5)
    ├── pyproject.toml, uv.lock, requirements.txt
    ├── data/inputs/                           # Barns (2026) CC BY 4.0 tracker, 159-footprint exclusion layer, SHA-256 manifest
    ├── results/                               # All deterministic Gate 1–5 CSV, JSON, and log outputs
    └── *.py                                   # Standalone scripts (zero notebooks or proprietary GIS required)
```

---

## Reproducing Every Number

### 1. Environment Setup (Python 3.12+)
```bash
cd calculations
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Verify Automated Unit & Regression Suite
```bash
python test_v3_suite.py
```

### 3. Re-Run Full Statistical Inference & Sensitivity Suite from Published Gate 5 Extracts (Instant)
```bash
python run_paper1_analysis.py --stage gate5   --confirm-osf-registered https://osf.io/8uw7q/overview   --comparator-mode auto   --sentinel2-parcel-csv results/gate5_sentinel2_parcel_medians.csv

python 32_gate5_full_inference_and_sensitivities.py
python 34_post_review_checks.py   # checks added after registration
```

### 4. Re-Run From Raw Open APIs (Element 84 STAC Sentinel-2 COGs, Vicmap, NSW Spatial Services, ACTmapi, City of Melbourne)
```bash
# Stage 0–6 cadastral frames & comparators (fetches and caches snapshots automatically)
python run_v3_pipeline.py --mode auto

# Gate 4 multi-city non-study validation (Melbourne CIR + 2019–20 l2a/c1, Sydney NSW 2022 All_Veg, Canberra ACT 2020)
python 26_gate4_check1_melbourne.py
python 27_gate4_check2_sydney.py
python 28_gate4_check3_canberra.py
python 29_gate4_consolidate_report.py

# Gate 5 3-season Sentinel-2 + open canopy extraction & full inference
python 30_gate5_extract_s2.py
python 31_gate5_extract_lidar_canopy.py
python 32_gate5_full_inference_and_sensitivities.py
```

---

## Licensing & Public-Deposit Boundaries

- **Code, protocols, cadastral/WSF/Sentinel-2/canopy outputs:** Released under **CC BY 4.0** (`LICENSE.md`).
- **Overture Maps `2026-12-16.0` derived building-footprint columns (`building_cover`, `building_cover_open_data`, `built_overture_strict`):** Released under **ODbL 1.0** (`odbl_overture_supplement/README.md`).
- **Intentionally excluded for licensing & firewall compliance:** Raw Scopus/Web of Science publisher abstract exports, unpublished manuscript drafts, and all proprietary aerial imagery (zero Nearmap data were accessed or used in this study).
- **Check before public release:** some input files still cite commercial directory pages that were used as discovery leads.
