# Supplementary Material

**Are data centres less green than their industrial neighbours? Satellite evidence and spatial permutation tests from Australia**

This document gives the detail behind the methods and results of the article. It has ten sections, S1 to S10. Each section says in words what was done and then names the file in the study repository that holds the data or code. The repository, which also holds this document, is at [link withheld for blind review]. File names are given relative to the main folder of the repository. Scripts are in the folder `calculations/` and results are in `calculations/results/`. Section S10 lists the main files.

Four terms are used throughout. A **neighbour** is an industrial property compared with a data centre. The **rank** of a data centre is its percentile position among its own neighbours, where 50 is the middle and 100 is the greenest. The **chance range** is the central 95% of mean ranks produced by random draws. A difference in **percentage points (pp)** is the green cover of the data centre minus the median of its neighbours.

# S1. Literature search record

## Main search

The main search was run on 27 December 2026, before registration, in two databases: Scopus (title, abstract and keywords) and the Web of Science Core Collection (topic). It covered all years, with no filter on language or document type. The same query was used in both databases:

> ("data center\*" OR "data centre\*" OR "hyperscale\*" OR "server farm\*") AND ("NDVI" OR "vegetation" OR "tree canopy" OR "green cover" OR "green infrastructure" OR "urban green\*" OR "impervious\*" OR "land cover" OR "urban heat island" OR "land surface temperature")

Table S1 gives the number of records at each step. In the Web of Science, 177 records came from the Science Citation Index Expanded, 48 from the Conference Proceedings Citation Index (Science), 20 from the Emerging Sources Citation Index, 14 from the Social Sciences Citation Index, 3 from the Book Citation Index (Science) and 1 from the Conference Proceedings Citation Index (Social Sciences and Humanities). A record can belong to more than one index.

**Table S1.** Records in the literature search

| Step | Records |
|:---|---:|
| Found in Scopus | 355 |
| Found in the Web of Science | 249 |
| Total | 604 |
| Duplicates removed by digital object identifier | 193 |
| Duplicates removed by title | 26 |
| **Unique records** | **385** |
| Found in both databases | 216 |
| Found in Scopus only | 136 |
| Found in the Web of Science only | 33 |
| Set aside: about scientific data archives | 195 |
| Set aside: off topic | 182 |
| **Included** | **8** |

The sorting was done by a script and should not be read as a full systematic review. The script removed duplicates by digital object identifier and then by title. A keyword rule set aside 195 records about scientific data archives, which use the words "data centre" for a data repository. The eight included studies were chosen by reading titles and abstracts and are named in the script. The remaining 182 records received a default "off topic" label. Table S2 lists the eight studies.

**Table S2.** Studies included from the database search

| Study | Published in | Subject |
|:---|:---|:---|
| D'Silva (2026) | *Frontiers in Sustainable Cities*, 8, 1912220, doi: 10.3389/frsc.2026.1912220 | Vegetation, water and built-up indices across 200 urban centres |
| Grochulska-Salak *et al.* (2025) | *Energies*, 18(24), 6592, doi: 10.3390/en18246592 | Blue and green infrastructure at data centres |
| Jing (2026) | *Environmental Research Letters*, 21(20), 204030, doi: 10.1088/1748-9326/aead02 | Surface temperature at a large data centre cluster near Tokyo |
| Mattioli *et al.* (2026) | *Urban Research & Practice*, doi: 10.1080/17535069.2026.2767798 | Planning of 39 announced data centres in Milan |
| Pinto *et al.* (2026) | *Environments*, 13(10), 568, doi: 10.3390/environments13100568 | Systematic review of 36 studies |
| Sailor *et al.* (2026) | *ASME Journal of Engineering for Sustainable Buildings and Cities*, 7(2), 024501, doi: 10.1115/1.4071922 | Air temperature measured near data centres in Phoenix |
| Smith *et al.* (2026) | *IGARSS 2026*, pp. 2846–2850, doi: 10.1109/igarss60577.2026.11730516 | Siting of data centres in China |
| Zhang (2025) | Conference paper, doi: 10.1109/geoinformatics67279.2025.11173558 | Land surface temperature in Ashburn |

Other sources cited in the article were found outside the two databases. They include three preprints or working papers (Chakraborty, 2026; Deng *et al.*, 2026; Janosov, 2026), one dataset (Wang *et al.*, 2026), one institutional report (Gibson *et al.*, 2026) and one journal article (Molla, 2026). The search found no earlier study that compared the green cover of Australian data centres with that of industrial neighbours, property by property. Three further articles, on jobs at data centres, cooling in a Melbourne park and biophilic urbanism, were added in the last revision. They are not part of the search counts.

## Further search for the revised literature review

A second search was made on 29 December 2026. It was run with an AI research tool, which recorded its sources, queries and counts. It had two parts. Part A looked for studies of data centres and their surroundings: vegetation, heat, siting and planning, reviews, and comparisons with warehouses or other industrial buildings. Part B looked for work on green cover and tree canopy on industrial land, satellite measurement of vegetation, the choice of comparison groups, reasons why some facilities draw more scrutiny than others, and planning rules for landscaping. Table S3 gives the sources.

**Table S3.** Sources used in the further search

| Part | Source | Searches | Results looked at |
|:---|:---|:---|:---|
| A | Crossref | 6 topic searches, and checks of digital object identifiers | First 20 of each topic search |
| A | SciSpace | 5 | 25 to 30 each |
| A | Exa | About 18 | 6 to 10 each |
| A | General web search | 3 | About 10 each |
| A | Semantic Scholar | 1, and later works that cite four key studies | 25, and 20 citing works |
| A | OpenAlex | 5 | None. The service refused the searches because of a daily limit |
| B | OpenAlex | 51, and later works that cite six key studies | First 12 of each search, and up to 15 citing works for each study |
| B | SciSpace | 5 | 20 to 30 each |
| B | Exa | 20 | 3 to 10 each |
| B | General web search | 2 | Planning documents |
| B | Crossref | 15 title searches, and 60 checks of digital object identifiers | 57 identifiers confirmed |

Notes: The counts are of results looked at and not of relevant studies. The searches in Crossref and OpenAlex match words loosely, so their total numbers of results have no useful meaning.

Each part gave a list of 30 sources. Part A has 15 peer-reviewed works, six preprints, eight reports and one dataset. Part B has 24 peer-reviewed works, four reports, one preprint and one dataset. Three sources are in both lists, so there are 57 different sources. Some sources were read in full or in their key sections, and others only as abstracts. The list of 57 sources is in `data/literature_further_search_57.csv`. It records how each source was read and whether the article cites it.

The further search found no study that compares vegetation on data centre land with vegetation on neighbouring industrial properties. The closest studies use industrial or developed land for comparison but measure surface temperature (Jing, 2026; Wang *et al.*, 2026). The article that belongs to the dataset of Wang *et al.* (2026) had not been published at the time of the search.

**[Note for the authors, before submission: Scopus and the Web of Science were not searched in this second round, so repeat both. Check whether the article by Wang *et al.* has appeared and reports vegetation at its matched sites. Read each source that the article cites.]**

## Files

For the main search, the log, with a checksum for each database export, is in `data/literature_search_log.csv`. The 385 unique records and the reason given to each are in `data/literature_deduplicated_385.csv`. The eight studies are in `data/literature_relevant_shortlist.csv`. The script is `calculations/24_literature_screening.py`. The raw database exports are kept by the authors and are not shared.

# S2. Site screening, eligibility and exclusions

## Rules for including a site

A property was included if it met all five rules below.

1. **In operation.** It was operating by 1 September 2025. For the check that uses summer 2024–25, the date is 1 December 2024. The registered protocol asks for two dated records: one from the operator and one independent public record.
2. **Complete on the outside.** No outside building work, earthworks, car park work or landscaping took place between 1 September 2025 and 28 February 2026. Work inside a finished building was accepted if no more than 1.0% of the property was newly built on after January 2025.
3. **Zoning.** At least half of the property lies in an eligible zone. The industrial group is IN1Z, IN2Z, IN3Z and, in Wyndham only, UGZ2 in Victoria; E4, E5, IN1, IN2 and IN3 in New South Wales (NSW); and IZ1 and IZ2 in the Australian Capital Territory (ACT). The commercial-industrial group is C2Z in Victoria and E3 in NSW.
4. **Size.** The property covers at least 1 ha.
5. **Use.** The whole property is used as a data centre.

Greenness was never used to accept or reject a site.

## Outcome of the screening

Candidate sites came from three sources: a national data centre register (Barns, 2026) and two commercial directories, Data Center Map and Certified Strategic. The commercial directories served only as leads. Each site was then checked against planning records and operator disclosures. The site file has 61 candidate entries: 16 in Victoria, 24 in NSW, eight in the ACT, five in Western Australia, three in Queensland, two in South Australia, two in Tasmania and one for the Northern Territory. These are entries and not a count of facilities. One Victorian entry groups four facilities in zones that are not industrial, and the Northern Territory entry is empty because no search was done there.

Of the 61 entries, 22 passed the first screening. Fifteen were rated as likely to meet all the rules, and seven as possible, which meant that one more check of public records was needed. Three of the seven had expansion works in 2025 and 2026 and were left out before any vegetation was measured, because earthworks remove vegetation for a time. The final sample is therefore 19 data centres. Table S4 lists them. The last column but one shows the four sites that needed the further check. Section S8 reports the result without them.

**Table S4.** The 19 data centres in the study

