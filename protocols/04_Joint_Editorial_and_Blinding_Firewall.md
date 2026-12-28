# Joint Editorial Governance, Distinct-Contribution Matrix, and Cross-Paper Blinding Firewall (`v3.0`)

**Addresses Action Items:** `P1-REP-08`, `P2-REP-04`, and `P2-RPT-02` (resolving Fatal Risk `F3` in Paper 2 and Moderate Risk `Mod1` in Paper 1).  
**Applies to:** Paper 1 (*Smart and Sustainable Built Environment*, SASBE; alternate venue: *Urban Forestry & Urban Greening*) and Paper 2 (*Architectural Science Review*).

---

## Table of Contents

- [1. Cross-Paper Blinding Firewall & Timeline Reconciliation (`P1-REP-08`, `P2-RPT-02`)](#1-cross-paper-blinding-firewall--timeline-reconciliation-p1-rep-08-p2-rpt-02)
- [2. Masked-Tile Preparation & Inter-Rater Systematic Bias Adjudication (`P2-RPT-02`)](#2-masked-tile-preparation--inter-rater-systematic-bias-adjudication-p2-rpt-02)
- [3. Joint Distinct-Contribution & Non-Overlapping-Dataset Matrix (Editorial Cover-Letter Attachment)](#3-joint-distinct-contribution--non-overlapping-dataset-matrix-editorial-cover-letter-attachment)
- [4. Public vs Internal Site-Disposition Separation Rule (Preventing Commercial Directory Republication)](#4-public-vs-internal-site-disposition-separation-rule-preventing-commercial-directory-republication)
- [5. Double-Anonymised Peer-Review Repository Protocol (`P1-REP-07`, `P2-REP-04`)](#5-double-anonymised-peer-review-repository-protocol-p1-rep-07-p2-rep-04)
- [6. References](#6-references)

---

## 1. Cross-Paper Blinding Firewall & Timeline Reconciliation (`P1-REP-08`, `P2-RPT-02`)

### The Draft 2 Vulnerability
In Draft 2, `08_Protocol_Open_data_paper_national.md` (§9) scheduled Paper 1 data analysis in **March 2027** and submission on **30 April 2027**, whereas `09_Protocol_Nearmap_paper_national.md` (§11, §17) scheduled manual Nearmap image coding in **April–May 2027** by the two study authors while openly admitting *"The open-data results will probably be known before the images are read."* Reviewers at *Architectural Science Review* will treat unblinded author-coding *after* viewing site-by-site Paper 1 vegetation rankings as fatal confirmation bias (`F3`).

### Binding v3 Blinding Firewall (Two Pre-Registered Execution Tracks)

Both protocols are registered on OSF on the **same day (Friday 12 February 2027)** before any vegetation or street-edge planting is measured in either study. **Selected Track (Reza, 27 Dec 2026 — pending Say Yen co-sign in `05` §2.2): Track A** (allowing Paper 1 to proceed immediately through Gate 5 → SASBE while committing any future Paper 2 manual coding to an independent hypothesis-blinded coder):

| Track | When Used | Exact Operational Firewall | Verification Artifact |
|---|---|---|---|
| **Track A (Recommended — Independent Hypothesis-Blinded Coder)** | UniMelb Copyright Office confirms Item 4 of `07_Ready_To_Send_Nearmap_Enquiries_v3.md` (permitting a supervised UniMelb graduate researcher / RA or staff colleague to code masked tiles on UniMelb storage) | 1. **Coder 1 (Blinded Primary Coder):** An enrolled UniMelb HDR researcher or colleague who is **blinded to the study hypothesis, site names, operator identities, and all Paper 1 outputs** codes 100% of masked tiles (`UUID_01..UUID_48`).<br>2. **Coder 2 (Firewall-Separated Co-Author):** Whichever co-author serves as Coder 2 is **embargoed from viewing site-level Paper 1 site names/ranks** until their Paper 2 coding sheet is time-stamped and locked on OSF/institutional storage (Paper 1's automated script outputs an anonymised manuscript draft and site-masked plot reviewed by the other author, or Paper 1 site labels remain sealed until Coder 2 locks Paper 2 ratings). | Signed Blinding Declaration + time-stamped SHA-256 hash of Coder 1 & Coder 2 CSVs predating any access to site-labelled Paper 1 outputs. |
| **Track B (Zero-Budget Author-Only Fallback — Sealed Paper 1 Execution Hold)** | Only the two named authors have approved imagery access (`09` §12 zero-cash constraint) | Because Paper 1's entire Sentinel-2 pipeline (`run_paper1_analysis.py`) is **100% automated** once Melbourne Check 1 and Sydney Check 2 pass on **26 February 2027**, **neither author runs or views study-site Sentinel-2 outcomes (`Gate 5`) until Paper 2 manual image readings are time-stamped and locked** (or, if Nearmap permission is still pending on **15 April 2027**, Paper 2 switches cleanly to `CC BY 4.0` state-government orthophotos under `07` §5 and completes coding in April–May 2027 before Paper 1 study-site results are unsealed!). | OSF commit timestamp of locked Paper 2 raw rating CSVs strictly precedes execution timestamp of Paper 1 `Gate 5` study-site Sentinel-2 run. |

---

## 2. Masked-Tile Preparation & Inter-Rater Systematic Bias Adjudication (`P2-RPT-02`)

Even without knowing Paper 1 results, data centres often carry visible rooftop chillers or perimeter fencing. To minimise visual halo bias during street-edge measurement:

1. **Tight Masked-Buffer Cropping & UUID Randomisation:**
   - During Step 5 image preparation (after rigid `(ΔX, ΔY)` cadastre alignment), a data-manager script/QGIS layout masks pixels **outside `property_polygon + 15 m outward buffer`** to neutral grey (`#808080`), strips all street-name labels, parcel PFIs, operator titles, and file metadata, and renames projects `UUID_001.qgz` … `UUID_048.qgz` using a sealed random key.
2. **Two-Pass Zoomed-In Street-Edge Coding (Roof Masked During Pass 1):**
   - **Pass 1 (Street-Edge Stations Only):** In the Pass 1 QGIS project, **interior pixels more than `12 m` inside the parcel boundary (i.e., the main building roof and mechanical plant yard!) are masked to neutral grey**! Coders zoom to `1:250` along the `0–10 m` perimeter stations and code street-edge planting depth and vegetation structure *without seeing rooftop chillers, generators, or solar panels*!
   - **Pass 2 (200 Interior Roof/Ground Points Only):** Only after Pass 1 CSVs are hashed and locked is the interior mask lifted for Pass 2 (`200` equal-area interior cells).
   - *Why Pass 1 interior masking is transformative:* It physically prevents rooftop data-centre equipment from cueing coders while they judge `0.5 m` street-edge planting depth!
3. **Inter-Rater Systematic Bias Adjudication Gate (`analysis_inference.evaluate_inter_rater_trial`):**
   - Simple averaging of two coders hides systematic calibration drift. Alongside `κ ≥ 0.70` (planted vs unplanted) and `median |R1 − R2| ≤ 0.50 m` (`max ≤ 1.00 m`), v3 enforces a **Bland–Altman signed-bias gate**:
     $$\left|\frac{1}{N}\sum_{i=1}^{N}\left(\bar{d}_{i,\text{R1}} - \bar{d}_{i,\text{R2}}\right)\right| \le 0.30\text{ m}$$
   - If `|mean_signed_bias| > 0.30 m` during the 9-property trial (or across full coding), silent averaging is **prohibited**; coders must audit discordant station examples on the two non-study practice tiles, document the boundary interpretation rule causing the offset, and re-read blinded before unsealing UUIDs.

---

## 3. Joint Distinct-Contribution & Non-Overlapping-Dataset Matrix (Editorial Cover-Letter Attachment)

Both cover letters (*Smart and Sustainable Built Environment* and *Architectural Science Review*) must disclose the companion manuscript transparently and include the following matrix demonstrating zero empirical duplication:

| Dimension | Paper 1 — Open-Data Landscape Equity Study | Paper 2 — Street-Edge Setback & Architectural Site Study | Overlap Assessment |
|---|---|---|---|
| **Target Journal & Audience** | *Smart and Sustainable Built Environment* (SASBE; sustainable built-environment governance, industrial greening equity, open geospatial remote sensing) *(alternate: Urban Forestry & Urban Greening)* | *Architectural Science Review* (architectural site planning, municipal landscape setback design, industrial building morphology) | Distinct disciplinary readerships |
| **Core Research Question** | Do operating data-centre parcels carry more or less **whole-parcel photosynthetic green cover** across seasons than all surrounding built industrial parcels? | How deep and structurally layered (trees/shrubs vs lawn) is the **0–10 m public street-edge planted setback**—and how are roofs and yards allocated—at data centres versus matched warehouses of comparable size and era? | Macro land-cover equity vs micro architectural street-interface design |
| **Primary & Co-Primary Outcomes** | Whole-parcel green vegetation fraction (%) and within-catchment percentile rank across 3 seasons (`Summer 2025–26`, `Spring 2025`, `Summer 2024–25`), plus open LiDAR `>3 m` tree canopy where available | Co-primary: (1) **Mean total planted setback depth (`0–10 m`, in metres)** and (2) **Mean woody tree/shrub setback depth (m)** along public road frontage; descriptive roof plant, solar PV, and open-yard paving shares | **Zero shared outcome data** (10 m pixels cannot resolve 3 m street strips) |
| **Imagery Sensor & Spatial Scale** | Copernicus Sentinel-2 L2A (`10 m` multispectral, multi-date seasonal medians) + open 20 cm CIR / LiDAR validation layers | High-resolution (`7.5 cm`) single-date leaf-on vertical aerial photography (`12 Nov – 10 Dec 2026`) + continuous ground laser/tape verification | **133× linear resolution difference** (`10 m` vs `0.075 m`) |
| **Comparison Design** | Census comparator design: **all** built industrial/C2 properties (`0.5×–2.0×` area) within `5 km` (`N ≈ 1,800+` comparators across `15–22` sites) | Matched-triplet design (`1:2` minimum-cost optimal bipartite match on parcel area, zone, `≥20 m` road-reserve frontage, and `±10 yr` building completion era; `24–48` properties) | Different eligibility cut-offs (e.g. `CDC Eastern Creek` qualifies for Paper 2 post-Sep-2026 completion, not Paper 1 Summer 2025–26) |
| **Shared Upstream Component** | **Citable National Site-Search & Screening Deposit (`DOI` on OSF/Zenodo)** documenting the 3-source Australian facility census and open cadastral coordinates | Cites the exact same public OSF/Zenodo National Site-Search record (`DOI`), applying Paper 2's distinct date, frontage (`≥20 m`), and warehouse-era rules | Transparent single shared sampling-frame citation |

---

## 4. Public vs Internal Site-Disposition Separation Rule (Preventing Commercial Directory Republication)

To eliminate the Draft 2 contradiction between §3/§4 (*"keep every row in the flow table"*) and §10/§13 (*"Use the two commercial directories only to find sites. Do not republish their lists"*):

1. **Internal Audit File (Private Project Storage Only):** Retains the full raw cross-walk of every row inspected across *Barns (2026)* (`CC BY 4.0`), *Data Center Map*, and *Certified Strategic* for internal verification.
2. **Public Citable OSF / Supplement Site-Disposition Record (`CC BY 4.0`):**
   - **PRISMA-style Aggregated Flow Table:** Reports exact counts discovered, deduplicated, and excluded by reason across all three sources (zero commercial list scraping republished).
   - **Property-Level Public Register:** Lists **only** sites whose existence, location, and disposition are independently established by **open public primary records** (Sarah Barns's `CC BY 4.0` Zenodo dataset, state/council planning portals, ASX/investor disclosures, official operator specification sheets, and state land registries), citing those public primary URLs directly.

---

## 5. Double-Anonymised Peer-Review Repository Protocol (`P1-REP-07`, `P2-REP-04`)

Both *Smart and Sustainable Built Environment* (SASBE) and *Architectural Science Review* use **double-anonymised peer review**:
1. Generate a **View-Only Anonymised OSF Link** (hiding contributor names, institutional affiliations, and commit emails) for manuscript review in **both** Paper 1 and Paper 2.
2. Strip all local editor/assistant folders (`.claude/`, `.DS_Store`, absolute `/Users/...` paths) using `run_v3_pipeline.py` release checks prior to upload.
3. For Paper 2, if Nearmap grants illustrative-figure permission (`MSA §2.2`), verify that the exported crop contains **zero institutional watermark/username overlays** while displaying the exact required copyright legend (`"Created with Nearmap MapBrowser © 2026 Nearmap Australia Pty Ltd"`).

---

## 6. References

- Barns, S. (2026). *Australian data centres tracker* [Dataset; CC BY 4.0]. Zenodo. https://zenodo.org/records/24575072
- Committee on Publication Ethics (COPE). (2019). *Text recycling / redundant (salami) publication guidelines*. https://publicationethics.org/
- Landis, J. R., & Koch, G. G. (1977). The measurement of observer agreement for categorical data. *Biometrics*, *33*(1), 159–174. https://doi.org/10.2307/2529310
