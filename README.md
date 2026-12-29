# Green cover and tree canopy on Australian data centre land: data, code and results

This repository holds the data, code and results behind a journal article. The article asks whether operating data centres in Victoria, New South Wales and the Australian Capital Territory have more or less green cover than the industrial properties around them. It covers 19 data centres and their 1,202 eligible neighbours, of which 1,087 had enough clear satellite images to be compared in the main season (summer 2025–26). All data are open: Sentinel-2 satellite images, government property and planning maps, and government tree canopy maps.

**To find the file behind a section, table or figure of the article, open the [Repository guide](REPOSITORY_GUIDE.md).**

**Authors:** Dr M. Reza Hosseini (The University of Melbourne), Professor Crystal Legacy (The University of Melbourne), Dr Mehran Oraee (The University of Melbourne), Dr Say Yen Teoh (RMIT University) and Dr Abdolmajid Erfani (University of Washington)  
**Registered protocol:** https://osf.io/8uw7q/overview (registered 28 December 2026; under embargo for 12 months)  
**How to cite:** see [CITATION.cff](CITATION.cff)

## Findings

- For green cover in the main season, the mean percentile rank of the 19 data centres among their neighbours was 65.8 (range expected by chance 36.3 to 63.2, p = 0.0221), with a median difference of 1.64 percentage points.
- For tree canopy at the 11 sites with open canopy maps, the mean rank was 26.8 (range expected by chance 32.9 to 67.0, p = 0.0064; p = 0.1182 when each operator has equal weight).
- For green cover at the same 11 sites, the mean rank was 54.7 (range expected by chance 32.4 to 67.3, p = 0.5947).

A rank of 50 means that a data centre is as green as its typical neighbour. One author coded the audit of 90 neighbours, and not every registered validation threshold was met; Supplement S6 and S9 give the details.

## What is in each folder

| Folder or file | Contents |
|---|---|
| [REPOSITORY_GUIDE.md](REPOSITORY_GUIDE.md) | Table that links each part of the article and supplement to its files |
| `supplementary/` | Supplementary Material, sections S1 to S10 |
| `figures/` | Figures of the article and supplement |
| `protocols/` | Registered protocol, site list, coding rules and audit sheet |
| `data/` | Literature search record and the coded audit of 90 neighbours |
| `calculations/` | Python scripts, their inputs (`data/inputs/`) and saved results (`results/`) |
| `odbl_overture_supplement/` | List of the columns that carry the Overture Maps licence |
| `03_...csv` and `09_...csv` in the top folder | Copies of the site list and audit sheet, placed where the scripts read them |

## Rerun the analysis from the saved tables

This needs no downloads apart from the Python packages. Use Python 3.12.

```bash
cd calculations
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python test_v3_suite.py                                # tests of the code and saved outputs
python 32_gate5_full_inference_and_sensitivities.py    # main test, robustness checks, tree canopy
python 34_post_review_checks.py                        # checks added after registration
python 37_make_main_table.py                           # main results table (Table 3)
```

To redraw the figures, use a second environment, because the plotting packages need other versions:

```bash
python3.12 -m venv .venv-figures
.venv-figures/bin/pip install -r requirements-figures.txt
.venv-figures/bin/python 35_make_figures.py --out ../figures
```

The scripts write to `calculations/results/`. All random draws use fixed seeds, so the numbers should match the saved files. Only the run times, and the checksums of files that contain a run time, change.

## Rerun the study from the raw open data

This downloads property, building, land date and satellite data from public services and takes much longer. Services may have changed since the study, so small differences are possible. Work in a copy of the repository, because these steps overwrite the saved tables.

```bash
python run_v3_pipeline.py --mode auto                  # sites, neighbours, validation areas, audit sample
python 25_audit_90_merge_and_evaluate.py               # puts the audit codes back into the new, blank audit sheet
python 26_gate4_check1_melbourne.py                    # validation in Melbourne, Sydney and Canberra
python 27_gate4_check2_sydney.py
python 28_gate4_check3_canberra.py
python 29_gate4_consolidate_report.py
python 30_gate5_extract_s2.py                          # green cover in three seasons
python 31_gate5_extract_lidar_canopy.py                # tree canopy at 11 sites
python 32_gate5_full_inference_and_sensitivities.py
python 34_post_review_checks.py
python 37_make_main_table.py                           # main results table (Table 3)
```

Downloads are kept in `~/.cache/australian_dc_protocol_v3/`. The Melbourne validation also needs the City of Melbourne 2019 false-colour aerial image (`FalseColourComposite_190303.tif`), saved by hand in the `cir_2019` folder there.

## What is not included

- The raw exports from Scopus and Web of Science, because the publishers' terms do not allow it. The search strings, counts, checksums and screened list are in `data/`. The script `24_literature_screening.py` cannot run without the exports.
- Manuscript drafts.
- Commercial aerial imagery. None was used in this study.

## Licences

- Code, protocols and results: Creative Commons Attribution 4.0 (CC BY 4.0). [LICENSE.md](LICENSE.md) lists the credits to data owners.
- Columns that come from Overture Maps building footprints: Open Database License 1.0. The [Overture supplement](odbl_overture_supplement/README.md) lists them.

Some site records cite the web page of a commercial data centre directory as a source.