| Site | State | Zone | Area (ha) | Land first built on | Opening year | New built land after January 2025 (%) | Checked further | Note |
|:---|:---|:---|---:|---:|---:|---:|:---|:---|
| AWS MEL22 | VIC | UGZ2 | 3.96 | 2021 | 2023 | 0.6 | Yes | Zone and reported extension discussed in the text |
| Dataspace Noble Park North | VIC | C2Z | 1.84 | 1987 | 1988 | 0.0 | No | Listed under its former name, Fujitsu Noble Park North, in the data files |
| Digital Realty MEL10 | VIC | IN1Z | 1.37 | 2008 | 2012 | 0.0 | No | Kept separate from MEL11; merged version tested in Section S8 |
| Digital Realty MEL11 | VIC | IN1Z | 1.66 | 2010 | 2013 | 0.0 | No | As MEL10 |
| Equinix ME1/ME2 | VIC | C2Z | 2.49 | 1985 | 2015 | 0.3 | No | Two buildings on one property, opened in 2015 and 2020 |
| Equinix ME4 | VIC | IN1Z | 2.44 | 2010 | 2012 | 0.0 | No | Two buildings, completed in 2012 and 2017 |
| Telstra Clayton | VIC | IN1Z | 3.19 | 1985 | 2000 | 0.0 | No | Telecommunications and data centre campus, sold as an existing campus in 2020 |
| Vocus Mitcham | VIC | C2Z | 1.47 | 1985 | 2015 | 0.0 | No | Opening year is the year the current operator bought an existing facility |
| AirTrunk SYD1 | NSW | E4 | 7.45 | 2018 | 2017 | 0.0 | No | Fifth building completed in 2022; possible second property not found in the open property layer |
| Dataspace Greystanes | NSW | IN2 | 3.85 | 1985 | 2011 | 0.0 | No | On a former quarry; the land layer may read the old quarry as built-up land |
| Digital Realty SYD10 | NSW | IN1 | 1.83 | 2006 | 2012 | 0.0 | No | Kept separate from SYD11; merged version tested in Section S8 |
| Digital Realty SYD11 | NSW | IN1 | 1.65 | 2018.5 | 2018 | 0.0 | No | As SYD10 |
| Digital Realty SYD14 | NSW | IN1 | 1.42 | 2021.5 | 2021 | 0.0 | No | Building missing from the footprint map |
| Equinix SY3 | NSW | E3 | 1.84 | 1985 | 2011 | 0.0 | Yes | Zone E3; discussed in the text |
| Equinix SY4/SY5 | NSW | E4 | 1.32 | 1985 | 2016 | 0.0 | Yes | Third phase completed in the second quarter of 2024 |
| Equinix SY6 | NSW | E4 | 1.68 | 1985 | 2013 | 0.0 | Yes | Later upgrades reported as internal |
| Equinix SY7 | NSW | E5 | 1.86 | 2006 | 2013 | 0.0 | No | Most of the building missing from the footprint map |
| CDC Fyshwick | ACT | IZ2 | 1.23 | 2013 | 2014 | 0.0 | No | Two buildings; the second completed in 2018 |
| Equinix CA1 | ACT | IZ1 | 1.15 | 1997 | 2015 | 0.0 | No | Opened on older industrial land |

Notes: The year in which land was first built on comes from the World Settlement Footprint satellite layers. A value of 1985 means 1985 or earlier, and a half year means the second half of that year. At AirTrunk SYD1 the satellite date for the land is one year later than the opening year. The opening year comes from operator or public records. For Telstra Clayton, the year in the data file is approximate and no opening record is held.

Table S5 gives the reason for each entry that was not included. The first three rows are the three sites left out because of expansion works. The site file still shows these three as "possible", which was their status before the last check.

**Table S5.** Candidate entries not included, with the main reason

| Candidate entry | State | Area (ha) | Zone | Reason |
|:---|:---|---:|:---|:---|
| AirTrunk MEL1 | VIC | 8.69 | IN2Z | Large multi-stage expansion under way in 2025 and 2026; 3.7% of the property was newly built on after January 2025, above the 1.0% limit |
| Microsoft Cawley Road | VIC | 2.24 | IN3Z | Second building under construction and fit-out in 2025 and 2026 |
| Equinix SY9x | NSW | 2.39 | E5 | Expansion works reported through 2025 and 2026 |
| NEXTDC M2 | VIC | 3.85 | IN1Z | Building work reported; almost no neighbours on land of similar age |
| NEXTDC M3 | VIC | 2.90 | IN3Z | Building work reported in 2024 with no end date found |
| CDC Brooklyn | VIC | 7.36 | IN1Z | Second building completed late in 2025 and a third planned; 2.7% newly built land |
| STACK MEL01 | VIC | 3.53 | IN3Z | Two more buildings under construction |
| Digital Realty MEL12 | VIC | Not tested | Not tested | Approved but not built; no operating record |
| Equinix ME5, Interactive, NEXTDC M1, NTT | VIC | 0.12; 0.59; 1.43 | MUZ; CCZ1; CCZ4 | Mixed-use and city centre zones (values in the order Equinix ME5, Interactive, and the one property shared by NEXTDC M1 and NTT) |
| AirTrunk SYD2 | NSW | 10.57 | E4 | Part under construction |
| CDC Eastern Creek | NSW | 14.52 | IN1 | Two buildings under construction in 2025 |
| DCI SYD01 | NSW | 3.49 | IN1 | Second building under construction on the same campus |
| AWS Eastern Creek | NSW | 5.70 | IN1 | Building work reported |
| AWS Smeaton Grange | NSW | 2.11 | E4 | Building work reported |
| Microsoft Seven Hills | NSW | 2.56 | E4 | Building work reported |
| AWS William Dean Street | NSW | 5.43 | None returned | The zoning service returns no standard zone for the land |
| NEXTDC S3 | NSW | 1.24 | E3 | Building work reported |
| Macquarie IC2/IC3 | NSW | 2.01 | E3 | New building under construction on the same campus |
| Microsoft Kemps Creek | NSW | 83.17 | IN1 | Building work reported; the property layer still shows the undivided parent property |
| NEXTDC S6 | NSW | 0.39 | E4 | Under 1 ha |
| Keppel Gore Hill | NSW | 0.67 | E4 | Under 1 ha |
| NEXTDC S1 | NSW | 0.97 | E2 | Commercial centre zone and under 1 ha |
| NEXTDC S4, Horsley Park | NSW | Not tested | Not tested | Set aside before screening and not tested |
| CDC Hume Two | ACT | 3.29 | IZ1 | New building under construction in the image period; no more than two neighbours on land of similar age, even within 10 km |
| CDC Hume One | ACT | 0.82 | IZ1 | Under 1 ha |
| CDC Beard | ACT | 4.76 | NUZ1 | Zone is not industrial |
| ADC Mitchell | ACT | 0.53 | Industrial | Under 1 ha |
| ADC Fyshwick | ACT | 0.92 | IZ2 | Under 1 ha |
| NEXTDC C1 | ACT | 2.68 | CZ5 | Mixed-use zone |
| STACK Perth | WA | 1.64 | Industrial | Never built |
| Dataspace Malaga | WA | 0.95 | Industrial | Under 1 ha |
| NEXTDC P1 | WA | 0.67 | Industrial | Under 1 ha |
| Pier DC | WA | 0.94 | Industrial | Just under 1 ha |
| Equinix PE2/PE3 | WA | 8.40 | Public purposes | Public purposes zone |
| DCI Kidman Park | SA | Not tested | Not tested | Property boundaries are not open data in South Australia |
| DigiCo Edinburgh | SA | Not tested | Not tested | Property boundaries are not open data in South Australia |
| Polaris | QLD | 0.70 | Not tested | Under 1 ha |
| Dataspace Eight Mile Plains | QLD | 0.75 | Not tested | Under 1 ha |
| DigiCo BNE1/BNE2 | QLD | Not separable | Not tested | Leased area inside one airport property of 1,141 ha; the site cannot be separated |
| 42-24 Derwent Park | TAS | 0.16 | Light Industrial | Under 1 ha |
| DXN Dowsing Point | TAS | 0.82 | Particular Purpose | Under 1 ha and not an industrial zone |
| No facility listed | NT | Not tested | Not tested | Empty entry; no search was done for the Northern Territory |

Notes: "Not tested" means that the value was not needed once the entry had failed another rule. Many of the entries with building work also had other open questions, which are recorded in the site file.

## Notes on zones

Two zones needed a judgement. In NSW, E3 allows data centres, warehouses and light industry beside offices. It is close in purpose to C2Z in Victoria. The two were therefore treated as one commercial-industrial group. Neighbours were always taken from the same group in the same state, so Equinix SY3 is compared only with 55 other E3 properties. Four sites are in this group: Equinix ME1/ME2, Dataspace Noble Park North, Vocus Mitcham and Equinix SY3. Section S8 reports the result without them.

UGZ2 is an urban growth zone. It was accepted only in the Truganina Employment Area in Wyndham. AWS MEL22 is the only site in this zone. An extension at this site was reported in 2025. Only 0.6% of the property was newly built on after January 2025, which is within the limit, but the permit record is still to be checked (see the note below).

## Notes on campuses and properties

The unit of analysis is the property as recorded in land title maps. Digital Realty MEL10 and MEL11 adjoin each other, and so do SYD10 and SYD11. Each was kept as a separate property, because the neighbours are also single properties and because SYD10 and SYD11 stand on land developed 12 years apart. Section S8 reports a check in which each pair is merged into one property of 3.03 ha and 3.48 ha.

AirTrunk SYD1 may include a second property at another street address. That address could not be found as a separate property in the open NSW property layer, so the main property of 7.45 ha was used.

Telstra Clayton, Vocus Mitcham and AWS MEL22 were not on the first shortlist, which covered Melbourne only. They were added when the same rules were applied in all states. Section S8 reports the result without them.

**[Note for the authors, before submission: archive the second independent record for Digital Realty MEL10, SYD11 and SYD14, Equinix ME1/ME2, ME4 and CA1, and Vocus Mitcham, and complete the Wyndham permit check for AWS MEL22. Also confirm that all of the Telstra Clayton property is used as a data centre, that the second AirTrunk SYD1 address is outside the property measured, and that the recent works at Equinix SY4/SY5 and SY6 were internal. Record the agreement of both authors to the site decisions, which the decision record shows for one author only.]**

## Rule for the size of the sample

The registered protocol set the type of study by the number of sites. At least 12 sites, with five or more in both Victoria and NSW, allowed a national comparison with a description of the two states. With 19 sites, eight in Victoria and nine in NSW, this rule was met.

The site file is `03_Master_Site_Disposition_v3.csv`. It is built by `calculations/run_v3_pipeline.py`.

# S3. Industrial neighbours and the check of 90 properties

## Rules for choosing neighbours

Table S6 lists the rules. A neighbour had to meet all of them.

**Table S6.** Rules for choosing industrial neighbours

| Number | Rule | Detail |
|:---|:---|:---|
| 1 | Same state and zone group | Industrial or commercial-industrial, as in Section S2 |
| 2 | Distance | Centre of the property no more than 5 km from the centre of the data centre property. The search is widened once, to 10 km, if fewer than ten are found. This was not needed for the main comparison |
| 3 | Size | Between half and twice the area of the data centre property |
| 4 | Shape | Compactness (4π × area / perimeter²) of at least 0.35, which removes roads and narrow strips |
| 5 | Zoning | At least half of the property in an eligible zone |
| 6 | Not a data centre | Less than 1% overlap with the study property, and not within 10 m of any of 159 known data centre outlines |
| 7 | No repeats | Where several titles have the same outline, one is kept |
| 8 | Built | Main group: mapped buildings (Overture Maps, release 2026-12-16.0) cover at least 10% of the property. Wider group: this, or at least 50% of the property built up in January 2026 in the World Settlement Footprint |

The 159 data centre outlines in rule 6 come from three sources and include sites that were operating, under construction or planned: 62 in Victoria, 58 in NSW, 11 in the ACT, 11 in Western Australia, eight in South Australia, six in Tasmania and three in Queensland. Fifty are property outlines, and 109 are circles with a radius of 25 m around a mapped point. They keep other data centres out of the comparison.

## Number of neighbours

Table S7 gives the number of properties at each step. The 19 data centres have 1,202 eligible neighbours within 5 km whose mapped buildings cover at least 10% of the land. In the main season, 1,087 of them had enough clear images to be measured. The numbers for the two other seasons are 1,186 and 1,195. The group used to draw the sample of 90 properties was larger (1,401), because it was fixed earlier and also covered three sites left out later and CDC Eastern Creek.

