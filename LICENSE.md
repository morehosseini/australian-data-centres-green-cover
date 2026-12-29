# Licensing and Data Attribution Separation (`v3.0`)

To comply with all upstream open-data licences and avoid share-alike contamination across independent public outputs (`P1-REP-07`, `P2-REP-04`), this repository separates licences cleanly by component:

## 1. Protocols, Analysis Code, Simulation Outputs, and Non-Overture Tables — `CC BY 4.0`

All protocol documents (`01`–`08`), Python scripts (`calculations/*.py`), synthetic simulation tables (`point_sampling.csv`, `planting_depth.csv`, `national_precision.csv`), satellite scene-date catalogues (`national_image_dates.csv`), validation block lists (`sydney_check_blocks.csv`, `melbourne_validation_properties.csv`), and cadastral/Sentinel-2/WSF-derived columns are licensed under the **Creative Commons Attribution 4.0 International Licence (`CC BY 4.0`)** (https://creativecommons.org/licenses/by/4.0/).

### Mandatory Upstream Credits (`CC BY` / `CC BY 4.0` / Copernicus)
- **State of Victoria (Department of Transport and Planning):** Vicmap Property (`v_property_mp`), Vicmap Planning (`plan_zone`), Vicmap Transport (`tr_road`), and Road Casement (`road_casement_polygon`) — `CC BY 4.0`.
- **NSW Spatial Services & NSW Department of Planning, Housing and Infrastructure:** NSW Land Parcel Property Theme (`Property` & `RoadCorridor`), LEP Land Zoning (`EPI_Primary_Planning_Layers`), and Greater Sydney Urban Tree Canopy Cover 2022 — `CC BY 4.0`.
- **Australian Capital Territory Government (ACTmapi):** `ACTGOV_BLOCKS`, `ACTGOV_TP_LAND_USE_ZONE`, and `ACTGOV_ROAD_RESERVES` — `CC BY 4.0`.
- **City of Melbourne:** Municipal boundary, 2019 False-Colour Composite Aerial Imagery (20 cm) and Tree Canopies 2021 (Urban Forest) — `CC BY 4.0`.
- **German Aerospace Center (DLR):** World Settlement Footprint (WSF) Evolution 1985–2015 and WSF Tracker 2016–2026 — `CC BY 4.0` (Marconcini et al., 2021).
- **European Space Agency / Copernicus:** Copernicus Sentinel-2 Level-2A Surface Reflectance products accessed via Element 84 Earth Search — free and open Copernicus licence.
- **Sarah Barns (2026):** *Australian Data Centres Tracker* (`Barns_DCTP_24575072_sites.csv`, Zenodo `24575072`) — `CC BY 4.0`.

---

## 2. Overture Maps Derived Columns & Supplements — `ODbL 1.0`

Columns derived from **Overture Maps Foundation Release `2026-12-16.0`** (`buildings` and `transportation` themes)—specifically `building_cover`, `building_cover_open_data`, `built_overture_strict`, and Overture-assisted street-segment flags in `calculations/results/national_*.csv` and `national_candidates_*.csv`—incorporate data licensed under the **Open Database License (`ODbL 1.0`)** (https://opendatacommons.org/licenses/odbl/1-0/; © Overture Maps Foundation and OpenStreetMap contributors).

- When depositing public research data on OSF or journal supplements:
  1. Primary analytical results that do **not** contain Overture-derived columns (property identifiers, jurisdictions, zones, cadastral areas, road-reserve street frontage, WSF land-first-built-on dates, Sentinel-2 vegetation ranks/fractions, and permitted Nearmap summary measurements) are released under **`CC BY 4.0`**.
  2. Candidate-screening supplements containing Overture-derived `building_cover` columns are packaged in a clearly labelled **`ODbL 1.0` Supplement** carrying full Overture Maps Foundation and OpenStreetMap attribution.

---

## 3. Commercial Directories & Nearmap Imagery Restrictions

- **Commercial Data-Centre Directories (*Data Center Map*, *Certified Strategic*, *Baxtel*, *DataCenterHawk*):** Used solely for discovery cross-checking. Raw commercial lists are **never** republished; public OSF tables contain only properties independently verified via open public planning, title, regulator, or operator records, plus aggregated exclusion counts by category.
- **Nearmap Imagery (Paper 2 only):** Governed strictly by institutional subscription agreements and written Copyright Office / Nearmap permissions (`07_Ready_To_Send_Nearmap_Enquiries_v3.md`). **Zero Nearmap images or tiles are stored in this repository or processed by automated scripts/AI.**
