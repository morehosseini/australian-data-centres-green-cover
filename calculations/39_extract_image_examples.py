"""Extract small image windows that show readers what the study measured (added after registration).

For each of the 19 data centres, and for one typical neighbour of Equinix ME1/ME2, this script rebuilds the
summer 2025-26 images from the same Sentinel-2 scenes, dates and masks as the main measurement:
  - a natural colour image (median of the clear dates), and
  - green cover of every 10 m pixel (Equation 1).
For the two Melbourne properties it also cuts the 2019 infrared aerial image and the 2021 tree crown map.

It changes no result. The green cover of each property is recalculated from the window and must agree with the
value in `gate5_sentinel2_parcel_medians.csv`, otherwise the script stops.

Output: `results/image_examples.npz`, read by `35_make_figures.py`.
"""
from __future__ import annotations

import importlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rasterio
import requests
import shapely
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from shapely.geometry import shape

import analysis_inference as AI
import s2_extractor as S2
from common import OUT, SNAPSHOTS, proj, rows

g5 = importlib.import_module("30_gate5_extract_s2")
SEASON, WINDOW, _ = g5.SEASONS[0]
HALF = 300.0                      # half the window side in metres
CIR = SNAPSHOTS.parent / "cir_2019" / "FalseColourComposite_190303.tif"
CIR_HALF = 160.0                  # half the side of the aerial image window
PAIR_SITE = "Equinix ME1/ME2"
TREES = "https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets/tree-canopies-2021-urban-forest/exports/geojson"


def typical_neighbour() -> str:
    """Neighbour of ME1/ME2 closest to the neighbours' median on both green cover and tree canopy."""
    g = {r["property_id"]: float(r["fv_clamped_pure_pct"]) for r in rows(OUT / "gate5_sentinel2_parcel_medians.csv")
         if r["season"] == SEASON and r["site"] == PAIR_SITE and r["role"] == "comparator" and r["built_overture_strict"] == "True"}
    c = {r["property_id"]: float(r["woody_canopy_gt3m_pct"]) for r in rows(OUT / "gate5_lidar_woody_canopy.csv")
         if r["site"] == PAIR_SITE and r["role"] == "comparator" and r["built_overture_strict"] == "True"}
    both = sorted(set(g) & set(c))
    gm, cm, gs, cs = np.median(list(g.values())), np.median(list(c.values())), np.std(list(g.values())), np.std(list(c.values()))
    return min(both, key=lambda p: abs(g[p] - gm) / gs + abs(c[p] - cm) / cs)


def region_geometries(vic, nsw, act, dcs):
    """The same set of properties per region as in script 30, so that the saved scene lists are found again."""
    by = {}
    for site, (_, g) in dcs.items():
        by.setdefault(g5.ACTIVE_19_META[site]["reg"], []).append(g)
    files = [(p.name.replace("national_candidates_", "").replace("_5km.csv", ""), p) for p in sorted(OUT.glob("national_candidates_*_5km.csv"))]
    files += [(n.split("_")[2], OUT / n) for n in ("national_candidates_mele_VocusMitcham_10km.csv", "national_candidates_act_Fyshwick_10km.csv", "national_candidates_wol_SY7_10km.csv")]
    for reg, p in files:
        look = vic if reg.startswith("mel") else act if reg == "act" else nsw
        by.setdefault(reg, []).extend(look[r["property_id"]] for r in rows(p) if r["site"] in g5.ACTIVE_19_META and r["built"] == "True")
    return by


def outline(g):
    parts = [g] if g.geom_type == "Polygon" else [p for p in g.geoms if p.geom_type == "Polygon"]
    out = []
    for p in parts:
        out += [np.asarray(p.exterior.coords)[:, :2], [[np.nan, np.nan]]]
    return np.vstack(out[:-1])