**Table S7.** Number of different neighbouring properties at each step

| Group of properties | Mapped buildings cover at least 10% (main group) | Any building or built-up evidence (wider group) |
|:---|---:|---:|
| Neighbours of the 23 sites used to draw the audit sample | 1,401 | 1,629 |
| Neighbours of the 22 sites that met or probably met the site rules | 1,374 | 1,600 |
| Eligible neighbours of the final 19 sites | 1,202 | 1,399 |
| Of these, with enough clear images in summer 2025–26 (main season) | 1,087 | 1,245 |
| Of these, with enough clear images in spring 2025 | 1,186 | 1,379 |
| Of these, with enough clear images in summer 2024–25 | 1,195 | 1,391 |

A property can be a neighbour of more than one data centre. This is so for 363 of the 1,087 properties measured in the main season. MEL10 and MEL11 share 214 measured neighbours, and SYD10 and SYD11 share 50. The statistical test allows for this (Section S8). The number of neighbours per site is in Section S4. In the main season it runs from 10 at Vocus Mitcham to 266 at Digital Realty MEL10.

## Check of 90 properties

Automatic data can mistake a paved yard or a quarry for a built property. A sample of 90 neighbours was therefore drawn at random (seed 20261226), with 30 in each jurisdiction. Half were to come from properties with mapped buildings on at least 10% of the land, and half from properties identified only by satellite evidence of settlement. The ACT had only nine properties of the second kind, so its sample was 21 and nine.

One author looked at each property on open aerial images and maps and gave it one of four codes: an active enclosed industrial, warehouse, logistics or utility building (valid); an open yard or hardstand; earthworks, vacant land or a quarry; or a use that is not industrial. Table S8 gives the results. The weighted rows allow for the different sampling rates in the three jurisdictions.

**Table S8.** Results of the check of 90 neighbouring properties

| Group | Jurisdiction | Properties in the group | Properties checked | Not a valid built property | Same, if retail complexes are also counted |
|:---|:---|---:|---:|---:|---:|
| Mapped buildings at least 10% | Victoria | 821 | 15 | 2 (13.3%) | 4 (26.7%) |
| Mapped buildings at least 10% | New South Wales | 499 | 15 | 0 (0.0%) | 1 (6.7%) |
| Mapped buildings at least 10% | ACT | 81 | 21 | 0 (0.0%) | 0 (0.0%) |
| Mapped buildings at least 10% | All, weighted | 1,401 | 51 | 2 (7.8%) | 5 (18.0%) |
| Satellite evidence only | Victoria | 161 | 15 | 8 (53.3%) | 8 (53.3%) |
| Satellite evidence only | New South Wales | 58 | 15 | 6 (40.0%) | 7 (46.7%) |
| Satellite evidence only | ACT | 9 | 9 | 4 (44.4%) | 4 (44.4%) |
| Satellite evidence only | All, weighted | 228 | 39 | 18 (49.6%) | 19 (51.3%) |

The registered rule was that the stricter group would be used in the main analysis if, in any jurisdiction, more than 10% of the properties with satellite evidence only were not valid while no more than 10% of those with mapped buildings were not valid. This was so in NSW and the ACT. It was not so in Victoria, where the share among properties with mapped buildings was 13.3%. The stricter group, with mapped buildings on at least 10% of the land, was therefore used, and the wider group became a check (Section S8).

Of the 20 properties that were not valid, 12 were open yards, seven were vacant land or earthworks and one was not industrial. In both groups together, 13.7% were not valid (weighted).

Four points about this check should be known.

- **One reviewer.** One author coded all 90 properties once. The registered protocol required two authors to code them independently and to reach an agreement (κ) of at least 0.80. No agreement statistic can be given. The column for an agreed code holds the code of the single reviewer.
- **Timing.** The coding was completed on 28 December 2026, after registration on the same day and before vegetation was measured at any study property.
- **Retail complexes.** Four properties are complexes for large-format retail. They were coded as valid, although retail is not an industrial use. The last column of Table S8 shows the result if they are counted as not valid. The shares become 18.0% and 51.3%. The rule is still met in NSW and the ACT, so the choice of the main group does not change.
- **Gaps in the record.** The column for web links to the evidence is empty for all 90 properties. In 30 rows, the note says that the footprint map missed a warehouse, although the map does show buildings there. Two NSW rows name a Victorian zone. The codes do not depend on these entries. Nine of the 90 properties are neighbours only of sites that were left out later.

The neighbour lists are the files `national_candidates_*_5km.csv`, made by `calculations/16_national_neighbours.py`. The sample was drawn by `calculations/23_stratified_90_audit_sample.py`. The coded audit sheet is `09_Stratified_90_Property_Audit_Sheet.csv`, the shares are calculated by `calculations/25_audit_90_merge_and_evaluate.py`, and the count with retail complexes is made by `calculations/34_post_review_checks.py`.

# S4. Satellite image processing

## Steps

Every data centre and neighbour was processed with the same code and in the same order.

1. **Images.** Sentinel-2 surface reflectance images from Collection 1 (Level-2A) were read from the open Earth Search catalogue (collection name `sentinel-2-c1-l2a`). Table S9 gives the three seasons.
2. **Scenes.** A scene was used if less than 30% of it was cloudy and if it covered the whole property. If no scene covered the whole property, one that covered at least 99% was accepted.
3. **One scene per date.** Each property was read from the one image tile with the most dates. If a date had more than one scene, the scene with the least cloud was used.
4. **Property outline.** The outline was converted to the coordinate system of the image. Pixels were read for the property and a margin of 40 m around it.
5. **Bands.** Blue, green, red and near-infrared bands were read at 10 m. The shortwave infrared band and the scene classification have pixels of 20 m and were resampled to 10 m by nearest neighbour.
6. **Reflectance.** Values were converted with the scale and offset stored inside each image file (0.0001 and −0.1 for this collection). A value of zero in any of the four 10 m bands was treated as missing. Negative reflectance was set to zero.
7. **Missing data and water.** Pixels classed as missing or defective were removed. Water was removed where the scene classification showed water, or where the water index (green − near-infrared) / (green + near-infrared) was above 0.10.
8. **Cloud.** Pixels classed as cloud, cloud shadow, thin cirrus or snow were removed, together with all pixels within two pixels (20 m) of them.
9. **Bright roofs.** Cloud masks often mistake bright metal roofs for cloud. A pixel was kept if it was classed as cloud on more than half of the usable dates, its blue reflectance was above 0.22, and its shortwave infrared reflectance was more than 0.85 times its blue reflectance. A pixel that looks like cloud on most dates is a roof and not a cloud.
10. **Pixel weights.** Each pixel was weighted by the exact share of it that lies inside the property.
11. **Clear dates.** A date was used for a property only if at least 90% of the property was clear on that date.
12. **Number of dates.** A property needed at least five clear dates in a summer and three in spring. A neighbour with fewer dates was left out of that season and listed in a file.
13. **Seasonal value.** The Normalised Difference Vegetation Index (NDVI) was calculated for each pixel and date, and the median over the clear dates was taken. The Enhanced Vegetation Index (EVI), used in one check, was treated in the same way.
14. **Green cover.** The median NDVI of each pixel was converted to a vegetation fraction, as below, and averaged over the property with the pixel weights.

**Table S9.** Seasons, clear dates needed and usable scenes in each region

| Season | Dates searched | Clear dates needed | Western Melbourne | Central Melbourne | Eastern Melbourne | Western Sydney | Inner Sydney | Wollongong | Canberra |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| Summer 2025–26 (main season) | 1 December 2025 to 28 February 2026 | 5 | 13 | 13 | 14 | 11 | 15 | 12 | 14 |
| Spring 2025 | 1 September to 30 November 2025 | 3 | 9 | 7 | 9 | 10 | 16 | 10 | 15 |
| Summer 2024–25 | 1 December 2024 to 28 February 2025 | 5 | 21 | 19 | 22 | 11 | 20 | 13 | 14 |

Note: A usable scene has less than 30% cloud over the whole scene. The number of clear dates at a given property is lower (Table S10).

## Vegetation fraction

The vegetation fraction, $f_v$, is given by Equation (S1), which is the same as Equation (1) of the article and follows Gutman and Ignatov (1998):

$$f_v = \frac{\text{NDVI} - \text{NDVI}_0}{\text{NDVI}_\infty - \text{NDVI}_0} \quad\quad\quad (S1)$$

Here $\text{NDVI}_0$ = 0.0376 is the value of bare surfaces and $\text{NDVI}_\infty$ = 0.8454 is the value of full vegetation. Section S6 explains how they were chosen. A roof can give a fraction slightly below 0% and dense lawn can give one near or above 100%. For this reason two forms of the average were kept:

- **For ranks**, the fraction was not limited. The rank then depends only on the mean NDVI of the property and does not depend on the two reference values.
- **For green cover in per cent**, the fraction of each pixel was limited to between 0% and 100% before averaging. This is the registered measure and is the one used in the article.

A second percentage measure limits the average of the property, and not each pixel, to between 0% and 100%. It is reported beside the first in Section S8 because some checks were calculated only in that form.

## Neighbours and clear dates at each site

Table S10 gives the number of neighbours used and the number of clear dates. Data centres had between seven and 13 clear dates in summer 2025–26, between five and 16 in spring 2025, and between six and 16 in summer 2024–25.

**Table S10.** Neighbours used and clear dates at each site

| Site | Eligible neighbours | Used, summer 2025–26 | Used, spring 2025 | Used, summer 2024–25 | Clear dates, summer 2025–26 | Clear dates, spring 2025 | Clear dates, summer 2024–25 |
|:---|---:|---:|---:|---:|---:|---:|---:|
| AWS MEL22 | 225 | 156 | 216 | 225 | 7 / 8 | 6 / 5 | 13 / 14 |
| Dataspace Noble Park North | 37 | 37 | 37 | 37 | 10 / 10 | 7 / 7 | 16 / 15 |
| Digital Realty MEL10 | 313 | 266 | 312 | 313 | 7 / 8 | 6 / 5 | 15 / 15 |
| Digital Realty MEL11 | 278 | 240 | 277 | 278 | 7 / 8 | 6 / 5 | 15 / 15 |
| Equinix ME1/ME2 | 14 | 14 | 14 | 14 | 10 / 11 | 5 / 5 | 16 / 17 |
| Equinix ME4 | 283 | 250 | 280 | 283 | 8 / 8 | 7 / 5 | 15 / 15 |
| Telstra Clayton | 65 | 65 | 63 | 65 | 10 / 10 | 6 / 6 | 14 / 15 |
| Vocus Mitcham | 10 | 10 | 10 | 10 | 10 / 10 | 6 / 6 | 16 / 17 |
| AirTrunk SYD1 | 45 | 45 | 45 | 45 | 11 / 10 | 7 / 6 | 7 / 7 |
| Dataspace Greystanes | 137 | 137 | 137 | 137 | 10 / 9 | 6 / 6 | 6 / 6 |
| Digital Realty SYD10 | 57 | 57 | 57 | 57 | 10 / 9 | 6 / 6 | 7 / 8 |
| Digital Realty SYD11 | 53 | 53 | 53 | 53 | 9 / 9 | 6 / 6 | 7 / 8 |
| Digital Realty SYD14 | 49 | 49 | 49 | 49 | 10 / 9 | 6 / 6 | 7 / 7 |
| Equinix SY3 | 55 | 55 | 55 | 55 | 12 / 13 | 16 / 16 | 16 / 16 |
| Equinix SY4/SY5 | 59 | 59 | 59 | 59 | 13 / 13 | 16 / 15 | 15 / 16 |
| Equinix SY6 | 62 | 62 | 62 | 62 | 9 / 9 | 7 / 7 | 7 / 7 |
| Equinix SY7 | 49 | 49 | 49 | 49 | 9 / 10 | 8 / 8 | 8 / 9 |
| CDC Fyshwick | 61 | 55 | 58 | 54 | 12 / 12 | 10 / 9 | 12 / 11 |
| Equinix CA1 | 20 | 20 | 20 | 20 | 13 / 13 | 8 / 8 | 11 / 12 |

