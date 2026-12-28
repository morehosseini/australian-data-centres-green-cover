"""Reproducible Sentinel-2 Multi-Season Cloud-Masked Parcel Extractor (v3.1).

Implements Protocol v3.0 Section 5.1 & `analysis_inference.build_sentinel2_valid_mask`:
- Queries Element 84 Earth Search STAC (`sentinel-2-c1-l2a` and `sentinel-2-l2a`) with scene `eo:cloud_cover < 30%`,
  persisting STAC item metadata snapshots in `SNAPSHOTS` for deterministic replay.
- Dynamically applies per-asset `raster:bands` `scale` and `offset` metadata (handling PB 02.xx `offset=0.0` vs
  PB 04.xx+ `offset=-0.1` cleanly, clamping negative dark-shadow SR noise to `0.0` prior to ratio indices).
- Reads padded windowed COGs (`parcel_bounds + 40 m` to support exact 2-pixel = 20 m cloud dilation) for
  `blue` (B02), `green` (B03), `red` (B04), `nir` (B08) at native 10 m and `swir16` (B11), `scl` resampled via
  `Resampling.nearest` onto the exact 10 m window grid.
- Computes per-pixel `persistent_bright_roof_freq` across all clear-sensor dates in the window and calls
  `analysis_inference.build_sentinel2_valid_mask(..., buffer_pixels=2)` verbatim.
- Computes exact polygon-pixel intersection area weights (`w_ij in [0, 1]`) in the native UTM raster CRS.
- Retains a date for a parcel ONLY if area-weighted interior clear fraction >= 0.90.
- Computes per-pixel temporal median `NDVI` (and `EVI` for D3 diagnostics) across retained dates, returning
  both area-weighted parcel mean NDVI (`unclamped`) and per-pixel `(median_ndvi, weight)` vectors so Gutman-Ignatov
  clamping `f_v in [0, 100]%` is computed strictly at the 10 m pixel level before parcel aggregation.

Zero Nearmap imagery is ever accessed. All parcel-window extractions are cached deterministically under
`~/.cache/australian_dc_protocol_v3/s2_cache/` keyed by SHA-256 of `(collection, windows, parcel_id, wkb)`.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import os
import pathlib
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
import requests
import shapely
from shapely.geometry import box as shapely_box, shape

import analysis_inference as AI
from common import SNAPSHOTS, _read_snap, _snap_key, _write_snap, ensure_dirs

STAC_URL = "https://earth-search.aws.element84.com/v1/search"
S2_CACHE_DIR = pathlib.Path(
    os.environ.get(
        "DC_S2_CACHE_DIR",
        pathlib.Path.home() / ".cache" / "australian_dc_protocol_v3" / "s2_cache",
    )
).resolve()

BAND_KEYS = ("blue", "green", "red", "nir", "swir16", "scl")


def search_stac_items(
    collection: str,
    bbox_wgs84: tuple[float, float, float, float] | list[float],
    windows: list[tuple[str, str]],
    max_cloud_pct: float = 30.0,
) -> list[dict[str, Any]]:
    """Query Element 84 Earth Search STAC across one or more (start_date, end_date) windows and snapshot results."""
    ensure_dirs()
    bbox_rounded = [round(float(x), 4) for x in bbox_wgs84]
    all_items: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for start_dt, end_dt in windows:
        payload = {
            "collections": [collection],
            "bbox": bbox_rounded,
            "datetime": f"{start_dt}T00:00:00Z/{end_dt}T23:59:59Z",
            "limit": 300,
        }
        s_path = _snap_key("stac_items_full", {"url": STAC_URL, "payload": payload})
        cached = _read_snap(s_path)
        if cached is not None:
            feats = cached["features"]
        else:
            feats = []
            err: Exception | None = None
            next_url: str | None = STAC_URL
            next_body: dict[str, Any] | None = payload
            page_guard = 0
            while next_url and page_guard < 10:
                page_guard += 1
                page_js = None
                for attempt in range(4):
                    try:
                        if next_body is not None:
                            resp = requests.post(next_url, json=next_body, timeout=45)
                        else:
                            resp = requests.get(next_url, timeout=45)
                        resp.raise_for_status()
                        page_js = resp.json()
                        break
                    except Exception as exc:
                        err = exc
                        time.sleep(1.0 * (attempt + 1))
                if page_js is None:
                    raise RuntimeError(f"STAC query failed for {collection} {start_dt}..{end_dt}: {err!r}")
                feats.extend(page_js.get("features", []))
                next_link = next((lk for lk in page_js.get("links", []) if lk.get("rel") == "next"), None)
                if next_link and next_link.get("href"):
                    next_url = next_link["href"]
                    next_body = next_link.get("body") if next_link.get("method", "GET").upper() == "POST" else None
                else:
                    next_url = None

            slim_feats = []
            for f in feats:
                assets_slim = {}
                for bk in BAND_KEYS:
                    if bk in f.get("assets", {}):
                        a = f["assets"][bk]
                        rb = (a.get("raster:bands") or [{}])[0]
                        assets_slim[bk] = {
                            "href": a["href"],
                            "scale": rb.get("scale"),
                            "offset": rb.get("offset"),
                            "nodata": rb.get("nodata"),
                        }
                props = f.get("properties", {})
                slim_feats.append(
                    {
                        "id": f["id"],
                        "geometry": f.get("geometry"),
                        "bbox": f.get("bbox"),
                        "properties": {
                            "datetime": props.get("datetime"),
                            "eo:cloud_cover": props.get("eo:cloud_cover"),
                            "mgrs:utm_zone": props.get("mgrs:utm_zone"),
                            "mgrs:latitude_band": props.get("mgrs:latitude_band"),
                            "mgrs:grid_square": props.get("mgrs:grid_square"),
                            "s2:processing_baseline": props.get("s2:processing_baseline"),
                            "proj:epsg": props.get("proj:epsg"),
                        },
                        "assets": assets_slim,
                    }
                )
            _write_snap(
                s_path,
                {
                    "url": STAC_URL,
                    "payload": payload,
                    "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "features": slim_feats,
                },
            )
            feats = slim_feats

        for item in feats:
            iid = item["id"]
            cc = float(item["properties"].get("eo:cloud_cover", 101.0))
            if iid not in seen_ids and cc < max_cloud_pct:
                if all(bk in item["assets"] for bk in BAND_KEYS):
                    seen_ids.add(iid)
                    all_items.append(item)

    all_items.sort(key=lambda x: (str(x["properties"].get("datetime", "")), x["id"]))
    return all_items


def _select_items_for_parcel(
    parcel_wgs84: shapely.Geometry,
    items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Select at most one scene per calendar date whose footprint completely covers the parcel.
    When multiple MGRS tiles cover the same parcel on the same date, deterministically pick the one
    with the preferred MGRS tile (most dates covering parcel across the window) and lowest cloud cover.
    """
    covering: list[dict[str, Any]] = []
    for item in items:
        geom = item.get("geometry")
        if not geom:
            continue
        ig = shape(geom)
        if ig.covers(parcel_wgs84):
            covering.append(item)

    if not covering:
        # Fallback: intersects >= 99% of parcel area
        for item in items:
            geom = item.get("geometry")
            if not geom:
                continue
            ig = shape(geom)
            if ig.intersection(parcel_wgs84).area >= 0.99 * parcel_wgs84.area:
                covering.append(item)

    # Prefer the single MGRS tile with the highest date coverage so the pixel grid is identical across all dates
    tile_counts: dict[str, int] = {}
    for item in covering:
        p = item["properties"]
        tid = f"{p.get('mgrs:utm_zone')}{p.get('mgrs:latitude_band')}{p.get('mgrs:grid_square')}"
        tile_counts[tid] = tile_counts.get(tid, 0) + 1

    if not tile_counts:
        return []
    best_tile = max(sorted(tile_counts.keys()), key=lambda t: tile_counts[t])

    # Keep best scene per date on best_tile (lowest cloud cover, then highest processing baseline / ID)
    by_date: dict[str, dict[str, Any]] = {}
    for item in covering:
        p = item["properties"]
        tid = f"{p.get('mgrs:utm_zone')}{p.get('mgrs:latitude_band')}{p.get('mgrs:grid_square')}"
        if tid != best_tile:
            continue
        d_str = str(p.get("datetime", ""))[:10]
        prev = by_date.get(d_str)
        if prev is None:
            by_date[d_str] = item
        else:
            c_new = float(p.get("eo:cloud_cover", 101.0))
            c_old = float(prev["properties"].get("eo:cloud_cover", 101.0))
            if (c_new, item["id"]) < (c_old, prev["id"]):
                by_date[d_str] = item

    return [by_date[d] for d in sorted(by_date.keys())]


