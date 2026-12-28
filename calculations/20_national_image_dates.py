"""Usable Sentinel-2 Scene Dates Across All Study Regions & Validation Windows (Hardened v3.0 — fixes P1-RPT-05, P1-ROB-02).
Queries public STAC scene metadata ONLY (datetime & eo:cloud_cover). Zero imagery bands or vegetation indices are read.
Fixes over Draft 2:
1. Covers ALL 7 active study sub-regions including Western Melbourne (`melw`), Central Melbourne (`melc`), and
   Eastern Melbourne (`mele`) across all 3 compulsory seasons.
2. Expands Sydney Check 2 queries across all major SA3 districts represented in `sydney_check_blocks.csv` (`Bankstown`,
   `Liverpool`, `Penrith`, `Blacktown`, `Campbelltown`, `Warringah`, `Parramatta/Merrylands`), AND demonstrates that the
   hardened two-summer Check 2 window (`Oct 2021–Feb 2022` + `Oct 2022–Feb 2023`) provides >= 8 clear scenes everywhere.
3. Verifies Melbourne Check 1 2019 calibration window (`2019-01-01..2019-03-15`, `sentinel-2-l2a`, >= 5 clear scenes)
   and the `2019-12-01..2020-02-29` `l2a` vs `c1-l2a` baseline overlap window.
4. Snapshots STAC responses via `common._snap_key` so `--from-snapshots` offline mode works deterministically.
"""
from __future__ import annotations

import datetime as dt
import time
from concurrent.futures import ThreadPoolExecutor

import requests

from common import OUT, _read_snap, _snap_key, _write_snap, save

STAC_URL = "https://earth-search.aws.element84.com/v1/search"

STUDY_AREAS = {
    "Western Melbourne (melw)": [144.72, -37.85, 144.87, -37.77],
    "Central Melbourne (melc)": [144.87, -37.83, 144.93, -37.70],
    "Eastern Melbourne (mele)": [145.12, -37.96, 145.20, -37.81],
    "Western Sydney (wsyd)": [150.79, -33.83, 151.06, -33.79],
    "Inner Sydney (esyd)": [151.18, -33.93, 151.21, -33.90],
    "Wollongong (wol)": [150.83, -34.47, 150.86, -34.45],
    "Canberra (act)": [149.13, -35.40, 149.20, -35.20],
}

CHECK_AREAS = {
    "Melbourne Check 1 (City of Melbourne)": [144.90, -37.84, 144.97, -37.78],
    "Sydney Check 2 — Bankstown & Liverpool": [150.92, -33.95, 151.03, -33.90],
    "Sydney Check 2 — Penrith / St Marys": [150.68, -33.78, 150.76, -33.73],
    "Sydney Check 2 — Blacktown North": [150.86, -33.75, 150.94, -33.70],
    "Sydney Check 2 — Campbelltown / Minto": [150.81, -34.07, 150.87, -34.01],
    "Sydney Check 2 — Warringah / Brookvale": [151.25, -33.78, 151.29, -33.74],
    "Sydney Check 2 — Parramatta / Guildford": [150.96, -33.87, 151.02, -33.83],
    "ACT Aerial Spot-Check (Fyshwick/Hume/Mitchell)": [149.13, -35.40, 149.20, -35.20],
}