Note: Neighbours are those with mapped buildings on at least 10% of the land. In the last three columns, the first number is the data centre and the second is the median of its neighbours.

In total, 1,543 property outlines were processed in each season: the 19 data centres, the two merged pairs and 1,522 neighbours. The neighbours are the 1,399 properties of the wider group within 5 km, and 123 properties between 5 km and 10 km from Vocus Mitcham, CDC Fyshwick or Equinix SY7. Those near CDC Fyshwick and Equinix SY7 are used in the land-age comparison. Some neighbours had too few clear dates in one season. There are 299 such cases, counted by site, neighbour and season: 264 in summer 2025–26, 27 in spring 2025 and eight in summer 2024–25. They concern 163 different properties, and none is a data centre. Most are in western Melbourne, where 147 of 661 neighbours fell short in summer 2025–26. All of these were measured in summer 2024–25, when the result was much the same (Section S8).

## Seasonal change

The seasonal change of a property is its green cover in spring 2025 minus its green cover in summer 2025–26. To compare regions, the change at a data centre was expressed relative to its neighbours: the change at the data centre minus the mean change of its neighbours, divided by the standard deviation of the change among them.

Areas and distances were calculated in the national map projections GDA2020 / MGA Zone 55 for Victoria and the ACT and Zone 56 for NSW. The image code is `calculations/s2_extractor.py`, with the cloud, water and roof rules in `calculations/analysis_inference.py`. The images for the three seasons are processed by `calculations/30_gate5_extract_s2.py`. The values for each property are in `gate5_sentinel2_parcel_medians.csv`, and the cases with too few dates are in `gate5_dropped_low_date_parcels.csv`.

# S5. Tree canopy data

A vegetation index cannot separate trees from grass. Tree canopy was therefore taken from three open government maps, which cover 11 of the 19 sites. Table S11 describes them.

**Table S11.** Tree canopy maps used in the study

| Map | Sites | Source of the map | Map unit | Minimum map coverage of a property |
|:---|---:|:---|:---|:---|
| NSW Urban Tree Canopy, Greater Sydney, 2022 | 8 | Aerial images | Census mesh block, split by land use | 70% |
| ACT canopy cover by block, 2020 | 2 | Airborne laser scanning (LiDAR) | Land block | 70% |
| City of Melbourne tree canopies, 2021 | 1 (ME1/ME2) | Aerial images with several colour bands | Outline of each tree crown | 80% of the property inside the city boundary |

For each property, the canopy share was the average of the map units that overlap it, weighted by the area of overlap. A neighbour was kept only if enough of it was covered by the map, as shown in the table. In Greater Sydney, only map units with an industrial or commercial land use or zone were used, so that parks and streets were left out. In the City of Melbourne, overlapping tree crowns were joined first, so that no area was counted twice. The lowest map coverage of any property used was 82.6%.

The number of neighbours with canopy data differs slightly from the number with green cover, because the canopy maps do not depend on clear images and do not reach every property. The numbers are in Section S7.

Five points describe these data.

- **Coverage.** There is no canopy map for the seven Melbourne sites outside the City of Melbourne or for Equinix SY7 in Wollongong. The canopy result says nothing about them.
- **Method.** Only the ACT map comes from airborne laser scanning (LiDAR). The publishers of the Sydney and Melbourne maps describe them as based on aerial images.
- **Map units.** The Sydney map gives one value for each small census block (mesh block) and not for each property. Properties in the same block share one value. For example, the 49 neighbours of SYD14 have only 14 different values. SYD10 and SYD11 lie in the same block and have the same value (4.28%). The value for SYD1 (19.80%) includes trees along a creek beside the site. The canopy values are therefore less independent than their number suggests.
- **Dates.** The maps date from 2020 to early 2023 (the Sydney images were taken from October 2022 to February 2023), and the satellite images from 2024 to 2026. The land of SYD14 was first built on in 2021, so any recent planting there is missing. A newer NSW map for 2024–25 was released in July 2026 and has not been used.
- **Status.** The registered protocol names tree canopy as a second outcome but sets no test or decision rule for it. The canopy results are exploratory.

The canopy shares are calculated by `calculations/31_gate5_extract_lidar_canopy.py`. The values for each property are in `gate5_lidar_woody_canopy.csv`, and a summary for each site is in `gate5_lidar_summary.json`. The word "lidar" in these file names is historical and does not describe the source of the Sydney and Melbourne maps.

# S6. Validation against reference data

The satellite estimates were tested in three cities at industrial places outside the study. All tests were completed before vegetation was measured at any study property. Table S12 gives every registered test with its threshold and outcome, including the tests that were not met or not done.

**Table S12.** Validation tests, thresholds and outcomes

| Test | Places | Reference | Measure | Threshold | Result | Outcome |
|:---|---:|:---|:---|:---|:---|:---|
| Melbourne, held-out properties | 19 | 2019 infrared aerial image, 25 cm | Mean error | Within ±3.0 pp | −0.52 pp | Met |
|  |  |  | Root mean square error | No more than 5.0 pp | 1.845 pp | Met |
|  |  |  | Rank correlation | None registered | 0.846 | Reported only |
| Melbourne, old and new image collections | 37 | Same properties and summer (2019–20) in both collections | Mean absolute difference | No more than 1.5 pp | 0.66 pp | Met |
|  |  |  | Root mean square difference | No more than 2.5 pp | 0.89 pp | Met |
|  |  |  | 95% limits of agreement | Within ±4.0 pp | −1.23 to +1.97 pp | Met |
| Sydney, registered reference | 60 | NSW 2022 tree canopy | Rank correlation | At least 0.80 | 0.775 | **Not met** |
| Sydney, substituted reference | 60 | NSW 2022 map of all vegetation | Rank correlation | At least 0.80 | 0.825 | Met on a reference that was not registered for this threshold |
|  |  |  | Mean error; root mean square error | None registered | +0.52 pp; 3.01 pp | Reported only |
| Canberra, all sampled blocks | 20 | ACT 2020 tree canopy (LiDAR) | Rank correlation | At least 0.80 | 0.738 | **Not met** |
|  |  |  | Root mean square error | No more than 5.0 pp | 11.11 pp | **Not met** |
| Canberra, built blocks only | 10 | ACT 2020 tree canopy (LiDAR) | Rank correlation | At least 0.80 | 0.879 | Met, but the split was not registered |
|  |  |  | Root mean square error | No more than 5.0 pp | 4.21 pp | Met, but the split was not registered |
| Melbourne, hand-labelled points | 1,000 and 500 | Points labelled by two authors | Agreement between labellers (κ); accuracy | At least 0.85; at least 90% | Not done | **Not done** |
| Sydney, hand-labelled points | 20 | 200 points on open aerial photographs | Rank correlation | At least 0.80 | Not done | **Not done** |
| Canberra, hand-labelled points | 20 | 200 points on open aerial photographs | Rank correlation; root mean square error | At least 0.80; no more than 5.0 pp | Not done | **Not done**; replaced by the ACT tree canopy map above |

Note: The thresholds "At least 0.80" and "No more than 5.0 pp" for Canberra were registered for hand-labelled points. They are applied here to the tree canopy map that replaced those points.

## Melbourne

The Melbourne test used the 65 industrial and commercial-industrial properties of at least 1 ha in the City of Melbourne. Five data centres and 23 properties that could serve as neighbours in the study were removed, which left 37. They were split at random within zone groups (seed 20190203) into 18 for calibration and 19 for testing.

The reference is an infrared aerial image taken on 2 and 3 February 2019. The city's web page gives a pixel size of 20 cm, but the file itself has pixels of 25 cm. A pixel was counted as green if its NDVI was at least 0.12 and it met three brightness rules that remove shadow and painted surfaces. The satellite images are from 1 January to 15 March 2019. The number of clear dates ranged from five to 18 at the calibration properties and from three to 18 at the test properties. One test property had fewer than five.

The cut-off of 0.12 was a choice. Table S13 shows that the thresholds are met at every cut-off from 0.08 to 0.18. This check was made with the fitted pair of reference values described below.

**Table S13.** Melbourne test with other cut-offs for green pixels in the infrared image

| NDVI cut-off in the infrared image | Mean error (pp) | Root mean square error (pp) | Rank correlation |
|:---|---:|---:|---:|
| 0.08 | −0.53 | 2.06 | 0.886 |
| 0.10 | +0.09 | 1.74 | 0.881 |
| 0.12 | +0.62 | 1.77 | 0.846 |
| 0.15 | +1.35 | 2.21 | 0.835 |
| 0.18 | +2.00 | 2.81 | 0.830 |

The study uses the newer image collection, but the 2019 images were available only in the older one. The two were compared at all 37 properties for summer 2019–20, when both exist. The agreement met all three registered limits with the pair of reference values used in the study, and also with the fitted pair (mean absolute difference 0.92 pp, root mean square difference 1.31 pp, limits −1.75 to +2.92 pp). In the older collection, four of the 19 test properties had only three or four clear dates.

Tree canopy alone is a different quantity from green cover. Across the 37 Melbourne properties, the rank correlation between satellite NDVI and mapped tree canopy in 2019 was 0.614. For the infrared image it was 0.805.

## An error found and corrected

The first comparison of the two image collections showed a mean difference of −6.48 pp. The cause was in the catalogue and not in the images. The catalogue listed an offset of −0.1 for older images whose files had already been corrected, so the offset was applied twice. The code was changed to read the scale and offset from inside each image file. All results in the article use the corrected code.

## Sydney

The Sydney test began with 6,119 census blocks. Of these, 337 were industrial, compact, between 1 ha and 15 ha, and away from known data centres. The nearest of the 58 known data centre outlines in NSW is 5.22 km from any of them. Sixty were drawn at random (seed 20270226). The satellite images are from October to February in 2021–22 and 2022–23, and every block had at least eight clear dates (median 11.5).