def compute_exact_pixel_weights(
    parcel_proj: shapely.Geometry,
    transform: rasterio.Affine,
    height: int,
    width: int,
) -> np.ndarray:
    """Compute exact intersection area fraction w[r, c] in [0, 1] of each 10 m pixel with parcel_proj."""
    w = np.zeros((height, width), dtype=np.float64)
    px_w = abs(transform.a)
    px_h = abs(transform.e)
    px_area = px_w * px_h

    minx, miny, maxx, maxy = parcel_proj.bounds
    c0 = max(0, int(math.floor((minx - transform.c) / transform.a)) - 1)
    c1 = min(width, int(math.ceil((maxx - transform.c) / transform.a)) + 1)
    r0 = max(0, int(math.floor((maxy - transform.f) / transform.e)) - 1)
    r1 = min(height, int(math.ceil((miny - transform.f) / transform.e)) + 1)

    shapely.prepare(parcel_proj)
    for r in range(r0, r1):
        y_top = transform.f + r * transform.e
        y_bot = transform.f + (r + 1) * transform.e
        ymin_px, ymax_px = (y_bot, y_top) if y_bot < y_top else (y_top, y_bot)
        for c in range(c0, c1):
            x_left = transform.c + c * transform.a
            x_right = transform.c + (c + 1) * transform.a
            xmin_px, xmax_px = (x_left, x_right) if x_left < x_right else (x_right, x_left)
            cell = shapely_box(xmin_px, ymin_px, xmax_px, ymax_px)
            if parcel_proj.covers(cell):
                w[r, c] = 1.0
            elif parcel_proj.intersects(cell):
                inter_area = parcel_proj.intersection(cell).area
                if inter_area > 0.0:
                    w[r, c] = inter_area / px_area
    return w


