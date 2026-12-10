"""Per-district heat statistics for Karlsruhe (zonal statistics on the LST and NDVI rasters).

Usage (from the repo root, after running 01_process_landsat.py for both labels):
    python scripts/02_district_stats.py --name-column NAME

Writes:
    results/district_stats.csv        one row per district, ready for tables and charts
    data/processed/districts_heat.gpkg the same values on the district polygons, for QGIS maps
    data/processed/lst_difference.tif heatwave minus reference LST (degrees C)
"""
import argparse
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask
from rasterio.warp import Resampling, reproject



def zonal(raster_path: Path, districts: gpd.GeoDataFrame) -> list[np.ndarray]:
    values = []
    with rasterio.open(raster_path) as src:
        for geom in districts.to_crs(src.crs).geometry:
            data, _ = mask(src, [geom], crop=True, nodata=np.nan, filled=True)
            band = data[0]
            values.append(band[np.isfinite(band)])
    return values


def difference_raster(a: Path, b: Path, out: Path) -> None:
    with rasterio.open(a) as src_a, rasterio.open(b) as src_b:
        target = src_a.read(1)
        other = np.full_like(target, np.nan)
        reproject(src_b.read(1), other, src_transform=src_b.transform, src_crs=src_b.crs,
                  dst_transform=src_a.transform, dst_crs=src_a.crs, resampling=Resampling.nearest,
                  src_nodata=np.nan, dst_nodata=np.nan)
        profile = src_a.profile
    with rasterio.open(out, "w", **profile) as dst:
        dst.write((target - other).astype("float32"), 1)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--districts", default=Path("data/boundaries/karlsruhe_districts.gpkg"), type=Path)
    p.add_argument("--name-column", default="NAME", help="column holding the district name")
    p.add_argument("--processed", default=Path("data/processed"), type=Path)
    p.add_argument("--heat", default="heatwave")
    p.add_argument("--ref", default="reference")
    p.add_argument("--green-ndvi", type=float, default=0.7,
                   help="NDVI above which a pixel counts as dense vegetation (trees). 0.7 because, during the\n"
                        "heatwave, dry grass (NDVI 0.4-0.6) was as hot as built-up surfaces")
    args = p.parse_args()

    districts = gpd.read_file(args.districts)
    if args.name_column not in districts:
        raise SystemExit(f"Column '{args.name_column}' not found. Columns: {list(districts.columns)}")
    districts = districts[[args.name_column, "geometry"]].rename(columns={args.name_column: "district"})

    rows = {d: {} for d in districts["district"]}
    for label in (args.heat, args.ref):
        lst = zonal(args.processed / f"lst_{label}.tif", districts)
        ndvi = zonal(args.processed / f"ndvi_{label}.tif", districts)
        for name, t, v in zip(districts["district"], lst, ndvi):
            rows[name][f"lst_mean_{label}"] = np.mean(t) if t.size else np.nan
            rows[name][f"lst_p90_{label}"] = np.percentile(t, 90) if t.size else np.nan
            rows[name][f"ndvi_mean_{label}"] = np.mean(v) if v.size else np.nan
            rows[name][f"green_share_{label}"] = np.mean(v > args.green_ndvi) if v.size else np.nan
            rows[name][f"clear_pixels_{label}"] = t.size

    stats = pd.DataFrame.from_dict(rows, orient="index").rename_axis("district").reset_index()
    stats["lst_increase"] = stats[f"lst_mean_{args.heat}"] - stats[f"lst_mean_{args.ref}"]
    city_mean = np.nanmean(np.concatenate(zonal(args.processed / f"lst_{args.heat}.tif", districts.dissolve())))
    stats["anomaly_vs_city"] = stats[f"lst_mean_{args.heat}"] - city_mean
    stats["rank_hottest"] = stats[f"lst_mean_{args.heat}"].rank(ascending=False, method="min").astype("Int64")
    stats = stats.sort_values("rank_hottest").round(3)

    Path("results").mkdir(exist_ok=True)
    stats.to_csv("results/district_stats.csv", index=False)
    districts.merge(stats, on="district").to_file(args.processed / "districts_heat.gpkg", driver="GPKG")
    difference_raster(args.processed / f"lst_{args.heat}.tif", args.processed / f"lst_{args.ref}.tif",
                      args.processed / "lst_difference.tif")

    print(f"City mean LST during the heatwave: {city_mean:.1f} C")
    print(stats[["rank_hottest", "district", f"lst_mean_{args.heat}", "anomaly_vs_city",
                 "lst_increase", f"green_share_{args.heat}"]].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