The registered reference was the NSW tree canopy map, and the registered threshold was a rank correlation of at least 0.80. The result was 0.775, so **the threshold was not met**. The same script also compared the satellite estimates with the map of all vegetation from the same NSW data. This map includes grass and shrubs and is closer to what the satellite measures. The rank correlation was 0.825. The study relies on this second comparison. It was not the registered one, so this is a departure from the registered protocol.

## Canberra

The Canberra test began with 28 industrial blocks that are not neighbours of any study site, and 20 were drawn at random (seed 20270227). The images are from the summers of 2019–20 and 2020–21, with 12 to 15 clear dates per block. The registered reference was a set of hand-labelled points on aerial photographs. This was not done, and the ACT tree canopy map was used instead.

Across all 20 blocks, **neither threshold was met**. Ten of the 20 blocks have few or no buildings (at most 5.7% of the land) and are mostly open grass, which the satellite counts as green and the tree map does not. On the ten built blocks, both thresholds were met. The split into built and other blocks was not registered. It supports the use of the method on built industrial land, but it does not show that the method is accurate on open grassland. The ranking of the 20 blocks was stable between 2020 and summer 2025–26 (rank correlation 0.925).

An index of greenness from ordinary colour photographs was also tried on ACT images from December 2025. The images had gaps, eucalypts were missed and a green roof was counted as vegetation, so the index was not used.

## Choice of the two reference values

The registered plan was to set the NDVI of bare surfaces and of full vegetation from the calibration properties alone. The values used in the study were set in another way. The bare value is the median NDVI at the calibration properties with less than 2% green cover in the infrared image. The value for full vegetation is the median of the park patches that were at least 80% green in that image. Table S14 shows that two of the four patches qualified.

**Table S14.** Park patches considered for the value of full vegetation

| Park patch | Green share in the infrared image (%) | Mean NDVI | Used |
|:---|---:|---:|---:|
| Fitzroy Gardens, tree canopy | 99.94 | 0.885 | Yes |
| Flagstaff Gardens, tree canopy | 96.80 | 0.806 | Yes |
| Royal Park, sports oval | 72.54 | 0.498 | No |
| Carlton Gardens | 0.00 | 0.018 | No |

Table S15 compares the pair used in the study with three other pairs on the 19 test properties. All four meet the Melbourne thresholds.

**Table S15.** Melbourne test with four pairs of reference values

| How the pair was set | NDVI, bare surface | NDVI, full vegetation | Mean error (pp) | Mean absolute error (pp) | Root mean square error (pp) | Pearson correlation |
|:---|---:|---:|---:|---:|---:|---:|
| **Used in the study:** bare calibration surfaces and the mean of two parks | 0.0376 | 0.8454 | −0.52 | 1.37 | 1.845 | 0.934 |
| Best fit to the calibration properties | 0.0750 | 0.6000 | +0.62 | 1.26 | 1.765 | 0.948 |
| Straight-line regression on the calibration properties | 0.0163 | 0.8098 | +1.20 | 1.82 | 2.298 | 0.914 |
| Bare calibration surfaces and the 90th percentile of the two parks | 0.0376 | 0.8801 | −0.82 | 1.50 | 1.992 | 0.934 |

The final choice was made **after the Sydney comparison had been seen**. In Sydney, the pair used in the study gave a mean error of +0.52 pp and a root mean square error of 3.01 pp. The fitted pair gave +3.32 pp and 5.83 pp. The Sydney errors are therefore not an independent test of the chosen pair. The choice does not affect any rank or *p*-value, and it changes the median difference between data centres and neighbours only from +1.64 pp to +1.57 pp.

## Hand-labelled points

The registered protocol included three sets of points to be labelled by people: 1,000 calibration points and 500 test points in Melbourne, 200 points on 20 blocks in Sydney, and 200 points on 20 blocks in Canberra. None was done. The 500 Melbourne test points were drawn and are kept, without labels, in `check1_foldB_500pt_sample.csv`. The accuracy of the infrared reference itself has therefore not been confirmed by people.

The tests are run by `calculations/26_gate4_check1_melbourne.py`, `calculations/27_gate4_check2_sydney.py` and `calculations/28_gate4_check3_canberra.py`. The results are in the files whose names begin with `check1_`, `check2_` and `check3_`.

# S7. Results by site

Table S16 gives the main results for each data centre. Green cover is for summer 2025–26. Fourteen of the 19 data centres were greener than the median of their neighbours, and five were less green: SYD11, SYD14, SY3, SY4/SY5 and SY6. The mean of the 19 differences is +4.68 pp. It is well above the median of +1.64 pp because three sites have large differences: Vocus Mitcham, Dataspace Noble Park North and Equinix SY7.

Seven of the 11 sites with canopy maps rank in the lowest 11% of their neighbours for tree canopy: ME1/ME2, Greystanes, SYD14, SY4/SY5, SY6, Fyshwick and CA1. Three rank above the middle: SYD1, SYD10 and SYD11.

**Table S16.** Green cover and tree canopy at each data centre and its neighbours

| Site | State | Neighbours | Data centre green cover (%) | Neighbour median (%) | Difference (pp) | Rank, summer 2025–26 | Rank, spring 2025 | Rank, summer 2024–25 | Data centre canopy (%) | Neighbour median canopy (%) | Canopy difference (pp) | Canopy rank |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AWS MEL22 | VIC | 156 | 10.58 | 4.93 | +5.64 | 92.31 | 89.35 | 94.22 | n/a | n/a | n/a | n/a |
| Dataspace Noble Park North | VIC | 37 | 24.50 | 9.11 | +15.39 | 100.00 | 97.30 | 100.00 | n/a | n/a | n/a | n/a |
| Digital Realty MEL10 | VIC | 266 | 8.84 | 4.49 | +4.35 | 80.45 | 70.51 | 83.07 | n/a | n/a | n/a | n/a |
| Digital Realty MEL11 | VIC | 240 | 6.48 | 5.01 | +1.47 | 63.33 | 61.01 | 67.63 | n/a | n/a | n/a | n/a |
| Equinix ME1/ME2 | VIC | 14 | 6.17 | 5.79 | +0.38 | 57.14 | 50.00 | 64.29 | 0.07 | 2.39 | −2.32 | 0.0 |
| Equinix ME4 | VIC | 250 | 6.98 | 5.48 | +1.51 | 68.40 | 72.86 | 67.84 | n/a | n/a | n/a | n/a |
| Telstra Clayton | VIC | 65 | 8.60 | 6.96 | +1.64 | 61.54 | 61.90 | 60.00 | n/a | n/a | n/a | n/a |
| Vocus Mitcham | VIC | 10 | 41.24 | 7.86 | +33.38 | 100.00 | 90.00 | 100.00 | n/a | n/a | n/a | n/a |
| AirTrunk SYD1 | NSW | 45 | 12.53 | 8.33 | +4.20 | 82.22 | 82.22 | 80.00 | 19.80 | 5.51 | +14.29 | 100.0 |
| Dataspace Greystanes | NSW | 137 | 17.76 | 8.23 | +9.53 | 89.05 | 88.32 | 89.78 | 2.37 | 5.85 | −3.48 | 5.1 |
| Digital Realty SYD10 | NSW | 57 | 13.33 | 9.54 | +3.79 | 75.44 | 73.68 | 84.21 | 4.28 | 3.06 | +1.22 | 67.5 |
| Digital Realty SYD11 | NSW | 53 | 7.76 | 9.54 | −1.78 | 43.40 | 47.17 | 41.51 | 4.28 | 3.15 | +1.13 | 63.2 |
| Digital Realty SYD14 | NSW | 49 | 6.10 | 8.73 | −2.63 | 36.73 | 32.65 | 34.69 | 2.01 | 4.28 | −2.27 | 4.1 |
| Equinix SY3 | NSW | 55 | 1.55 | 9.06 | −7.51 | 5.45 | 5.45 | 5.45 | 5.73 | 6.49 | −0.76 | 34.5 |
| Equinix SY4/SY5 | NSW | 59 | 6.18 | 8.55 | −2.37 | 27.12 | 23.73 | 20.34 | 1.64 | 6.41 | −4.77 | 1.7 |
| Equinix SY6 | NSW | 62 | 9.70 | 10.78 | −1.09 | 45.16 | 43.55 | 41.94 | 3.46 | 10.24 | −6.78 | 10.5 |
| Equinix SY7 | NSW | 49 | 27.46 | 12.61 | +14.85 | 81.63 | 81.63 | 81.63 | n/a | n/a | n/a | n/a |
| CDC Fyshwick | ACT | 55 | 13.31 | 5.52 | +7.79 | 85.45 | 81.03 | 77.78 | 0.00 | 0.92 | −0.92 | 3.3 |
| Equinix CA1 | ACT | 20 | 7.22 | 6.80 | +0.43 | 55.00 | 65.00 | 60.00 | 0.42 | 3.52 | −3.10 | 5.0 |
| **All sites: median (cover, difference) or mean (rank)** |  |  | 8.84 | 8.23 | +1.64 | 65.8 | 64.1 | 66.0 | 2.37 | 4.28 | −2.27 | 26.8 |

Notes: "n/a" means that no open canopy map covers the site. The number of neighbours is for green cover in summer 2025–26. Neighbours for canopy are in Table S18. In the last row, the median of the neighbours is the median of the 19 (or 11) site medians, so the median difference is not the difference between the two medians.

Table S17 gives further values for each site. The seasonal change is explained in Section S4. The wider group includes neighbours identified only by satellite evidence of settlement.

**Table S17.** Further results for each data centre

