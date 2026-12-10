"""Land-surface temperature (LST) and NDVI for Karlsruhe from one Landsat 8/9 Collection 2 Level-2 scene.

Usage (from the repo root):
    python scripts/01_process_landsat.py --scene-dir data/raw/LC09_L2SP_195026_20260626_... --label heatwave
    python scripts/01_process_landsat.py --scene-dir data/raw/LC08_L2SP_195026_20240702_... --label reference

Writes:
    data/processed/lst_<label>.tif    LST in degrees Celsius, clouds masked (nodata = NaN)
    data/processed/ndvi_<label>.tif   NDVI, clouds masked
    results/scene_<label>.json        scene date, sensor, clear-pixel share, LST summary
"""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.mask import mask

# Landsat Collection 2 Level-2 scale factors (USGS)
ST_SCALE, ST_OFFSET = 0.00341802, 149.0          # surface temperature -> Kelvin
SR_SCALE, SR_OFFSET = 0.0000275, -0.2            # surface reflectance
# QA_PIXEL bits: 1 dilated cloud, 2 cirrus, 3 cloud, 4 cloud shadow, 5 snow
QA_BAD_BITS = (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4) | (1 << 5)


def find_band(scene_dir: Path, suffix: str) -> Path:
    matches = sorted(scene_dir.glob(f"*_{suffix}.TIF")) + sorted(scene_dir.glob(f"*_{suffix}.tif"))
    if not matches:
        raise SystemExit(f"No *_{suffix}.TIF in {scene_dir}")
    return matches[0]


def read_clipped(path: Path, aoi: gpd.GeoDataFrame):
    with rasterio.open(path) as src:
        shapes = aoi.to_crs(src.crs).geometry
        data, transform = mask(src, shapes, crop=True, filled=False)
        profile = src.profile.copy()
    profile.update(height=data.shape[1], width=data.shape[2], transform=transform)
    return data[0], profile


def write(path: Path, array: np.ndarray, profile: dict) -> None:
    out = profile.copy()
    out.update(dtype="float32", count=1, nodata=np.nan, compress="deflate")
    with rasterio.open(path, "w", **out) as dst:
        dst.write(array.astype("float32"), 1)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scene-dir", required=True, type=Path, help="unzipped Landsat C2 L2 scene folder")
    p.add_argument("--label", required=True, help="short name, e.g. heatwave or reference")
    p.add_argument("--aoi", default=Path("data/boundaries/karlsruhe_districts.gpkg"), type=Path,
                   help="Karlsruhe boundary or districts (any vector format)")
    p.add_argument("--out-dir", default=Path("data/processed"), type=Path)
    args = p.parse_args()

    aoi = gpd.read_file(args.aoi).dissolve()
    st, profile = read_clipped(find_band(args.scene_dir, "ST_B10"), aoi)
    qa, _ = read_clipped(find_band(args.scene_dir, "QA_PIXEL"), aoi)
    red, _ = read_clipped(find_band(args.scene_dir, "SR_B4"), aoi)
    nir, _ = read_clipped(find_band(args.scene_dir, "SR_B5"), aoi)

    outside = np.ma.getmaskarray(st) | (st.filled(0) == 0)
    cloudy = (qa.filled(0).astype(np.uint16) & QA_BAD_BITS) > 0
    valid = ~outside & ~cloudy

    lst_c = st.filled(0).astype("float64") * ST_SCALE + ST_OFFSET - 273.15
    red_r = red.filled(0).astype("float64") * SR_SCALE + SR_OFFSET
    nir_r = nir.filled(0).astype("float64") * SR_SCALE + SR_OFFSET
    with np.errstate(divide="ignore", invalid="ignore"):
        ndvi = (nir_r - red_r) / (nir_r + red_r)

    lst_c[~valid] = np.nan
    ndvi[~valid] = np.nan

    args.out_dir.mkdir(parents=True, exist_ok=True)
    write(args.out_dir / f"lst_{args.label}.tif", lst_c, profile)
    write(args.out_dir / f"ndvi_{args.label}.tif", ndvi, profile)

    name = find_band(args.scene_dir, "ST_B10").name.split("_")
    clear_share = float(valid.sum() / max((~outside).sum(), 1))
    summary = {
        "label": args.label,
        "sensor": name[0],
        "path_row": name[2],
        "date": f"{name[3][:4]}-{name[3][4:6]}-{name[3][6:8]}",
        "clear_pixel_share": round(clear_share, 3),
        "lst_mean_c": round(float(np.nanmean(lst_c)), 2),
        "lst_p05_c": round(float(np.nanpercentile(lst_c, 5)), 2),
        "lst_p95_c": round(float(np.nanpercentile(lst_c, 95)), 2),
        "lst_max_c": round(float(np.nanmax(lst_c)), 2),
    }
    Path("results").mkdir(exist_ok=True)
    Path(f"results/scene_{args.label}.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    if clear_share < 0.9:
        print(f"WARNING: only {clear_share:.0%} of Karlsruhe is cloud-free in this scene; consider another date.")


if __name__ == "__main__":
    main()