def read_scene(item, box, shp):
    """Six bands in one window, scaled in the same way as the batch reader in `s2_extractor.py`."""
    env = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="1",
               AWS_NO_SIGN_REQUEST="YES", GDAL_HTTP_CONNECTTIMEOUT="15", GDAL_HTTP_TIMEOUT="45")
    out, missing = {"date": str(item["properties"]["datetime"])[:10]}, np.zeros(shp, bool)
    with rasterio.Env(**env):
        for band in ("red", "green", "blue", "nir", "swir16", "scl"):
            with rasterio.open(item["assets"][band]["href"]) as src:
                win = from_bounds(*box, src.transform)
                if band == "red":
                    out["transform"] = tuple(src.window_transform(win.round_offsets().round_lengths()))[:6]
                if band not in ("swir16", "scl"):
                    win = win.round_offsets().round_lengths()
                dn = src.read(1, window=win, out_shape=shp, resampling=Resampling.nearest, boundless=True, fill_value=0)
                scale, offset = float(src.scales[0]), float(src.offsets[0])
            if band == "scl":
                out[band] = np.where(missing, 0, dn.astype(np.int16)); continue
            if scale == 1.0 and offset == 0.0:
                scale = 0.0001
            missing |= dn == 0; out[band] = np.where(dn == 0, np.nan, np.maximum(dn.astype(np.float32) * scale + offset, 0.0))
    return out


def satellite(geom, items, saved, n0, ninf):
    chosen = S2._select_items_for_parcel(geom, items)
    epsg = int(chosen[0]["properties"].get("proj:epsg") or str(chosen[0]["properties"]["proj:code"]).split(":")[1])
    gp = proj(geom, epsg); x0, y0, x1, y1 = gp.bounds; cx, cy = round((x0 + x1) / 20) * 10, round((y0 + y1) / 20) * 10
    box = (cx - HALF, cy - HALF, cx + HALF, cy + HALF); shp = (int(HALF / 5),) * 2
    with ThreadPoolExecutor(8) as ex:
        recs = list(ex.map(lambda it: read_scene(it, box, shp), chosen))
    tr = rasterio.Affine(*recs[0]["transform"]); w = S2.compute_exact_pixel_weights(gp, tr, *shp)
    scl = np.stack([r["scl"] for r in recs])
    freq = np.isin(scl, [8, 9]).sum(0) / np.maximum((~np.isin(scl, [0, 1])).sum(0), 1)
    nd, rgb, dates = [], [], []
    for r in recs:
        z = lambda k: np.nan_to_num(r[k], nan=0.0)
        ok, _ = AI.build_sentinel2_valid_mask(r["scl"], z("green"), z("nir"), z("blue"), z("swir16"), persistent_bright_roof_freq=freq.astype(np.float32), buffer_pixels=2)
        if (w * ok).sum() / w.sum() < 0.90:
            continue
        s = r["nir"] + r["red"]
        nd.append(np.where(ok & (s > 1e-6), (r["nir"] - r["red"]) / np.maximum(s, 1e-6), np.nan))
        rgb.append(np.where(ok[..., None], np.stack([r["red"], r["green"], r["blue"]], -1), np.nan)); dates.append(r["date"])
    with np.errstate(all="ignore"):
        nd, rgb = np.nanmedian(nd, 0), np.nanmedian(rgb, 0)
    fv = 100 * (nd - n0) / (ninf - n0); inside = (w > 0) & np.isfinite(fv)
    got = float((w[inside] * np.clip(fv[inside], 0, 100)).sum() / w[inside].sum())
    assert abs(got - saved) < 0.05, f"green cover {got:.3f} differs from saved {saved:.3f}"
    return dict(rgb=rgb.astype(np.float32), fv=fv.astype(np.float32), outline=(outline(gp) - [tr.c, tr.f]).astype(np.float32), extent=np.array([0, 2 * HALF, -2 * HALF, 0], np.float32),
                green=np.float32(saved), dates=np.array(dates)), f"{len(dates)} clear dates, green cover {got:.2f}% (saved {saved:.2f}%)"


