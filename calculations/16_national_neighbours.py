"""National Neighbour, Building, Street-Edge, and Land-Age Pipeline (Hardened v3.0).
Fixes P1-REP-04, P1-REP-05, P1-ROB-05, P2-ROB-01, and P2-ROB-02:
1. Dynamic Overture bounding box (`site_extent ± (RADIUS_KM + 1.5 km)`): 10 km fallbacks (e.g. CDC Hume Two, Fyshwick,
   Equinix SY7, Vocus Mitcham) never clip Overture buildings or roads.
2. Jurisdictional road-reserve street-edge measurement (`street_edge_m`):
   - Evaluates ALL constituent exterior rings of Polygon and MultiPolygon parcels (`exterior_rings_clockwise`).
   - Requires the 8 m outward normal point to lie inside an official public road-reserve polygon
     (VIC `road_casement_polygon`, NSW `RoadCorridor` + `Road`, ACT `ACTGOV_ROAD_RESERVES`) AND within 40 m of an
     open, non-freeway public road centreline (VIC `tr_road` class 1-5 open/sealed; NSW/ACT Overture non-motorway
     roads including `service` roads inside gazetted road corridors). Restores VIC agreement with `09_street_frontage.py`
     (e.g. `Vocus Mitcham` ~30 m rather than 378 m).
3. Jurisdictional cadastre, zone, split-zone, strata, and ID fixes:
   - Tiles VIC `plan_zone` queries and restricts `UGZ2` strictly to Wyndham LGA (`lga='WYNDHAM'`, Truganina Employment Area).
   - Assigns split-zoned parcels by dominant-area intersection (`>= 50%` of parcel area inside eligible zones) rather
     than `representative_point()`.
   - Uses verified native server units for pre-filtering (ACT `EPSG:7855` true m², NSW `EPSG:3857` `1/cos²(lat)`,
     VIC local latitude `m2_per_deg2(lat)`), followed by exact projected `EPSG:7855`/`7856` `[0.5, 2.0]` ratio checks.
   - Tightens study-site overlap exclusion to `< 1%` of `min(u.area, s.area)` and excludes all 3-source data-centre
     cadastral polygons + 10 m buffer (`dc_exclusion_footprints.geojson`).
   - Deterministically deduplicates strata outlines via `min(str(property_id))` and eliminates null ACT `None/0/*` IDs.
   - Reports both standard (`Overture >= 10% OR WSF >= 50%`) and strict (`Overture >= 10%`) comparator counts.
   - Writes structured logs to `results/16_log.txt`.
Zero imagery and zero vegetation are opened.

Usage:
  python 16_national_neighbours.py all
  python 16_national_neighbours.py REGION [RADIUS_KM] [SITE_SUBSTRING]
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import time
import urllib.parse as U
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import duckdb
import numpy as np
import shapely
from pyproj import Transformer
from shapely import STRtree
from shapely.geometry import Point, shape

import building_age as BA
from build_dc_exclusion_register import build_register
from common import (
    DC_EXCLUSION_GEOJSON,
    OUT,
    SNAPSHOT_MODE,
    SNAPSHOTS,
    arcgis_records,
    box,
    ensure_dirs,
    m2_per_deg2,
    save,
    wfs,
)
from station_generator import exterior_rings_clockwise

REL = "2026-12-16.0"
NSWP = "https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Land_Parcel_Property_Theme/FeatureServer/12/query"
NSW_RC = "https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Land_Parcel_Property_Theme/FeatureServer/5/query"
NSW_RD = "https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Land_Parcel_Property_Theme/FeatureServer/6/query"
NSWZ = "https://mapprod3.environment.nsw.gov.au/arcgis/rest/services/Planning/EPI_Primary_Planning_Layers/MapServer/2/query"
ACT_BASE = "https://services1.arcgis.com/E5n4f1VY84i0xSjy/arcgis/rest/services/"
ACTB = ACT_BASE + "ACTGOV_BLOCKS/FeatureServer/0/query"
ACTZ = ACT_BASE + "ACTGOV_TP_LAND_USE_ZONE/FeatureServer/1/query"
ACT_RR = ACT_BASE + "ACTGOV_ROAD_RESERVES/FeatureServer/0/query"

REGION_SITES: dict[str, dict[str, Any]] = {
    "wsyd": {
        "AirTrunk SYD1": ("35 HUNTINGWOOD DRIVE HUNTINGWOOD", 150.88162, -33.79950),
        "Digital Realty SYD10": ("1-11 TEMPLAR ROAD ERSKINE PARK", 150.79593, -33.81618),
        "Digital Realty SYD11": ("15 TEMPLAR ROAD ERSKINE PARK", 150.79543, -33.81746),
        "Digital Realty SYD14": ("16 LOCKWOOD ROAD ERSKINE PARK", 150.79850, -33.81836),
        "Equinix SY6": ("8-14 EGERTON STREET SILVERWATER", 151.05327, -33.83672),
        "Equinix SY9x": ("8A GRAND AVENUE ROSEHILL", 151.03553, -33.82236),
        "Dataspace Greystanes": ("6 BELLEVUE CIRCUIT PEMULWUY", 150.92400, -33.82126),
        "CDC Eastern Creek": ("17 ROBERTS ROAD EASTERN CREEK", 150.83858, -33.81779),
    },
    "esyd": {
        "Equinix SY3": ("47-49 BOURKE ROAD ALEXANDRIA", 151.19293, -33.91176),
        "Equinix SY4/SY5": ("200 BOURKE ROAD ALEXANDRIA", 151.18941, -33.91817),
    },
    "wol": {
        "Equinix SY7": ("LATHE PLACE UNANDERRA", 150.84450, -34.46080),
    },
    "act": {
        "CDC Fyshwick": (7, 85, 149.18340, -35.33800),
        "Equinix CA1": (22, 47, 149.13536, -35.20850),
        "CDC Hume Two": (103, 7, 149.16370, -35.39590),
    },
    "melw": {
        "AirTrunk MEL1": ("430872848", 144.773648, -37.800397),
        "NEXTDC M3": ("1097450", 144.863573, -37.804556),
        "CDC Brooklyn": ("453269801", 144.842294, -37.818303),
        "Digital Realty MEL10": ("210569759", 144.779311, -37.781931),
        "Digital Realty MEL11": ("210569767", 144.777769, -37.781684),
        "Equinix ME4": ("210572955", 144.786160, -37.788365),
        "STACK MEL01": ("430008011", 144.747642, -37.819933),
        "AWS MEL22": ("430214938", 144.755673, -37.838017),
        "Microsoft Cawley Road": ("1089575", 144.858881, -37.822419),
    },
    "melc": {
        "NEXTDC M2": ("214554170", 144.875694, -37.708029),
        "Equinix ME1/ME2": ("221794916", 144.915400, -37.822705),
    },
    "mele": {
        "Telstra Clayton": ("468471", 145.133442, -37.919833),
        "Fujitsu Noble Park North": ("1679314", 145.184961, -37.948203),
        "Vocus Mitcham": ("67126", 145.187735, -37.821432),
    },
}

COMMERCIAL = ("Equinix SY3", "Equinix ME1/ME2", "Fujitsu Noble Park North", "Vocus Mitcham")


def _site_lon_lat(reg: str, spec: Any) -> tuple[float, float]:
    if reg == "act":
        return float(spec[2]), float(spec[3])
    return float(spec[1]), float(spec[2])


def compute_dynamic_box(reg: str, sites: dict[str, Any], km: float) -> tuple[float, float, float, float]:
    """Compute guaranteed-unclipped Overture download bbox: site_extent ± (km + 1.5 km)."""
    coords = [_site_lon_lat(reg, sp) for sp in sites.values()]
    lons = [c[0] for c in coords]
    lats = [c[1] for c in coords]
    mean_lat = sum(lats) / len(lats)
    pad_km = km + 1.5
    dlat = pad_km / 110.574
    dlon = pad_km / (111.320 * math.cos(math.radians(mean_lat)))
    return (
        round(min(lons) - dlon, 3),
        round(min(lats) - dlat, 3),
        round(max(lons) + dlon, 3),
        round(max(lats) + dlat, 3),
    )


def load_overture_outlines(reg: str, dyn_box: tuple[float, float, float, float]) -> tuple[list[shapely.Geometry], list[shapely.Geometry]]:
    """Fetch or replay Overture buildings (>100 m² bbox) and non-motorway roads (incl. service roads) inside dyn_box."""
    ensure_dirs()
    b_tag = hashlib.sha256(f"{REL}:{reg}:{dyn_box}".encode("utf-8")).hexdigest()[:12]
    f = {k: SNAPSHOTS / f"overture_{reg}_{b_tag}_{k}.parquet" for k in ("b", "r")}

    need_fetch = SNAPSHOT_MODE == "freeze" or not all(p.exists() and p.stat().st_size > 500 for p in f.values())
    if need_fetch:
        if SNAPSHOT_MODE == "offline":
            raise RuntimeError(f"Offline snapshot mode enabled, missing Overture Parquet for {reg} {dyn_box}")
        p = U.urlparse(os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY") or "")
        held = {k: os.environ.pop(k) for k in list(os.environ) if k.lower() in ("http_proxy", "https_proxy", "all_proxy")}
        try:
            cfg = (
                dict(
                    http_proxy=f"{p.hostname}:{p.port}",
                    http_proxy_username=U.unquote(p.username or ""),
                    http_proxy_password=U.unquote(p.password or ""),
                )
                if p.hostname
                else {}
            )
            c = duckdb.connect(config=cfg)
            c.execute(
                f"SET memory_limit='2GB'; SET threads=4; SET home_directory='{SNAPSHOTS}'; "
                f"SET extension_directory='{SNAPSHOTS}/ext'; INSTALL httpfs; LOAD httpfs; "
                f"SET s3_region='us-west-2'; INSTALL spatial; LOAD spatial;"
            )
            w = f"bbox.xmin<{dyn_box[2]} AND bbox.xmax>{dyn_box[0]} AND bbox.ymin<{dyn_box[3]} AND bbox.ymax>{dyn_box[1]}"
            src = f"s3://overturemaps-us-west-2/release/{REL}/theme="
            c.execute(
                f"COPY (SELECT ST_AsWKB(geometry) AS g FROM read_parquet('{src}buildings/type=building/*') "
                f"WHERE {w} AND (bbox.xmax-bbox.xmin)*(bbox.ymax-bbox.ymin)*1.02e10>100) TO '{f['b']}' (FORMAT parquet)"
            )
            c.execute(
                f"COPY (SELECT ST_AsWKB(geometry) AS g FROM read_parquet('{src}transportation/type=segment/*') "
                f"WHERE {w} AND subtype='road' AND class IN "
                f"('trunk','primary','secondary','tertiary','residential','unclassified','living_street','service')) "
                f"TO '{f['r']}' (FORMAT parquet)"
            )
        finally:
            os.environ.update(held)

    return [
        [shapely.from_wkb(bytes(r[0])) for r in duckdb.sql(f"SELECT g FROM '{f[k]}'").fetchall()]
        for k in ("b", "r")
    ]


def load_dc_exclusion_polygons(epsg: int, state_code: str) -> list[shapely.Geometry]:
    """Load all 3-source data-centre cadastral footprints for state_code, projected & buffered by 10 m."""
    if not DC_EXCLUSION_GEOJSON.exists():
        build_register()
    tr = Transformer.from_crs(4326, epsg, always_xy=True)
    flat_fn = lambda g: shapely.make_valid(shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1]))))
    fc = json.loads(DC_EXCLUSION_GEOJSON.read_text(encoding="utf-8"))
    polys = []
    for feat in fc["features"]:
        if feat["properties"].get("state") == state_code and feat.get("geometry"):
            polys.append(flat_fn(shape(feat["geometry"])).buffer(10.0))
    return polys


def measure_street_edge_m(
    g: shapely.Geometry,
    res_tree: STRtree,
    rd_tree: STRtree,
    max_road_dist_m: float = 40.0,
) -> int:
    """Metres of boundary across ALL constituent exterior rings whose 8 m outward normal lies in an official
    public road-reserve polygon AND within max_road_dist_m of an eligible non-freeway public road centreline.
    """
    total_hits = 0
    for ring in exterior_rings_clockwise(g):
        if ring.length < 2.0:
            continue
        d = np.arange(1.0, ring.length, 2.0)
        if len(d) == 0:
            continue
        a = shapely.get_coordinates(shapely.line_interpolate_point(ring, d))
        q = shapely.get_coordinates(shapely.line_interpolate_point(ring, np.minimum(d + 0.5, ring.length)))
        v = q - a
        v /= np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]
        m = np.column_stack([v[:, 1], -v[:, 0]])
        m[shapely.contains_xy(g, *(a + 0.5 * m).T)] *= -1.0
        o = shapely.points(a + 8.0 * m)

        outside_self = ~shapely.contains(g, o)
        in_res = np.zeros(len(o), dtype=bool)
        q_res = res_tree.query(o, predicate="intersects")
        if q_res.shape[1] > 0:
            in_res[q_res[0]] = True

        near_rd = np.zeros(len(o), dtype=bool)
        idx_rd, _ = rd_tree.query_nearest(o, max_distance=max_road_dist_m, all_matches=False)
        if len(idx_rd) > 0:
            near_rd[idx_rd] = True

        total_hits += int((outside_self & in_res & near_rd).sum())
    return total_hits * 2


def run_region(reg: str, km: float = 5.0, only: str = "") -> tuple[list[dict[str, Any]], list[dict[str, Any]], str]:
    t0 = time.time()
    sites = {k: v for k, v in REGION_SITES[reg].items() if only in k}
    if not sites:
        raise SystemExit(f"No sites matched only={only!r} in region {reg!r}")

    epsg = 7855 if (reg == "act" or reg.startswith("mel")) else 7856
    state_code = "ACT" if reg == "act" else ("VIC" if reg.startswith("mel") else "NSW")
    tr = Transformer.from_crs(4326, epsg, always_xy=True)
    flat = lambda g: shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1])))
    poly = lambda g: shapely.make_valid(flat(g))

    dyn_box = compute_dynamic_box(reg, sites, km)
    Bl_raw, Rd_raw = load_overture_outlines(reg, dyn_box)
    Bl = [poly(b) for b in Bl_raw]
    Bt = STRtree(Bl)
    Rd_overture = [flat(r) for r in Rd_raw]
    dc_excl_polys = load_dc_exclusion_polygons(epsg, state_code)
    dc_excl_tree = STRtree(dc_excl_polys)

    def load_site_and_candidates(item: tuple[str, Any]):
        n, a = item
        reach = km * 1000.0 + 250.0
        site_id_self = ""
        if reg == "act":
            feats = arcgis_records(
                ACTB,
                dict(
                    outFields="OBJECTID,DIVISION_CODE,DIVISION_SHORT,SECTION_NUMBER,BLOCK_NUMBER",
                    where=f"BLOCK_NUMBER={a[0]} AND SECTION_NUMBER={a[1]} AND CURRENT_LIFECYCLE_STAGE='REGISTERED'",
                ),
            )
            q = Point(a[2], a[3])
            chosen = min(feats, key=lambda f: shape(f["geometry"]).distance(q))
            g = shape(chosen["geometry"])
            pr = chosen["properties"]
            div = pr.get("DIVISION_SHORT") or pr.get("DIVISION_CODE") or f"ACT_OBJ{pr.get('OBJECTID')}"
            site_id_self = f"{div}/{pr.get('SECTION_NUMBER')}/{pr.get('BLOCK_NUMBER')}"
        elif reg.startswith("mel"):
            feats = wfs("v_property_mp", box(a[2] - 0.0008, a[1] - 0.0008, 0.0016, 0.0016), "prop_pfi", "prop_pfi,geom")
            g = [shape(f["geometry"]) for f in feats if str(f["properties"]["prop_pfi"]) == str(a[0])][0]
            site_id_self = str(a[0])
        else:
            addr, lon, lat = a
            feats = arcgis_records(NSWP, dict(outFields="address,propid", where=f"address='{addr}'"))
            if not feats:
                feats = arcgis_records(
                    NSWP,
                    dict(
                        geometry=f"{lon},{lat}",
                        geometryType="esriGeometryPoint",
                        inSR=4326,
                        distance=60,
                        units="esriSRUnit_Meter",
                        spatialRel="esriSpatialRelIntersects",
                        outFields="address,propid",
                        where="1=1",
                    ),
                )
            chosen = max(feats, key=lambda f: shape(f["geometry"]).area)
            g = shape(chosen["geometry"])
            site_id_self = str(chosen["properties"].get("propid") or chosen["properties"].get("RID"))

        g = shapely.make_valid(g)
        s = poly(g)
        c = g.representative_point()
        near = dict(
            geometry=f"{c.x},{c.y}",
            geometryType="esriGeometryPoint",
            inSR=4326,
            distance=reach,
            units="esriSRUnit_Meter",
            spatialRel="esriSpatialRelIntersects",
        )

        # Fetch parcels, zones, and official jurisdictional road reserves for this catchment
        if reg == "act":
            Z_raw = [
                f["geometry"]
                for f in arcgis_records(
                    ACTZ, {**near, "outFields": "LAND_USE_ZONE_CODE_ID", "where": "LAND_USE_ZONE_CODE_ID IN ('IZ1','IZ2')"}
                )
            ]
            # ACT Shape__Area is native EPSG:7855 true m² (verified); use generous [0.35, 2.50] server pre-filter
            P_feats = arcgis_records(
                ACTB,
                {
                    **near,
                    "outFields": "OBJECTID,DIVISION_CODE,DIVISION_SHORT,SECTION_NUMBER,BLOCK_NUMBER",
                    "where": f"CURRENT_LIFECYCLE_STAGE='REGISTERED' AND Shape__Area BETWEEN {s.area * 0.35:.1f} AND {s.area * 2.50:.1f}",
                },
            )
            P = []
            for f in P_feats:
                pr = f["properties"]
                div = pr.get("DIVISION_SHORT") or pr.get("DIVISION_CODE") or f"ACT_OBJ{pr.get('OBJECTID')}"
                sec = pr.get("SECTION_NUMBER") if pr.get("SECTION_NUMBER") is not None else 0
                blk = pr.get("BLOCK_NUMBER") if pr.get("BLOCK_NUMBER") is not None else pr.get("OBJECTID")
                P.append((f"{div}/{sec}/{blk}", f["geometry"]))

            rr_feats = arcgis_records(ACT_RR, {**near, "outFields": "OBJECTID,ROAD_HIERARCHY", "where": "1=1"})
            res_polys = [poly(shape(f["geometry"])) for f in rr_feats if f.get("geometry")]
            rd_lines = Rd_overture

        elif reg.startswith("mel"):
            local_m2_deg2 = m2_per_deg2(c.y)
            m_lat = 111132.9
            m_lon = 111412.8 * math.cos(math.radians(c.y))
            h, w = reach / m_lat, reach / m_lon
            N_grid = 6 if km > 6.0 else 4
            J = [
                (c.y - h + i * (2 * h / N_grid), c.x - w + j * (2 * w / N_grid))
                for i in range(N_grid)
                for j in range(N_grid)
            ]
            dh, dw = 2 * h / N_grid, 2 * w / N_grid
            z_clause = (
                " AND zone_code='C2Z'"
                if n in COMMERCIAL
                else " AND (zone_code LIKE 'IN%' OR (zone_code='UGZ2' AND lga='WYNDHAM'))"
            )
            with ThreadPoolExecutor(6) as ex:
                Z_batches = list(ex.map(lambda b: wfs("plan_zone", box(*b, dh, dw) + z_clause, "pfi", "pfi,zone_code,lga,geom"), J))
                P_batches = list(
                    ex.map(
                        lambda b: wfs(
                            "v_property_mp",
                            box(*b, dh, dw)
                            + f" AND area(geom)>{0.35 * s.area / local_m2_deg2:.4e} AND area(geom)<{2.50 * s.area / local_m2_deg2:.4e} AND prop_status='A'",
                            "prop_pfi",
                            "prop_pfi,geom",
                        ),
                        J,
                    )
                )
            Z_raw = [f["geometry"] for F in Z_batches for f in F]
            P = [(str(f["properties"]["prop_pfi"]), f["geometry"]) for F in P_batches for f in F]

            # Fetch VIC road_casement_polygon and tr_road across the catchment box (paginated WFS)
            rc_feats = wfs("road_casement_polygon", box(c.y - h, c.x - w, 2 * h, 2 * w), "pfi", "pfi,geom")
            tr_feats = wfs(
                "tr_road",
                box(c.y - h, c.x - w, 2 * h, 2 * w) + " AND road_status='O' AND road_seal='1'",
                "pfi",
                "pfi,class_code,road_status,road_seal,geom",
            )
            res_polys = [poly(shape(f["geometry"])) for f in rc_feats if f.get("geometry")]
            rd_lines = [
                flat(shape(f["geometry"]))
                for f in tr_feats
                if f.get("geometry")
                and f["properties"].get("class_code") is not None
                and 1 <= int(f["properties"]["class_code"]) <= 5
            ]

        else:
            # NSW Shape__Area is Web Mercator EPSG:3857 (verified); scale by m_merc = 1 / cos^2(lat) with generous margin
            m_merc = 1.0 / (math.cos(math.radians(c.y)) ** 2)
            Z_raw = [
                f["geometry"]
                for f in arcgis_records(
                    NSWZ,
                    {
                        **near,
                        "outFields": "SYM_CODE",
                        "where": "SYM_CODE='E3'" if n in COMMERCIAL else "SYM_CODE IN ('E4','E5','IN1','IN2','IN3')",
                    },
                )
            ]
            P = [
                (str(f["properties"].get("propid") or f["properties"].get("RID")), f["geometry"])
                for f in arcgis_records(
                    NSWP,
                    {
                        **near,
                        "outFields": "propid",
                        "where": f"Shape__Area BETWEEN {s.area * m_merc * 0.35:.1f} AND {s.area * m_merc * 2.50:.1f}",
                    },
                )
            ]
            rc_feats = arcgis_records(NSW_RC, {**near, "outFields": "RID", "where": "1=1"})
            rd_feats = arcgis_records(NSW_RD, {**near, "outFields": "RID", "where": "1=1"})
            # Modern NSW Torrens industrial subdivisions (e.g. Eastern Creek M7 Hub, Pemulwuy Nelson Ridge) store
            # dedicated public road corridors as elongated polygons (compactness < 0.25) in FeatureServer/12 rather than layer 5/6
            subdiv_feats = arcgis_records(
                NSWP,
                {**near, "outFields": "RID", "where": "Shape__Area < 0.02 * Shape__Length * Shape__Length"},
            )
            rd_lines = Rd_overture
            rd_line_tree_tmp = STRtree(rd_lines or [Point(0, 0)])
            subdiv_road_polys = []
            for sf in subdiv_feats:
                if sf.get("geometry"):
                    sp = poly(shape(sf["geometry"]))
                    if len(rd_line_tree_tmp.query(sp, predicate="intersects")) > 0:
                        subdiv_road_polys.append(sp)
            res_polys = [poly(shape(f["geometry"])) for f in (rc_feats + rd_feats) if f.get("geometry")] + subdiv_road_polys

        Z_proj = [poly(shape(x)) for x in Z_raw if x]
        z_tree = STRtree(Z_proj)
        res_tree = STRtree(res_polys or [Point(0, 0)])
        rd_tree = STRtree(rd_lines or [Point(0, 0)])

        C: dict[tuple[int, int, int], tuple[str, shapely.Geometry, shapely.Geometry, float]] = {}
        for pid, geom_json in P:
            if not geom_json or str(pid) == site_id_self:
                continue
            h = shapely.make_valid(shape(geom_json))
            u = poly(h)
            if u.is_empty or u.area <= 0 or u.length <= 0:
                continue
            r = u.area / s.area
            if not (0.5 <= r <= 2.0):
                continue
            if (4.0 * math.pi * u.area / (u.length ** 2)) < 0.35:
                continue
            if u.centroid.distance(s.centroid) > km * 1000.0:
                continue
            # Tight overlap exclusion (<1% of min area) against study parcel
            if u.intersection(s).area >= 0.01 * min(u.area, s.area):
                continue
            # Exclude any parcel overlapping or within 10 m of ANY 3-source DC cadastral polygon
            if len(dc_excl_tree.query(u, predicate="intersects")) > 0:
                continue
            # Dominant-area split-zone test: >= 50% of parcel area must lie inside eligible zone polygons
            z_hits = z_tree.query(u, predicate="intersects")
            if len(z_hits) == 0:
                continue
            z_cov = shapely.union_all([Z_proj[idx] for idx in z_hits]).intersection(u).area
            if z_cov < 0.50 * u.area:
                continue

            dedup_key = (round(u.centroid.x), round(u.centroid.y), round(u.area))
            # Deterministic strata deduplication: always keep lexicographically smallest property_id
            if dedup_key not in C or str(pid) < C[dedup_key][0]:
                C[dedup_key] = (str(pid), h, u, r)

        cand_list = sorted(C.values(), key=lambda item: item[0])
        return n, g, s, cand_list, res_tree, rd_tree

    with ThreadPoolExecutor(min(4, len(sites))) as ex:
        D = list(ex.map(load_site_and_candidates, sites.items()))

    def cover(g_proj: shapely.Geometry) -> float:
        idxs = [j for j in Bt.query(g_proj, predicate="intersects") if Bl[j].intersection(g_proj).area > 0.5 * Bl[j].area]
        return float(shapely.union_all([Bl[j] for j in idxs]).intersection(g_proj).area / g_proj.area) if idxs else 0.0

    age_inputs = {("dc", n): g for n, g, *_ in D} | {("c", pid): h for _, _, _, C, _, _ in D for pid, h, _, _ in C}
    A = BA.date_properties(age_inputs, return_extended=True)

    R: list[dict[str, Any]] = []
    Q: list[dict[str, Any]] = []
    log_lines: list[str] = [f"=== Region {reg} | radius={km}km | only={only!r} | dyn_box={dyn_box} ==="]

    for n, g, s, C, res_tree, rd_tree in D:
        y, dc_wsf_share, after25, from25 = A[("dc", n)]
        b = s.bounds
        T_rows: list[dict[str, Any]] = []
        for pid, h, u, r in C:
            a, share, c_after25, _c_from25 = A[("c", pid)]
            k = cover(u)
            is_built = (k >= 0.10) or (share >= 0.50)
            is_strict_ov = k >= 0.10
            se_m = measure_street_edge_m(u, res_tree, rd_tree) if (2.0 / 3.0 <= r <= 1.5) else ""
            T_rows.append(
                dict(
                    site=n,
                    property_id=pid,
                    area_ratio=round(r, 3),
                    distance_m=round(u.centroid.distance(s.centroid)),
                    building_cover=round(k, 3),
                    built_up_share=round(share, 3),
                    built=is_built,
                    built_overture_strict=is_strict_ov,
                    land_first_built_on=a,
                    after_jan_2025_pct=round(100.0 * c_after25, 1),
                    similar_age=(y is not None and a is not None and abs(float(a) - float(y)) <= 10.0),
                    street_edge_m=se_m,
                )
            )
        B = [t for t in T_rows if t["built"]]
        B_strict = [t for t in T_rows if t["built_overture_strict"]]
        W = [t for t in B if t["street_edge_m"] != "" and int(t["street_edge_m"]) >= 20]
        W_strict = [t for t in B_strict if t["street_edge_m"] != "" and int(t["street_edge_m"]) >= 20]
        Q += T_rows

        w_exp = b[2] - b[0] + 40.0
        h_exp = b[3] - b[1] + 40.0
        mp = round(w_exp * h_exp / (0.075 ** 2) / 1e6, 1)
        site_rec = dict(
            site=n,
            radius_km=km,
            area_ha=round(s.area / 1e4, 2),
            building_cover_open_data=round(cover(s), 2),
            wsf_built_up_share=round(dc_wsf_share, 2),
            street_edge_m=measure_street_edge_m(s, res_tree, rd_tree),
            export_megapixels=mp,
            export_tiles_50mp=max(1, math.ceil(mp / 48.0)),
            land_first_built_on=y,
            after_jan_2025_pct=round(100.0 * after25, 1),
            from_jan_2025_pct=round(100.0 * from25, 1),
            same_zone_and_size=len(T_rows),
            open_data_neighbours=len(B),
            open_data_neighbours_strict_overture=len(B_strict),
            kept_only_by_wsf=sum(t["building_cover"] < 0.10 for t in B),
            open_data_similar_age=sum(bool(t["similar_age"]) for t in B),
            nearmap_candidates=len(W),
            nearmap_candidates_strict_overture=len(W_strict),
            nearmap_similar_age=sum(bool(t["similar_age"]) for t in W),
        )
        R.append(site_rec)
        print(site_rec, flush=True)
        log_lines.append(json.dumps(site_rec))

    tag = f"{reg}{'_' + ''.join(ch for ch in only if ch.isalnum()) if only else ''}_{km:g}km"
    save(f"national_{tag}.csv", R)
    save(f"national_candidates_{tag}.csv", Q)
    done_msg = f"Completed {tag} in {round(time.time() - t0, 1)} s ({len(R)} sites, {len(Q)} candidates)"
    print(done_msg, flush=True)
    log_lines.append(done_msg)
    return R, Q, "\n".join(log_lines)


def run_all_national() -> None:
    logs: list[str] = []
    # 1. All 7 regions at primary 5 km radius
    for reg in ("act", "wol", "esyd", "wsyd", "melc", "mele", "melw"):
        _, _, lg = run_region(reg, 5.0, "")
        logs.append(lg)
    # 2. Pre-specified 10 km fallback diagnostics (Hume Two, Fyshwick similar-age, SY7 tight pool, Vocus Mitcham small pool)
    for reg, km, only in (
        ("act", 10.0, "Hume Two"),
        ("act", 10.0, "Fyshwick"),
        ("wol", 10.0, "SY7"),
        ("mele", 10.0, "Vocus Mitcham"),
    ):
        _, _, lg = run_region(reg, km, only)
        logs.append(lg)
    (OUT / "16_log.txt").write_text("\n\n".join(logs) + "\n", encoding="utf-8")


if __name__ == "__main__":
    arg1 = sys.argv[1] if len(sys.argv) > 1 else "all"
    if arg1 == "all":
        run_all_national()
    else:
        km_arg = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
        only_arg = sys.argv[3] if len(sys.argv) > 3 else ""
        _, _, lg = run_region(arg1, km_arg, only_arg)
        with open(OUT / "16_log.txt", "a", encoding="utf-8") as lf:
            lf.write(lg + "\n")