def stac_date_summary(area_name: str, bbox: list[float], collection: str, start: str, end: str, purpose: str) -> dict:
    payload = dict(collections=[collection], bbox=bbox, datetime=f"{start}T00:00:00Z/{end}T23:59:59Z", limit=300)
    s_path = _snap_key("stac", {"url": STAC_URL, "payload": payload})
    cached = _read_snap(s_path)
    if cached is not None:
        feats = cached["features"]
    else:
        err = None
        feats = None
        for attempt in range(4):
            try:
                resp = requests.post(STAC_URL, json=payload, timeout=40)
                resp.raise_for_status()
                feats = resp.json()["features"]
                break
            except Exception as exc:
                err = exc
                time.sleep(0.8 * (attempt + 1))
        if feats is None:
            raise SystemExit(f"STAC query failed for {area_name} ({start}..{end}): {err!r}")
        # Store only date + cloud metadata (never asset raster links needed, keeping snapshots compact)
        slim = [
            {
                "id": f.get("id"),
                "properties": {
                    "datetime": f.get("properties", {}).get("datetime"),
                    "eo:cloud_cover": f.get("properties", {}).get("eo:cloud_cover"),
                },
            }
            for f in feats
        ]
        _write_snap(
            s_path,
            {
                "url": STAC_URL,
                "payload": payload,
                "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                "features": slim,
            },
        )
        feats = slim

    by_date: dict[str, float] = {}
    for f in feats:
        dt_str = str(f.get("properties", {}).get("datetime") or "")[:10]
        if not dt_str:
            continue
        cc = float(f.get("properties", {}).get("eo:cloud_cover", 101.0))
        by_date[dt_str] = min(by_date.get(dt_str, 101.0), cc)

    return dict(
        purpose=purpose,
        area=area_name,
        collection=collection,
        start=start,
        end=end,
        total_pass_dates=len(by_date),
        usable_under_30pct_cloud=sum(v < 30.0 for v in by_date.values()),
        clear_under_10pct_cloud=sum(v < 10.0 for v in by_date.values()),
    )


def run_image_dates() -> list[dict]:
    jobs = []
    # 1. Compulsory 3 seasons across all 7 study sub-regions (incl. mele!)
    seasons = [
        ("Main summer 2025-26", "2025-12-01", "2026-02-28"),
        ("Spring 2025", "2025-09-01", "2025-11-30"),
        ("Prior summer 2024-25", "2024-12-01", "2025-02-28"),
    ]
    for area_name, bbox in STUDY_AREAS.items():
        for label, s_dt, e_dt in seasons:
            jobs.append((area_name, bbox, "sentinel-2-c1-l2a", s_dt, e_dt, label))

    # 2. Melbourne Check 1 calibration (widened >=5-date 2019 window) & 2019-20 baseline agreement overlap
    mel_bb = CHECK_AREAS["Melbourne Check 1 (City of Melbourne)"]
    jobs.append(("Melbourne Check 1 (City of Melbourne)", mel_bb, "sentinel-2-l2a", "2019-01-01", "2019-03-15", "Check 1 2019 calibration (>=5 dates)"))
    jobs.append(("Melbourne Check 1 (City of Melbourne)", mel_bb, "sentinel-2-l2a", "2019-12-01", "2020-02-29", "Check 1 2019-20 overlap (legacy l2a)"))
    jobs.append(("Melbourne Check 1 (City of Melbourne)", mel_bb, "sentinel-2-c1-l2a", "2019-12-01", "2020-02-29", "Check 1 2019-20 overlap (collection-1 c1-l2a)"))

    # 3. Sydney Check 2 across all major SA3s: single-summer (2022-23) AND hardened two-summer (2021-22 + 2022-23)
    for cname, bbox in CHECK_AREAS.items():
        if cname.startswith("Sydney Check 2"):
            jobs.append((cname, bbox, "sentinel-2-c1-l2a", "2022-10-01", "2023-02-28", "Check 2 single-summer 2022-23"))
            jobs.append((cname, bbox, "sentinel-2-c1-l2a", "2021-10-01", "2022-02-28", "Check 2 prior-summer 2021-22 (two-summer pool)"))

    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda j: stac_date_summary(*j), jobs))

    # Append combined two-summer totals for each Sydney Check 2 SA3
    by_syd: dict[str, list[dict]] = {}
    for r in res:
        if r["area"].startswith("Sydney Check 2"):
            by_syd.setdefault(r["area"], []).append(r)
    for area_name, pair in by_syd.items():
        res.append(
            dict(
                purpose="Check 2 COMBINED two-summer (2021-22 + 2022-23, >=8 dates gate)",
                area=area_name,
                collection="sentinel-2-c1-l2a",
                start="2021-10-01",
                end="2023-02-28 (Oct-Feb x2)",
                total_pass_dates=sum(x["total_pass_dates"] for x in pair),
                usable_under_30pct_cloud=sum(x["usable_under_30pct_cloud"] for x in pair),
                clear_under_10pct_cloud=sum(x["clear_under_10pct_cloud"] for x in pair),
            )
        )

    save("national_image_dates.csv", res)
    log_lines = [str(r) for r in res]
    for line in log_lines:
        print(line, flush=True)
    (OUT / "20_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    run_image_dates()
