# Pre-Registration Author Decision Log, Eligibility Hierarchy, & Literature Audit (`v3.0`)

**Addresses Action Items:** `P1-RPT-02`, `P1-RPT-06`, `P1-ROB-07`, `P2-ROB-02`, and `P2-ROB-06`.  
**Blocking Gate:** Must be completed and co-signed by Dr M. Reza Hosseini and Dr Say Yen Teoh **prior to OSF pre-registration (`12 February 2027`)** and before viewing any study-site vegetation or exporting any Nearmap tile.

---

## Table of Contents

- [1. Deterministic Public-Record Eligibility Evidence Hierarchy (`P1-RPT-02`)](#1-deterministic-public-record-eligibility-evidence-hierarchy-p1-rpt-02)
- [2. Binding Campus-Merging & Edge-Case Resolution Rules (`P1-RPT-02`, `P2-ROB-02`)](#2-binding-campus-merging--edge-case-resolution-rules-p1-rpt-02-p2-rob-02)
- [3. Pre-2000 Brownfield Adaptive-Reuse & Rebuild Tracking Matrix (`P1-ROB-07`)](#3-pre-2000-brownfield-adaptive-reuse--rebuild-tracking-matrix-p1-rob-07)
- [4. Scopus & Web of Science Pre-Registration Search Protocol (`P1-RPT-06`, `P2-ROB-06`)](#4-scopus--web-of-science-pre-registration-search-protocol-p1-rpt-06-p2-rob-06)
- [5. Verified Complete APA 7th Reference Master List (`P1-RPT-06`, `P2-ROB-06`)](#5-verified-complete-apa-7th-reference-master-list-p1-rpt-06-p2-rob-06)

---

## 1. Deterministic Public-Record Eligibility Evidence Hierarchy (`P1-RPT-02`)

To ensure independent investigators reach identical `Include` / `Exclude` site decisions without ever inspecting satellite greenness or aerial vegetation:

### 1.1 Criterion 1 — Operating by Cut-Off Date
- **Cut-off dates:** **1 September 2025** for Paper 1 (`Spring 2025` + `Summer 2025–26` main analysis; **1 December 2024** for the `Summer 2024–25` prior-summer check); **survey capture date (`12 Nov – 10 Dec 2026`)** for Paper 2.
- **Required two-source proof:**
  1. **Tier-A Operator Record (dated):** Investor presentation/filing (e.g. ASX/SEC/Infratil/Equinix quarterly stabilized-asset table), official operator facility datasheet/media release announcing live customer service/RFS (*Ready for Service*), or AEMO/network energisation notice; **AND**
  2. **Tier-B Independent Public Record (dated):** State/council Occupation Certificate (OC) or Building Permit final inspection record, NSW Major Projects / Victoria DTP / ACT planning post-approval compliance or operations audit, EPA generator/cooling registration, or commercial property/REIT ownership compendium (e.g. Centuria CIP statutory portfolio schedule).
- **Hard exclusion:** Uncorroborated third-party directory entries (*Data Center Map*, *Baxtel*, *DataCenterHawk*) never satisfy Tier A or Tier B.

### 1.2 Criterion 2 — No External Building or Ground Works During Window
- **Window:** `1 September 2025 – 28 February 2026` (Paper 1 main) or `3 months prior to survey date` (Paper 2).
- **Deterministic exclusion triggers (any one excludes):**
  1. Active planning modification, Construction Certificate (CC), or builder contract announcement indicating civil earthworks, shell construction, external substation/chiller yard installation, or carpark/landscaping works intersecting the window;
  2. Operator/investor report listing an external building stage on the same cadastral parcel as *"under construction"* during the window (internal server-hall fit-out inside a previously completed building envelope is permitted **only** when planning/investor documents explicitly state *"internal fit-out within existing shell"* AND WSF Tracker post-Jan-2025 newly built share `after_jan_2025_pct ≤ 1.0%`).

---

## 2. Binding Campus-Merging & Edge-Case Resolution Rules (`P1-RPT-02`, `P2-ROB-02`)

### 2.1 Deterministic Multi-Parcel Campus Rule
Two adjacent cadastral parcels operated by the same company are **merged into a single campus observation** before computing area, comparator radius, frontage, and vegetation if and only if **both** conditions hold in public records:
1. **Contiguity:** The two cadastral polygons share a common boundary (or are separated solely by a private internal access lot, not a gazetted public road reserve); **AND**
2. **Unified Campus Governance:** Either (a) a single master Development Consent / Planning Permit covers both parcels as one integrated campus, **or** (b) the operator's official specification sheet markets both buildings under one campus boundary with shared security/utility perimeter.
- *Pre-registered sensitivity guarantee:* Whether treated as separate parcels in primary analysis or merged, **both** protocols retain the opposite representation as a mandatory pre-registered sensitivity check!

### 2.2 Site-Specific Pre-Registration Sign-Off Table

| Site / Edge Case | Technical Finding from v3 Audit | Recommended Default Rule (Lock Before OSF) | Reza Sign-Off | Say Yen Sign-Off |
|---|---|---|---|---|
| **Digital Realty `MEL10` (`210569759`) & `MEL11` (`210569767`), Deer Park** | Separate adjacent Vicmap title parcels (`98` and `72 Radnor Drive`; `1.37 ha` and `1.66 ha`); marketed as Digital Realty Melbourne Deer Park Campus (`MEL10` + `MEL11`). Share `311` 5 km comparators. | **Primary:** Keep property-level unit (`1 parcel = 1 observation`) per §3/§4 definition, using simultaneous bipartite matching; **Co-reported check:** Merged `3.03 ha` campus (`MEL10+11`). Verify Brimbank planning permit for shared perimeter fence before OSF freeze. | `[x] Approve (Reza, 27 Dec 2026)` | `[ ] Approve` |
| **Digital Realty `SYD10` (`1-11 Templar Rd`) & `SYD11` (`15 Templar Rd`), Erskine Park** | Adjacent NSW Cadastre parcels (`1.83 ha`, land date `2006`; `1.65 ha`, land date `2018.0` — built 12 years apart!). | **Primary:** Separate property units (distinct development eras 12 yr apart); **Co-reported check:** Merged `3.48 ha` campus (`SYD10+11`). | `[x] Approve (Reza, 27 Dec 2026)` | `[ ] Approve` |
| **AirTrunk `SYD1` (`35 Huntingwood Dr` vs `24 Healey Circuit`)** | `35 Huntingwood Dr` (`7.45 ha`) is resolved in NSW Cadastre; `24 Healey Circuit` was absent as a separate street-address string in `FeatureServer/12`. | Query adjoining Lot/DP numbers in NSW Planning Portal SSD consent for `SYD1` (`130 MW` 5-building campus) before OSF freeze: merge adjoining Lot/DP if inside the stamped SSD campus boundary; otherwise retain `7.45 ha` parcel. | `[x] Approve (Reza, 27 Dec 2026)` | `[ ] Approve` |
| **NSW Zone `E3 Productivity Support` (`Equinix SY3`, Alexandria)** | NSW `E3` (formerly `B7 Business Park` / `IN2` transition) permits data centres, warehouses, and light industry alongside commercial offices—closely analogous to Victoria's **`C2Z Commercial 2 Zone`** (`ME1/ME2`, `Noble Park North`, `Vocus Mitcham`). | **Accept `E3` in the Commercial-Industrial group** (matched strictly against `E3` built comparators within 5 km, `n = 58` in `esyd`), AND include a `"Drop C2Z/E3 commercial-industrial group"` sensitivity check; document assumption, justification, and office-mix limitation in Methods §3.3 & §6.1. | `[x] Approve (Reza, 27 Dec 2026)` | `[ ] Approve` |
| **Victorian Sites Outside Original `v1.1` Frozen 14 (`Telstra Clayton`, `Vocus Mitcham`, `AWS MEL22`; `Microsoft Cawley Rd` excluded under Decision 3)** | Applying the uniform national 3-source screening rule across VIC/NSW/ACT requires treating all VIC operating sites identically rather than privileged-freezing an incomplete earlier list. | **Admit `Telstra Clayton`, `Vocus Mitcham`, and `AWS MEL22` under the exact same 2-record public evidence gate** as NSW/ACT sites; report a `"VIC original frozen-list subset"` check in the supplement and document frame-expansion & `UGZ2` PSP assumptions/limitations in Methods §3.3 & §6.1. | `[x] Approve (Reza, 27 Dec 2026)` | `[ ] Approve` |
| **Reconciled Exclusions (`MEL12`, `CDC Hume Two`, `B020/B021`, `STACK Perth`)** | `MEL12` = permitted/unbuilt; `CDC Hume Two` = `HU6` under construction + `≤1` similar-age match at 10 km; `B020/B021` (`NEXTDC M1` & `NTT`) = share single `CCZ4` parcel `202959350`; `STACK Perth` = never built (`I31`). | **Formally excluded in both papers** and reconciled 1:1 in `03_Master_Site_Disposition_v3.csv`. | `[x] Approve (Reza, 27 Dec 2026)` | `[ ] Approve` |
| **Possible Sites with 2025–26 Construction Signals (`AirTrunk MEL1`, `Equinix SY9x`, `Microsoft Cawley Rd`)** | Gate 2 public audit (27 Dec 2026) found: `AirTrunk MEL1` active AU\$1B 2024–26 expansion matching its `3.7%` post-Jan-2025 WSF flag; `Equinix SY9x` Grand Ave 2025–26 expansion; `Microsoft Cawley Rd` `MEL05` 2025–26 fit-out/works. | **Retain all 3 in the transparent data-collection screening frame, then exclude all 3 under a conservative zero-concurrent-expansion methodological assumption** (with explicit justification in Methods §3.3 to prevent transient earthworks/laydown disturbance from biasing operational green cover; leaves `15` likely + `4` clean possible = `15–19` sites). | `[x] Approve (Reza, 27 Dec 2026)` | `[ ] Approve` |
| **Target Journal (SASBE) & `Deng et al. (2026)` (`SSRN 7729740`) Verification** | Primary Paper 1 venue updated to *Smart and Sustainable Built Environment* (SASBE, Emerald Publishing; Emerald Harvard style, ≤250-word structured abstract). Primary PDF (`92 pp.`, 16 Dec 2026) verified locally & archived (`Source_documents/Background/Deng_et_al_SSRN_7729740.pdf`, SHA-256 `7b331d00...`). | **Confirm SASBE** as Paper 1 target journal (`11_Paper1_SASBE_Manuscript_Methods_Draft.md`) and **retain verified `Deng et al. (2026)`** (*The Thirsty Digital Infrastructure*, `1 km` pixel / `15 km` radius county study contrasting with our `10 m` parcel design). | `[x] Approve (Reza, 27 Dec 2026)` | `[ ] Approve` |
| **Cross-Paper Blinding Firewall Track (`04` §1)** | Track A permits Paper 1 Gate 5 execution and SASBE submission immediately after Gate 4, committing any future Paper 2 manual coding to an independent hypothesis-blinded UniMelb coder (plus firewall-embargoed Coder 2); Track B would delay Paper 1 until Paper 2 manual coding locks. | **Select Track A** (proceed straight through Paper 1 Gate 5 → SASBE; commit Paper 2 to independent hypothesis-blinded coding). | `[x] Approve (Reza, 27 Dec 2026)` | `[ ] Approve` |

---

## 3. Pre-2000 Brownfield Adaptive-Reuse & Rebuild Tracking Matrix (`P1-ROB-07`)

Because DLR WSF Evolution (`1985–2015`) measures *when land was first impervious/built*, `10` of the `22` candidate sites (`6/15` likely + `4/7` possible) sit on pre-2000 industrial land (`1985–1997`). Before OSF freeze, record public Development Application (DA) / Planning Permit / ASX opening year for every pre-2000 parcel so greenfield builds (`land_age ≈ facility_age`) are distinguished from brownfield adaptive-reuse or knockdown-rebuild facilities:

| Site | Jurisdiction & Zone | WSF `land_first_built_on` | Development Mode to Confirm from Public Planning/Operator Records | Facility Opening Year (Public Record) |
|---|---|---:|---|---|
| `Equinix ME1/ME2` (`B015`) | VIC, `C2Z` | `1985` | Adaptive reuse / staged industrial conversion (`ME1` + `ME2`, 578 Lorimer St) | **ME1: Mar 2015; ME2: Feb 2020** (verify Tier-B OC) |
| `Dataspace Noble Park North` (`B018`) | VIC, `C2Z` | `1987` | Established enterprise data centre campus (former Fujitsu facility; Next Capital Jul 2026 / Dataspace Nov 2026) | **Built 1988** (verify whole-parcel occupation) |
| `Telstra Clayton` (`468471`) | VIC, `IN1Z` | `1985` | Purpose-built telecommunications/data campus on older industrial land | **Sold to Centuria CIP Aug 2020** (pre-existing 10-bldg campus; verify build era) |
| `Vocus Mitcham` (`B077`) | VIC, `C2Z` | `1985` | Business-park conversion (`30 m` public road-casement neck, 28 Thornton Cres) | **Acquired from EDC Feb 2015** (verify Whitehorse permit) |
| `Microsoft Cawley Road` | VIC, `IN3Z` | `1985` | Brownfield industrial knockdown-rebuild (`MEL04`/`MEL05`) | **MEL04 operational early 2025; MEL05 fit-out/works 2025–26** (confirm internal vs external) |
| `Dataspace Greystanes` | NSW, `IN2` | `1985` | Reclaimed quarry industrial estate (Pemulwuy; check quarry WSF artifact!) | **Opened Nov 2011** (Fujitsu; Dataspace launch Nov 2026) |
| `Equinix CA1` | ACT, `IZ1` | `1997` | Adaptive reuse / purpose-built Metronode conversion (51 Dacre St, Mitchell) | **Opened 2015** (acquired by Equinix Apr 2018; verify ACT DA/OC) |
| `Equinix SY3`, `SY4/SY5`, `SY6` | NSW, `E3`/`E4` | `1985` | Inner-ring brownfield industrial conversions (Alexandria & Silverwater) | **SY3: Aug 2011 / Nov 2012; SY4: Aug 2016 (SY5 exp. 2024; Oct 2026 internal room); SY6: Jul 2013** |

---

## 4. Scopus & Web of Science Pre-Registration Search Protocol (`P1-RPT-06`, `P2-ROB-06`)

- **Query A (Paper 1) — EXECUTED & ARCHIVED (27 December 2026):** Run across **Scopus** (`355` raw hits) and **Web of Science Core Collection** (`249` raw hits; `SCI-EXPANDED`, `CPCI-S`, `ESCI`, `SSCI`, `BKCI-S`, `CPCI-SSH`). Processed deterministically by `calculations/24_literature_screening.py` into `data/literature_search_log.csv`, `data/literature_deduplicated_385.csv`, `data/literature_relevant_shortlist.csv`, and `data/literature_prisma_summary.json` (`604` raw − `219` duplicates = `385` unique → `8` directly relevant peer-reviewed studies; **`0` prior parcel-to-parcel Australian industrial comparisons**). Raw exports and screenshots archived with SHA-256 checksums in `data/`.
- **Query B (Paper 2):** Pending execution prior to Paper 2 OSF registration.

- **Query String A (Paper 1 — Satellite / Urban Greening / Land Cover around Data Centres):**
  ```text
  TITLE-ABS-KEY ( ( "data center*" OR "data centre*" OR "hyperscale*" OR "server farm*" ) AND ( "NDVI" OR "vegetation" OR "tree canopy" OR "green cover" OR "green infrastructure" OR "urban green*" OR "impervious*" OR "land cover" OR "urban heat island" OR "land surface temperature" ) )
  ```
- **Query String B (Paper 2 — Industrial / Data Centre Street-Edge Setbacks, Landscaping, & Frontage Morphology):**
  ```text
  TITLE-ABS-KEY ( ( "data center*" OR "data centre*" OR "warehouse*" OR "logistics park*" OR "industrial estate*" OR "industrial zone*" ) AND ( "street edge" OR "frontage*" OR "landscape setback*" OR "planted strip*" OR "buffer planting" OR "verge planting" OR "green roof*" OR "site landscaping" ) )
  ```

---

## 5. Verified Complete APA 7th Reference Master List (`P1-RPT-06`, `P2-ROB-06`)

All truncated `"et al."` entries and informal links from Draft 2 (`08` and `09`) have been expanded into standard APA 7th format below. **Mandatory rule before manuscript submission:** Both authors must read the full text of every cited article (not abstracts alone) and verify the three recent 2026 working-paper/dataset records (`Deng et al.`, `Janosov`, `Wang et al.`) directly from their primary repository deposits.

- Barns, S. (2026). *Australian data centres tracker* [Dataset; CC BY 4.0]. Zenodo. https://doi.org/10.5281/zenodo.24575072
- Booth, D. T., Cox, S. E., & Berryman, R. D. (2006). Point sampling digital imagery with 'SamplePoint'. *Environmental Monitoring and Assessment*, *123*(1–3), 97–108. https://doi.org/10.1007/s10661-005-9164-7
- Chakraborty, T. C. (2026). *Local heat islands and vegetation losses are microclimatic consequences of global data centers* [Preprint]. EarthArXiv. https://doi.org/10.31223/X59J47
- Deng, Z., Liu, Y., & Zhang, F. (2026, December 16). *The thirsty digital infrastructure: Hyperscale data centers and the vanishing green* [Working paper; verified from primary PDF, 92 pp., `Source_documents/Background/Deng_et_al_SSRN_7729740.pdf`]. SSRN. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7729740
- Drusch, M., Del Bello, U., Carlier, S., Colin, O., Fernandez, V., Gascon, F., Hoersch, B., Isola, C., Laberinti, P., Martimort, P., Meygret, A., Spoto, F., Sy, O., Marchese, F., & Bargellini, P. (2012). Sentinel-2: ESA's optical high-resolution mission for GMES operational services. *Remote Sensing of Environment*, *120*, 25–36. https://doi.org/10.1016/j.rse.2011.11.026
- Fensham, R. J., & Fairfax, R. J. (2007). Effect of photoscale, interpreter bias and land type on woody crown-cover estimates from aerial photography. *Australian Journal of Botany*, *55*(4), 457–463. https://doi.org/10.1071/BT05211
- German Aerospace Center (DLR). (2026). *World Settlement Footprint Tracker, 2016–2026* [Dataset; CC BY 4.0]. https://doi.org/10.15489/3fa4d2j0tk78
- Gibson, C., Madden, B., Dougall, S. D., Larkin, N., Dufty-Jones, R., Alizadeh, T., & Padman, E. (2026, September). *Data centres: Their unfolding geography and scale in Australia*. The University of Sydney. *(Corrected 27 Dec 2026 from institutional record; retrieve primary PDF before submission.)*
- Gutman, G., & Ignatov, A. (1998). The derivation of the green vegetation fraction from NOAA/AVHRR data for use in numerical weather prediction models. *International Journal of Remote Sensing*, *19*(8), 1533–1543. https://doi.org/10.1080/014311698215333
- Infrastructure NSW. (2026, August). *NSW data centre guidelines* (Publication No. ID0073). State of New South Wales. https://www.infrastructure.nsw.gov.au/media/4jlictae/id0073_nsw-data-centre_guidelines.pdf
- Jackson, T. A., Moisen, G. G., & Patterson, P. L. (2012). Repeatability in photo-interpretation of tree canopy cover and its effect on predictive mapping. In R. S. Morin & G. C. Liknes (Comps.), *Moving from status to trends: Forest Inventory and Analysis (FIA) Symposium 2012* (Gen. Tech. Rep. NRS-P-105, pp. 396–401). U.S. Department of Agriculture, Forest Service, Northern Research Station. https://www.fs.usda.gov/research/treesearch/42797
- Janosov, M. (2026). *Quantifying vegetation loss around the largest U.S. data centers with season-controlled Sentinel-2 NDVI* [Preprint]. ResearchGate. https://doi.org/10.13140/RG.2.2.33354.12483
- Jing, J. (2026). Satellite observations and energy balance constrain the thermal footprint of a hyperscale data-centre cluster. *Environmental Research Letters*, *21*(20), 204030. https://doi.org/10.1088/1748-9326/aead02
- D’Silva, N. (2026). The cloud is not weightless: Data-centre infrastructure, urban surface conditions, and governance across 200 global urban centres. *Frontiers in Sustainable Cities*, *8*, 1912220. https://doi.org/10.3389/frsc.2026.1912220
- Grochulska-Salak, M., Maciejewska, E., Bujak, P., Płoszaj-Mazurek, M., Pękalska, M., Amiri, O., Rybak-Niedziółka, K., & Wężyk, T. (2025). Green data centres: Sustainable solutions with green energy and green–blue infrastructure. *Energies*, *18*(24), 6592. https://doi.org/10.3390/en18246592
- Mattioli, C., Franchina, A., Fedeli, V., & Morello, E. (2026). Governing data center development in metropolitan areas: Emerging planning responses in Milan. *Urban Research and Practice*. https://doi.org/10.1080/17535069.2026.2767798
- Sailor, D. J., Abolhassani, S. S., & Martin, E. P. (2026). Data center waste heat as an emerging urban thermal hazard: First field measurements of neighborhood-scale air temperature impacts. *Journal of Engineering for Sustainable Buildings and Cities*, *7*(2), 024501. https://doi.org/10.1115/1.4071922
- Smith, G., Bakar, S., Dallas, R., Wheeler, R., Hathaway, J., Austin, M., Boldt, D., Cody, T., Lakshmi, V., & Beling, P. A. (2026). Quantifying data center carrying capacity: A multi-source remote sensing framework for Pareto-optimal siting. *Proceedings of IGARSS 2026*, 2846–2850. https://doi.org/10.1109/igarss60577.2026.11730516
- Zhang, J. C. (2025). The heat price of big data: Leveraging machine learning to analyze the urban heat effects of Data Center Alley in Washington D.C.'s hinterlands. *International Conference on Geoinformatics*. https://doi.org/10.1109/geoinformatics67279.2025.11173558
- Kiyono, T., Fujiwara, K., & Tsurumi, R. (2022). Development and evaluation of an open dataset for vegetation cover fraction in each town block across Japan using Google Earth Engine. *AIJ Journal of Technology and Design*, *28*(68), 521–526. https://doi.org/10.3130/aijt.28.521
- Landis, J. R., & Koch, G. G. (1977). The measurement of observer agreement for categorical data. *Biometrics*, *33*(1), 159–174. https://doi.org/10.2307/2529310
- Lopez, F., & Diguet, C. (2025). An infrastructure without architecture? In *Digital conquest: Data centres and the restructuring of territory* (pp. 23–28). Bristol University Press. https://doi.org/10.51952/9781529252187.ch003
- Marconcini, M., Metz-Marconcini, A., Esch, T., & Gorelick, N. (2021). Understanding current trends in global urbanisation: The World Settlement Footprint suite. *GI_Forum*, *9*(1), 33–38. https://doi.org/10.1553/giscience2021_01_s33
- Micklewright, J., Schiller, J., Pauleit, S., & Michaeli, M. (2026). A typo-morphological approach to frontage zones' potential for urban green infrastructure. *Urban Forestry & Urban Greening*, *119*, 129383. https://doi.org/10.1016/j.ufug.2026.129383
- Molla, A. (2026). In my backyard? Digital heat islands and the environmental justice of AI infrastructure in Phoenix. *Climate Physics and Atmospheric Science*, *3–4*, 100016. https://doi.org/10.1016/j.cpas.2026.100016
- Niedźwiecka-Filipiak, I., Gubański, J., Podolska, A., Serafin, L., & Rubaszek, J. (2024). Landscape design of zones with large-scale warehouse and industrial development located in peri-urban areas: A case study of Wrocław, Poland. *Sustainability*, *17*(1), 78. https://doi.org/10.3390/su17010078
- Olofsson, P., Foody, G. M., Herold, M., Stehman, S. V., Woodcock, C. E., & Wulder, M. A. (2014). Good practices for estimating area and assessing accuracy of land change. *Remote Sensing of Environment*, *148*, 42–57. https://doi.org/10.1016/j.rse.2014.02.015
- Pinto, A., D'Alterio, G., Borlini, S., Signorelli, C., & Pennisi, F. (2026). Environmental pressures and modelled health pathways of data centers in the AI era. *Environments*, *13*(10), 568. https://doi.org/10.3390/environments13100568
- State of Victoria (Department of Transport and Planning). (2026, October). *Sustainable data centre action plan* and *Minister for Planning statement of expectation for use and development of data centres in Victoria*. https://www.planning.vic.gov.au/guides-and-resources/guides/sustainable-data-centre-action-plan
- Tucker, C. J. (1979). Red and photographic infrared linear combinations for monitoring vegetation. *Remote Sensing of Environment*, *8*(2), 127–150. https://doi.org/10.1016/0034-4257(79)90013-0
- Wang, F., Sun, K., Yuan, X., & Qin, Z. (2026). *Data and code for: Do data centers create heat islands? Evidence from 161 campuses in China matched on development intensity* (Version 1) [Dataset]. Mendeley Data. https://doi.org/10.17632/4cs56bvh4m.1
