# Repository guide

This guide links each part of the article and its Supplementary Material to the files behind it. Find the part you are reading and open the file named beside it.

## Reading the file names

The files keep the names they had when the protocol was registered, so that the scripts still run and the record can be checked. Some names contain internal labels:

| Label | Meaning |
|---|---|
| `paper1` | This study |
| `gate4` | Validation at places outside the study |
| `gate5` | Main analysis of the data centres and their neighbours |
| `check1`, `check2`, `check3` | Validation in Melbourne, Sydney and Canberra |
| `s2` | Sentinel-2 satellite images |
| `lidar` | Tree canopy maps; only the Canberra map comes from laser scanning |
| `tier1_s1` to `tier1_s4` (inside result files) | Registered robustness checks, not supplement sections S1 to S4 |
| `tier2_d1` to `tier2_d4` (inside result files) | Registered diagnostic checks |
| `built_overture_strict` | Neighbour whose mapped buildings cover at least 10% of the land; the group used in the main result |
| `greenfield`, `brownfield` | Land first developed after 2005, or before 2000 |
| `melw`, `melc`, `mele` | Western, central and eastern Melbourne |
| `wsyd`, `esyd`, `wol`, `act` | Western Sydney, eastern Sydney, Wollongong, Canberra |

Numbers at the start of script names give the order in which they were written and, broadly, the order in which they run.

## The article