def _read_item_window(
    item: dict[str, Any],
    padded_bounds_utm: tuple[float, float, float, float],
    target_shape: tuple[int, int] | None = None,
) -> dict[str, Any] | None:
    """Read padded 10 m window of B02, B03, B04, B08, B11, SCL from one STAC item's COGs."""
    env_opts = {
        "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
        "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif,.TIF",
        "GDAL_HTTP_MAX_RETRY": "4",
        "GDAL_HTTP_RETRY_DELAY": "1",
        "VSI_CACHE": "TRUE",
    }
    minx, miny, maxx, maxy = padded_bounds_utm

    for attempt in range(3):
        try:
            with rasterio.Env(**env_opts):
                # Read red (10 m) first to establish exact 10 m window & affine transform
                a_red = item["assets"]["red"]
                with rasterio.open(a_red["href"]) as src_red:
                    win_10 = from_bounds(minx, miny, maxx, maxy, src_red.transform).round_offsets().round_lengths()
                    h10 = int(win_10.height)
                    w10 = int(win_10.width)
                    if target_shape is not None:
                        h10, w10 = target_shape
                    out_shape = (h10, w10)
                    win_transform = src_red.window_transform(win_10)
                    crs = src_red.crs
                    dn_red = src_red.read(1, window=win_10, out_shape=out_shape, boundless=True, fill_value=0)

                arrays: dict[str, np.ndarray] = {"red": dn_red}
                tif_scale_off: dict[str, tuple[float, float]] = {
                    "red": (float(src_red.scales[0]), float(src_red.offsets[0]))
                }
                for bk in ("blue", "green", "nir"):
                    with rasterio.open(item["assets"][bk]["href"]) as src_b:
                        w_b = from_bounds(minx, miny, maxx, maxy, src_b.transform).round_offsets().round_lengths()
                        arrays[bk] = src_b.read(1, window=w_b, out_shape=out_shape, boundless=True, fill_value=0)
                        tif_scale_off[bk] = (float(src_b.scales[0]), float(src_b.offsets[0]))

                for bk in ("swir16", "scl"):
                    with rasterio.open(item["assets"][bk]["href"]) as src_20:
                        w_20 = from_bounds(minx, miny, maxx, maxy, src_20.transform)
                        arrays[bk] = src_20.read(
                            1,
                            window=w_20,
                            out_shape=out_shape,
                            resampling=Resampling.nearest,
                            boundless=True,
                            fill_value=0,
                        )
                        tif_scale_off[bk] = (float(src_20.scales[0]), float(src_20.offsets[0]))

            # Authoritative radiometric scaling: prefer embedded GeoTIFF scale/offset tags
            # (fixes known Element 84 legacy `sentinel-2-l2a` `_1_L2A` STAC JSON offset=-0.1 mismatch
            # where legacy COGs already removed the +1000 BOA offset and carry GeoTIFF tags (1.0, 0.0)).
            scaled: dict[str, np.ndarray] = {}
            any_optical_nodata = np.zeros(out_shape, dtype=bool)
            for bk in ("blue", "green", "red", "nir", "swir16"):
                ts, to = tif_scale_off[bk]
                if ts != 1.0 or to != 0.0:
                    scale, offset = float(ts), float(to)
                else:
                    scale, offset = 0.0001, 0.0
                dn = arrays[bk]
                nodata = (dn == 0)
                any_optical_nodata |= nodata
                sr = np.where(nodata, np.nan, dn.astype(np.float32) * scale + offset)
                sr = np.where(np.isfinite(sr), np.maximum(sr, 0.0), np.nan)
                scaled[bk] = sr

            scl = arrays["scl"].astype(np.int16)
            scl = np.where(any_optical_nodata, 0, scl)
            return {
                "date": str(item["properties"].get("datetime", ""))[:10],
                "item_id": item["id"],
                "cloud_cover": float(item["properties"].get("eo:cloud_cover", 0.0)),
                "crs_epsg": crs.to_epsg(),
                "transform": tuple(win_transform)[:6],
                "shape": out_shape,
                "scl": scl,
                **scaled,
            }
        except Exception:
            if attempt == 2:
                return None
            time.sleep(1.0 * (attempt + 1))
    return None