| Site | Building cover (%) | Mean NDVI | Difference, spring 2025 (pp) | Difference, summer 2024–25 (pp) | Spring minus summer (pp) | Standardised seasonal change | Rank, wider group | Difference, wider group (pp) |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| AWS MEL22 | 20 | 0.1178 | +6.87 | +6.86 | +1.71 | −0.206 | 91.26 | +5.61 |
| Dataspace Noble Park North | 31 | 0.2353 | +19.13 | +14.23 | +4.42 | +0.783 | 100.00 | +15.13 |
| Digital Realty MEL10 | 40 | 0.0933 | +3.21 | +4.53 | −0.08 | −0.865 | 80.82 | +4.56 |
| Digital Realty MEL11 | 47 | 0.0754 | +1.35 | +1.38 | +0.91 | −0.479 | 63.08 | +1.48 |
| Equinix ME1/ME2 | 56 | 0.0714 | +1.29 | +2.09 | +1.35 | +0.631 | 57.14 | +0.38 |
| Equinix ME4 | 27 | 0.0819 | +3.19 | +1.32 | +2.76 | +0.186 | 66.90 | +1.51 |
| Telstra Clayton | 50 | 0.0904 | +2.29 | +1.86 | +1.90 | +0.091 | 58.11 | +1.26 |
| Vocus Mitcham | 23 | 0.3649 | +36.90 | +32.53 | +3.85 | +0.665 | 100.00 | +33.38 |
| AirTrunk SYD1 | 31 | 0.1267 | +4.65 | +5.64 | +2.53 | +0.843 | 81.25 | +3.44 |
| Dataspace Greystanes | 24 | 0.1795 | +11.36 | +10.29 | +3.61 | +0.581 | 88.89 | +9.32 |
| Digital Realty SYD10 | 43 | 0.1276 | +3.25 | +5.35 | +0.58 | −0.237 | 73.44 | +3.72 |
| Digital Realty SYD11 | 50 | 0.0850 | −2.14 | −2.04 | +1.15 | −0.040 | 40.00 | −2.04 |
| Digital Realty SYD14 | 0 | 0.0696 | −3.36 | −3.68 | +0.77 | −0.440 | 32.76 | −3.17 |
| Equinix SY3 | 84 | 0.0242 | −7.33 | −6.62 | +0.93 | −0.133 | 6.90 | −7.59 |
| Equinix SY4/SY5 | 60 | 0.0553 | −3.75 | −2.59 | +0.71 | −0.535 | 26.76 | −2.71 |
| Equinix SY6 | 31 | 0.0978 | −1.25 | −1.72 | +2.16 | +0.084 | 43.24 | −1.26 |
| Equinix SY7 | 2 | 0.2523 | +15.19 | +16.28 | +1.02 | +0.001 | 77.97 | +14.03 |
| CDC Fyshwick | 48 | 0.1408 | +8.92 | +6.73 | +2.18 | −0.292 | 85.00 | +7.74 |
| Equinix CA1 | 14 | 0.0936 | +0.89 | +0.97 | +3.73 | −0.062 | 52.17 | 0.00 |

Note: The building cover of 0% at SYD14 and 2% at SY7 is an error in the footprint map, which misses these buildings. The two sites are left out of the building cover comparison in Section S8.

Table S18 gives the canopy map and the number of neighbours at the 11 sites. It also shows low vegetation, up to 3 m tall, which only the NSW map records.

**Table S18.** Canopy maps, neighbours and low vegetation at the 11 sites with canopy data

| Site | Canopy map | Neighbours | Different canopy values among neighbours | Data centre low vegetation (%) | Neighbour median low vegetation (%) | Difference (pp) |
|:---|:---|---:|---:|---:|---:|---:|
| Equinix ME1/ME2 | City of Melbourne 2021 | 12 | 12 | n/a | n/a | n/a |
| AirTrunk SYD1 | NSW 2022 | 45 | 25 | 12.54 | 9.86 | +2.68 |
| Dataspace Greystanes | NSW 2022 | 137 | 72 | 12.45 | 7.27 | +5.18 |
| Digital Realty SYD10 | NSW 2022 | 57 | 20 | 12.15 | 13.50 | −1.35 |
| Digital Realty SYD11 | NSW 2022 | 53 | 20 | 12.15 | 15.09 | −2.94 |
| Digital Realty SYD14 | NSW 2022 | 49 | 14 | 9.71 | 15.09 | −5.38 |
| Equinix SY3 | NSW 2022 | 55 | 34 | 4.77 | 1.69 | +3.08 |
| Equinix SY4/SY5 | NSW 2022 | 58 | 36 | 3.40 | 1.56 | +1.84 |
| Equinix SY6 | NSW 2022 | 62 | 40 | 4.03 | 3.41 | +0.62 |
| CDC Fyshwick | ACT 2020 | 61 | 56 | n/a | n/a | n/a |
| Equinix CA1 | ACT 2020 | 20 | 20 | n/a | n/a | n/a |

The values are in `gate5_site_profiles.csv`, made by `calculations/32_gate5_full_inference_and_sensitivities.py`. The low vegetation values are in `gate5_lidar_summary.json`.

## Images of the 19 sites

Figure S1 shows each data centre from above, with the green cover of each pixel below it. It uses the same satellite images, dates and cloud rules as the main measurement. The images were cut after the analysis, for illustration only, and change no result. When green cover was calculated again from these images, it matched the values in Table S16 at every site. The script is `calculations/39_extract_image_examples.py`.

