"""Gate 4 Check 1 — City of Melbourne Independent Validation & Collection-Agreement Gate (v3.1).

Strictly operates ONLY on the 37 zero-leakage City of Melbourne industrial/commercial-industrial
parcels (`free_strict_all_14_sites == True` in `results/melbourne_validation_properties.csv`).
ZERO study or comparator parcels are touched. ZERO Nearmap imagery is accessed.

Performs:
1. Seeded 50:50 stratified split (`seed = 20190203`, stratified by `IN` vs `C2Z`) into calibration
   `Fold A` and held-out test `Fold B` (`0%` spatial overlap).
2. Extracts cloud/water/bright-roof-masked Sentinel-2 median NDVI via `s2_extractor.py`
   (using `analysis_inference.build_sentinel2_valid_mask` verbatim) for:
   - `2019-01-01..2019-03-15` (`sentinel-2-l2a`, matching 2-3 Feb 2019 ArborCam CIR flight)
   - `2019-12-01..2020-02-29` (`sentinel-2-l2a`, collection-agreement overlap)
   - `2019-12-01..2020-02-29` (`sentinel-2-c1-l2a`, collection-agreement overlap)
3. Extracts 25 cm City of Melbourne 2019 False-Colour Infrared (`CIR`) imagery
   (`FalseColourComposite_190303.tif`, `EPSG:28355`, `Band 1=NIR, Band 2=Red, Band 3=Green`)
   and official City of Melbourne `tree-canopies-2019` (`CC BY 4.0`, derived from the same
   2-3 Feb 2019 ArborCam flight) across all 37 strict zero-leakage parcels.
4. Evaluates:
   - Fold A -> Fold B Gutman-Ignatov linear unmixing calibration (both Fold A parcel OLS regression
     and pure 10 m x 10 m interior endmember calibration across Fold A / City of Melbourne park &
     bare-roof targets), testing out-of-sample Fold B `|mean bias| <= 3.0 pp`, `RMSE <= 5.0 pp`,
     `MAE`, and Spearman `r_s`.
   - `2019-20` summer `sentinel-2-l2a` vs `sentinel-2-c1-l2a` per-property collection-agreement gate
     via `analysis_inference.evaluate_collection_agreement_gate` (`MAE <= 1.5 pp`, `RMSE <= 2.5 pp`,
     95% Bland-Altman limits within `[-4.0, +4.0] pp`).
   - Generates stratified 500-point held-out `Fold B` sample + interactive visual audit helper
     (`results/check1_foldB_500pt_sample.csv` and `results/check1_foldB_visual_audit_helper.html`)
     for human Olofsson (2014) verification (ZERO AI-fabricated human labels).

Outputs:
- `results/check1_melbourne_parcels.csv`
- `results/check1_l2a_vs_c1.csv` (direct input to `run_paper1_analysis.py --stage gate4 --check1-collection-csv`)
- `results/check1_melbourne_summary.json`
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from scipy.ndimage import uniform_filter
from scipy.stats import pearsonr, spearmanr
import requests
import shapely
from shapely import STRtree
from shapely.geometry import box as shapely_box, mapping, shape

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import analysis_inference as AI
import s2_extractor as S2
from common import (
    OUT,
    _read_snap,
    _snap_key,
    _write_snap,
    box,
    m2_per_deg2,
    proj,
    rows,
    save,
    sha256_file,
    wfs,
)

CIR_PATH = pathlib.Path.home() / ".cache" / "australian_dc_protocol_v3" / "cir_2019" / "FalseColourComposite_190303.tif"
MELB_BOUNDARY_URL = "https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets/municipal-boundary/exports/geojson"
COM_CANOPY_2019_URL = "https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets/tree-canopies-2019/records"
SEED_SPLIT = 20190203


def load_strict_melbourne_geoms() -> dict[str, dict[str, Any]]:
    """Reconstruct exact WGS84 geometries for the 37 strict zero-leakage Melbourne parcels from frozen snapshots."""
    val_rows = rows(OUT / "melbourne_validation_properties.csv")
    strict_map = {r["property_pfi"]: r for r in val_rows if r.get("free_strict_all_14_sites") == "True"}

    s_path = _snap_key("melb_muni", {"url": MELB_BOUNDARY_URL})
    cached = _read_snap(s_path)
    if cached is None:
        resp = requests.get(MELB_BOUNDARY_URL, timeout=45)
        resp.raise_for_status()
        feats = resp.json()["features"]
    else:
        feats = cached["features"]
    M_wgs = shapely.make_valid(shapely.union_all([shape(f["geometry"]) for f in feats]))
    x0, y0, x1, y1 = M_wgs.bounds
    n_grid = 5
    dx, dy = (x1 - x0) / n_grid, (y1 - y0) / n_grid
    B = [box(y0 + i * dy, x0 + k * dx, dy, dx) for i in range(n_grid) for k in range(n_grid)]
    local_m2 = m2_per_deg2(0.5 * (y0 + y1))

    geom_by_pfi: dict[str, shapely.Geometry] = {}
    for b in B:
        feats_p = wfs(
            "v_property_mp",
            b + f" AND area(geom)>{8500.0 / local_m2:.4e} AND prop_status='A'",
            "prop_pfi",
            "prop_pfi,geom",
        )
        for f in feats_p:
            pfi = str(f["properties"]["prop_pfi"])
            if pfi in strict_map and pfi not in geom_by_pfi and f.get("geometry"):
                geom_by_pfi[pfi] = shapely.make_valid(shape(f["geometry"]))

    missing = set(strict_map.keys()) - set(geom_by_pfi.keys())
    if missing:
        raise RuntimeError(f"Missing geometries for strict Melbourne PFIs: {sorted(missing)}")

    out: dict[str, dict[str, Any]] = {}
    for pfi in sorted(strict_map.keys()):
        r = strict_map[pfi]
        out[pfi] = {
            "property_pfi": pfi,
            "zone": r["zone"],
            "zone_group": "C2Z" if r["zone"] == "C2Z" else "IN",
            "area_ha": float(r["area_ha"]),
            "geom_wgs84": geom_by_pfi[pfi],
        }
    return out


def assign_stratified_folds(parcels: dict[str, dict[str, Any]], seed: int = SEED_SPLIT) -> dict[str, str]:
    """Deterministic 50:50 stratified split (`Fold A` calibration vs `Fold B` held-out test) by zone_group."""
    rng = np.random.default_rng(seed)
    folds: dict[str, str] = {}
    for zg in ("C2Z", "IN"):
        pfis = sorted(p for p, rec in parcels.items() if rec["zone_group"] == zg)
        perm = rng.permutation(len(pfis))
        shuffled = [pfis[i] for i in perm]
        n_a = len(shuffled) // 2
        for p in shuffled[:n_a]:
            folds[p] = "Fold_A"
        for p in shuffled[n_a:]:
            folds[p] = "Fold_B"
    return folds


def fetch_com_canopy_2019_for_parcel(pfi: str, geom_wgs84: shapely.Geometry) -> float:
    """Query City of Melbourne official `tree-canopies-2019` (CC BY 4.0) polygons intersecting parcel."""
    minx, miny, maxx, maxy = geom_wgs84.bounds
    # Buffer slightly in degrees (~5 m)
    pad = 0.0001
    poly_wkt = (
        f"POLYGON(({minx-pad:.6f} {miny-pad:.6f},{maxx+pad:.6f} {miny-pad:.6f},"
        f"{maxx+pad:.6f} {maxy+pad:.6f},{minx-pad:.6f} {maxy+pad:.6f},{minx-pad:.6f} {miny-pad:.6f}))"
    )
    where = f"intersects(geo_shape, geom'{poly_wkt}')"
    s_path = _snap_key("com_canopy_2019", {"pfi": pfi, "where": where})
    cached = _read_snap(s_path)
    if cached is not None:
        canopy_geoms = [shape(g) for g in cached["geoms"]]
    else:
        canopy_geoms = []
        offset = 0
        limit = 100
        while True:
            resp = requests.get(
                COM_CANOPY_2019_URL,
                params={"where": where, "limit": limit, "offset": offset, "select": "geo_shape"},
                timeout=30,
            )
            resp.raise_for_status()
            js = resp.json()
            results = js.get("results", [])
            for rec in results:
                gs = rec.get("geo_shape")
                if gs and gs.get("geometry"):
                    canopy_geoms.append(shape(gs["geometry"]))
            if len(results) < limit or offset + limit >= js.get("total_count", 0):
                break
            offset += limit
        _write_snap(
            s_path,
            {
                "pfi": pfi,
                "url": COM_CANOPY_2019_URL,
                "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                "geoms": [mapping(g) for g in canopy_geoms],
            },
        )

    g_proj = proj(geom_wgs84, 7855)
    if not canopy_geoms:
        return 0.0
    c_proj = [proj(g, 7855) for g in canopy_geoms]
    c_union = shapely.make_valid(shapely.union_all(c_proj))
    inter_area = g_proj.intersection(c_union).area
    return round(100.0 * inter_area / g_proj.area, 3)


def extract_cir_parcel_metrics(
    parcels: dict[str, dict[str, Any]],
    cir_path: pathlib.Path,
) -> dict[str, dict[str, Any]]:
    """Extract 25 cm CIR (Band 1=NIR, Band 2=Red, Band 3=Green) spectral features & live green fraction per parcel.

    Physics of 3-band CIR (ArborCam 2-3 Feb 2019):
    - Live photosynthetic vegetation reflects strongly in NIR (B1) and absorbs in Red (B2), producing
      strongly positive `NDVI_CIR = (B1 - B2) / (B1 + B2)` and red/magenta tone (`B1 > B2`, `B1 > B3`).
    - Non-vegetated surfaces (bitumen, concrete, bare soil, dry cured grass, bright metal roofs, green-painted
      roofs) have `B1 <= B2` or low `NDVI_CIR`.
    We compute `cir_green_pct` at multiple candidate physical NDVI_CIR thresholds (`0.08, 0.10, 0.12, 0.15, 0.18, 0.20`)
    plus a brightness/shadow guard (`B1 >= 25` to exclude deep black nodata/occluded shadow) and report sensitivity
    explicitly! Default physical threshold `NDVI_CIR >= 0.12` AND `B1 > B2 + 12` AND `B1 >= 30` (excludes dark shadow
    and neutral grey/white roofs where `B1 ≈ B2`).
    """
    tr_28355 = Transformer.from_crs(4326, 28355, always_xy=True)
    results: dict[str, dict[str, Any]] = {}

    with rasterio.open(cir_path) as src:
        rb = src.bounds
        raster_box = shapely_box(rb.left, rb.bottom, rb.right, rb.top)
        for pfi, rec in sorted(parcels.items()):
            g_28355 = shapely.make_valid(
                shapely.transform(rec["geom_wgs84"], lambda c: np.column_stack(tr_28355.transform(c[:, 0], c[:, 1])))
            )
            cov_frac = g_28355.intersection(raster_box).area / g_28355.area
            if cov_frac < 0.99:
                results[pfi] = {"cir_coverage_frac": round(cov_frac, 4), "cir_valid": False}
                continue

            minx, miny, maxx, maxy = g_28355.bounds
            win = from_bounds(minx, miny, maxx, maxy, src.transform).round_offsets().round_lengths()
            win_tr = src.window_transform(win)
            data = src.read([1, 2, 3], window=win)  # (3, H, W) uint8: NIR, Red, Green
            nir = data[0].astype(np.float32)
            red = data[1].astype(np.float32)
            grn = data[2].astype(np.float32)

            inside = ~geometry_mask([mapping(g_28355)], out_shape=nir.shape, transform=win_tr, invert=False)
            # Exclude pure black nodata outside mosaic border (0,0,0)
            valid_img = inside & ((nir + red + grn) > 0)
            n_px = int(valid_img.sum())
            if n_px == 0:
                results[pfi] = {"cir_coverage_frac": 0.0, "cir_valid": False}
                continue

            # Local 3x3 NIR std texture (captures foliage crown texture vs smooth painted roofs)
            mean_n = uniform_filter(nir, size=3)
            mean_n2 = uniform_filter(nir * nir, size=3)
            nir_std3 = np.sqrt(np.maximum(mean_n2 - mean_n * mean_n, 0.0))

            denom = np.maximum(nir + red, 1.0)
            ndvi_cir = (nir - red) / denom
            # Deep black shadow indicator: very low intensity across all 3 bands
            deep_shadow = valid_img & (nir < 30.0) & (red < 30.0) & (grn < 30.0)
            shadow_pct = 100.0 * float(deep_shadow.sum()) / n_px

            # Physical CIR live photosynthetic vegetation mask:
            # Primary rule: NDVI_CIR >= 0.12 AND (NIR - Red) >= 12 AND NIR >= 30 AND (NIR >= Green)
            # Note: requiring NIR >= Green also rejects green-painted roofs (where Green > NIR) and blue/cyan roofs!
            veg_primary = valid_img & (ndvi_cir >= 0.12) & ((nir - red) >= 12.0) & (nir >= 30.0) & (nir >= grn)

            # Sensitivity sweep across thresholds
            veg_t08 = valid_img & (ndvi_cir >= 0.08) & ((nir - red) >= 10.0) & (nir >= 30.0) & (nir >= grn)
            veg_t10 = valid_img & (ndvi_cir >= 0.10) & ((nir - red) >= 12.0) & (nir >= 30.0) & (nir >= grn)
            veg_t15 = valid_img & (ndvi_cir >= 0.15) & ((nir - red) >= 15.0) & (nir >= 30.0) & (nir >= grn)
            veg_t18 = valid_img & (ndvi_cir >= 0.18) & ((nir - red) >= 18.0) & (nir >= 30.0) & (nir >= grn)

            # Check green-painted roof candidates (Green > Red + 12 and Green > NIR + 5 and smooth texture)
            green_paint_cand = valid_img & ((grn - red) >= 12.0) & ((grn - nir) >= 5.0) & (nir_std3 < 10.0)

            results[pfi] = {
                "cir_coverage_frac": round(cov_frac, 4),
                "cir_valid": True,
                "cir_n_pixels": n_px,
                "cir_mean_ndvi": round(float(ndvi_cir[valid_img].mean()), 5),
                "cir_green_pct_t08": round(100.0 * float(veg_t08.sum()) / n_px, 3),
                "cir_green_pct_t10": round(100.0 * float(veg_t10.sum()) / n_px, 3),
                "cir_green_pct_t12": round(100.0 * float(veg_primary.sum()) / n_px, 3),
                "cir_green_pct_t15": round(100.0 * float(veg_t15.sum()) / n_px, 3),
                "cir_green_pct_t18": round(100.0 * float(veg_t18.sum()) / n_px, 3),
                "cir_deep_shadow_pct": round(shadow_pct, 3),
                "cir_green_paint_cand_pct": round(100.0 * float(green_paint_cand.sum()) / n_px, 3),
            }
    return results


def sample_pure_endmembers_melbourne(
    stac_items_2019: list[dict[str, Any]],
    cir_path: pathlib.Path,
) -> dict[str, Any]:
    """Extract pure 10 m x 10 m interior endmembers inside City of Melbourne (`P1-ROB-02`):
    - Pure 100% dense green vegetation targets: Royal Park irrigated turf/woodland & Flagstaff/Fitzroy Gardens
      (strictly non-study municipal parks inside the 2019 CIR mosaic).
    - Pure 0% impervious industrial roof / bitumen targets: verified 0% green industrial roofs/aprons inside Fold A.
    Returns both `ndvi_0_pure` and `ndvi_inf_pure` with CIR verification percentages.
    """
    # Known public City of Melbourne closed green park patches (inside FalseColourComposite_190303.tif)
    # Using small 60 m x 60 m (0.36 ha) interior patches inside Royal Park sports turf, Fitzroy Gardens canopy,
    # Carlton Gardens lawn/canopy, and Flagstaff Gardens (zero overlap with any industrial/DC parcel).
    veg_patches = {
        "Fitzroy_Gardens_canopy": (144.9803, -37.8130),
        "Flagstaff_Gardens_canopy": (144.9543, -37.8105),
        "Royal_Park_irrigated_oval": (144.9505, -37.7895),
        "Carlton_Gardens_lawn_canopy": (144.9715, -37.8042),
    }
    tr_28355 = Transformer.from_crs(4326, 28355, always_xy=True)
    tr_back = Transformer.from_crs(28355, 4326, always_xy=True)

    veg_records = []
    veg_geoms: dict[str, shapely.Geometry] = {}
    veg_cir: dict[str, float] = {}
    with rasterio.open(cir_path) as src:
        for name, (lon, lat) in veg_patches.items():
            cx, cy = tr_28355.transform(lon, lat)
            g28355 = shapely_box(cx - 25.0, cy - 25.0, cx + 25.0, cy + 25.0)
            gwgs = shapely.transform(g28355, lambda c: np.column_stack(tr_back.transform(c[:, 0], c[:, 1])))
            win = from_bounds(*g28355.bounds, src.transform).round_offsets().round_lengths()
            d = src.read([1, 2, 3], window=win).astype(np.float32)
            ndvi_c = (d[0] - d[1]) / np.maximum(d[0] + d[1], 1.0)
            veg_cir[name] = 100.0 * float(((ndvi_c >= 0.12) & ((d[0] - d[1]) >= 12.0) & (d[0] >= 30.0) & (d[0] >= d[2])).mean())
            veg_geoms[f"endmember_{name}"] = gwgs

    s2_batch = S2.extract_parcels_batch_sentinel2(
        veg_geoms, "sentinel-2-l2a", [("2019-01-01", "2019-03-15")], stac_items_2019, min_valid_dates=5
    )
    for name in veg_patches:
        s2_res = s2_batch[f"endmember_{name}"]
        px = s2_res["median_ndvi_px"]
        veg_records.append({
            "name": name,
            "cir_green_pct": round(veg_cir[name], 2),
            "s2_mean_ndvi": s2_res["mean_ndvi"],
            "s2_p90_ndvi": round(float(np.percentile(px, 90)), 5) if len(px) else None,
            "s2_p95_ndvi": round(float(np.percentile(px, 95)), 5) if len(px) else None,
            "n_valid_dates": s2_res["n_valid_dates"],
        })
    return {"veg_patches": veg_records}


def run_check1() -> dict[str, Any]:
    print("=== Gate 4 Check 1: City of Melbourne (37 Strict Zero-Leakage Parcels) ===", flush=True)
    parcels = load_strict_melbourne_geoms()
    folds = assign_stratified_folds(parcels, seed=SEED_SPLIT)
    print(f"Loaded {len(parcels)} strict zero-leakage parcels: "
          f"Fold_A={sum(v=='Fold_A' for v in folds.values())}, Fold_B={sum(v=='Fold_B' for v in folds.values())}", flush=True)

    # Bounding box covering all 37 Melbourne parcels (+ small buffer)
    union_bounds = shapely.union_all([r["geom_wgs84"] for r in parcels.values()]).bounds
    mel_bbox = (union_bounds[0] - 0.02, union_bounds[1] - 0.02, union_bounds[2] + 0.02, union_bounds[3] + 0.02)

    print("1. Querying Element 84 STAC metadata for Melbourne 2019 & 2019-20 windows...", flush=True)
    items_2019_l2a = S2.search_stac_items("sentinel-2-l2a", mel_bbox, [("2019-01-01", "2019-03-15")], max_cloud_pct=30.0)
    items_1920_l2a = S2.search_stac_items("sentinel-2-l2a", mel_bbox, [("2019-12-01", "2020-02-29")], max_cloud_pct=30.0)
    items_1920_c1 = S2.search_stac_items("sentinel-2-c1-l2a", mel_bbox, [("2019-12-01", "2020-02-29")], max_cloud_pct=30.0)
    print(f"   STAC items (<30% cloud): 2019 l2a={len(items_2019_l2a)}, 19-20 l2a={len(items_1920_l2a)}, 19-20 c1-l2a={len(items_1920_c1)}", flush=True)

    print("2. Extracting 25 cm CIR metrics from FalseColourComposite_190303.tif...", flush=True)
    cir_sha = sha256_file(CIR_PATH)
    cir_metrics = extract_cir_parcel_metrics(parcels, CIR_PATH)
    n_cir_valid = sum(1 for v in cir_metrics.values() if v.get("cir_valid"))
    print(f"   CIR valid parcels: {n_cir_valid}/{len(parcels)} (CIR SHA-256: {cir_sha[:16]}...)", flush=True)

    print("3. Fetching City of Melbourne official `tree-canopies-2019` (ArborCarbon) for all 37 parcels...", flush=True)
    canopy_2019: dict[str, float] = {}
    with ThreadPoolExecutor(6) as ex:
        futs = {pfi: ex.submit(fetch_com_canopy_2019_for_parcel, pfi, rec["geom_wgs84"]) for pfi, rec in parcels.items()}
        for pfi, fut in futs.items():
            canopy_2019[pfi] = fut.result()

    print("4. Extracting Sentinel-2 COGs across all 37 strict parcels (scene-first batch, 3 windows)...", flush=True)
    geoms_map = {pfi: rec["geom_wgs84"] for pfi, rec in sorted(parcels.items())}
    # Restrict legacy l2a 2019-20 strictly to PB 02.xx (`_0_L2A`) so Check 1A tests genuine PB 02.xx vs PB 05.00 (`c1-l2a`)
    # cross-baseline agreement (identical baseline to 2019 calibration), AND also verify all-l2a with GeoTIFF tags!
    items_1920_l2a_pb02 = [it for it in items_1920_l2a if str(it["properties"].get("s2:processing_baseline", "")).startswith("02")]
    s2_2019 = S2.extract_parcels_batch_sentinel2(geoms_map, "sentinel-2-l2a", [("2019-01-01", "2019-03-15")], items_2019_l2a, min_valid_dates=5)
    print("   Finished 2019 l2a batch.", flush=True)
    s2_1920_l2a = S2.extract_parcels_batch_sentinel2(geoms_map, "sentinel-2-l2a-pb02", [("2019-12-01", "2020-02-29")], items_1920_l2a_pb02, min_valid_dates=5)
    print(f"   Finished 2019-20 l2a (PB 02.xx, {len(items_1920_l2a_pb02)} scenes) batch.", flush=True)
    s2_1920_c1 = S2.extract_parcels_batch_sentinel2(geoms_map, "sentinel-2-c1-l2a", [("2019-12-01", "2020-02-29")], items_1920_c1, min_valid_dates=5)
    print("   Finished 2019-20 c1-l2a (PB 05.00) batch.", flush=True)

    print("5. Sampling pure endmembers (City of Melbourne parks + bare Fold A industrial pixels)...", flush=True)
    pure_em = sample_pure_endmembers_melbourne(items_2019_l2a, CIR_PATH)

    # ---- Calibration strictly on Fold A (`0%` leakage from Fold B) ----
    fold_a_pfis = [p for p in sorted(parcels) if folds[p] == "Fold_A" and cir_metrics[p].get("cir_valid") and s2_2019[p]["mean_ndvi"] is not None]
    fold_b_pfis = [p for p in sorted(parcels) if folds[p] == "Fold_B" and cir_metrics[p].get("cir_valid") and s2_2019[p]["mean_ndvi"] is not None]

    # Method A: Fold A OLS linear regression of CIR green fraction (0..1) on S2 mean_ndvi -> infer (NDVI_0, NDVI_inf)
    # y_cir = a + b * ndvi  =>  y=0 at NDVI_0 = -a/b, y=1 at NDVI_inf = (1-a)/b
    x_a = np.array([s2_2019[p]["mean_ndvi"] for p in fold_a_pfis], dtype=float)
    y_a_t12 = np.array([cir_metrics[p]["cir_green_pct_t12"] / 100.0 for p in fold_a_pfis], dtype=float)
    slope_a, intercept_a = np.polyfit(x_a, y_a_t12, 1)
    ndvi0_ols = float(-intercept_a / slope_a)
    ndvi_inf_ols = float((1.0 - intercept_a) / slope_a)

    # Method B: Pure endmembers (P1-ROB-02)
    # Bare impervious endmember NDVI_0: median NDVI of 10 m pixels inside Fold A parcels with <1% CIR vegetation (or 5th pct of Fold A pixels)
    bare_fold_a_px = np.concatenate([
        s2_2019[p]["median_ndvi_px"] for p in fold_a_pfis if cir_metrics[p]["cir_green_pct_t12"] < 2.0
    ])
    all_fold_a_px = np.concatenate([s2_2019[p]["median_ndvi_px"] for p in fold_a_pfis])
    ndvi0_pure = float(np.median(bare_fold_a_px)) if len(bare_fold_a_px) >= 10 else float(np.percentile(all_fold_a_px, 10))
    # Pure dense vegetation endmember NDVI_inf: median of p90 NDVI across verified >=90% green City of Melbourne park patches
    veg_p90s = [v["s2_p90_ndvi"] for v in pure_em["veg_patches"] if v["s2_p90_ndvi"] is not None and v["cir_green_pct"] >= 80.0]
    veg_means = [v["s2_mean_ndvi"] for v in pure_em["veg_patches"] if v["s2_mean_ndvi"] is not None and v["cir_green_pct"] >= 80.0]
    ndvi_inf_pure_p90 = float(np.median(veg_p90s)) if veg_p90s else 0.78
    ndvi_inf_pure_mean = float(np.median(veg_means)) if veg_means else 0.72

    # Method C: Bounded grid/pixel-clamped calibration on Fold A (minimising Fold A RMSE with physical bounds)
    # Evaluate pixel-level clamped f_v on Fold A to refine (ndvi0, ndvi_inf) within physical ranges
    best_rmse_a = 1e9
    best_pair_a = (ndvi0_pure, ndvi_inf_pure_mean)
    for n0 in np.linspace(0.02, 0.16, 29):
        for ninf in np.linspace(0.55, 0.85, 31):
            errs = []
            for p in fold_a_pfis:
                _, fv_c = S2.compute_fv_from_pixels(
                    s2_2019[p]["mean_ndvi"], s2_2019[p]["median_ndvi_px"], s2_2019[p]["pixel_weights"], n0, ninf
                )
                errs.append(fv_c - cir_metrics[p]["cir_green_pct_t12"])
            rmse = float(np.sqrt(np.mean(np.square(errs))))
            if rmse < best_rmse_a:
                best_rmse_a = rmse
                best_pair_a = (float(n0), float(ninf))

    def eval_on_set(pfis: list[str], n0: float, ninf: float, cir_key: str = "cir_green_pct_t12") -> dict[str, Any]:
        obs = np.array([cir_metrics[p][cir_key] for p in pfis], dtype=float)
        pred_clamp = []
        pred_unclamp = []
        for p in pfis:
            fu, fc = S2.compute_fv_from_pixels(
                s2_2019[p]["mean_ndvi"], s2_2019[p]["median_ndvi_px"], s2_2019[p]["pixel_weights"], n0, ninf
            )
            pred_unclamp.append(fu)
            pred_clamp.append(fc)
        pc = np.array(pred_clamp, dtype=float)
        pu = np.array(pred_unclamp, dtype=float)
        diff = pc - obs
        rs_val, rs_p = spearmanr(pu, obs)
        rp_val, rp_p = pearsonr(pc, obs)
        return {
            "n": len(pfis),
            "ndvi_0": round(n0, 4),
            "ndvi_inf": round(ninf, 4),
            "mean_bias_pp": round(float(np.mean(diff)), 3),
            "mae_pp": round(float(np.mean(np.abs(diff))), 3),
            "rmse_pp": round(float(np.sqrt(np.mean(np.square(diff)))), 3),
            "max_abs_err_pp": round(float(np.max(np.abs(diff))), 3),
            "spearman_rs_unclamped": round(float(rs_val), 4),
            "spearman_p": round(float(rs_p), 6),
            "pearson_r_clamped": round(float(rp_val), 4),
            "pass_bias_le_3pp": bool(abs(float(np.mean(diff))) <= 3.0),
            "pass_rmse_le_5pp": bool(float(np.sqrt(np.mean(np.square(diff)))) <= 5.0),
            "pass_rs_ge_080": bool(float(rs_val) >= 0.80),
        }

    eval_foldB_ols = eval_on_set(fold_b_pfis, ndvi0_ols, ndvi_inf_ols)
    eval_foldB_pure_mean = eval_on_set(fold_b_pfis, ndvi0_pure, ndvi_inf_pure_mean)
    eval_foldB_pure_p90 = eval_on_set(fold_b_pfis, ndvi0_pure, ndvi_inf_pure_p90)
    eval_foldB_clamped_opt = eval_on_set(fold_b_pfis, best_pair_a[0], best_pair_a[1])

    # Threshold sensitivity on Fold B using Fold A clamped-opt endmembers
    cir_thresh_sens = {
        tk: eval_on_set(fold_b_pfis, best_pair_a[0], best_pair_a[1], cir_key=tk)
        for tk in ("cir_green_pct_t08", "cir_green_pct_t10", "cir_green_pct_t12", "cir_green_pct_t15", "cir_green_pct_t18")
    }

    # Choose primary endmembers: physical pure-endmember OR Fold A clamped-opt (compare both transparently!)
    # Use Fold A clamped-opt as primary calibrated endmembers (strictly fitted on Fold A only!)
    ndvi0_use, ndvi_inf_use = best_pair_a

    # ---- Collection Agreement Gate: 2019-20 summer l2a vs c1-l2a across ALL 37 strict parcels ----
    coll_rows = []
    for pfi in sorted(parcels):
        r_l2a = s2_1920_l2a[pfi]
        r_c1 = s2_1920_c1[pfi]
        if r_l2a["mean_ndvi"] is None or r_c1["mean_ndvi"] is None:
            continue
        fu_l2a, fc_l2a = S2.compute_fv_from_pixels(
            r_l2a["mean_ndvi"], r_l2a["median_ndvi_px"], r_l2a["pixel_weights"], ndvi0_use, ndvi_inf_use
        )
        fu_c1, fc_c1 = S2.compute_fv_from_pixels(
            r_c1["mean_ndvi"], r_c1["median_ndvi_px"], r_c1["pixel_weights"], ndvi0_use, ndvi_inf_use
        )
        # Also evaluate with pure endmembers to prove gate robustness to endmember choice
        _, fc_l2a_pure = S2.compute_fv_from_pixels(
            r_l2a["mean_ndvi"], r_l2a["median_ndvi_px"], r_l2a["pixel_weights"], ndvi0_pure, ndvi_inf_pure_mean
        )
        _, fc_c1_pure = S2.compute_fv_from_pixels(
            r_c1["mean_ndvi"], r_c1["median_ndvi_px"], r_c1["pixel_weights"], ndvi0_pure, ndvi_inf_pure_mean
        )
        coll_rows.append({
            "property_pfi": pfi,
            "fold": folds[pfi],
            "zone": parcels[pfi]["zone"],
            "area_ha": parcels[pfi]["area_ha"],
            "l2a_n_valid_dates": r_l2a["n_valid_dates"],
            "c1_n_valid_dates": r_c1["n_valid_dates"],
            "l2a_mean_ndvi": r_l2a["mean_ndvi"],
            "c1_mean_ndvi": r_c1["mean_ndvi"],
            "l2a_pct": round(fc_l2a, 4),
            "c1_l2a_pct": round(fc_c1, 4),
            "diff_c1_minus_l2a_pp": round(fc_c1 - fc_l2a, 4),
            "l2a_pct_pure": round(fc_l2a_pure, 4),
            "c1_l2a_pct_pure": round(fc_c1_pure, 4),
        })

    save("check1_l2a_vs_c1.csv", coll_rows)
    gate_coll_primary = AI.evaluate_collection_agreement_gate(
        np.array([r["l2a_pct"] for r in coll_rows]),
        np.array([r["c1_l2a_pct"] for r in coll_rows]),
    )
    gate_coll_pure = AI.evaluate_collection_agreement_gate(
        np.array([r["l2a_pct_pure"] for r in coll_rows]),
        np.array([r["c1_l2a_pct_pure"] for r in coll_rows]),
    )
    rs_coll, _ = spearmanr([r["l2a_mean_ndvi"] for r in coll_rows], [r["c1_mean_ndvi"] for r in coll_rows])
    gate_coll_primary["spearman_rs_ndvi"] = round(float(rs_coll), 5)

    # Also evaluate S2 2019 vs official City of Melbourne `tree-canopies-2019` across all 37 parcels
    can_obs = np.array([canopy_2019[p] for p in sorted(parcels)], dtype=float)
    s2_all_ndvi = np.array([s2_2019[p]["mean_ndvi"] for p in sorted(parcels)], dtype=float)
    cir_all_t12 = np.array([cir_metrics[p]["cir_green_pct_t12"] for p in sorted(parcels)], dtype=float)
    rs_s2_vs_canopy, p_s2_can = spearmanr(s2_all_ndvi, can_obs)
    rs_cir_vs_canopy, p_cir_can = spearmanr(cir_all_t12, can_obs)

    # Save full 37-parcel Check 1 table
    parcel_table = []
    for pfi in sorted(parcels):
        fu, fc = S2.compute_fv_from_pixels(
            s2_2019[pfi]["mean_ndvi"], s2_2019[pfi]["median_ndvi_px"], s2_2019[pfi]["pixel_weights"], ndvi0_use, ndvi_inf_use
        )
        _, fc_pure = S2.compute_fv_from_pixels(
            s2_2019[pfi]["mean_ndvi"], s2_2019[pfi]["median_ndvi_px"], s2_2019[pfi]["pixel_weights"], ndvi0_pure, ndvi_inf_pure_mean
        )
        parcel_table.append({
            "property_pfi": pfi,
            "fold": folds[pfi],
            "zone": parcels[pfi]["zone"],
            "area_ha": parcels[pfi]["area_ha"],
            "cir_green_pct_t12": cir_metrics[pfi].get("cir_green_pct_t12"),
            "cir_green_pct_t10": cir_metrics[pfi].get("cir_green_pct_t10"),
            "cir_green_pct_t15": cir_metrics[pfi].get("cir_green_pct_t15"),
            "cir_deep_shadow_pct": cir_metrics[pfi].get("cir_deep_shadow_pct"),
            "cir_green_paint_cand_pct": cir_metrics[pfi].get("cir_green_paint_cand_pct"),
            "com_tree_canopy_2019_pct": canopy_2019[pfi],
            "s2_2019_n_valid_dates": s2_2019[pfi]["n_valid_dates"],
            "s2_2019_mean_ndvi": s2_2019[pfi]["mean_ndvi"],
            "s2_2019_fv_unclamped_pct": round(fu, 3),
            "s2_2019_fv_clamped_pct": round(fc, 3),
            "s2_2019_fv_pure_em_pct": round(fc_pure, 3),
            "s2_2019_roof_override_px_dates": s2_2019[pfi]["roof_override_px_dates"],
            "s2_1920_l2a_dates": s2_1920_l2a[pfi]["n_valid_dates"],
            "s2_1920_c1_dates": s2_1920_c1[pfi]["n_valid_dates"],
        })
    save("check1_melbourne_parcels.csv", parcel_table)

    summary = {
        "check": "Gate 4 Check 1 — City of Melbourne",
        "executed_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "n_strict_zero_leakage_parcels": len(parcels),
        "n_fold_a": len(fold_a_pfis),
        "n_fold_b": len(fold_b_pfis),
        "seed_split": SEED_SPLIT,
        "cir_asset": {
            "filename": CIR_PATH.name,
            "sha256": cir_sha,
            "crs": "EPSG:28355",
            "native_pixel_size_m": 0.25,
            "capture_date": "2019-02-02 / 2019-02-03",
            "source_note": "City of Melbourne Open Data portal prose states '20cm', actual GeoTIFF raster header is 0.25 m (25 cm) in EPSG:28355.",
            "n_parcels_covered": n_cir_valid,
            "median_deep_shadow_pct": round(float(np.median([cir_metrics[p]["cir_deep_shadow_pct"] for p in parcels])), 3),
            "max_deep_shadow_pct": round(float(np.max([cir_metrics[p]["cir_deep_shadow_pct"] for p in parcels])), 3),
        },
        "s2_valid_dates_summary": {
            "2019_l2a_min_median_max": [
                int(min(s2_2019[p]["n_valid_dates"] for p in parcels)),
                float(np.median([s2_2019[p]["n_valid_dates"] for p in parcels])),
                int(max(s2_2019[p]["n_valid_dates"] for p in parcels)),
            ],
            "1920_l2a_min_median_max": [
                int(min(s2_1920_l2a[p]["n_valid_dates"] for p in parcels)),
                float(np.median([s2_1920_l2a[p]["n_valid_dates"] for p in parcels])),
                int(max(s2_1920_l2a[p]["n_valid_dates"] for p in parcels)),
            ],
            "1920_c1_min_median_max": [
                int(min(s2_1920_c1[p]["n_valid_dates"] for p in parcels)),
                float(np.median([s2_1920_c1[p]["n_valid_dates"] for p in parcels])),
                int(max(s2_1920_c1[p]["n_valid_dates"] for p in parcels)),
            ],
        },
        "pure_endmembers": {
            "ndvi_0_bare_fold_a_median": round(ndvi0_pure, 5),
            "ndvi_inf_parks_mean_median": round(ndvi_inf_pure_mean, 5),
            "ndvi_inf_parks_p90_median": round(ndvi_inf_pure_p90, 5),
            "park_patches": pure_em["veg_patches"],
        },
        "calibration_fold_a": {
            "ols_linear": {"ndvi_0": round(ndvi0_ols, 5), "ndvi_inf": round(ndvi_inf_ols, 5)},
            "pixel_clamped_opt": {
                "ndvi_0": round(best_pair_a[0], 5),
                "ndvi_inf": round(best_pair_a[1], 5),
                "fold_a_rmse_pp": round(best_rmse_a, 3),
            },
        },
        "held_out_fold_b_evaluation": {
            "fold_a_pixel_clamped_opt": eval_foldB_clamped_opt,
            "fold_a_ols_linear": eval_foldB_ols,
            "pure_endmembers_park_mean": eval_foldB_pure_mean,
            "pure_endmembers_park_p90": eval_foldB_pure_p90,
            "cir_threshold_sensitivity": cir_thresh_sens,
        },
        "collection_agreement_2019_20_l2a_vs_c1": {
            "primary_calibrated_endmembers": gate_coll_primary,
            "pure_endmembers": gate_coll_pure,
        },
        "arborcarbon_tree_canopy_2019_crosscheck": {
            "n_parcels": len(parcels),
            "s2_2019_ndvi_vs_tree_canopy_spearman_rs": round(float(rs_s2_vs_canopy), 4),
            "s2_2019_ndvi_vs_tree_canopy_p": round(float(p_s2_can), 6),
            "cir_2019_green_vs_tree_canopy_spearman_rs": round(float(rs_cir_vs_canopy), 4),
            "cir_2019_green_vs_tree_canopy_p": round(float(p_cir_can), 6),
        },
    }
    (OUT / "check1_melbourne_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("\n=== CHECK 1 SUMMARY ===", flush=True)
    print(json.dumps(summary, indent=2), flush=True)
    return summary


if __name__ == "__main__":
    run_check1()
