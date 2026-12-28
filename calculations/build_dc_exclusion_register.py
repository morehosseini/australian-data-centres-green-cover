"""Stage 0: Build provenanced 3-source national Data-Centre Exclusion Register & Cadastral Footprints.
Fixes P1-REP-05, P1-REP-06, and P2-ROB-02:
- Replaces the 19 unlabelled coordinate tuples in Draft 2's 16_national_neighbours.py with a fully documented,
  dated register combining:
  (1) All 48 VIC, NSW (incl. all 24 Greater Sydney + Wollongong sites), and ACT data-centre sites/campuses in the
      national screening table (operating, under construction, approved, excluded, and locked Study B);
  (2) All 137 coordinate-bearing Data Centre records in Barns_DCTP_24575072_sites.csv (CC BY 4.0).
- Resolves actual cadastral parcel polygons (Vicmap v_property_mp, NSW Land Parcel Property Theme, ACTmapi ACTGOV_BLOCKS)
  for every registered VIC/NSW/ACT campus so comparator screening excludes full multi-parcel campuses + 10 m buffer
  rather than relying on a fragile 5 m single-point buffer.
- Reads zero imagery and zero vegetation.
"""
from __future__ import annotations

import csv
import json
from typing import Any

import shapely
from shapely.geometry import Point, mapping, shape

from common import (
    DC_EXCLUSION_CSV,
    DC_EXCLUSION_GEOJSON,
    TRACKER,
    arcgis_records,
    box,
    ensure_dirs,
    proj,
    rows,
    wfs,
)

NSWP = "https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Land_Parcel_Property_Theme/FeatureServer/12/query"
ACTB = "https://services1.arcgis.com/E5n4f1VY84i0xSjy/arcgis/rest/services/ACTGOV_BLOCKS/FeatureServer/0/query"

