# Australian Data Centres — Hardened Protocol Suite `v3.0` (`2026-12-26`)

**Prepared for:** Dr M. Reza Hosseini (The University of Melbourne) and Dr Say Yen Teoh (RMIT University)  
**Purpose:** Complete, self-contained v3.0 resolution of all **36 methodological, legal, geospatial, and statistical action items** identified in [10_Action_Report_Paper1_Open_Data.md](../_archive/2026-12-25_inspection/10_Action_Report_Paper1_Open_Data.md) (`21` items) and [11_Action_Report_Paper2_Nearmap.md](../_archive/2026-12-25_inspection/11_Action_Report_Paper2_Nearmap.md) (`15` items).  
**Pre-Registration & Legal Integrity:** All 120 files in `../2026-12-25_inspection/` remain **100% unmodified**. Zero Nearmap images were opened, downloaded, or measured, and zero Sentinel-2 or NSW vegetation values were read at any study or comparison property.

---

## Package Structure

| File / Folder | Purpose & Action Items Addressed |
|---|---|
| [01_Protocol_Paper1_Open_Data_v3.md](01_Protocol_Paper1_Open_Data_v3.md) | Hardened Draft 3 National Open-Data Sentinel-2 Protocol (*Smart and Sustainable Built Environment*, SASBE; alternate: *Urban Forestry & Urban Greening*) |
| *Moved to standalone package* → [01_Protocol_Paper2_Standalone.md](../Paper2_StreetEdge_Morphology/protocol/01_Protocol_Paper2_Standalone.md) | Street-Edge & Site Morphology Protocol (*Architectural Science Review*; historical v3 archived at [02_Protocol_Paper2_Nearmap_v3.md](../Paper2_StreetEdge_Morphology/protocol/background/02_Protocol_Paper2_Nearmap_v3.md)) |
| [03_Master_Site_Disposition_v3.csv](03_Master_Site_Disposition_v3.csv) | Auto-reconciled 61-row national site register (`62` CSV lines incl. header; reconciles `MEL12`, `CDC Hume Two`, `B020/B021`, `STACK Perth`, pre-2000 brownfield flags, corrected `2016.5 + (m-1)/2` WSF land dates, road-reserve street frontage, strict-Overture counts, and optimal bipartite match counts) |
| [04_Joint_Editorial_and_Blinding_Firewall.md](04_Joint_Editorial_and_Blinding_Firewall.md) | Track A / Track B Cross-Paper Blinding Firewall, Pass-1 Roof-Masked `UUID` Coding, Bland–Altman Inter-Rater Gate (`≤ 0.30 m`), Joint Distinct-Contribution Matrix, & Commercial-Directory Firewall (`P1-REP-08`, `P2-REP-04`, `P2-RPT-02`) |
| [05_PreRegistration_Author_Decision_Log.md](05_PreRegistration_Author_Decision_Log.md) | Two-tier public-record eligibility hierarchy, binding campus-merging sign-off sheet (`MEL10/11`, `SYD10/11`, `SYD1`, `E3`, 4 VIC sites), pre-2000 brownfield DA tracker, Scopus/WoS search strings, & verified APA 7th references (`P1-RPT-02`, `P1-RPT-06`, `P1-ROB-07`, `P2-ROB-02`, `P2-ROB-06`) |
| [06_Codebooks_and_Validation_Rubrics.md](06_Codebooks_and_Validation_Rubrics.md) | 20 cm 3-band `CIR` classifier (`Fold A`) vs 500-point held-out Olofsson protocol (`Fold B`), stratified 90-property `Overture` vs `WSF-only` hardstand rubric, active `(ΔX, ΔY)` cadastre alignment (`≥0.50 m`), co-primary woody-vs-total planting codebook, & continuous laser/tape field protocol (`P1-RPT-01`, `P1-RPT-04`, `P2-RPT-03`, `P2-ROB-03`, `P2-ROB-05`) |
| *Moved to standalone package* → [01_Ready_To_Send_Nearmap_Enquiries.md](../Paper2_StreetEdge_Morphology/legal_and_permissions/01_Ready_To_Send_Nearmap_Enquiries.md) | Ready-to-send UniMelb & RMIT Copyright Office letters, Nearmap escalation template, & `CC BY 4.0` Open State Orthophoto Contingency |
| [08_Action_Item_Closure_Matrix_v3.md](08_Action_Item_Closure_Matrix_v3.md) | Complete 36-item closure & empirical verification matrix (`P1-REP-01`–`P2-ROB-06`) |
| [09_Stratified_90_Property_Audit_Sheet.csv](09_Stratified_90_Property_Audit_Sheet.csv) | Pre-sampled, Horvitz–Thompson-weighted 90-parcel open-record use audit sheet (`30` VIC + `30` NSW + `30` ACT stratified across `Overture >= 10%` vs `WSF-only`) ready for dual-author coding (`P1-RPT-04`) |
| [10_Paper1_Gate1_Gate2_Evidence_and_Methods_Log.md](10_Paper1_Gate1_Gate2_Evidence_and_Methods_Log.md) | Internal Gate 1/2 public-record audit log, SASBE journal specification, reference verification, SHA-256 verification log, & OSF deposit checklist *(keep commercial discovery leads internal per `04` §4)* |
| [11_Paper1_SASBE_Manuscript_Methods_Draft.md](11_Paper1_SASBE_Manuscript_Methods_Draft.md) | Double-anonymised *Smart and Sustainable Built Environment* (SASBE) manuscript shell & complete reproducible Methods section (Emerald Harvard style, ≤250-word structured abstract template) |
| [LICENSE.md](LICENSE.md) | Clean `CC BY 4.0` vs `ODbL 1.0` (Overture-derived columns) licence separation (`P1-REP-07`, `P2-REP-04`) |
| [calculations/](calculations/README.md) | Standalone Python 3.12 reproducible pipeline (`pyproject.toml`, `uv.lock`, `run_v3_pipeline.py`, `test_v3_suite.py`, `data/inputs/snapshot_manifest.sha256`, `results/`; persistent cache in `~/.cache/australian_dc_protocol_v3/`) |

---

## Reproducing Everything in One Command

```bash
cd calculations
# Replay deterministically from SHA-256-verified snapshots in ~/.cache/australian_dc_protocol_v3/snapshots (zero network calls, survives Mac reboots):
~/.cache/australian_dc_protocol_v3/venv/bin/python run_v3_pipeline.py --mode offline

# Run automated unit and regression test suite:
~/.cache/australian_dc_protocol_v3/venv/bin/python test_v3_suite.py
```

---

## References

- Barns, S. (2026). *Australian data centres tracker* [Dataset; CC BY 4.0]. Zenodo. https://doi.org/10.5281/zenodo.24575072
- Marconcini, M., Metz-Marconcini, A., Esch, T., & Gorelick, N. (2021). Understanding current trends in global urbanisation: The World Settlement Footprint suite. *GI_Forum*, *9*(1), 33–38. https://doi.org/10.1553/giscience2021_01_s33
- Olofsson, P., Foody, G. M., Herold, M., Stehman, S. V., Woodcock, C. E., & Wulder, M. A. (2014). Good practices for estimating area and assessing accuracy of land change. *Remote Sensing of Environment*, *148*, 42–57. https://doi.org/10.1016/j.rse.2014.02.015
