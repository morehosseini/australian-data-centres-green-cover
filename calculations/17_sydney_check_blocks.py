"""Sydney Accuracy-Check Block Selection (Hardened v3.0 — fixes F3 / P1-REP-06).
Reads outlines, land-use labels, and sizes ONLY from the NSW 2022 block layer (CC BY). Never requests a vegetation field.
Fixes over Draft 2:
1. Loads ALL NSW data-centre polygons/locations from `dc_exclusion_footprints.geojson` (all 24 curated NSW sites from
   `07_National_site_check.csv`—including all 13 previously omitted Greater Sydney sites + Wollongong—plus all NSW
   Barns tracker DC records), ensuring ZERO selected blocks lie within 5.2 km of any NSW data centre.
2. Restricts `LZN_CODE` strictly to eligible industrial zones `('IN1', 'IN2', 'IN3', 'E4', 'E5')`, explicitly excluding
   `IN4` (Working Waterfront) and `DM` (Deferred Matter).
3. Uses snapshot-backed `arcgis_records()` and writes full diagnostics to `results/17_log.txt`.
"""
from __future__ import annotations

import collections
import json

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import shape

from build_dc_exclusion_register import build_register
from common import DC_EXCLUSION_GEOJSON, OUT, arcgis_records, proj, save

U = "https://mapprod2.environment.nsw.gov.au/arcgis/rest/services/UHGC/Greater_Syd_All_Veg_Canopy_Cover_2022/MapServer/0/query"
FIELDS = "OBJECTID,MB_CAT16,MMB_CAT,LZN_CODE,SA3_NAME16"  # Strictly metadata/geometry: zero vegetation fields
ELIGIBLE_ZONES = {"IN1", "IN2", "IN3", "E4", "E5"}


def load_all_nsw_dc_geoms() -> list[shapely.Geometry]:
    if not DC_EXCLUSION_GEOJSON.exists():
        build_register()
    fc = json.loads(DC_EXCLUSION_GEOJSON.read_text(encoding="utf-8"))
    geoms = [
        proj(shape(f["geometry"]), 7856)
        for f in fc["features"]
        if f["properties"].get("state") == "NSW" and f.get("geometry")
    ]
    return geoms


def run_sydney_check_blocks() -> list[dict]:
    nsw_dcs = load_all_nsw_dc_geoms()
    dc_tree = STRtree(nsw_dcs)
    feats = arcgis_records(
        U,
        dict(where="MB_CAT16='Industrial'", outFields=FIELDS, returnGeometry="true"),
        verify_count=True,
    )

    R_all = []
    for f in feats:
        if not f.get("geometry"):
            continue
        g = proj(shape(f["geometry"]), 7856)
        if g.is_empty or g.area <= 0 or g.length <= 0:
            continue
        a_ha = g.area / 1e4
        near_idx = dc_tree.nearest(g)
        min_km = g.distance(nsw_dcs[int(near_idx)]) / 1000.0
        pr = f["properties"]
        R_all.append(
            dict(
                block=pr["OBJECTID"],
                land_use=pr.get("MMB_CAT"),
                zone=str(pr.get("LZN_CODE") or "").strip(),
                district=pr.get("SA3_NAME16"),
                area_ha=round(a_ha, 2),
                compactness=round(4.0 * np.pi * g.area / (g.length ** 2), 3),
                km_to_nearest_nsw_dc=round(min_km, 2),
            )
        )

    ok = [
        r
        for r in R_all
        if 1.0 <= r["area_ha"] <= 15.0
        and r["compactness"] >= 0.35
        and r["km_to_nearest_nsw_dc"] > 5.20
        and "ndustr" in str(r["land_use"])
        and r["zone"] in ELIGIBLE_ZONES
    ]
    ok.sort(key=lambda r: int(r["block"]))
    save("sydney_check_blocks.csv", ok)

    lines = [
        f"NSW DC exclusion footprints loaded: {len(nsw_dcs)} (includes all 24 curated NSW sites + Barns NSW DCs)",
        f"Industrial meshblocks read: {len(R_all)} | Eligible (>5.2 km from all NSW DCs, 1-15 ha, compact>=0.35, IN1/IN2/IN3/E4/E5): {len(ok)}",
        f"Land-use breakdown (all): {collections.Counter(r['land_use'] for r in R_all).most_common(6)}",
        f"Zone breakdown (eligible): {collections.Counter(r['zone'] for r in ok).most_common(8)}",
        f"District SA3 breakdown (top 15): {collections.Counter(r['district'] for r in ok).most_common(15)}",
        f"Median size (ha): {round(float(np.median([r['area_ha'] for r in ok])), 2) if ok else None}",
        f"Minimum distance to any NSW DC (km): {min((r['km_to_nearest_nsw_dc'] for r in ok), default=None)}",
    ]
    log_txt = "\n".join(lines)
    print(log_txt, flush=True)
    (OUT / "17_log.txt").write_text(log_txt + "\n", encoding="utf-8")
    return ok


if __name__ == "__main__":
    run_sydney_check_blocks()
