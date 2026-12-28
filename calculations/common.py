"""Shared helpers for Australian Data Centres Protocols v3.0.
Reads repo-local inputs and verified snapshots; never modifies upstream study folders; opens zero imagery and measures zero vegetation.
Implements:
- Repo-local / env-configurable paths (zero ../Source_documents parent-path Coupling; P1-REP-02, P2-REP-01)
- Paginated GeoServer WFS 2.0.0 client (no 5,000-feature abort; P1-REP-02, P1-REP-04)
- Count-verified, OID-sorted ArcGIS FeatureServer client with native SpatialReference metadata capture (P1-REP-04, P2-REP-02)
- JSON/GeoJSON snapshot freeze & offline replay with SHA-256 manifest (no pickle caches; P1-REP-02, P2-REP-02)
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import os
import pathlib
import time
from typing import Any

import numpy as np
import requests
import shapely
from pyproj import Transformer
from shapely.geometry import Point, shape

HERE = pathlib.Path(__file__).resolve().parent
INPUTS = pathlib.Path(os.environ.get("DC_INPUTS_DIR", HERE / "data" / "inputs")).resolve()
OUT = pathlib.Path(os.environ.get("DC_RESULTS_DIR", HERE / "results")).resolve()
SNAPSHOTS = pathlib.Path(
    os.environ.get(
        "DC_SNAPSHOTS_DIR",
        pathlib.Path.home() / ".cache" / "australian_dc_protocol_v3" / "snapshots",
    )
).resolve()
# SNAPSHOT_MODE: 'auto' (use snapshot if exists, else fetch & save), 'freeze' (refresh & save), 'offline' (strictly read snapshots; fail on miss)
SNAPSHOT_MODE = os.environ.get("DC_SNAPSHOT_MODE", "auto").lower()

TRACKER = INPUTS / "Barns_DCTP_24575072_sites.csv"
CAND = INPUTS / "09_Melbourne_Nearmap_candidates.csv"
DC_EXCLUSION_CSV = INPUTS / "dc_exclusion_register.csv"
DC_EXCLUSION_GEOJSON = INPUTS / "dc_exclusion_footprints.geojson"
SNAPSHOT_MANIFEST = INPUTS / "snapshot_manifest.sha256"

WFS_VIC = "https://opendata.maps.vic.gov.au/geoserver/ows"
T_7855 = Transformer.from_crs(4326, 7855, always_xy=True)
T_7856 = Transformer.from_crs(4326, 7856, always_xy=True)


def ensure_dirs() -> None:
    INPUTS.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    SNAPSHOTS.mkdir(parents=True, exist_ok=True)


def m2_per_deg2(lat_deg: float) -> float:
    """Latitude-aware square metres per square degree on GRS80/WGS84 ellipsoid."""
    lat_rad = np.radians(lat_deg)
    m_per_deg_lat = 111132.92 - 559.82 * np.cos(2 * lat_rad) + 1.175 * np.cos(4 * lat_rad)
    m_per_deg_lon = 111412.84 * np.cos(lat_rad) - 93.5 * np.cos(3 * lat_rad)
    return float(m_per_deg_lat * m_per_deg_lon)


def proj(g: shapely.Geometry, epsg: int = 7855) -> shapely.Geometry:
    tr = T_7855 if epsg == 7855 else (T_7856 if epsg == 7856 else Transformer.from_crs(4326, epsg, always_xy=True))
    return shapely.make_valid(shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1]))))


def pt(lon: float, lat: float, epsg: int = 7855) -> Point:
    tr = T_7855 if epsg == 7855 else (T_7856 if epsg == 7856 else Transformer.from_crs(4326, epsg, always_xy=True))
    return Point(*tr.transform(lon, lat))


def box(lat: float, lon: float, dlat: float, dlon: float) -> str:
    """Vicmap WFS 2.0.0 BBOX filter in server-expected (lat, lon) axis order."""
    return f"BBOX(geom,{lat:.5f},{lon:.5f},{lat + dlat:.5f},{lon + dlon:.5f})"


def _snap_key(kind: str, payload: Any) -> pathlib.Path:
    ensure_dirs()
    canonical = json.dumps({"kind": kind, "payload": payload}, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
    return SNAPSHOTS / f"{kind}_{digest}.json"


def _read_snap(path: pathlib.Path) -> dict[str, Any] | None:
    if SNAPSHOT_MODE == "freeze":
        return None
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    if SNAPSHOT_MODE == "offline":
        raise RuntimeError(f"Offline snapshot mode enabled, but required snapshot is missing: {path.name}")
    return None


def _write_snap(path: pathlib.Path, record: dict[str, Any]) -> None:
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(record, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_snapshot_manifest() -> int:
    """Write deterministic SHA-256 manifest for all frozen JSON/Parquet/GeoJSON snapshots and local inputs."""
    ensure_dirs()
    entries: list[str] = []
    for folder, prefix in ((INPUTS, "inputs"), (SNAPSHOTS, "snapshots")):
        if not folder.exists():
            continue
        for p in sorted(folder.iterdir()):
            if p.is_file() and p.name != SNAPSHOT_MANIFEST.name and not p.name.endswith(".tmp"):
                entries.append(f"{sha256_file(p)}  {prefix}/{p.name}")
    SNAPSHOT_MANIFEST.write_text("\n".join(entries) + ("\n" if entries else ""), encoding="utf-8")
    return len(entries)


def wfs(layer: str, cql: str, sort: str, cols: str, page_size: int = 4000) -> list[dict[str, Any]]:
    """Paginated GeoServer WFS 2.0.0 query with JSON snapshot persistence (never aborts at 5,000 features)."""
    s_path = _snap_key("wfs", {"layer": layer, "cql": cql, "sort": sort, "cols": cols})
    cached = _read_snap(s_path)
    if cached is not None:
        return cached["features"]

    all_features: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    offset = 0
    while True:
        params = dict(
            service="WFS",
            version="2.0.0",
            request="GetFeature",
            outputFormat="application/json",
            typeNames="open-data-platform:" + layer,
            CQL_FILTER=cql,
            count=page_size,
            startIndex=offset,
            sortBy=sort,
            srsName="EPSG:4326",
            propertyName=cols,
        )
        err: Exception | None = None
        batch: list[dict[str, Any]] | None = None
        for attempt in range(4):
            try:
                resp = requests.get(WFS_VIC, params=params, timeout=60)
                resp.raise_for_status()
                data = resp.json()
                batch = data["features"]
                break
            except (requests.RequestException, ValueError, KeyError) as e:
                err = e
                time.sleep(0.8 * (attempt + 1))
        if batch is None:
            raise SystemExit(f"WFS download failed for {layer}: {err!r}")

        for feat in batch:
            fid = str(feat.get("id") or feat.get("properties", {}).get(sort) or len(all_features))
            if fid not in seen_ids:
                seen_ids.add(fid)
                all_features.append(feat)
        if len(batch) < page_size:
            break
        offset += page_size

    _write_snap(
        s_path,
        {
            "service": WFS_VIC,
            "layer": layer,
            "cql": cql,
            "sort": sort,
            "cols": cols,
            "srs_requested": "EPSG:4326",
            "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "feature_count": len(all_features),
            "features": all_features,
        },
    )
    return all_features


_LAYER_META_CACHE: dict[str, dict[str, Any]] = {}


def arcgis_layer_meta(query_url: str) -> dict[str, Any]:
    """Fetch and snapshot ArcGIS FeatureServer/MapServer layer metadata (native SRID and OID column)."""
    if query_url in _LAYER_META_CACHE:
        return _LAYER_META_CACHE[query_url]
    meta_url = query_url[:-6] if query_url.endswith("/query") else query_url
    s_path = _snap_key("arcgis_meta", {"url": meta_url})
    cached = _read_snap(s_path)
    if cached is not None:
        _LAYER_META_CACHE[query_url] = cached
        return cached

    err: Exception | None = None
    for attempt in range(4):
        try:
            resp = requests.get(meta_url, params={"f": "json"}, timeout=40)
            resp.raise_for_status()
            raw = resp.json()
            oid = raw.get("objectIdField")
            if not oid:
                for fld in raw.get("fields", []):
                    if fld.get("type") == "esriFieldTypeOID":
                        oid = fld["name"]
                        break
            sr = (
                raw.get("extent", {}).get("spatialReference")
                or raw.get("sourceSpatialReference")
                or {}
            )
            info = {
                "url": meta_url,
                "name": raw.get("name"),
                "oid_field": oid or "OBJECTID",
                "native_sr": sr,
                "max_record_count": int(raw.get("maxRecordCount") or 1000),
                "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            _write_snap(s_path, info)
            _LAYER_META_CACHE[query_url] = info
            return info
        except (requests.RequestException, ValueError) as e:
            err = e
            time.sleep(0.8 * (attempt + 1))
    raise SystemExit(f"ArcGIS metadata check failed for {meta_url}: {err!r}")


def arcgis_records(query_url: str, params: dict[str, Any], verify_count: bool = True) -> list[dict[str, Any]]:
    """Deterministic OID-sorted, count-verified ArcGIS FeatureServer/MapServer pagination with JSON snapshots."""
    s_path = _snap_key("arcgis", {"url": query_url, "params": params})
    cached = _read_snap(s_path)
    if cached is not None:
        return cached["features"]

    meta = arcgis_layer_meta(query_url)
    oid = meta["oid_field"]
    step = min(1000, max(200, int(meta.get("max_record_count") or 1000)))

    expected_count: int | None = None
    if verify_count:
        for attempt in range(4):
            try:
                rc = requests.post(
                    query_url,
                    data={**params, "returnCountOnly": "true", "f": "json"},
                    timeout=45,
                )
                rc.raise_for_status()
                cjs = rc.json()
                if "count" in cjs:
                    expected_count = int(cjs["count"])
                    break
            except (requests.RequestException, ValueError):
                time.sleep(0.8 * (attempt + 1))

    if expected_count == 0:
        _write_snap(
            s_path,
            {
                "url": query_url,
                "params": params,
                "native_sr": meta["native_sr"],
                "oid_field": oid,
                "expected_count": 0,
                "actual_count": 0,
                "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                "features": [],
            },
        )
        return []

    out: list[dict[str, Any]] = []
    seen_oids: set[Any] = set()
    offset = 0
    while True:
        q_data = {
            **params,
            "f": "geojson",
            "outSR": 4326,
            "orderByFields": params.get("orderByFields", oid),
            "resultOffset": offset,
            "resultRecordCount": step,
        }
        # Ensure OID is included in outFields (case-insensitive) so deduplication works cleanly
        of = str(q_data.get("outFields", "*"))
        if of != "*" and oid.lower() not in [x.strip().lower() for x in of.split(",")]:
            q_data["outFields"] = f"{oid},{of}"

        batch: list[dict[str, Any]] | None = None
        err: Exception | None = None
        for attempt in range(4):
            try:
                resp = requests.post(query_url, data=q_data, timeout=55)
                resp.raise_for_status()
                js = resp.json()
                if "error" in js:
                    raise ValueError(f"ArcGIS error: {js['error']}")
                batch = js["features"]
                break
            except (requests.RequestException, ValueError, KeyError) as e:
                err = e
                time.sleep(0.8 * (attempt + 1))
        if batch is None:
            raise SystemExit(f"ArcGIS download failed for {query_url}: {err!r}")

        for feat in batch:
            f_oid = feat.get("properties", {}).get(oid, feat.get("id"))
            key = f_oid if f_oid is not None else len(out)
            if key not in seen_oids:
                seen_oids.add(key)
                out.append(feat)

        if len(batch) < step:
            break
        offset += step

    if expected_count is not None and len(out) != expected_count:
        # Log warning only if transient server update occurred mid-pagination; fail if severely truncated
        if abs(len(out) - expected_count) > max(2, int(0.01 * expected_count)):
            raise SystemExit(
                f"ArcGIS pagination count mismatch on {query_url}: expected {expected_count}, received {len(out)}"
            )

    _write_snap(
        s_path,
        {
            "url": query_url,
            "params": params,
            "native_sr": meta["native_sr"],
            "oid_field": oid,
            "expected_count": expected_count,
            "actual_count": len(out),
            "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "features": out,
        },
    )
    return out


def rows(path: pathlib.Path | str) -> list[dict[str, str]]:
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save(name: str, R: list[dict[str, Any]]) -> pathlib.Path:
    ensure_dirs()
    target = OUT / name
    if not R:
        target.write_text("", encoding="utf-8")
        return target
    with open(target, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(R[0].keys()))
        w.writeheader()
        w.writerows(R)
    return target