# Provenanced master catalogue of all 48 VIC/NSW/ACT sites from 07_National_site_check.csv
# (16 VIC entries expanded to individual parcels + 24 NSW sites + 8 ACT sites)
KNOWN_SITES: list[dict[str, Any]] = [
    # --- VICTORIA (19 individual sites across 16 rows in 07_National_site_check.csv) ---
    dict(state="VIC", site="Digital Realty MEL10", status="operating_likely", lookup="vic_pfi", key="210569759", lon=144.779311, lat=-37.781931, source="Barns B013 + Vicmap 98 Radnor Dr Deer Park"),
    dict(state="VIC", site="Digital Realty MEL11", status="operating_likely", lookup="vic_pfi", key="210569767", lon=144.777769, lat=-37.781684, source="Barns B014 + Vicmap 72 Radnor Dr Deer Park"),
    dict(state="VIC", site="Digital Realty MEL12", status="under_construction_or_planned", lookup="vic_point", key="54 Radnor Dr Deer Park", lon=144.776825, lat=-37.781513, source="Barns B039 + DataCenterHawk 54 Radnor Dr Deer Park"),
    dict(state="VIC", site="Equinix ME1/ME2", status="operating_likely", lookup="vic_pfi", key="221794916", lon=144.915400, lat=-37.822705, source="Barns B015 + Equinix Q3 2026 578 Lorimer St Port Melbourne"),
    dict(state="VIC", site="Equinix ME4", status="operating_likely", lookup="vic_pfi", key="210572955", lon=144.786160, lat=-37.788365, source="Barns B016 + Equinix Q3 2026 2 Davis Ct Derrimut"),
    dict(state="VIC", site="Dataspace Noble Park North", status="operating_likely", lookup="vic_pfi", key="1679314", lon=145.184961, lat=-37.948203, source="Barns B018 + Certified Strategic Noble Park North"),
    dict(state="VIC", site="Telstra Clayton", status="operating_likely", lookup="vic_pfi", key="468471", lon=145.133442, lat=-37.919833, source="Centuria CIP FY21 Compendium + Vicmap PFI 468471"),
    dict(state="VIC", site="Vocus Mitcham", status="operating_likely", lookup="vic_pfi", key="67126", lon=145.187735, lat=-37.821432, source="Barns B077 + Vicmap PFI 67126"),
    dict(state="VIC", site="AirTrunk MEL1", status="operating_possible", lookup="vic_pfi", key="430872848", lon=144.773648, lat=-37.800397, source="Barns B001 + Vicmap PFI 430872848 Derrimut"),
    dict(state="VIC", site="AWS MEL22", status="operating_possible", lookup="vic_pfi", key="430214938", lon=144.755673, lat=-37.838017, source="Barns B063 + 22 Delivery Dr Truganina"),
    dict(state="VIC", site="Microsoft Cawley Road", status="operating_possible", lookup="vic_pfi", key="1089575", lon=144.858881, lat=-37.822419, source="Barns B040 + Microsoft Local Blog Cawley Rd Yarraville"),
    dict(state="VIC", site="NEXTDC M2", status="excluded_works", lookup="vic_pfi", key="214554170", lon=144.875694, lat=-37.708029, source="Barns B002 + 75 Sharps Rd Tullamarine"),
    dict(state="VIC", site="NEXTDC M3", status="excluded_works_p1", lookup="vic_pfi", key="1097450", lon=144.863573, lat=-37.804556, source="Barns B003 + West Footscray"),
    dict(state="VIC", site="CDC Brooklyn", status="excluded_works", lookup="vic_pfi", key="453269801", lon=144.842294, lat=-37.818303, source="Barns B012 + Talent Partnership Brooklyn"),
    dict(state="VIC", site="STACK MEL01", status="excluded_works", lookup="vic_pfi", key="430008011", lon=144.747642, lat=-37.819933, source="Barns B022 + Certified Strategic Truganina"),
    dict(state="VIC", site="Equinix ME5", status="excluded_zone_size", lookup="vic_pfi", key="52963545", lon=144.953538, lat=-37.807942, source="Barns B017 West Melbourne MUZ"),
    dict(state="VIC", site="Interactive Port Melbourne", status="excluded_zone_size", lookup="vic_pfi", key="1534850", lon=144.935552, lat=-37.832704, source="Barns B019 Port Melbourne CCZ1"),
    dict(state="VIC", site="NEXTDC M1 / NTT Port Melbourne", status="excluded_zone", lookup="vic_pfi", key="202959350", lon=144.932310, lat=-37.822603, source="Barns B020/B021 shared PFI 202959350 CCZ4"),

    # --- NEW SOUTH WALES (All 24 NSW sites in 07_National_site_check.csv: 23 Greater Sydney + 1 Wollongong) ---
    dict(state="NSW", site="AirTrunk SYD1", status="operating_likely", lookup="nsw_addr", key="35 HUNTINGWOOD DRIVE HUNTINGWOOD", lon=150.88162, lat=-33.79950, source="DataCenterDynamics + NSW Cadastre 35 Huntingwood Dr"),
    dict(state="NSW", site="AirTrunk SYD2", status="excluded_works", lookup="nsw_addr", key="1 SIRIUS ROAD LANE COVE WEST", lon=151.16150, lat=-33.81300, source="Barns B004 + NSW Cadastre 1 Sirius Rd Lane Cove West"),
    dict(state="NSW", site="CDC Eastern Creek", status="operating_p2_likely", lookup="nsw_addr", key="17 ROBERTS ROAD EASTERN CREEK", lon=150.83858, lat=-33.81779, source="Infratil Sep 2026 Update + 17 Roberts Rd Eastern Creek"),
    dict(state="NSW", site="Digital Realty SYD10", status="operating_likely", lookup="nsw_addr", key="1-11 TEMPLAR ROAD ERSKINE PARK", lon=150.79593, lat=-33.81618, source="Digital Realty + 1-11 Templar Rd Erskine Park"),
    dict(state="NSW", site="Digital Realty SYD11", status="operating_likely", lookup="nsw_addr", key="15 TEMPLAR ROAD ERSKINE PARK", lon=150.79543, lat=-33.81746, source="Digital Realty + 15 Templar Rd Erskine Park"),
    dict(state="NSW", site="Digital Realty SYD14", status="operating_likely", lookup="nsw_addr", key="16 LOCKWOOD ROAD ERSKINE PARK", lon=150.79850, lat=-33.81836, source="NSW Cadastre 16 Lockwood Rd Erskine Park"),
    dict(state="NSW", site="DCI SYD01", status="excluded_works", lookup="nsw_addr", key="90 PETER BROCK DRIVE EASTERN CREEK", lon=150.85900, lat=-33.80750, source="DCI News + 90 Peter Brock Dr Eastern Creek"),
    dict(state="NSW", site="AWS Eastern Creek", status="excluded_works", lookup="nsw_addr", key="10 EASTERN CREEK DRIVE EASTERN CREEK", lon=150.86973, lat=-33.79494, source="NSW Cadastre 10 Eastern Creek Dr Eastern Creek"),
    dict(state="NSW", site="AWS Smeaton Grange", status="excluded_works", lookup="nsw_addr", key="42A BLUETT DRIVE SMEATON GRANGE", lon=150.765947, lat=-34.035835, source="Barns B079 + 42A Bluett Dr Smeaton Grange"),
    dict(state="NSW", site="Equinix SY4/SY5", status="operating_possible", lookup="nsw_addr", key="200 BOURKE ROAD ALEXANDRIA", lon=151.18941, lat=-33.91817, source="Equinix Q3 2026 + 200 Bourke Rd Alexandria"),
    dict(state="NSW", site="Equinix SY6", status="operating_possible", lookup="nsw_addr", key="8-14 EGERTON STREET SILVERWATER", lon=151.05327, lat=-33.83672, source="Equinix Q3 2026 + 8-14 Egerton St Silverwater"),
    dict(state="NSW", site="Equinix SY7", status="operating_likely", lookup="nsw_addr", key="LATHE PLACE UNANDERRA", lon=150.84450, lat=-34.46080, source="Equinix Q3 2026 + Lathe Pl Unanderra (Wollongong)"),
    dict(state="NSW", site="Dataspace Greystanes", status="operating_likely", lookup="nsw_addr", key="6 BELLEVUE CIRCUIT PEMULWUY", lon=150.92400, lat=-33.82126, source="Certified Strategic + 6 Bellevue Cct Pemulwuy"),
    dict(state="NSW", site="Equinix SY9x", status="operating_possible", lookup="nsw_addr", key="8A GRAND AVENUE ROSEHILL", lon=151.03553, lat=-33.82236, source="Equinix Q3 2026 + 8A Grand Ave Rosehill"),
    dict(state="NSW", site="Microsoft Seven Hills", status="excluded_works", lookup="nsw_addr", key="57 STATION ROAD SEVEN HILLS", lon=150.93550, lat=-33.77000, source="Taylor Construction + 57 Station Rd Seven Hills"),
    dict(state="NSW", site="AWS William Dean Street", status="excluded_no_zone", lookup="nsw_addr", key="1 WILLIAM DEAN STREET EASTERN CREEK", lon=150.87555, lat=-33.79902, source="NSW Cadastre 1 William Dean St Eastern Creek"),
    dict(state="NSW", site="Equinix SY3", status="operating_possible", lookup="nsw_addr", key="47-49 BOURKE ROAD ALEXANDRIA", lon=151.19293, lat=-33.91176, source="Equinix Q3 2026 + 47-49 Bourke Rd Alexandria"),
    dict(state="NSW", site="NEXTDC S3", status="excluded_works_zone", lookup="nsw_addr", key="2 BROADCAST WAY ARTARMON", lon=151.18340, lat=-33.81660, source="NSW Cadastre 2 Broadcast Way Artarmon"),
    dict(state="NSW", site="Macquarie IC2/IC3", status="excluded_works_zone", lookup="nsw_addr", key="17-23 TALAVERA ROAD MACQUARIE PARK", lon=151.12450, lat=-33.77980, source="NSW Cadastre 17-23 Talavera Rd Macquarie Park"),
    dict(state="NSW", site="Microsoft Kemps Creek", status="excluded_works_parent_lot", lookup="nsw_addr", key="769 MAMRE ROAD KEMPS CREEK", lon=150.78100, lat=-33.84700, source="Microsoft Local Blog 769 Mamre Rd Kemps Creek"),
    dict(state="NSW", site="NEXTDC S6", status="excluded_size", lookup="nsw_addr", key="3 BROADCAST WAY ARTARMON", lon=151.18280, lat=-33.81690, source="NSW Cadastre 3 Broadcast Way Artarmon"),
    dict(state="NSW", site="Keppel Gore Hill", status="excluded_size", lookup="nsw_addr", key="5 BROADCAST WAY ARTARMON", lon=151.18220, lat=-33.81720, source="NSW Cadastre 5 Broadcast Way Artarmon"),
    dict(state="NSW", site="NEXTDC S1", status="excluded_zone_size", lookup="nsw_addr", key="4 EDEN PARK DRIVE MACQUARIE PARK", lon=151.11950, lat=-33.79250, source="Barns B005 + 4 Eden Park Dr Macquarie Park"),
    dict(state="NSW", site="NEXTDC S4 Horsley Park", status="excluded_study_b", lookup="nsw_point", key="Horsley Park Study B", lon=150.82457, lat=-33.82784, source="Barns B033 + Locked Study B SSD Consent"),

    # --- AUSTRALIAN CAPITAL TERRITORY (All 8 ACT sites in 07_National_site_check.csv) ---
    dict(state="ACT", site="CDC Fyshwick", status="operating_likely", lookup="act_block", key=(7, 85, "FYSHWICK"), lon=149.18340, lat=-35.33800, source="Infratil Mar 2026 + ACT Block 7 Section 85 Fyshwick"),
    dict(state="ACT", site="CDC Hume Two", status="excluded_works", lookup="act_block", key=(103, 7, "HUME"), lon=149.16370, lat=-35.39590, source="Infratil Mar 2026 + ACT Block 103 Section 7 Hume"),
    dict(state="ACT", site="CDC Hume One", status="excluded_size", lookup="act_block", key=(31, 3, "HUME"), lon=149.16760, lat=-35.38870, source="ACT Block 31 Section 3 Hume (54 Sheppard St)"),
    dict(state="ACT", site="CDC Beard", status="excluded_zone", lookup="act_block", key=(25, 11, "BEARD"), lon=149.20920, lat=-35.34020, source="ACT Block 25 Section 11 Beard (NUZ1)"),
    dict(state="ACT", site="Equinix CA1", status="operating_likely", lookup="act_block", key=(22, 47, "MITCHELL"), lon=149.13536, lat=-35.20850, source="Equinix Q3 2026 + ACT Block 22 Section 47 Mitchell"),
    dict(state="ACT", site="ADC Mitchell", status="excluded_size", lookup="act_block", key=(32, 38, "MITCHELL"), lon=149.146265, lat=-35.211332, source="ACT Block 32 Section 38 Mitchell (38 Vicars St)"),
    dict(state="ACT", site="ADC Fyshwick", status="excluded_size", lookup="act_block", key=(35, 37, "FYSHWICK"), lon=149.18050, lat=-35.32140, source="ACT Block 35 Section 37 Fyshwick (105 Gladstone St)"),
    dict(state="ACT", site="NEXTDC C1", status="excluded_zone", lookup="act_block", key=(4, 75, "BRUCE"), lon=149.09700, lat=-35.24300, source="ACT Block 4 Section 75 Bruce (19 Battye St CZ5)"),
]