| Part | File | What the file does |
|---|---|---|
| 1 Introduction | [Supplementary_Material_v3.md](supplementary/Supplementary_Material_v3.md) | Holds the Supplementary Material, sections S1 to S10. |
| 2 Literature review | [literature_search_log.csv](data/literature_search_log.csv) | Records the date, database, search string and number of hits of each search. |
|  | [literature_deduplicated_385.csv](data/literature_deduplicated_385.csv) | Lists the 385 unique records with the screening decision for each. |
| Table 1 (literature comparison) | [literature_relevant_shortlist.csv](data/literature_relevant_shortlist.csv) | Lists the eight peer-reviewed studies kept after the screening done before registration. |
|  | [literature_further_search_57.csv](data/literature_further_search_57.csv) | Lists the 57 sources found in the second search, how each was read, and whether the article cites it. |
|  | [Supplementary_Material_v3.md](supplementary/Supplementary_Material_v3.md) | Holds the Supplementary Material, sections S1 to S10. |
| 3 Methods: study design and registration | [01_Protocol_Paper1_Open_Data_v3.md](protocols/01_Protocol_Paper1_Open_Data_v3.md) | Is the registered protocol: questions, site rules, image processing, tests and claim rules. |
| Figure 1 (procedure) | [Figure_1_study_procedure.pdf](figures/Figure_1_study_procedure.pdf)<br>[Figure_1_study_procedure.png](figures/Figure_1_study_procedure.png) | Shows the seven stages of the study, with inputs, tasks and outputs. |
|  | [35_make_figures.py](calculations/35_make_figures.py) | Draws all figures from the saved results. |
| Table 2 (open data used) | [LICENSE.md](LICENSE.md) | Gives the licence of each part and the credits to data owners. |
| 3 Methods: data centres and neighbours | [03_Master_Site_Disposition_v3.csv](03_Master_Site_Disposition_v3.csv) | Lists all 61 candidate records with area, zone, land date, decision, reason and source. |
|  | [16_national_neighbours.py](calculations/16_national_neighbours.py) | Finds the industrial neighbours of each site by zone, distance, size, shape and buildings. |
|  | `calculations/results/national_candidates_*_5km.csv` (7 files) | Hold, for each region, one row per neighbour within 5 km, before the check of image dates. |
|  | [audit_90_summary.json](calculations/results/audit_90_summary.json) | Holds the audit error rates and the choice of neighbour group; its pool of 1,401 properties also covers sites that were later left out. |
| 3 Methods: green cover and tree canopy | [s2_extractor.py](calculations/s2_extractor.py) | Reads the Sentinel-2 images, removes cloud and water, and calculates the vegetation index for each property. |
|  | [30_gate5_extract_s2.py](calculations/30_gate5_extract_s2.py) | Measures green cover at the data centres and their neighbours in three seasons. |
|  | [31_gate5_extract_lidar_canopy.py](calculations/31_gate5_extract_lidar_canopy.py) | Measures tree canopy at 11 sites and their neighbours from open government maps. |
| Figure 2 (from image to measurement) | [Figure_2_from_image_to_measurement.pdf](figures/Figure_2_from_image_to_measurement.pdf)<br>[Figure_2_from_image_to_measurement.png](figures/Figure_2_from_image_to_measurement.png) | Shows one data centre and one typical neighbour in the aerial image, the satellite image, the green cover map and the canopy map. |
|  | [image_examples.npz](calculations/results/image_examples.npz) | Holds the cut images from which Figures 2, 4 and S1 are drawn. |
|  | [39_extract_image_examples.py](calculations/39_extract_image_examples.py) | Cuts the satellite, aerial and canopy images used as examples; it needs downloads and changes no result. |
|  | [35_make_figures.py](calculations/35_make_figures.py) | Draws all figures from the saved results. |
| 3 Methods: validation | [gate4_check_report.json](calculations/results/gate4_check_report.json) | Holds the validation results and thresholds, and the departures found at that stage. |
| 3 Methods: statistical analysis | [analysis_inference.py](calculations/analysis_inference.py) | Holds the cloud and roof mask rules and the statistical tests. |
|  | [run_paper1_analysis.py](calculations/run_paper1_analysis.py) | Runs the registered main test and its first set of robustness checks. |
|  | [32_gate5_full_inference_and_sensitivities.py](calculations/32_gate5_full_inference_and_sensitivities.py) | Runs the main test, the registered robustness checks and the tree canopy test. |
| 4 Results: green cover | [gate5_sentinel2_parcel_medians.csv](calculations/results/gate5_sentinel2_parcel_medians.csv) | Is the main data table: green cover of every data centre and neighbour in each season. |
|  | [gate5_paper1_results.json](calculations/results/gate5_paper1_results.json) | Holds the main test and its first set of robustness checks. |
| Table 3 (main results) | [main_table_3.csv](calculations/results/main_table_3.csv) | Holds the numbers in the main results table. |
|  | [37_make_main_table.py](calculations/37_make_main_table.py) | Writes the main results table from the saved results. |
| Figure 3 (green cover by site) | [Figure_3_green_cover_by_site.pdf](figures/Figure_3_green_cover_by_site.pdf)<br>[Figure_3_green_cover_by_site.png](figures/Figure_3_green_cover_by_site.png) | Shows the green cover rank of each data centre among its own industrial neighbours. |
|  | [gate5_site_profiles.csv](calculations/results/gate5_site_profiles.csv) | Holds the results for each of the 19 data centres, one row per site. |
|  | [35_make_figures.py](calculations/35_make_figures.py) | Draws all figures from the saved results. |
| Figure 4 (images of four data centres) | [Figure_4_what_the_ranks_look_like.pdf](figures/Figure_4_what_the_ranks_look_like.pdf)<br>[Figure_4_what_the_ranks_look_like.png](figures/Figure_4_what_the_ranks_look_like.png) | Shows satellite images and green cover of four data centres with different ranks. |
|  | [image_examples.npz](calculations/results/image_examples.npz) | Holds the cut images from which Figures 2, 4 and S1 are drawn. |
|  | [39_extract_image_examples.py](calculations/39_extract_image_examples.py) | Cuts the satellite, aerial and canopy images used as examples; it needs downloads and changes no result. |
|  | [35_make_figures.py](calculations/35_make_figures.py) | Draws all figures from the saved results. |
| 4 Results: tree canopy | [gate5_lidar_woody_canopy.csv](calculations/results/gate5_lidar_woody_canopy.csv) | Holds tree canopy for each data centre and neighbour at the 11 sites. |
|  | [gate5_complete_analysis.json](calculations/results/gate5_complete_analysis.json) | Holds the full set of registered results, including tree canopy, land age, state and season. |
| 4 Results: green cover at the 11 canopy sites | [gate5_post_review_checks.json](calculations/results/gate5_post_review_checks.json) | Holds the results of the checks added after registration. |
| Figure 5 (green cover and canopy, 11 sites) | [Figure_5_green_cover_and_tree_canopy.pdf](figures/Figure_5_green_cover_and_tree_canopy.pdf)<br>[Figure_5_green_cover_and_tree_canopy.png](figures/Figure_5_green_cover_and_tree_canopy.png) | Shows green cover and tree canopy ranks at the 11 sites with open canopy maps. |
|  | [gate5_site_profiles.csv](calculations/results/gate5_site_profiles.csv) | Holds the results for each of the 19 data centres, one row per site. |
|  | [35_make_figures.py](calculations/35_make_figures.py) | Draws all figures from the saved results. |
| 4 Results: land age, state and season | [gate5_complete_analysis.json](calculations/results/gate5_complete_analysis.json) | Holds the full set of registered results, including tree canopy, land age, state and season. |
| 5 Discussion | [gate5_complete_analysis.json](calculations/results/gate5_complete_analysis.json) | Holds the full set of registered results, including tree canopy, land age, state and season. |
|  | [gate5_post_review_checks.json](calculations/results/gate5_post_review_checks.json) | Holds the results of the checks added after registration. |
| 6 Conclusions | [Supplementary_Material_v3.md](supplementary/Supplementary_Material_v3.md) | Holds the Supplementary Material, sections S1 to S10. |