![**Figure S1.** The 19 data centres in Sentinel-2 images, summer 2025–26 (upper image of each pair), and the green cover of each pixel (lower image). Sites are ordered by rank within Victoria, the ACT and New South Wales. Red lines show property boundaries. Grey areas had no clear image. "Digital R." is Digital Realty, and "Noble Pk" is Noble Park North. Source: Authors' own work; contains modified Copernicus Sentinel data 2025–2026.](figures/Figure_S1_images_of_all_19_data_centres.png){width=24cm}

# S8. Robustness and diagnostic checks

## The test

Each data centre was ranked among its neighbours, with ties counted as half. The test statistic is the mean rank over all sites. In each of 10,000 random draws, one neighbour was picked for each data centre, all at once and with no property used twice, and was ranked against the remaining neighbours of that site. The *p*-value is the share of draws whose mean rank is at least as far from 50 as the observed mean. The equal-weight version first averages the ranks of each operator and then averages the eight operators.

## All checks

Table S19 gives every check. The registered label is the name used in the registered protocol and is not a section number of this document. "Site rules" marks checks on which sites are included that are set out in the protocol or in the decision record filed with it. "Not named in protocol" marks checks that were reported but are not listed there.

**Table S19.** Results of all checks on green cover, and the building cover comparison

| Check | Registered label | Sites | Mean rank | Chance range | *p* | Equal-weight operator rank | *p* (operator) | Median difference, limited by pixel (pp) | Median difference, limited by property (pp) |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| All sites, summer 2025–26 (main test) | Main test | 19 | 65.8 | 36.3 to 63.2 | 0.0221 | 78.1 | 0.0008 | +1.64 | +2.55 |
| Spring 2025 | S1 | 19 | 64.1 | 36.8 to 63.7 | 0.0384 | 75.4 | 0.0029 | +3.19 | +3.85 |
| Summer 2024–25 | S1 | 19 | 66.0 | 36.7 to 63.2 | 0.0175 | 77.2 | 0.0012 | +2.09 | +2.65 |
| Any building or built-up evidence (wider group of neighbours) | S3 | 19 | 64.5 | 36.8 to 63.4 | 0.0316 | 76.9 | 0.0010 | +1.51 | +2.52 |
| Adjoining properties merged | S4 | 17 | 66.3 | 35.9 to 63.5 | 0.0215 | 77.9 | 0.0012 | n/a | +2.77 |
| Only the 15 sites first rated as likely to meet the rules | Not named in protocol | 15 | 72.0 | 35.0 to 64.9 | 0.0034 | 78.5 | 0.0016 | +3.79 | +4.76 |
| Industrial zones only (C2Z and E3 sites left out) | Site rules | 15 | 65.8 | 35.5 to 64.6 | 0.0325 | 75.1 | 0.0054 | +1.64 | +2.55 |
| Three Victorian sites added after the first shortlist left out | Site rules | 16 | 62.2 | 35.8 to 64.4 | 0.0989 | 74.1 | 0.0086 | +1.49 | +2.43 |
| Victoria only | D4 | 8 | 77.9 | 29.7 to 70.3 | 0.0061 | 81.4 | 0.0029 | +2.99 | +3.90 |
| New South Wales only | D4 | 9 | 54.0 | 30.7 to 69.0 | 0.6835 | 65.7 | 0.1943 | −1.09 | −1.26 |
| Newer land, neighbours of similar land age | D1 | 10 | 74.9 | 31.0 to 69.6 | 0.0093 | 82.6 | 0.0036 | +2.45 | +4.03 |
| Newer land, all neighbours | D1 | 10 | 70.9 | 32.0 to 67.8 | 0.0204 | 79.0 | 0.0052 | +4.00 | +5.01 |
| Newer land, registered definition, neighbours of similar land age | D1 | 8 | 80.8 | 30.1 to 70.9 | 0.0027 | 87.5 | 0.0009 | n/a | +4.99 |
| Older industrial land, all neighbours | D1 | 9 | 60.1 | 30.5 to 69.6 | 0.3220 | 73.5 | 0.0533 | +0.43 | +1.21 |
| All sites, neighbours of similar land age | D1 | 19 | 69.2 | 36.1 to 64.0 | 0.0059 | 82.5 | 0.0001 | n/a | +3.48 |
| Sites of at least 2 ha | D2 | 6 | 75.1 | 26.5 to 73.5 | 0.0349 | 77.6 | 0.0238 | +2.92 | +3.99 |
| Ten neighbours closest in size | D3 | 19 | 61.6 | 36.3 to 64.3 | 0.1042 | 76.2 | 0.0055 | n/a | +2.40 |
| Second vegetation index (EVI) | D3 | 19 | 69.0 | 36.3 to 63.1 | 0.0049 | 80.3 | 0.0002 | n/a | +0.023 |
| Fitted instead of chosen reference values | D3 | 19 | 65.8 | 36.3 to 63.2 | 0.0221 | 78.1 | 0.0008 | +1.57 | n/a |
| Green share of land without buildings | Not named in protocol | 19 | 58.0 | 36.7 to 63.1 | 0.2271 | 70.2 | 0.0209 | n/a | +3.22 |
| Building cover | Outcome registered, no test | 17 | 38.2 | 36.2 to 64.1 | 0.1003 | 32.8 | 0.0593 | n/a | −4.70 |

Notes: "n/a" means that the measure was not calculated. The two forms of the median difference are explained in Section S4. The EVI difference is in index units and not in percentage points. Fitted reference values change the size of the difference but not the ranks, so the test is the same as in the main row. The green share of land without buildings is green cover divided by the share of the property not covered by buildings. The building cover difference is in percentage points of land.

The mean rank for green cover is above 50 in every row. The chance range is not exceeded in five rows on green cover: without the three added Victorian sites, in NSW alone, on older industrial land, with the ten neighbours closest in size, and for the green share of land without buildings. The building cover comparison is also inside its chance range. These results do not show that there is no difference. The smallest difference that these smaller groups could detect was not calculated.

The registered protocol fixed the wording for each possible outcome. The main result lies outside the chance range, but the median difference is below 5 pp. The registered wording for this case is "a small or structurally sensitive difference close to satellite measurement uncertainty".

Three rows need more detail.

- **Adjoining properties merged.** MEL10 and MEL11 were merged, and so were SYD10 and SYD11. The merged properties were compared with neighbours between half and twice their joint size, taken from the neighbours already found for these sites and the ones beside them. This gave 204 and 46 neighbours.
- **Building cover.** SYD14 and SY7 were left out because the footprint map misses their buildings. They were kept in the row on land without buildings, where the same error makes their share of open ground too large and the green share too low.
- **Closest in size.** Each data centre was compared only with the ten neighbours closest to it in area.

## Leaving out one operator or one state

Table S20 repeats the main test without each operator and without each state or territory. **These runs used 2,000 random draws each, and not the 10,000 used in the main test.** Their *p*-values are therefore less precise.

**Table S20.** Main test without one operator, state or territory

| Sites left out | Sites | Mean rank | Chance range | *p* | Equal-weight operator rank | *p* (operator) | Median difference, limited by property (pp) |
|:---|---:|---:|---:|---:|---:|---:|---:|
| No operator or state left out | 19 | 65.8 | 36.3 to 63.2 | 0.0221 | 78.1 | 0.0008 | +2.55 |
| AWS left out | 18 | 64.3 | 36.8 to 63.6 | 0.0335 | 76.0 | 0.0025 | +2.43 |
| AirTrunk left out | 18 | 64.9 | 36.2 to 63.6 | 0.0375 | 77.5 | 0.0015 | +2.43 |
| CDC left out | 18 | 64.7 | 36.5 to 63.0 | 0.0330 | 77.0 | 0.0020 | +2.43 |
| Dataspace left out | 17 | 62.4 | 36.1 to 64.4 | 0.0910 | 75.7 | 0.0090 | +2.31 |
| Digital Realty left out | 14 | 67.9 | 34.5 to 65.4 | 0.0190 | 80.7 | 0.0005 | +3.99 |
| Equinix left out | 12 | 75.8 | 33.7 to 66.6 | 0.0015 | 82.3 | 0.0010 | +5.35 |
| Telstra left out | 18 | 66.0 | 35.9 to 63.1 | 0.0200 | 80.4 | 0.0005 | +3.65 |
| Vocus left out | 18 | 63.9 | 35.8 to 64.2 | 0.0580 | 74.9 | 0.0035 | +2.43 |
| Australian Capital Territory left out | 17 | 65.3 | 35.7 to 63.8 | 0.0325 | 76.9 | 0.0010 | +2.55 |
| New South Wales left out | 10 | 76.4 | 31.1 to 68.8 | 0.0040 | 81.6 | 0.0030 | +3.90 |
| Victoria left out | 11 | 57.0 | 32.6 to 67.5 | 0.4190 | 70.3 | 0.0720 | +1.21 |

The mean rank stays above 50 in every run. With all sites weighted equally, it falls inside the chance range when Dataspace, Vocus or Victoria is left out. With operators weighted equally, it falls inside the chance range only when Victoria is left out.

## States and seasonal change

Table S21 compares Victoria and NSW. The registered protocol treats this comparison as a description and not as a test. The intervals come from 10,000 bootstrap draws of the sites in each state.

**Table S21.** Victoria and New South Wales compared

| Measure | Victoria (8 sites) | New South Wales (9 sites) | Victoria minus New South Wales | 95% interval |
|:---|---:|---:|---:|---:|
| Mean green cover rank | 77.9 | 54.0 | +23.87 | +2.96 to +45.59 |
| Mean difference from neighbours (pp) | +7.97 | +1.89 | +6.08 | −1.59 to +15.35 |
| Mean standardised seasonal change | +0.10 | +0.01 | +0.09 | −0.40 to +0.54 |

The difference in rank is positive and its interval does not include zero. The interval for the difference in percentage points does include zero. The two ACT sites are reported one by one. At CDC Fyshwick, green cover was 13.31% against a neighbour median of 5.52% (rank 85.45). At Equinix CA1 it was 7.22% against 6.80% (rank 55.0).

The standardised change from spring to summer has a median of −0.04 across the 19 sites, and the interval for the state difference includes zero. Data centres lost about as much green cover between spring and summer as their neighbours did. There is no sign that they stayed greener through summer.

## Land age

Ten sites stand on land first built on in 2006 or later, and nine on land first built on before 2000. Table S22 lists the ten newer sites and the number of neighbours whose land was first built on within ten years of theirs. If too few were found within 5 km, the search was widened to 10 km.

**Table S22.** Data centres on newer land and their neighbours of similar land age

| Site on newer land | Land first built on | Opening year | Within five years | Neighbours of similar land age | Search distance (km) |
|:---|---:|---:|---:|---:|---:|
| AWS MEL22 | 2021 | 2023 | Yes | 32 | 5 |
| Digital Realty MEL10 | 2008 | 2012 | Yes | 140 | 5 |
| Digital Realty MEL11 | 2010 | 2013 | Yes | 107 | 5 |
| Equinix ME4 | 2010 | 2012 | Yes | 91 | 5 |
| AirTrunk SYD1 | 2018 | 2017 | Yes | 17 | 5 |
| Digital Realty SYD10 | 2006 | 2012 | No | 26 | 5 |
| Digital Realty SYD11 | 2018.5 | 2018 | Yes | 27 | 5 |
| Digital Realty SYD14 | 2021.5 | 2021 | Yes | 11 | 5 |
| Equinix SY7 | 2006 | 2013 | No | 3 | 10 |
| CDC Fyshwick | 2013 | 2014 | Yes | 19 | 10 |

Two sites have a gap of more than five years between the land being developed and the data centre opening. They do not meet the registered definition of a newer site, which is one that opened within five years. Table S19 gives the result with and without them. Without them, the mean rank is 80.8. The result for newer land depends on few neighbours at some sites, most of all at SY7, which has three.

## Green cover and canopy at the same sites

The main test uses 19 sites and the canopy comparison uses 11. Table S23 gives both measures for the same sites, so that a difference between them cannot come from the choice of sites. These checks were added after registration.

**Table S23.** Green cover, tree canopy and low vegetation at the same sites

| Measure | Sites included | Sites | Mean rank | Chance range | *p* | Equal-weight operator rank | *p* (operator) | Median difference, limited by property (pp) |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| Green cover, summer 2025–26 | 11 with canopy maps | 11 | 54.7 | 32.4 to 67.3 | 0.5947 | 69.3 | 0.0820 | +0.48 |
| Green cover, spring 2025 | 11 with canopy maps | 11 | 53.9 | 32.7 to 67.2 | 0.6609 | 68.1 | 0.1048 | +0.75 |
| Green cover, summer 2024–25 | 11 with canopy maps | 11 | 54.5 | 32.7 to 67.1 | 0.6194 | 67.9 | 0.1026 | +1.01 |
| Green cover, summer 2025–26 | 8 without canopy maps | 8 | 81.0 | 29.8 to 70.2 | 0.0014 | 83.5 | 0.0006 | +6.49 |
| Tree canopy taller than 3 m | 11 with canopy maps | 11 | 26.8 | 32.9 to 67.0 | 0.0064 | 32.7 | 0.1182 | −2.27 |
| Tree canopy taller than 3 m | 6 not run by Equinix | 6 | 40.5 | 27.2 to 73.1 | 0.4287 | 38.3 | 0.3937 | +0.10 |
| Tree canopy taller than 3 m | 8 in Greater Sydney | 8 | 35.8 | 30.1 to 70.2 | 0.1743 | 41.4 | 0.4995 | −1.52 |
| Low vegetation up to 3 m | 8 in Greater Sydney | 8 | 57.8 | 29.9 to 69.9 | 0.4473 | 63.3 | 0.2820 | +1.23 |

At the 11 sites with canopy maps, green cover was close to that of the neighbours, and tree canopy was lower. The higher green cover in the main result comes largely from the eight sites without a canopy map. In Greater Sydney alone, the canopy difference is inside the chance range. With operators weighted equally, the canopy result for all 11 sites is also inside the chance range (*p* = 0.1182).

The canopy result depends on the sites of the largest operator. Equinix runs five of the 11 sites and four of the seven with the lowest ranks. Without them the mean rank is 40.5, inside the chance range. When any other operator is left out, the mean rank stays below the chance range (19.5 to 29.2, *p* from 0.0005 to 0.0244).

## Sites run by the same operator

The random draws treat the sites as independent. If sites of the same operator resemble each other, the true *p*-value is larger. Table S24 shows how much larger. Ranks were simulated with a set correlation between the sites of one operator, and the observed result was compared with them.

**Table S24.** Effect of similarity between sites of one operator on the main p-value

| Correlation between sites of one operator | *p*, mean of sites | *p*, equal weight per operator |
|:---|---:|---:|
| 0 | 0.0178 | 0.0007 |
| 0.1 | 0.0411 | 0.0010 |
| 0.2 | 0.0664 | 0.0011 |
| 0.3 | 0.0943 | 0.0019 |
| 0.5 | 0.1448 | 0.0025 |

If all sites are weighted equally, the result passes the 5% level only when the correlation is about 0.1 or less. If operators are weighted equally, it passes at every correlation tested. This is the reason why the article reports both. The equal-weight version limits the influence of operators with many sites, but its *p*-value comes from the same draws and does not itself model the similarity.

Before registration, a simulation estimated the smallest difference that the study could detect with 80% power. Table S25 gives the results for correlations of 0.2 and 0.3 within operators, with shared neighbours. The false alarm rate should be 5%.

**Table S25.** Detectable differences and false alarm rates by number of sites

| Sites | Smallest detectable difference if all sites were independent (SD) | False alarm rate, mean of sites (0.2 / 0.3) | Smallest detectable difference, adjusted operator test (SD; 0.2 / 0.3) |
|:---|---:|---:|---:|
| 8 | 1.08 | 7.2% / 9.5% | 1.16 / 1.21 |
| 12 | 0.88 | 8.1% / 10.5% | 1.06 / 1.05 |
| 14 | 0.78 | 10.8% / 12.2% | 1.06 / 1.08 |
| 16 | 0.74 | 8.2% / 11.5% | 0.94 / 0.94 |
| 22 | 0.64 | 11.2% / 15.4% | 0.86 / 0.90 |

Note: SD is the standard deviation of the simulated green cover values among neighbours. The simulation used no image data.

The checks are run by `calculations/run_paper1_analysis.py`, `calculations/32_gate5_full_inference_and_sensitivities.py`, `calculations/34_post_review_checks.py` and `calculations/38_canopy_leave_one_operator_out.py`. The results are in `gate5_complete_analysis.json`, `gate5_post_review_checks.json` and `gate5_canopy_leave_one_operator_out.json`. The power simulation is `calculations/19_national_precision.py`, with results in `national_precision.csv`.

# S9. Departures from the registered protocol

The protocol was registered on 28 December 2026, before vegetation was measured at any study property. Table S26 lists each point where the completed study differs from it. The change of the main group of neighbours to those with mapped buildings is not in the table, because the protocol itself set the rule for that change (Section S3).

**Table S26.** Departures from the registered protocol

| Topic | Registered | What was done | Effect and where reported |
|:---|:---|:---|:---|
| 1. Check of 90 properties: reviewers | Two authors code independently, with κ of at least 0.80, before vegetation is measured | One author coded all 90, after registration and before vegetation was measured | No agreement statistic. Retail complexes do not change the choice of group (Section S3) |
| 2. Check of 90 properties: sample | In each jurisdiction, 15 properties with mapped buildings and 15 with satellite evidence only | 21 and nine in the ACT, which has only nine of the second kind | Allowed for in the weights (Section S3) |
| 3. Hand-labelled points | Points labelled by people in Melbourne, Sydney and Canberra | Not done in any city | The reference data have no check by people (Section S6) |
| 4. Sydney reference | Rank correlation of at least 0.80 with tree canopy | The result was 0.775 and the threshold was not met. The map of all vegetation was used instead (0.825) | Weaker support than planned (Section S6) |
| 5. Canberra reference | Hand-labelled points on 20 blocks | The ACT tree canopy map was used. Thresholds were not met on all 20 blocks and were met on the ten built blocks. The split was not registered | Accuracy is not shown for open grassland (Section S6) |
| 6. Reference values for the vegetation fraction | Set from the Melbourne calibration properties only | Set from bare calibration surfaces and two parks, and chosen after the Sydney comparison was seen | No effect on ranks or *p*-values. The median difference changes from +1.64 to +1.57 pp with the fitted pair (Section S6) |
| 7. Definition of newer sites | Data centre opened within five years of the land first being developed. One table in the protocol says "post-2010" | Land first built on in 2006 or later. SYD10 and SY7 do not meet the registered definition | Without them the mean rank is 80.8, *p* = 0.0027 (Section S8) |
| 8. Verge check | Repeat the comparison for a 10 m band outside each property | Not reported | The effect of street trees at the boundary was not tested |
| 9. Roof check | Set roof pixels to zero green cover in Victoria and the ACT | Not reported | The effect of coloured or planted roofs was not tested |
| 10. Detectable differences | State the smallest detectable difference where no difference is found | Not calculated for the smaller groups of sites | Results inside the chance range do not show that there is no difference (Section S8) |
| 11. Random draws | 10,000 draws in the main test. No other number is given for the checks | 2,000 draws when one operator or state is left out | Less precise *p*-values in those runs (Section S8) |
| 12. Image scale and offset | Read from the catalogue record | Read from inside the image files, after an error was found in the catalogue | Corrects a mean difference of −6.48 pp in the older images (Section S6) |
| 13. Clear dates in validation | At least five in summer | One Melbourne test property had fewer in 2019, and four had fewer in the older images of 2019–20. All were kept | Slightly noisier validation (Section S6) |
| 14. Infrared reference image | Described as 20 cm | The file has pixels of 25 cm | None expected (Section S6) |
| 15. Tree canopy | Second outcome, with no test or decision rule. The Melbourne map is described as LiDAR | Tested in the same way as green cover. The Sydney and Melbourne maps come from aerial images | Exploratory result (Sections S5 and S8) |
| 16. Building cover | Reported for Victoria and the ACT | Reported for 17 sites, including NSW, with the same test | Inside the chance range (Section S8) |
| 17. Added checks | Not planned | Green cover at the sites with canopy maps, canopy in Sydney alone, canopy without each operator, similarity within operators, retail complexes counted as not valid, and the green share of land without buildings | Marked as added or not named in the protocol (Sections S3 and S8) |
| 18. Records of operation | Two dated records for each site | The second record is still to be archived for some sites | See the note to the authors in Section S2 |
| 19. Validation thresholds | Conditions to be met before any study property was measured | Measurement went ahead with the substitute reference in Sydney and with the ten built blocks in Canberra | Two conditions were not met as registered (Section S6) |
| 20. Reading the infrared image | A trained classifier, tested on 500 labelled points | A fixed NDVI cut-off of 0.12 | Table S13 shows other cut-offs (Section S6) |
| 21. Melbourne test properties | Held back for one test | Also used to compare cut-offs and reference values (Tables S13 and S15) | The error at these properties may be slightly too low |
| 22. Further checks | Reported with confidence intervals | Reported with chance ranges. Intervals are given only for the comparison of states | None on the results |
| 23. Title | The registered title refers to pervious land | Perviousness was not measured, and the article makes no claim about it | None on the results |

**[Note for the authors: the registered protocol says that known quarry land near Dataspace Greystanes would be flagged and left out before registration. No script or record of a separate step was found. Please confirm whether this was done, and add a row to the table if it was not.]**

# S10. Software, random seeds and file guide

## File guide

Table S27 shows where each part of the article and of this supplement comes from. Scripts are in `calculations/` and results are in `calculations/results/`, unless a folder is given. Some file names keep the working labels used while the study was being done. "Gate 4" in a file name refers to the validation stage and "gate 5" to the main analysis. "Paper1" in a file name refers to this study.

**Table S27.** Repository file behind each part of the article and supplement

| Part | Registered label | File | What the file does |
|:---|:---|:---|:---|
| Section 2; S1 |  | `24_literature_screening.py` | Removes duplicates from the database exports and sorts the records |
| Section 2, Table 1; S1 |  | `data/literature_further_search_57.csv` | Sources found in the second search. Table 1 was written from these sources |
| Table 2 |  | `calculations/data/inputs/snapshot_manifest.sha256` | Checksums of the saved open data |
| Registered protocol |  | `protocols/01_Protocol_Paper1_Open_Data_v3.md` | The registered protocol |
|  |  | `protocols/05_PreRegistration_Author_Decision_Log.md` | Decisions on sites and campuses made before registration |
| Section 3, sites; S2 |  | `03_Master_Site_Disposition_v3.csv` | One row for each candidate entry, with area, zone, land date and reason |
|  |  | `run_v3_pipeline.py` | Builds the site file and the neighbour lists from saved data |
| Section 3, neighbours; S3 |  | `build_dc_exclusion_register.py` | Collects the 159 known data centre outlines |
|  |  | `16_national_neighbours.py` | Finds the neighbours of each data centre |
|  |  | `building_age.py` | Reads the year in which land was first built on |
|  |  | `23_stratified_90_audit_sample.py` | Draws the sample of 90 properties |
|  |  | `09_Stratified_90_Property_Audit_Sheet.csv` | The coded audit sheet |
|  |  | `25_audit_90_merge_and_evaluate.py` | Calculates the shares of properties that are not valid and applies the rule |
| Section 3, green cover, Equation (1); S4 |  | `20_national_image_dates.py` | Counts usable scenes in each region and season |
|  |  | `s2_extractor.py` | Reads the satellite images and calculates NDVI, EVI and green cover |
|  |  | `30_gate5_extract_s2.py` | Runs the image code for all properties and seasons |
| Section 3, tree canopy; S5 |  | `31_gate5_extract_lidar_canopy.py` | Calculates the canopy share of each property |
| Section 3, validation; S6 | Check 1 | `22_national_validation_overlap.py` | Removes study neighbours from the Melbourne test properties |
|  | Check 1 | `26_gate4_check1_melbourne.py` | Melbourne test, comparison of image collections and reference values |
|  | Check 2 | `17_sydney_check_blocks.py` | Finds the 337 Sydney blocks away from data centres |
|  | Check 2 | `27_gate4_check2_sydney.py` | Sydney test |
|  | Check 3 | `28_gate4_check3_canberra.py` | Canberra test |
|  | Checks 1 to 3 | `29_gate4_consolidate_report.py` | Collects the validation results in one report |
| Section 3, statistics; S8 | Main test | `analysis_inference.py` | The rank test, and the cloud, water and roof rules |
|  |  | `19_national_precision.py` | Estimates the smallest detectable differences |
| Section 4; S7, S8 | S1 to S3, D4 | `run_paper1_analysis.py` | Main test, other seasons, wider group, and runs without one operator or state |
|  | S4, D1 to D4 | `32_gate5_full_inference_and_sensitivities.py` | All other registered checks, the canopy comparison and the table of sites |
|  | Added later | `34_post_review_checks.py` | Checks added after registration |
|  | Added later | `38_canopy_leave_one_operator_out.py` | Tree canopy test without each operator in turn |
| Table 3 |  | `37_make_main_table.py` | Writes Table 3 from the result files to `main_table_3.csv` |
| Figures 1 to 5 and S1 |  | `35_make_figures.py` | Draws all figures |
| Figures 2, 4 and S1 |  | `39_extract_image_examples.py` | Cuts the satellite, aerial and canopy images shown as examples |
| S7 data |  | `gate5_site_profiles.csv` | Results for each of the 19 data centres |
| S8 data |  | `gate5_complete_analysis.json` | Results of the main test and the registered checks |
|  |  | `gate5_post_review_checks.json` | Results of the checks added after registration |
|  |  | `gate5_canopy_leave_one_operator_out.json` | Results of the tree canopy test without each operator |
| All |  | `common.py` | Shared functions for reading public data and saving copies |
|  |  | `test_v3_suite.py` | Tests of the main functions |

## Order of work

`run_v3_pipeline.py` rebuilds the site file and the neighbour lists from saved copies of the public data. The validation scripts (26 to 29) come next, followed by the image and canopy scripts (30 and 31), the analysis (32, 34 and 38), the main table (37), and the example images and figures (39 and 35). The saved inputs are listed with checksums in `calculations/data/inputs/snapshot_manifest.sha256`. A full run of the first stage on 27 December 2026 reproduced all 32 output tables exactly. `test_v3_suite.py` runs five groups of tests on the main functions, and all passed.

## Random seeds

Table S28 lists the random seeds. With the same seed and software, each script gives the same result.

**Table S28.** Random seeds

| Seed | Used for | File |
|:---|:---|:---|
| 20261226 | Sample of 90 neighbouring properties | `23_stratified_90_audit_sample.py` |
| 20190203 | Split of the Melbourne validation properties, and the 500 unlabelled points | `26_gate4_check1_melbourne.py` |
| 20270226 | Sample of 60 Sydney blocks | `27_gate4_check2_sydney.py` |
| 20270227 | Sample of 20 Canberra blocks | `28_gate4_check3_canberra.py` |
| 20270212 | Main test, checks, bootstrap intervals and the simulation of similarity within operators | `run_paper1_analysis.py`, `32_gate5_full_inference_and_sensitivities.py`, `34_post_review_checks.py`, `38_canopy_leave_one_operator_out.py` |
| Set for each run | Power simulation: fixed numbers built from the number of sites | `19_national_precision.py` |

## Software

Table S29 lists the software versions. The exact list of packages is in `calculations/requirements.txt` and `calculations/uv.lock`. The figures use a separate list, `calculations/requirements-figures.txt`.

**Table S29.** Software versions used in the analysis

| Software | Version | Use |
|:---|:---|:---|
| Python | 3.12.12 | All scripts |
| GDAL | 3.12.2 | Reading images and maps |
| PROJ | 9.8.1 | Map projections |
| GEOS | 3.14.1 | Geometry |
| numpy | 2.5.5 | Calculation |
| scipy | 1.18.1 | Statistics |
| shapely | 2.2.0 | Property outlines |
| pyproj | 3.8.0 | Map projections |
| rasterio | 1.5.2 | Reading images |
| duckdb | 2.0.1 | Reading building footprints |
| requests | 2.34.2 | Downloading public data |

## Licences

The code, the text and most results are shared under the Creative Commons Attribution 4.0 licence. Tables that contain building cover from Overture Maps are shared under the Open Database Licence 1.0. The commercial directories used to find sites are not shared.