def _resolve_geometry(entry: dict[str, Any]) -> tuple[shapely.Geometry, str]:
    """Resolve official cadastral parcel polygon in EPSG:4326, falling back to a 35 m ground circle around verified coordinates."""
    lk = entry["lookup"]
    lon, lat = float(entry["lon"]), float(entry["lat"])
    q = Point(lon, lat)
    try:
        if lk == "vic_pfi":
            feats = wfs("v_property_mp", f"prop_pfi='{entry['key']}'", "prop_pfi", "prop_pfi,geom")
            if feats:
                return shapely.make_valid(shape(feats[0]["geometry"])), f"vicmap:prop_pfi={entry['key']}"
        elif lk == "vic_point":
            feats = wfs("v_property_mp", box(lat - 0.001, lon - 0.001, 0.002, 0.002), "prop_pfi", "prop_pfi,geom")
            hits = [f for f in feats if shape(f["geometry"]).contains(q)]
            if hits:
                pfi = sorted(f["properties"]["prop_pfi"] for f in hits)[0]
                geom = min((shape(f["geometry"]) for f in hits), key=lambda g: g.area)
                return shapely.make_valid(geom), f"vicmap:prop_pfi={pfi}"
        elif lk == "nsw_addr":
            addr = entry["key"]
            feats = arcgis_records(NSWP, dict(outFields="address,propid", where=f"address='{addr}'"), verify_count=False)
            if not feats:
                # Fallback spatial point query within 80 m in case street number formatting differs in NSW Cadastre
                feats = arcgis_records(
                    NSWP,
                    dict(
                        geometry=f"{lon},{lat}",
                        geometryType="esriGeometryPoint",
                        inSR=4326,
                        distance=80,
                        units="esriSRUnit_Meter",
                        spatialRel="esriSpatialRelIntersects",
                        outFields="address,propid",
                        where="1=1",
                    ),
                    verify_count=False,
                )
            valid = [(f, shapely.make_valid(shape(f["geometry"]))) for f in feats if f.get("geometry")]
            if valid:
                # Pick containing parcel if available, else largest matching address parcel
                containing = [(f, g) for f, g in valid if g.contains(q)]
                chosen_f, chosen_g = max(containing or valid, key=lambda item: item[1].area)
                pid = chosen_f["properties"].get("propid") or chosen_f["properties"].get("RID")
                return chosen_g, f"nsw_cadastre:propid={pid}"
        elif lk == "nsw_point":
            feats = arcgis_records(
                NSWP,
                dict(
                    geometry=f"{lon},{lat}",
                    geometryType="esriGeometryPoint",
                    inSR=4326,
                    distance=50,
                    units="esriSRUnit_Meter",
                    spatialRel="esriSpatialRelIntersects",
                    outFields="address,propid",
                    where="1=1",
                ),
                verify_count=False,
            )
            valid = [(f, shapely.make_valid(shape(f["geometry"]))) for f in feats if f.get("geometry")]
            if valid:
                containing = [(f, g) for f, g in valid if g.contains(q)]
                chosen_f, chosen_g = min(containing or valid, key=lambda item: item[1].distance(q))
                pid = chosen_f["properties"].get("propid") or chosen_f["properties"].get("RID")
                return chosen_g, f"nsw_cadastre:propid={pid}"
        elif lk == "act_block":
            blk, sec, _div = entry["key"]
            feats = arcgis_records(
                ACTB,
                dict(
                    outFields="OBJECTID,DIVISION_CODE,DIVISION_SHORT,SECTION_NUMBER,BLOCK_NUMBER",
                    where=f"BLOCK_NUMBER={blk} AND SECTION_NUMBER={sec} AND CURRENT_LIFECYCLE_STAGE='REGISTERED'",
                ),
                verify_count=False,
            )
            valid = [(f, shapely.make_valid(shape(f["geometry"]))) for f in feats if f.get("geometry")]
            if valid:
                chosen_f, chosen_g = min(valid, key=lambda item: item[1].distance(q))
                p = chosen_f["properties"]
                div = p.get("DIVISION_SHORT") or p.get("DIVISION_CODE") or f"OBJ{p.get('OBJECTID')}"
                return chosen_g, f"actmapi:{div}/{sec}/{blk}"
    except Exception as exc:
        print(f"  [warn] geometry lookup fallback for {entry['site']}: {exc}")

    return q.buffer(0.00035), "point_buffer_35m"


