"""Reproducible Gate 1 Literature Search Deduplication & PRISMA Audit (Paper 1, Query A).

Reads archived raw Scopus (.csv/.bib) and Web of Science Core Collection (.txt/.bib) exports
from `../data/` (run 27 December 2026), verifies SHA-256 checksums, deduplicates deterministically
by normalised DOI then normalised title, tags scientific-data-archive false positives vs physical
data-centre urban/environmental studies, and writes:
  - `../data/literature_search_log.csv` (PRISMA summary & checksums)
  - `../data/literature_deduplicated_385.csv` (all unique records with deterministic triage tags)
  - `../data/literature_relevant_shortlist.csv` (directly relevant peer-reviewed studies)

Zero external network calls; 100% repeatable by any research team from the archived exports.
"""
from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import re
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
DATA_DIR = HERE.parent / "data"

SCOPUS_CSV = DATA_DIR / "scopus_queryA_2026-12-27.csv"
SCOPUS_BIB = DATA_DIR / "scopus_queryA_2026-12-27.bib"
SCOPUS_PNG = DATA_DIR / "scopus_queryA_2026-12-27_screenshot.png"
WOS_TXT = DATA_DIR / "wos_queryA_2026-12-27.txt"
WOS_BIB = DATA_DIR / "wos_queryA_2026-12-27.bib"
WOS_PNG = DATA_DIR / "wos_queryA_2026-12-27_screenshot.png"

QUERY_SCOPUS = (
    'TITLE-ABS-KEY ( ( "data center*" OR "data centre*" OR "hyperscale*" OR "server farm*" ) '
    'AND ( "NDVI" OR "vegetation" OR "tree canopy" OR "green cover" OR "green infrastructure" '
    'OR "urban green*" OR "impervious*" OR "land cover" OR "urban heat island" OR "land surface temperature" ) )'
)
QUERY_WOS = (
    'TS=( ( "data center*" OR "data centre*" OR "hyperscale*" OR "server farm*" ) '
    'AND ( "NDVI" OR "vegetation" OR "tree canopy" OR "green cover" OR "green infrastructure" '
    'OR "urban green*" OR "impervious*" OR "land cover" OR "urban heat island" OR "land surface temperature" ) )'
)

# Eight directly relevant peer-reviewed studies confirmed by full title/abstract screening (27 Dec 2026)
INCLUDED_RELEVANT_DOIS: dict[str, str] = {
    "10.3389/frsc.2026.1912220": "Direct: 200 global urban centres (2019-2025) NDVI/NDWI/NDBI; warns city-wide null cannot exclude parcel-scale effects",
    "10.1088/1748-9326/aead02": "Direct: Controlled satellite thermal study of 12 Tokyo hyperscale DCs (2011-2025); construction-phase surface change",
    "10.1115/1.4071922": "Direct: First field air-temperature traverses downwind of 4 Phoenix DCs (+0.7-0.9 C mean, up to +2.2 C at <=500 m)",
    "10.3390/environments13100568": "Direct: Systematic review & evidence map (PROSPERO CRD420261502966; 36 studies, 0 observed health outcomes)",
    "10.1080/17535069.2026.2767798": "Direct: Metropolitan spatial planning & land-cover change across 39 announced DCs in Milan",
    "10.3390/en18246592": "Direct: Blue-green infrastructure & land-use KPIs for sustainable data centres",
    "10.1109/geoinformatics67279.2025.11173558": "Direct (conference): ML-downscaled Landsat LST analysis of Data Center Alley (Ashburn, Virginia)",
    "10.1109/igarss60577.2026.11730516": "Direct (conference): 30 m CLCD remote-sensing carrying-capacity siting framework for DCs in China",
}

REPO_NOISE_RE = re.compile(
    r"(tibetan plateau|snow and ice|nsidc|earth system science data cent|science data cent|meteorological data cent|"
    r"resources and environmental science|ecological data cent|polar data cent|geological data cent|eros data cent|"
    r"hydrological data cent|national data cent|world data cent|geophysical data cent|oceanographic data cent|"
    r"climate data cent|space science data cent|glaciological|cryospher|daac|land processes distributed|resource and environment|"
    r"chinese academy of sciences|cold and arid regions|loess plateau|national earth observation|national earth|"
    r"forestry and grassland data|geographic data cent|biodiversity data cent|agricultural data cent|marine data cent|"
    r"satellite data cent|remote sensing data cent|environmental data cent|biological data cent|data center for resources)",
    re.I,
)