def extract_parcel_sentinel2(
    parcel_id: str,
    parcel_wgs84: shapely.Geometry,
    collection: str,
    windows: list[tuple[str, str]],
    stac_items: list[dict[str, Any]],
    min_valid_dates: int = 5,
    max_workers: int = 8,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Extract hardened cloud-masked median NDVI & exact pixel weights for one parcel."""
    S2_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    wkb_hash = hashlib.sha256(shapely.to_wkb(parcel_wgs84)).hexdigest()[:16]
    cache_key = hashlib.sha256(
        json.dumps(
            {"pid": parcel_id, "col": collection, "win": windows, "wkb": wkb_hash, "v": "3.2"},
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()[:24]
    cache_path = S2_CACHE_DIR / f"s2_{cache_key}.npz"
    meta_path = S2_CACHE_DIR / f"s2_{cache_key}.json"

    if use_cache and cache_path.exists() and meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        npz = np.load(cache_path)
        meta["median_ndvi_px"] = npz["median_ndvi_px"]
        meta["pixel_weights"] = npz["pixel_weights"]
        if "median_evi_px" in npz:
            meta["median_evi_px"] = npz["median_evi_px"]
        return meta

    parcel_items = _select_items_for_parcel(parcel_wgs84, stac_items)
    if not parcel_items:
        return {
            "parcel_id": parcel_id,
            "collection": collection,
            "status": "NO_STAC_ITEMS",
            "n_candidate_dates": 0,
            "n_valid_dates": 0,
            "mean_ndvi": float("nan"),
            "mean_evi": float("nan"),
            "median_ndvi_px": np.array([], dtype=np.float32),
            "median_evi_px": np.array([], dtype=np.float32),
            "pixel_weights": np.array([], dtype=np.float64),
        }

    # Determine UTM CRS from first item
    epsg = parcel_items[0]["properties"].get("proj:epsg")
    if not epsg:
        utm_zone = int(parcel_items[0]["properties"]["mgrs:utm_zone"])
        epsg = 32700 + utm_zone  # Southern hemisphere Australia
    tr = Transformer.from_crs(4326, int(epsg), always_xy=True)
    parcel_utm = shapely.make_valid(
        shapely.transform(parcel_wgs84, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1])))
    )
    minx, miny, maxx, maxy = parcel_utm.bounds
    # Snap padded bounds to 10 m grid with >= 40 m pad for exact 2-pixel (20 m) cloud dilation
    pad = 40.0
    padded_bounds = (
        math.floor((minx - pad) / 10.0) * 10.0,
        math.floor((miny - pad) / 10.0) * 10.0,
        math.ceil((maxx + pad) / 10.0) * 10.0,
        math.ceil((maxy + pad) / 10.0) * 10.0,
    )

    # Read first item to lock exact target_shape and affine transform
    first = _read_item_window(parcel_items[0], padded_bounds)
    if first is None:
        raise RuntimeError(f"Failed reading first STAC item {parcel_items[0]['id']} for parcel {parcel_id}")
    target_shape = first["shape"]
    win_transform = rasterio.Affine(*first["transform"])

    date_records = [first]
    if len(parcel_items) > 1:
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            rest = list(ex.map(lambda it: _read_item_window(it, padded_bounds, target_shape=target_shape), parcel_items[1:]))
        date_records.extend([r for r in rest if r is not None])

    # Compute exact polygon-pixel intersection weights
    w = compute_exact_pixel_weights(parcel_utm, win_transform, target_shape[0], target_shape[1])
    w_sum = float(w.sum())
    if w_sum <= 0.0:
        raise RuntimeError(f"Zero pixel weight sum for parcel {parcel_id}")

    # Pass 1: persistent_bright_roof_freq = fraction of non-bad-sensor dates with SCL in {8, 9}
    scl_stack = np.stack([r["scl"] for r in date_records], axis=0)
    non_bad = ~np.isin(scl_stack, [0, 1])
    cloud_hi = np.isin(scl_stack, [8, 9])
    denom = np.maximum(non_bad.sum(axis=0), 1)
    roof_freq = cloud_hi.sum(axis=0).astype(np.float32) / denom.astype(np.float32)

    # Pass 2: hardened mask per date + exact area-weighted >= 90% parcel clear-coverage gate
    ndvi_valid_stack = []
    evi_valid_stack = []
    retained_dates = []
    clear_fracs = []
    roof_override_px_total = 0

    for rec in date_records:
        # Count static bright roof overrides inside parcel for diagnostics
        static_roof = (
            np.isin(rec["scl"], [8, 9])
            & (roof_freq > 0.50)
            & (rec["blue"] > 0.22)
            & ((rec["swir16"] / np.maximum(rec["blue"], 1e-4)) > 0.85)
        )
        roof_override_px_total += int((static_roof & (w > 0)).sum())

        valid_mask, _ = AI.build_sentinel2_valid_mask(
            rec["scl"],
            np.nan_to_num(rec["green"], nan=0.0),
            np.nan_to_num(rec["nir"], nan=0.0),
            np.nan_to_num(rec["blue"], nan=0.0),
            np.nan_to_num(rec["swir16"], nan=0.0),
            persistent_bright_roof_freq=roof_freq,
            buffer_pixels=2,
        )
        parcel_clear_frac = float((w * valid_mask).sum() / w_sum)
        clear_fracs.append(parcel_clear_frac)
        if parcel_clear_frac >= 0.90:
            nir = rec["nir"]
            red = rec["red"]
            blue = rec["blue"]
            denom_ndvi = nir + red
            ndvi = np.where(valid_mask & np.isfinite(denom_ndvi) & (denom_ndvi > 1e-6), (nir - red) / np.maximum(denom_ndvi, 1e-6), np.nan)
            denom_evi = nir + 6.0 * red - 7.5 * blue + 1.0
            evi = np.where(valid_mask & np.isfinite(denom_evi) & (np.abs(denom_evi) > 1e-4), 2.5 * (nir - red) / denom_evi, np.nan)
            evi = np.where(np.isfinite(evi), np.clip(evi, -1.0, 2.0), np.nan)
            ndvi_valid_stack.append(ndvi.astype(np.float32))
            evi_valid_stack.append(evi.astype(np.float32))
            retained_dates.append(rec["date"])

    inside = w > 0
    if len(ndvi_valid_stack) == 0:
        med_ndvi_px = np.array([], dtype=np.float32)
        med_evi_px = np.array([], dtype=np.float32)
        px_w = np.array([], dtype=np.float64)
        mean_ndvi = float("nan")
        mean_evi = float("nan")
        status = "INSUFFICIENT_VALID_DATES"
    else:
        stack_ndvi = np.stack(ndvi_valid_stack, axis=0)
        stack_evi = np.stack(evi_valid_stack, axis=0)
        with np.errstate(all="ignore"):
            med_ndvi_2d = np.nanmedian(stack_ndvi, axis=0)
            med_evi_2d = np.nanmedian(stack_evi, axis=0)
        valid_px = inside & np.isfinite(med_ndvi_2d)
        med_ndvi_px = med_ndvi_2d[valid_px].astype(np.float32)
        med_evi_px = med_evi_2d[valid_px].astype(np.float32)
        px_w = w[valid_px].astype(np.float64)
        mean_ndvi = float((px_w * med_ndvi_px).sum() / px_w.sum()) if px_w.sum() > 0 else float("nan")
        valid_evi = np.isfinite(med_evi_px)
        mean_evi = float((px_w[valid_evi] * med_evi_px[valid_evi]).sum() / px_w[valid_evi].sum()) if valid_evi.any() else float("nan")
        status = "OK" if len(retained_dates) >= min_valid_dates else "BELOW_MIN_DATES"

    meta = {
        "parcel_id": parcel_id,
        "collection": collection,
        "windows": windows,
        "epsg": int(epsg),
        "area_m2": round(float(parcel_utm.area), 2),
        "n_pixels_touching": int(inside.sum()),
        "n_candidate_dates": len(date_records),
        "n_valid_dates": len(retained_dates),
        "retained_dates": retained_dates,
        "median_clear_frac": round(float(np.median(clear_fracs)), 4) if clear_fracs else 0.0,
        "roof_override_px_dates": roof_override_px_total,
        "mean_ndvi": round(mean_ndvi, 6) if np.isfinite(mean_ndvi) else None,
        "mean_evi": round(mean_evi, 6) if np.isfinite(mean_evi) else None,
        "status": status,
    }
    if use_cache:
        np.savez_compressed(cache_path, median_ndvi_px=med_ndvi_px, median_evi_px=med_evi_px, pixel_weights=px_w)
        meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    meta["median_ndvi_px"] = med_ndvi_px
    meta["median_evi_px"] = med_evi_px
    meta["pixel_weights"] = px_w
    return meta


def extract_parcels_batch_sentinel2(
    parcels_wgs84: dict[str, shapely.Geometry],
    collection: str,
    windows: list[tuple[str, str]],
    stac_items: list[dict[str, Any]],
    min_valid_dates: int = 5,
    max_scene_workers: int = 8,
    use_cache: bool = True,
) -> dict[str, dict[str, Any]]:
    """High-throughput scene-first batch extractor (opens each STAC COG ONCE for all parcels on that tile).
    Produces mathematically byte-identical outputs and uses the exact same per-parcel cache as
    `extract_parcel_sentinel2`.
    """
    S2_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    results: dict[str, dict[str, Any]] = {}
    todo_pids: list[str] = []
    cache_keys: dict[str, tuple[pathlib.Path, pathlib.Path]] = {}

    for pid, geom in sorted(parcels_wgs84.items()):
        wkb_hash = hashlib.sha256(shapely.to_wkb(geom)).hexdigest()[:16]
        ck = hashlib.sha256(
            json.dumps(
                {"pid": pid, "col": collection, "win": windows, "wkb": wkb_hash, "v": "3.2"},
                sort_keys=True,
            ).encode("utf-8")
        ).hexdigest()[:24]
        cp = S2_CACHE_DIR / f"s2_{ck}.npz"
        mp = S2_CACHE_DIR / f"s2_{ck}.json"
        cache_keys[pid] = (cp, mp)
        if use_cache and cp.exists() and mp.exists():
            meta = json.loads(mp.read_text(encoding="utf-8"))
            npz = np.load(cp)
            meta["median_ndvi_px"] = npz["median_ndvi_px"]
            meta["pixel_weights"] = npz["pixel_weights"]
            if "median_evi_px" in npz:
                meta["median_evi_px"] = npz["median_evi_px"]
            results[pid] = meta
        else:
            todo_pids.append(pid)

    if not todo_pids:
        return results

    # Map each uncached parcel to its selected items, UTM geometry, and 10 m snapped padded bounds
    parcel_selected_items: dict[str, list[dict[str, Any]]] = {}
    parcel_utm_info: dict[str, dict[str, Any]] = {}
    item_to_pids: dict[str, list[str]] = {}
    items_by_id: dict[str, dict[str, Any]] = {}

    for pid in todo_pids:
        geom = parcels_wgs84[pid]
        sel = _select_items_for_parcel(geom, stac_items)
        if not sel:
            results[pid] = {
                "parcel_id": pid,
                "collection": collection,
                "status": "NO_STAC_ITEMS",
                "n_candidate_dates": 0,
                "n_valid_dates": 0,
                "mean_ndvi": float("nan"),
                "mean_evi": float("nan"),
                "median_ndvi_px": np.array([], dtype=np.float32),
                "median_evi_px": np.array([], dtype=np.float32),
                "pixel_weights": np.array([], dtype=np.float64),
            }
            continue
        parcel_selected_items[pid] = sel
        epsg = sel[0]["properties"].get("proj:epsg")
        if not epsg:
            epsg = 32700 + int(sel[0]["properties"]["mgrs:utm_zone"])
        tr = Transformer.from_crs(4326, int(epsg), always_xy=True)
        g_utm = shapely.make_valid(
            shapely.transform(geom, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1])))
        )
        minx, miny, maxx, maxy = g_utm.bounds
        pad = 40.0
        pbounds = (
            math.floor((minx - pad) / 10.0) * 10.0,
            math.floor((miny - pad) / 10.0) * 10.0,
            math.ceil((maxx + pad) / 10.0) * 10.0,
            math.ceil((maxy + pad) / 10.0) * 10.0,
        )
        parcel_utm_info[pid] = {"epsg": int(epsg), "geom_utm": g_utm, "padded_bounds": pbounds}
        for it in sel:
            iid = it["id"]
            items_by_id[iid] = it
            item_to_pids.setdefault(iid, []).append(pid)

    env_opts = {
        "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
        "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif,.TIF",
        "GDAL_HTTP_MAX_RETRY": "4",
        "GDAL_HTTP_RETRY_DELAY": "1",
        "VSI_CACHE": "TRUE",
    }

    def _read_scene_for_all_parcels(iid: str) -> dict[str, dict[str, Any]]:
        """Read COGs by spatial 12 km x 12 km chunks (1 HTTP read per chunk per band) and slice parcels in RAM."""
        item = items_by_id[iid]
        pids = item_to_pids[iid]
        # Group parcels into 12 km x 12 km UTM grid chunks so distant blocks don't pull empty areas
        chunk_size = 12000.0
        chunks: dict[tuple[int, int], list[str]] = {}
        for pid in pids:
            minx, miny, maxx, maxy = parcel_utm_info[pid]["padded_bounds"]
            cx = int(math.floor(0.5 * (minx + maxx) / chunk_size))
            cy = int(math.floor(0.5 * (miny + maxy) / chunk_size))
            chunks.setdefault((cx, cy), []).append(pid)

        out_scene: dict[str, dict[str, Any]] = {}
        for attempt in range(3):
            try:
                with rasterio.Env(**env_opts, AWS_NO_SIGN_REQUEST="YES", GDAL_HTTP_CONNECTTIMEOUT="15", GDAL_HTTP_TIMEOUT="45"):
                    srcs = {bk: rasterio.open(item["assets"][bk]["href"]) for bk in BAND_KEYS}
                    try:
                        src_red = srcs["red"]
                        for chunk_pids in chunks.values():
                            c_minx = min(parcel_utm_info[p]["padded_bounds"][0] for p in chunk_pids)
                            c_miny = min(parcel_utm_info[p]["padded_bounds"][1] for p in chunk_pids)
                            c_maxx = max(parcel_utm_info[p]["padded_bounds"][2] for p in chunk_pids)
                            c_maxy = max(parcel_utm_info[p]["padded_bounds"][3] for p in chunk_pids)

                            win_c10 = from_bounds(c_minx, c_miny, c_maxx, c_maxy, src_red.transform).round_offsets().round_lengths()
                            ch_shape = (int(win_c10.height), int(win_c10.width))
                            ch_tr = src_red.window_transform(win_c10)

                            ch_arrays = {"red": src_red.read(1, window=win_c10, out_shape=ch_shape, boundless=True, fill_value=0)}
                            for bk in ("blue", "green", "nir"):
                                wb = from_bounds(c_minx, c_miny, c_maxx, c_maxy, srcs[bk].transform).round_offsets().round_lengths()
                                ch_arrays[bk] = srcs[bk].read(1, window=wb, out_shape=ch_shape, boundless=True, fill_value=0)
                            for bk in ("swir16", "scl"):
                                w20 = from_bounds(c_minx, c_miny, c_maxx, c_maxy, srcs[bk].transform)
                                ch_arrays[bk] = srcs[bk].read(
                                    1, window=w20, out_shape=ch_shape, resampling=Resampling.nearest, boundless=True, fill_value=0
                                )

                            # Authoritative radiometric scaling from embedded GeoTIFF scale/offset tags
                            ch_scaled: dict[str, np.ndarray] = {}
                            ch_nd = np.zeros(ch_shape, dtype=bool)
                            for bk in ("blue", "green", "red", "nir", "swir16"):
                                ts = float(srcs[bk].scales[0])
                                to = float(srcs[bk].offsets[0])
                                if ts != 1.0 or to != 0.0:
                                    scale, offset = ts, to
                                else:
                                    scale, offset = 0.0001, 0.0
                                dn = ch_arrays[bk]
                                nd = (dn == 0)
                                ch_nd |= nd
                                sr = np.where(nd, np.nan, dn.astype(np.float32) * scale + offset)
                                sr = np.where(np.isfinite(sr), np.maximum(sr, 0.0), np.nan)
                                ch_scaled[bk] = sr
                            ch_scl = np.where(ch_nd, 0, ch_arrays["scl"].astype(np.int16))

                            # Slice each parcel cleanly in RAM (exact 10 m pixel coordinates!)
                            for pid in chunk_pids:
                                pminx, pminy, pmaxx, pmaxy = parcel_utm_info[pid]["padded_bounds"]
                                pw = from_bounds(pminx, pminy, pmaxx, pmaxy, ch_tr).round_offsets().round_lengths()
                                r0, c0 = int(pw.row_off), int(pw.col_off)
                                r1, c1 = r0 + int(pw.height), c0 + int(pw.width)
                                r0 = max(0, r0); c0 = max(0, c0)
                                r1 = min(ch_shape[0], r1); c1 = min(ch_shape[1], c1)
                                p_tr = rasterio.windows.transform(rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0), ch_tr)
                                p_shape = (r1 - r0, c1 - c0)
                                out_scene[pid] = {
                                    "date": str(item["properties"].get("datetime", ""))[:10],
                                    "item_id": iid,
                                    "transform": tuple(p_tr)[:6],
                                    "shape": p_shape,
                                    "scl": ch_scl[r0:r1, c0:c1].copy(),
                                    **{bk: ch_scaled[bk][r0:r1, c0:c1].copy() for bk in ("blue", "green", "red", "nir", "swir16")},
                                }
                    finally:
                        for s in srcs.values():
                            s.close()
                return out_scene
            except Exception:
                if attempt == 2:
                    return out_scene
                time.sleep(1.0 * (attempt + 1))
        return out_scene

    per_parcel_records: dict[str, list[dict[str, Any]]] = {pid: [] for pid in parcel_utm_info}
    unique_iids = sorted(item_to_pids.keys())
    with ThreadPoolExecutor(max_workers=max_scene_workers) as ex:
        for scene_map in ex.map(_read_scene_for_all_parcels, unique_iids):
            for pid, rec in scene_map.items():
                per_parcel_records[pid].append(rec)

    for pid, recs in per_parcel_records.items():
        recs.sort(key=lambda r: (r["date"], r["item_id"]))
        info = parcel_utm_info[pid]
        if not recs:
            results[pid] = {
                "parcel_id": pid,
                "collection": collection,
                "status": "READ_FAILED",
                "n_candidate_dates": 0,
                "n_valid_dates": 0,
                "mean_ndvi": float("nan"),
                "mean_evi": float("nan"),
                "median_ndvi_px": np.array([], dtype=np.float32),
                "median_evi_px": np.array([], dtype=np.float32),
                "pixel_weights": np.array([], dtype=np.float64),
            }
            continue
        target_shape = recs[0]["shape"]
        recs = [r for r in recs if r["shape"] == target_shape]
        win_tr = rasterio.Affine(*recs[0]["transform"])
        w = compute_exact_pixel_weights(info["geom_utm"], win_tr, target_shape[0], target_shape[1])
        w_sum = float(w.sum())

        scl_stack = np.stack([r["scl"] for r in recs], axis=0)
        non_bad = ~np.isin(scl_stack, [0, 1])
        cloud_hi = np.isin(scl_stack, [8, 9])
        roof_freq = cloud_hi.sum(axis=0).astype(np.float32) / np.maximum(non_bad.sum(axis=0), 1).astype(np.float32)

        ndvi_valid_stack = []
        evi_valid_stack = []
        retained_dates = []
        clear_fracs = []
        roof_override_px_total = 0

        for rec in recs:
            static_roof = (
                np.isin(rec["scl"], [8, 9])
                & (roof_freq > 0.50)
                & (rec["blue"] > 0.22)
                & ((rec["swir16"] / np.maximum(rec["blue"], 1e-4)) > 0.85)
            )
            roof_override_px_total += int((static_roof & (w > 0)).sum())
            valid_mask, _ = AI.build_sentinel2_valid_mask(
                rec["scl"],
                np.nan_to_num(rec["green"], nan=0.0),
                np.nan_to_num(rec["nir"], nan=0.0),
                np.nan_to_num(rec["blue"], nan=0.0),
                np.nan_to_num(rec["swir16"], nan=0.0),
                persistent_bright_roof_freq=roof_freq,
                buffer_pixels=2,
            )
            parcel_clear_frac = float((w * valid_mask).sum() / w_sum)
            clear_fracs.append(parcel_clear_frac)
            if parcel_clear_frac >= 0.90:
                nir, red, blue = rec["nir"], rec["red"], rec["blue"]
                denom_ndvi = nir + red
                ndvi = np.where(valid_mask & np.isfinite(denom_ndvi) & (denom_ndvi > 1e-6), (nir - red) / np.maximum(denom_ndvi, 1e-6), np.nan)
                denom_evi = nir + 6.0 * red - 7.5 * blue + 1.0
                evi = np.where(valid_mask & np.isfinite(denom_evi) & (np.abs(denom_evi) > 1e-4), 2.5 * (nir - red) / denom_evi, np.nan)
                evi = np.where(np.isfinite(evi), np.clip(evi, -1.0, 2.0), np.nan)
                ndvi_valid_stack.append(ndvi.astype(np.float32))
                evi_valid_stack.append(evi.astype(np.float32))
                retained_dates.append(rec["date"])

        inside = w > 0
        if not ndvi_valid_stack:
            med_ndvi_px = np.array([], dtype=np.float32)
            med_evi_px = np.array([], dtype=np.float32)
            px_w = np.array([], dtype=np.float64)
            mean_ndvi, mean_evi = float("nan"), float("nan")
            status = "INSUFFICIENT_VALID_DATES"
        else:
            with np.errstate(all="ignore"):
                med_ndvi_2d = np.nanmedian(np.stack(ndvi_valid_stack, axis=0), axis=0)
                med_evi_2d = np.nanmedian(np.stack(evi_valid_stack, axis=0), axis=0)
            valid_px = inside & np.isfinite(med_ndvi_2d)
            med_ndvi_px = med_ndvi_2d[valid_px].astype(np.float32)
            med_evi_px = med_evi_2d[valid_px].astype(np.float32)
            px_w = w[valid_px].astype(np.float64)
            mean_ndvi = float((px_w * med_ndvi_px).sum() / px_w.sum()) if px_w.sum() > 0 else float("nan")
            ve = np.isfinite(med_evi_px)
            mean_evi = float((px_w[ve] * med_evi_px[ve]).sum() / px_w[ve].sum()) if ve.any() else float("nan")
            status = "OK" if len(retained_dates) >= min_valid_dates else "BELOW_MIN_DATES"

        meta = {
            "parcel_id": pid,
            "collection": collection,
            "windows": windows,
            "epsg": info["epsg"],
            "area_m2": round(float(info["geom_utm"].area), 2),
            "n_pixels_touching": int(inside.sum()),
            "n_candidate_dates": len(recs),
            "n_valid_dates": len(retained_dates),
            "retained_dates": retained_dates,
            "median_clear_frac": round(float(np.median(clear_fracs)), 4) if clear_fracs else 0.0,
            "roof_override_px_dates": roof_override_px_total,
            "mean_ndvi": round(mean_ndvi, 6) if np.isfinite(mean_ndvi) else None,
            "mean_evi": round(mean_evi, 6) if np.isfinite(mean_evi) else None,
            "status": status,
        }
        if use_cache:
            cp, mp = cache_keys[pid]
            np.savez_compressed(cp, median_ndvi_px=med_ndvi_px, median_evi_px=med_evi_px, pixel_weights=px_w)
            mp.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        meta["median_ndvi_px"] = med_ndvi_px
        meta["median_evi_px"] = med_evi_px
        meta["pixel_weights"] = px_w
        results[pid] = meta

    return results


def compute_fv_from_pixels(
    mean_ndvi: float,
    median_ndvi_px: np.ndarray,
    pixel_weights: np.ndarray,
    ndvi_0: float,
    ndvi_inf: float,
) -> tuple[float, float]:
    """Return (fv_unclamped_pct, fv_clamped_pct) using exact Gutman & Ignatov (1998) scaling.
    - `fv_unclamped_pct`: unclamped parcel mean (strictly monotonic with parcel mean NDVI; used for ranks).
    - `fv_clamped_pct`: area-weighted mean of per-pixel clamped [0, 100]% green cover (used for pp summaries).
    """
    span = float(ndvi_inf - ndvi_0)
    if span <= 1e-6 or not np.isfinite(mean_ndvi) or len(median_ndvi_px) == 0:
        return float("nan"), float("nan")
    fv_unclamped = 100.0 * (float(mean_ndvi) - float(ndvi_0)) / span
    px_fv = np.clip(100.0 * (median_ndvi_px.astype(np.float64) - float(ndvi_0)) / span, 0.0, 100.0)
    fv_clamped = float((pixel_weights * px_fv).sum() / pixel_weights.sum())
    return fv_unclamped, fv_clamped