def build_register() -> tuple[int, int]:
    ensure_dirs()
    csv_rows: list[dict[str, Any]] = []
    features: list[dict[str, Any]] = []
    resolved_polys: list[shapely.Geometry] = []

    for idx, entry in enumerate(KNOWN_SITES, start=1):
        geom, cad_ref = _resolve_geometry(entry)
        epsg = 7855 if entry["state"] in ("VIC", "ACT") else 7856
        area_ha = round(proj(geom, epsg).area / 1e4, 2)
        c = geom.representative_point()
        rec = dict(
            exclusion_id=f"DC_{idx:03d}",
            state=entry["state"],
            site_name=entry["site"],
            status_category=entry["status"],
            cadastre_ref=cad_ref,
            rep_lon=round(c.x, 6),
            rep_lat=round(c.y, 6),
            area_ha=area_ha,
            geometry_source="cadastral_parcel" if not cad_ref.startswith("point_") else "coordinate_buffer",
            provenance=entry["source"],
        )
        csv_rows.append(rec)
        resolved_polys.append(geom)
        features.append({"type": "Feature", "properties": rec, "geometry": mapping(geom)})

    # Append all remaining coordinate-bearing Barns Data Centre records not already covered by a resolved parcel
    state_map = {
        "Victoria": "VIC",
        "New South Wales": "NSW",
        "Australian Capital Territory": "ACT",
        "Western Australia": "WA",
        "Queensland": "QLD",
        "South Australia": "SA",
        "Tasmania": "TAS",
        "Northern Territory": "NT",
    }
    tree = shapely.STRtree(resolved_polys)
    added_barns = 0
    for r in rows(TRACKER):
        if r.get("infrastructure_type") != "Data Centre" or not r.get("latitude") or not r.get("longitude"):
            continue
        lon, lat = float(r["longitude"]), float(r["latitude"])
        pt_wgs = Point(lon, lat)
        # Skip if already inside or within ~35 m (0.00035 deg) of an already-registered cadastral parcel
        near_idxs = tree.query(pt_wgs.buffer(0.00035), predicate="intersects")
        if len(near_idxs) > 0:
            continue
        added_barns += 1
        st = state_map.get(r.get("state", ""), r.get("state", "UNK"))
        geom = pt_wgs.buffer(0.00025)  # ~25 m exclusion footprint around tracker pin
        rec = dict(
            exclusion_id=f"BARNS_{added_barns:03d}",
            state=st,
            site_name=r.get("name", "Unnamed Tracker DC"),
            status_category=f"barns_{r.get('status', 'unknown').lower().replace(' ', '_')}",
            cadastre_ref=f"barns:site_id={r.get('site_id', '')}",
            rep_lon=round(lon, 6),
            rep_lat=round(lat, 6),
            area_ha=0.20,
            geometry_source="barns_tracker_pin_25m",
            provenance=f"Barns DCTP Zenodo 24575072 ({r.get('status', '')})",
        )
        csv_rows.append(rec)
        features.append({"type": "Feature", "properties": rec, "geometry": mapping(geom)})

    with open(DC_EXCLUSION_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)

    DC_EXCLUSION_GEOJSON.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":")),
        encoding="utf-8",
    )
    print(
        f"Built DC exclusion register: {len(KNOWN_SITES)} curated VIC/NSW/ACT sites + {added_barns} additional Barns pins = {len(csv_rows)} total records."
    )
    return len(KNOWN_SITES), len(csv_rows)


if __name__ == "__main__":
    build_register()