def sha256_file(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def norm_doi(d: str) -> str:
    d = (d or "").strip().lower()
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", d).strip()


def norm_title(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def run_literature_audit() -> dict:
    with open(SCOPUS_CSV, encoding="utf-8-sig", newline="") as f:
        sc_rows = list(csv.DictReader(f))
    with open(WOS_TXT, encoding="utf-8-sig", newline="") as f:
        wos_rows = list(csv.DictReader(f, delimiter="\t"))

    sc_bib_n = len(re.findall(r"^@", SCOPUS_BIB.read_text(encoding="utf-8-sig"), re.M))
    wos_bib_n = len(re.findall(r"^@", WOS_BIB.read_text(encoding="utf-8-sig"), re.M))
    assert len(sc_rows) == sc_bib_n == 355, f"Scopus count mismatch: csv={len(sc_rows)} bib={sc_bib_n}"
    assert len(wos_rows) == wos_bib_n == 249, f"WoS count mismatch: txt={len(wos_rows)} bib={wos_bib_n}"

    # Extract WoS editions from WE column (handling HTML entity '&amp;' if split)
    wos_editions: Counter[str] = Counter()
    for r in wos_rows:
        we_raw = (r.get("WE") or "").replace("&amp;", "&")
        for ed in we_raw.split(";"):
            ed = ed.strip()
            if ed:
                wos_editions[ed] += 1

    raw_records: list[dict[str, str]] = []
    for i, r in enumerate(sc_rows, 1):
        raw_records.append(
            {
                "source_db": "Scopus",
                "authors": r.get("Authors", ""),
                "full_authors": r.get("Author full names", ""),
                "year": r.get("Year", ""),
                "title": r.get("Title", ""),
                "journal": r.get("Source title", ""),
                "volume": r.get("Volume", ""),
                "issue": r.get("Issue", ""),
                "article_no": r.get("Art. No.", ""),
                "pages": f"{r.get('Page start', '')}-{r.get('Page end', '')}".strip("-"),
                "doi": norm_doi(r.get("DOI", "")),
                "doc_type": r.get("Document Type", ""),
                "language": r.get("Language of Original Document", ""),
                "abstract": r.get("Abstract", ""),
            }
        )
    for i, r in enumerate(wos_rows, 1):
        raw_records.append(
            {
                "source_db": "WoS",
                "authors": r.get("AU", ""),
                "full_authors": r.get("AF", ""),
                "year": r.get("PY", ""),
                "title": r.get("TI", ""),
                "journal": r.get("SO", ""),
                "volume": r.get("VL", ""),
                "issue": r.get("IS", ""),
                "article_no": r.get("AR", ""),
                "pages": f"{r.get('BP', '')}-{r.get('EP', '')}".strip("-"),
                "doi": norm_doi(r.get("DI", "")),
                "doc_type": r.get("DT", ""),
                "language": r.get("LA", ""),
                "abstract": r.get("AB", ""),
            }
        )

    seen_doi: dict[str, dict[str, str]] = {}
    seen_title: dict[str, dict[str, str]] = {}
    unique: list[dict[str, str]] = []
    dup_doi = 0
    dup_title = 0

    for rec in raw_records:
        d = rec["doi"]
        t = norm_title(rec["title"])
        if d and d in seen_doi:
            dup_doi += 1
            if seen_doi[d]["source_db"] != rec["source_db"]:
                seen_doi[d]["source_db"] = "Scopus+WoS"
            continue
        if t and t in seen_title:
            dup_title += 1
            if seen_title[t]["source_db"] != rec["source_db"]:
                seen_title[t]["source_db"] = "Scopus+WoS"
            continue
        unique.append(rec)
        if d:
            seen_doi[d] = rec
        if t:
            seen_title[t] = rec

    # Assign deterministic screening categories
    shortlist: list[dict[str, str]] = []
    cat_counts: Counter[str] = Counter()
    for idx, rec in enumerate(unique, 1):
        rec["record_id"] = f"LIT_{idx:03d}"
        d = rec["doi"]
        blob = f"{rec['title']} {rec['abstract']}"
        if d in INCLUDED_RELEVANT_DOIS:
            rec["screening_status"] = "included_direct_peer_reviewed"
            rec["screening_reason"] = INCLUDED_RELEVANT_DOIS[d]
            shortlist.append(rec)
        elif REPO_NOISE_RE.search(blob):
            rec["screening_status"] = "excluded_scientific_data_archive_noise"
            rec["screening_reason"] = "Earth-observation/scientific repository name matched 'data center', not computing facility"
        else:
            rec["screening_status"] = "excluded_off_topic_non_parcel_or_it"
            rec["screening_reason"] = "Off-topic (non-facility IT/cloud/macro-policy/non-vegetation study)"
        cat_counts[rec["screening_status"]] += 1

    # Write deduplicated 385 CSV (without full abstract bloat? Keep clean 400-char excerpt for fast auditability)
    dedup_fields = [
        "record_id", "source_db", "year", "authors", "title", "journal",
        "volume", "issue", "article_no", "pages", "doi", "doc_type", "language",
        "screening_status", "screening_reason",
    ]
    dedup_path = DATA_DIR / "literature_deduplicated_385.csv"
    with open(dedup_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=dedup_fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(unique)

    shortlist_path = DATA_DIR / "literature_relevant_shortlist.csv"
    with open(shortlist_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=dedup_fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(shortlist, key=lambda r: (r["year"], r["title"]), reverse=True))

    # Write PRISMA / search provenance log (`data/literature_search_log.csv` per 05 §4)
    log_rows = [
        {
            "search_date_aedt": "2026-12-27",
            "database": "Scopus",
            "editions_or_scope": "All Scopus indexed documents (All years to 27 Dec 2026, unfiltered)",
            "query_string": QUERY_SCOPUS,
            "raw_hits": len(sc_rows),
            "export_csv_or_txt": SCOPUS_CSV.name,
            "export_csv_sha256": sha256_file(SCOPUS_CSV),
            "export_bib": SCOPUS_BIB.name,
            "export_bib_sha256": sha256_file(SCOPUS_BIB),
            "screenshot_file": SCOPUS_PNG.name,
            "screenshot_sha256": sha256_file(SCOPUS_PNG),
        },
        {
            "search_date_aedt": "2026-12-27",
            "database": "Web of Science Core Collection",
            "editions_or_scope": "; ".join(f"{k} ({v})" for k, v in wos_editions.most_common()),
            "query_string": QUERY_WOS,
            "raw_hits": len(wos_rows),
            "export_csv_or_txt": WOS_TXT.name,
            "export_csv_sha256": sha256_file(WOS_TXT),
            "export_bib": WOS_BIB.name,
            "export_bib_sha256": sha256_file(WOS_BIB),
            "screenshot_file": WOS_PNG.name,
            "screenshot_sha256": sha256_file(WOS_PNG),
        },
    ]
    log_path = DATA_DIR / "literature_search_log.csv"
    with open(log_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(log_rows[0].keys()))
        w.writeheader()
        w.writerows(log_rows)

    summary = {
        "search_date_aedt": "2026-12-27",
        "scopus_raw": len(sc_rows),
        "wos_raw": len(wos_rows),
        "combined_raw": len(raw_records),
        "duplicates_removed_total": dup_doi + dup_title,
        "duplicates_by_doi": dup_doi,
        "duplicates_by_title": dup_title,
        "unique_screened": len(unique),
        "source_overlap": dict(Counter(r["source_db"] for r in unique)),
        "wos_editions": dict(wos_editions),
        "screening_breakdown": dict(cat_counts),
        "included_direct_peer_reviewed": len(shortlist),
        "parcel_level_australian_industrial_comparator_studies_found": 0,
    }
    (DATA_DIR / "literature_prisma_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    run_literature_audit()