## The Supplementary Material

| Part | File | What the file does |
|---|---|---|
| S1 Literature search record | [literature_search_log.csv](data/literature_search_log.csv) | Records the date, database, search string and number of hits of each search. |
|  | [literature_prisma_summary.json](data/literature_prisma_summary.json) | Holds the counts of records found, removed, screened and kept. |
|  | [literature_deduplicated_385.csv](data/literature_deduplicated_385.csv) | Lists the 385 unique records with the screening decision for each. |
|  | [literature_relevant_shortlist.csv](data/literature_relevant_shortlist.csv) | Lists the eight peer-reviewed studies kept after the screening done before registration. |
|  | [literature_further_search_57.csv](data/literature_further_search_57.csv) | Lists the 57 sources found in the second search, how each was read, and whether the article cites it. |
|  | [24_literature_screening.py](calculations/24_literature_screening.py) | Removes duplicates and applies the screening rules; it needs the raw database exports, which cannot be shared. |
| S2 Site screening | [03_Master_Site_Disposition_v3.csv](03_Master_Site_Disposition_v3.csv) | Lists all 61 candidate records with area, zone, land date, decision, reason and source. |
|  | [Barns_DCTP_24575072_sites.csv](calculations/data/inputs/Barns_DCTP_24575072_sites.csv) | Is the open national data centre register (Barns, 2026) from which candidate sites were drawn. |
|  | [seed_07_national_site_check.csv](calculations/data/inputs/seed_07_national_site_check.csv) | Holds the first site screening table, from which the site list is built. |
|  | [building_age.py](calculations/building_age.py) | Finds the year in which land was first built on, from the World Settlement Footprint. |
|  | [run_v3_pipeline.py](calculations/run_v3_pipeline.py) | Runs the site, neighbour, validation-area and sampling steps in order from open data. |
| S3 Industrial neighbours and use audit | [16_national_neighbours.py](calculations/16_national_neighbours.py) | Finds the industrial neighbours of each site by zone, distance, size, shape and buildings. |
|  | `calculations/results/national_*_5km.csv` (7 files) | Hold, for each region, one row per data centre with counts of its neighbours within 5 km. |
|  | `calculations/results/national_*_10km.csv` (4 files) | Hold the same counts within 10 km for four sites with few neighbours. |
|  | `calculations/results/national_candidates_*_5km.csv` (7 files) | Hold, for each region, one row per neighbour within 5 km, before the check of image dates. |
|  | `calculations/results/national_candidates_*_10km.csv` (4 files) | Hold the neighbours of those four sites within 10 km, used only in the comparison by land age. |
|  | [dc_exclusion_register.csv](calculations/data/inputs/dc_exclusion_register.csv) | Lists 159 known data centre locations that may not serve as neighbours. |
|  | [dc_exclusion_footprints.geojson](calculations/data/inputs/dc_exclusion_footprints.geojson) | Holds the property outlines of those 159 locations. |
|  | [build_dc_exclusion_register.py](calculations/build_dc_exclusion_register.py) | Builds the list and outlines of known data centres. |
|  | [06_Codebooks_and_Validation_Rubrics.md](protocols/06_Codebooks_and_Validation_Rubrics.md) | Gives the coding rules for the audit of neighbours and for the validation; its sections 3 to 5 belong to a companion study. |
|  | [23_stratified_90_audit_sample.py](calculations/23_stratified_90_audit_sample.py) | Draws the random sample of 90 neighbours for the audit; it writes a blank coding sheet. |
|  | [09_Audit_90_Reza_Coded.csv](data/09_Audit_90_Reza_Coded.csv) | Holds the codes and notes that one author gave to the 90 neighbours. |
|  | [09_Stratified_90_Property_Audit_Sheet.csv](09_Stratified_90_Property_Audit_Sheet.csv) | Holds the 90 sampled neighbours with sampling weights, codes and notes. |
|  | [25_audit_90_merge_and_evaluate.py](calculations/25_audit_90_merge_and_evaluate.py) | Adds the codes to the audit sheet and applies the registered rule for choosing the neighbour group. |
|  | [audit_90_summary.json](calculations/results/audit_90_summary.json) | Holds the audit error rates and the choice of neighbour group; its pool of 1,401 properties also covers sites that were later left out. |
| S4 Satellite processing | [s2_extractor.py](calculations/s2_extractor.py) | Reads the Sentinel-2 images, removes cloud and water, and calculates the vegetation index for each property. |
|  | [analysis_inference.py](calculations/analysis_inference.py) | Holds the cloud and roof mask rules and the statistical tests. |
|  | [20_national_image_dates.py](calculations/20_national_image_dates.py) | Counts the usable image dates for each region and season. |
|  | [national_image_dates.csv](calculations/results/national_image_dates.csv) | Holds the number of usable image dates for each region and season. |
|  | [30_gate5_extract_s2.py](calculations/30_gate5_extract_s2.py) | Measures green cover at the data centres and their neighbours in three seasons. |
|  | [gate5_sentinel2_parcel_medians.csv](calculations/results/gate5_sentinel2_parcel_medians.csv) | Is the main data table: green cover of every data centre and neighbour in each season. |
|  | [gate5_unique_parcels_s2.csv](calculations/results/gate5_unique_parcels_s2.csv) | Holds the same measurements with one row per property and season, plus image quality counts. |
|  | [gate5_dropped_low_date_parcels.csv](calculations/results/gate5_dropped_low_date_parcels.csv) | Lists the neighbours left out of a season because they had too few clear dates. |
| S5 Canopy data | [31_gate5_extract_lidar_canopy.py](calculations/31_gate5_extract_lidar_canopy.py) | Measures tree canopy at 11 sites and their neighbours from open government maps. |
|  | [gate5_lidar_woody_canopy.csv](calculations/results/gate5_lidar_woody_canopy.csv) | Holds tree canopy for each data centre and neighbour at the 11 sites. |
|  | [gate5_lidar_summary.json](calculations/results/gate5_lidar_summary.json) | Holds the canopy result and the map used for each of the 11 sites. |
| S6 Validation | [22_national_validation_overlap.py](calculations/22_national_validation_overlap.py) | Selects industrial properties in inner Melbourne that are not in the study. |
|  | [melbourne_validation_properties.csv](calculations/results/melbourne_validation_properties.csv) | Lists those Melbourne properties. |
|  | [17_sydney_check_blocks.py](calculations/17_sydney_check_blocks.py) | Selects industrial blocks in Sydney that lie away from every data centre. |
|  | [sydney_check_blocks.csv](calculations/results/sydney_check_blocks.csv) | Lists those Sydney blocks. |
|  | [26_gate4_check1_melbourne.py](calculations/26_gate4_check1_melbourne.py) | Compares satellite green cover with an infrared aerial image in Melbourne. |
|  | [check1_melbourne_parcels.csv](calculations/results/check1_melbourne_parcels.csv) | Holds the Melbourne comparison, one row per property. |
|  | [check1_l2a_vs_c1.csv](calculations/results/check1_l2a_vs_c1.csv) | Compares the two processing versions of the Sentinel-2 images. |
|  | [check1_melbourne_summary.json](calculations/results/check1_melbourne_summary.json) | Holds the Melbourne accuracy measures and the NDVI end values used in the study. |
|  | [check1_foldB_500pt_sample.csv](calculations/results/check1_foldB_500pt_sample.csv) | Lists 500 sample points for a manual check that was registered but not coded. |
|  | [27_gate4_check2_sydney.py](calculations/27_gate4_check2_sydney.py) | Compares satellite green cover with the state vegetation map in Sydney. |
|  | [check2_sydney_blocks.csv](calculations/results/check2_sydney_blocks.csv) | Holds the Sydney comparison, one row per block. |
|  | [check2_sydney_summary.json](calculations/results/check2_sydney_summary.json) | Holds the Sydney accuracy measures. |
|  | [28_gate4_check3_canberra.py](calculations/28_gate4_check3_canberra.py) | Compares satellite green cover with the tree canopy map in Canberra. |
|  | [check3_canberra_blocks.csv](calculations/results/check3_canberra_blocks.csv) | Holds the Canberra comparison, one row per block. |
|  | [check3_canberra_summary.json](calculations/results/check3_canberra_summary.json) | Holds the Canberra accuracy measures. |
|  | [29_gate4_consolidate_report.py](calculations/29_gate4_consolidate_report.py) | Collects the three validation results in one report. |
|  | [gate4_check_report.json](calculations/results/gate4_check_report.json) | Holds the validation results and thresholds, and the departures found at that stage. |
| S7 Results by site | [gate5_site_profiles.csv](calculations/results/gate5_site_profiles.csv) | Holds the results for each of the 19 data centres, one row per site. |
|  | [Figure_S1_images_of_all_19_data_centres.pdf](figures/Figure_S1_images_of_all_19_data_centres.pdf)<br>[Figure_S1_images_of_all_19_data_centres.png](figures/Figure_S1_images_of_all_19_data_centres.png) | Shows satellite images and green cover of all 19 data centres. |
|  | [image_examples.npz](calculations/results/image_examples.npz) | Holds the cut images from which Figures 2, 4 and S1 are drawn. |
|  | [39_extract_image_examples.py](calculations/39_extract_image_examples.py) | Cuts the satellite, aerial and canopy images used as examples; it needs downloads and changes no result. |
| S8 Robustness checks | [32_gate5_full_inference_and_sensitivities.py](calculations/32_gate5_full_inference_and_sensitivities.py) | Runs the main test, the registered robustness checks and the tree canopy test. |
|  | [gate5_complete_analysis.json](calculations/results/gate5_complete_analysis.json) | Holds the full set of registered results, including tree canopy, land age, state and season. |
|  | [34_post_review_checks.py](calculations/34_post_review_checks.py) | Runs the checks that were added after registration. |
|  | [gate5_post_review_checks.json](calculations/results/gate5_post_review_checks.json) | Holds the results of the checks added after registration. |
|  | [38_canopy_leave_one_operator_out.py](calculations/38_canopy_leave_one_operator_out.py) | Repeats the tree canopy test without each operator in turn (added after registration). |
|  | [gate5_canopy_leave_one_operator_out.json](calculations/results/gate5_canopy_leave_one_operator_out.json) | Holds the tree canopy results without each operator. |
|  | [gate5_merged_campuses_s2.csv](calculations/results/gate5_merged_campuses_s2.csv) | Holds green cover for two pairs of adjoining properties treated as one. |
|  | [gate5_10km_fallback_s2.csv](calculations/results/gate5_10km_fallback_s2.csv) | Holds green cover of neighbours within 10 km, for the comparison by land age. |
|  | [19_national_precision.py](calculations/19_national_precision.py) | Simulates the smallest difference that the design can detect. |
|  | [national_precision.csv](calculations/results/national_precision.csv) | Holds the simulated detectable differences. |
| S9 Departures from the registered protocol | [01_Protocol_Paper1_Open_Data_v3.md](protocols/01_Protocol_Paper1_Open_Data_v3.md) | Is the registered protocol: questions, site rules, image processing, tests and claim rules. |
|  | [gate4_check_report.json](calculations/results/gate4_check_report.json) | Holds the validation results and thresholds, and the departures found at that stage. |
|  | [Supplementary_Material_v3.md](supplementary/Supplementary_Material_v3.md) | Holds the Supplementary Material, sections S1 to S10. |
| S10 Software and file guide | [requirements.txt](calculations/requirements.txt) | Lists the exact package versions. |
|  | [uv.lock](calculations/uv.lock) | Locks every package version with a checksum. |
|  | [pyproject.toml](calculations/pyproject.toml) | Describes the Python project and its main packages. |
|  | [requirements-figures.txt](calculations/requirements-figures.txt) | Lists the extra packages needed to draw the figures. |
|  | [runtime_manifest.json](calculations/results/runtime_manifest.json) | Records software versions and checksums of the preparation run. |
|  | [snapshot_manifest.sha256](calculations/data/inputs/snapshot_manifest.sha256) | Lists the checksum of every downloaded source file. |
|  | [common.py](calculations/common.py) | Holds the shared functions for downloads, saved copies and file paths. |
|  | [test_v3_suite.py](calculations/test_v3_suite.py) | Tests the code and the saved outputs. |
|  | [README.md](calculations/README.md) | Is the technical log of the scripts, written with internal labels. |