def melbourne_extras(geom):
    """Infrared aerial image (2019) and tree crowns (2021) in a window around the property, in metres from its top left corner."""
    gp = proj(geom, 28355); x0, y0, x1, y1 = gp.bounds; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    with rasterio.open(CIR) as src:                       # 320 m window at the full 25 cm resolution
        win = from_bounds(cx - CIR_HALF, cy - CIR_HALF, cx + CIR_HALF, cy + CIR_HALF, src.transform)
        cir = src.read((1, 2, 3), window=win, out_shape=(3, 1280, 1280), boundless=True, fill_value=255)
    d = 0.0045; lon, lat = geom.centroid.x, geom.centroid.y
    where = f"intersects(geo_shape, geom'POLYGON(({lon-d:.6f} {lat-d:.6f},{lon+d:.6f} {lat-d:.6f},{lon+d:.6f} {lat+d:.6f},{lon-d:.6f} {lat+d:.6f},{lon-d:.6f} {lat-d:.6f}))')"
    for attempt in range(3):
        try:
            r = requests.get(TREES, params={"where": where, "select": "geo_shape"}, timeout=60); r.raise_for_status(); break
        except requests.RequestException:
            if attempt == 2:
                raise
    crowns = [f["geometry"] for f in r.json()["features"] if f.get("geometry")]
    trees = shapely.make_valid(shapely.union_all([proj(shape(g), 28355) for g in crowns])); o = np.array([cx - HALF, cy + HALF])
    share = 100 * gp.intersection(trees).area / gp.area
    polys = [p for p in getattr(trees, "geoms", [trees]) if p.geom_type in ("Polygon", "MultiPolygon")]
    ring = np.vstack([np.vstack([outline(p), [[np.nan, np.nan]]]) for p in polys])
    return dict(cir=np.moveaxis(cir, 0, -1), trees=(ring - o).astype(np.float32), outline_mga=(outline(gp) - o).astype(np.float32)), share


def main():
    n0, ninf, *_ = g5.verify_gate4_unlocked()
    vic, nsw, act, dcs = g5.index_all_snapshot_geometries(); by = region_geometries(vic, nsw, act, dcs)
    table = {(r["site"], r["role"], r["property_id"]): float(r["fv_clamped_pure_pct"]) for r in rows(OUT / "gate5_sentinel2_parcel_medians.csv") if r["season"] == SEASON}
    canopy = {(r["site"], r["property_id"]): float(r["woody_canopy_gt3m_pct"]) for r in rows(OUT / "gate5_lidar_woody_canopy.csv")}
    items = {}
    for reg, gs in by.items():
        b = shapely.union_all(gs).bounds
        items[reg] = S2.search_stac_items("sentinel-2-c1-l2a", (b[0] - .015, b[1] - .015, b[2] + .015, b[3] + .015), WINDOW, max_cloud_pct=30.0)
    nb = typical_neighbour(); print("typical neighbour of", PAIR_SITE, "is property", nb, flush=True)
    jobs = [(s, g5.ACTIVE_19_META[s]["reg"], g, table[(s, "dc", pid)], canopy.get((s, pid))) for s, (pid, g) in dcs.items()]
    jobs.append(("NEIGHBOUR", "melc", vic[nb], table[(PAIR_SITE, "comparator", nb)], canopy[(PAIR_SITE, nb)]))

    def one(job):
        name, reg, g, saved, can = job
        extra, more = {}, ""
        if name in (PAIR_SITE, "NEIGHBOUR"):
            extra, share = melbourne_extras(g); assert abs(share - can) < 0.05, f"canopy {share:.3f} differs from saved {can:.3f}"
            more = f", canopy {share:.2f}% (saved {can:.2f}%)"
        d, note = satellite(g, items[reg], saved, n0, ninf); d.update(extra); note += more
        d["canopy"] = np.float32(np.nan if can is None else can); print(f"{name}: {note}", flush=True)
        return {f"{name}|{k}": v for k, v in d.items()}

    store = {}
    jobs.sort(key=lambda j: j[1] != "melc")
    with ThreadPoolExecutor(7) as ex:
        for d in ex.map(one, jobs):
            store.update(d)
    out = OUT / "image_examples.npz"
    np.savez_compressed(out, **store); print("saved", out.name, f"{out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