## Other files

| Part | File | What the file does |
|---|---|---|
| Registered documents | [00_README_v3_Release_Notes.md](protocols/00_README_v3_Release_Notes.md) | Lists the contents of the registered package. |
|  | [04_Joint_Editorial_and_Blinding_Firewall.md](protocols/04_Joint_Editorial_and_Blinding_Firewall.md) | Explains how this study and a companion study are kept apart, and what may be made public. |
|  | [05_PreRegistration_Author_Decision_Log.md](protocols/05_PreRegistration_Author_Decision_Log.md) | Records the decisions the authors made about sites before registration. |
|  | [08_Action_Item_Closure_Matrix_v3.md](protocols/08_Action_Item_Closure_Matrix_v3.md) | Is the internal checklist of changes made before registration. |
|  | [03_Master_Site_Disposition_v3.csv](protocols/03_Master_Site_Disposition_v3.csv) | Is an identical copy of the site list, kept with the registered documents. |
|  | [09_Stratified_90_Property_Audit_Sheet.csv](protocols/09_Stratified_90_Property_Audit_Sheet.csv) | Is an identical copy of the audit sheet, kept with the registered documents. |
|  | [paper1_execution_plan.json](calculations/results/paper1_execution_plan.json) | Records the analysis settings that were fixed before registration. |
|  | `calculations/results/*_log.txt` (9 files) | Are the logs of the preparation scripts, numbered as the scripts are. |
| Licence and citation | [LICENSE.md](LICENSE.md) | Gives the licence of each part and the credits to data owners. |
|  | [README.md](odbl_overture_supplement/README.md) | Lists every column that comes from Overture Maps and carries its own licence. |
|  | [CITATION.cff](CITATION.cff) | Says how to cite this repository. |
| Preparation for a companion study, not used in the article | [08_point_sampling.py](calculations/08_point_sampling.py) | Simulates how many sample points a property needs. |
|  | [point_sampling.csv](calculations/results/point_sampling.csv) | Holds the result of that simulation. |
|  | [18_planting_depth.py](calculations/18_planting_depth.py) | Simulates the measurement of planted strips along streets. |
|  | [planting_depth.csv](calculations/results/planting_depth.csv) | Holds the result of that simulation. |
|  | [21_national_matching.py](calculations/21_national_matching.py) | Pairs data centres with similar warehouses. |
|  | [national_matching.csv](calculations/results/national_matching.csv) | Holds the number of possible pairs for each site. |
|  | [national_optimal_pairs_m2.csv](calculations/results/national_optimal_pairs_m2.csv) | Lists the pairs. |
|  | [station_generator.py](calculations/station_generator.py) | Places sample positions along property edges. |
|  | [09_Melbourne_Nearmap_candidates.csv](calculations/data/inputs/09_Melbourne_Nearmap_candidates.csv) | Lists the first Victorian candidate sites; it holds no imagery. |

## The registered record

The documents in `protocols/` are the registered record. Their content is not changed here. After registration, one line recording the registration was added to the protocol (`01_...`), one link was corrected in each of `00_...` and `08_...`, and the audit sheet (`09_...`), which was registered blank, was filled in. They still contain internal labels and planned dates, and they mention a companion study that uses other data. Where the completed study differs from them, the article and Supplement S9 apply.

Scripts 25 to 32 and `s2_extractor.py` were finished after registration. Scripts 34 and 38 hold checks added after registration. Scripts 35, 37 and 39 only make the figures, the main table and the example images. The other scripts are the same as in the registered package.
