"""Air temperature (2 m) from DWD HOSTRADA for Karlsruhe's districts, compared with Landsat LST.

HOSTRADA: hourly 1 km grids for Germany,
https://opendata.dwd.de/climate_environment/CDC/grids_germany/hourly/hostrada/air_temperature_mean/
Download the monthly NetCDF files for the months of both Landsat dates into data/raw/hostrada/.

Usage (from the repo root, after 02_district_stats.py):
    python scripts/05_hostrada_air_temp.py --districts data/boundaries/karlsruhe_districts.geojson \
        --heat-time 2026-06-25T10:00 --ref-time 2024-07-29T10:00 \
        --heatwave-start 2026-06-17 --heatwave-end 2026-06-30

Times are UTC (HOSTRADA is in UTC; Landsat passes Karlsruhe at about 10:15 UTC).

Writes:
    results/hostrada_districts.csv  per district: air temperature at the overpass hour (both dates), daily max,
                                    night minimum, number of tropical nights (min >= 20 C) in the heatwave window
    figures/07_day_heat_vs_night.png daytime LST vs the following night's lowest air temperature
    figures/08_daily_cycle.png      hourly air temperature on the heatwave day, hottest vs coolest districts
"""
import argparse
import glob
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr
from scipy import stats

plt.rcParams.update({"figure.dpi": 150, "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
HOT, COOL, GREY = "#c0392b", "#2e86c1", "#7f8c8d"


def open_hostrada(folder: Path, var: str | None, aoi: gpd.GeoDataFrame, crs: str, margin_m=5000) -> xr.DataArray:
    """Open the monthly files, cut each to the area of interest (+margin) before loading, join on time."""
    files = sorted(glob.glob(str(folder / "*.nc")))
    if not files:
        raise SystemExit(f"No .nc files in {folder}")
    parts = []
    for f in files:
        ds = xr.open_dataset(f)
        if var is None:
            candidates = [v for v in ds.data_vars if "time" in ds[v].dims and ds[v].ndim == 3]
            var = "tas" if "tas" in candidates else candidates[0]
        da = ds[var]
        ydim, xdim = [d for d in da.dims if d != "time"]
        if "lat" in da.coords and "lon" in da.coords:
            b = aoi.to_crs(4326).total_bounds
            pad = margin_m / 111000
            lat, lon = da["lat"].values, da["lon"].values
            lat, lon = np.broadcast_to(lat, (da.sizes[ydim], da.sizes[xdim])), np.broadcast_to(lon, (da.sizes[ydim], da.sizes[xdim]))
            inside = (lon >= b[0] - pad) & (lon <= b[2] + pad) & (lat >= b[1] - pad) & (lat <= b[3] + pad)
        else:
            b = aoi.to_crs(crs).total_bounds
            xx, yy = np.meshgrid(da[xdim].values, da[ydim].values)
            inside = (xx >= b[0] - margin_m) & (xx <= b[2] + margin_m) & (yy >= b[1] - margin_m) & (yy <= b[3] + margin_m)
        rows, cols = np.where(inside)
        if rows.size == 0:
            raise SystemExit(f"{f}: no grid cells near the area of interest; check --grid-crs")
        parts.append(da.isel({ydim: slice(rows.min(), rows.max() + 1), xdim: slice(cols.min(), cols.max() + 1)}).load())
        ds.close()
    da = xr.concat(parts, dim="time").sortby("time")
    sample = float(da.isel(time=0).median())
    if sample > 200:            # Kelvin
        da = da - 273.15
    elif abs(sample) > 60:      # tenths of a degree
        da = da / 10.0
    return da


def cell_points(da: xr.DataArray, crs: str) -> gpd.GeoDataFrame:
    """One point per grid cell, using 2-D lat/lon if the file has them, else x/y in `crs`."""
    ydim, xdim = [d for d in da.dims if d != "time"]
    if "lat" in da.coords and "lon" in da.coords:
        lat, lon = np.broadcast_to(da["lat"].values, (da.sizes[ydim], da.sizes[xdim])), \
                   np.broadcast_to(da["lon"].values, (da.sizes[ydim], da.sizes[xdim]))
        pts = gpd.points_from_xy(lon.ravel(), lat.ravel(), crs=4326)
    else:
        xx, yy = np.meshgrid(da[xdim].values, da[ydim].values)
        pts = gpd.points_from_xy(xx.ravel(), yy.ravel(), crs=crs)
    iy, ix = np.unravel_index(np.arange(da.sizes[ydim] * da.sizes[xdim]), (da.sizes[ydim], da.sizes[xdim]))
    return gpd.GeoDataFrame({"iy": iy, "ix": ix}, geometry=pts), ydim, xdim


def district_series(da, districts, crs) -> dict:
    """Hourly mean air temperature per district (cells whose centre lies inside; nearest cell if none)."""
    pts, ydim, xdim = cell_points(da, crs)
    d = districts.to_crs(3035)
    pts = pts.to_crs(3035)
    bbox = d.total_bounds
    pts = pts.cx[bbox[0] - 2000:bbox[2] + 2000, bbox[1] - 2000:bbox[3] + 2000]
    joined = gpd.sjoin(pts, d[["district", "geometry"]], predicate="within")
    out = {}
    for _, row in d.iterrows():
        cells = joined[joined["district"] == row["district"]]
        if cells.empty:
            nearest = pts.distance(row.geometry.centroid).idxmin()
            cells = pts.loc[[nearest]]
        sel = da.isel({ydim: xr.DataArray(cells["iy"].values, dims="c"),
                       xdim: xr.DataArray(cells["ix"].values, dims="c")})
        out[row["district"]] = (sel.mean("c").to_series(), len(cells))
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--districts", default=Path("data/boundaries/karlsruhe_districts.gpkg"), type=Path)
    p.add_argument("--name-column", default="NAME")
    p.add_argument("--hostrada-dir", default=Path("data/raw/hostrada"), type=Path)
    p.add_argument("--var", default=None, help="NetCDF variable (default: auto, prefers 'tas')")
    p.add_argument("--grid-crs", default="EPSG:3034", help="CRS of x/y if the file has no lat/lon")
    p.add_argument("--heat-time", required=True, help="UTC hour of the heatwave overpass, e.g. 2026-06-25T10:00")
    p.add_argument("--ref-time", required=True, help="UTC hour of the reference overpass")
    p.add_argument("--heatwave-start", required=True, help="first day of the heatwave window (tropical nights)")
    p.add_argument("--heatwave-end", required=True)
    args = p.parse_args()

    districts = gpd.read_file(args.districts).rename(columns={args.name_column: "district"})
    da = open_hostrada(args.hostrada_dir, args.var, districts, args.grid_crs)
    series = district_series(da, districts, args.grid_crs)

    heat_t, ref_t = pd.Timestamp(args.heat_time), pd.Timestamp(args.ref_time)
    day = heat_t.normalize()
    rows = []
    for name, (s, n_cells) in series.items():
        s = s.sort_index()
        hw = s[args.heatwave_start:pd.Timestamp(args.heatwave_end) + pd.Timedelta(hours=23)]
        # night = 18 UTC to 06 UTC (20:00-08:00 local summer time), assigned to the evening's date
        night = hw[(hw.index.hour >= 18) | (hw.index.hour < 6)]
        night_min = night.groupby((night.index - pd.Timedelta(hours=6)).normalize()).min()
        night_min = night_min[args.heatwave_start:args.heatwave_end]  # only nights starting inside the window
        rows.append({
            "district": name,
            "hostrada_cells": n_cells,
            "air_overpass_heatwave": s.asof(heat_t),
            "air_overpass_reference": s.asof(ref_t),
            "air_max_heat_day": s[day:day + pd.Timedelta(hours=23)].max(),
            "air_min_night_after_heat_day": night_min.get(day, np.nan),
            "tropical_nights_heatwave": int((night_min >= 20).sum()),
        })
    air = pd.DataFrame(rows)

    lst = pd.read_csv("results/district_stats.csv")
    m = lst.merge(air, on="district")
    m["lst_minus_air_heatwave"] = m["lst_mean_heatwave"] - m["air_overpass_heatwave"]
    Path("results").mkdir(exist_ok=True)
    m[["district"] + list(air.columns[1:]) + ["lst_mean_heatwave", "lst_minus_air_heatwave"]].round(2) \
        .to_csv("results/hostrada_districts.csv", index=False)

    # Figure 7: daytime surface heat vs the following night's air temperature
    fit = stats.linregress(m["lst_mean_heatwave"], m["air_min_night_after_heat_day"])
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    sc = ax.scatter(m["lst_mean_heatwave"], m["air_min_night_after_heat_day"], c=m["tropical_nights_heatwave"],
                    cmap="OrRd", edgecolor="black", lw=0.4, s=40, zorder=3)
    xs = np.linspace(m["lst_mean_heatwave"].min(), m["lst_mean_heatwave"].max(), 50)
    ax.plot(xs, fit.slope * xs + fit.intercept, color=GREY, lw=1.2)
    extremes = pd.concat([m.nlargest(2, "air_min_night_after_heat_day"), m.nsmallest(2, "air_min_night_after_heat_day")])
    for _, r in extremes.iterrows():
        ax.annotate(r["district"], (r["lst_mean_heatwave"], r["air_min_night_after_heat_day"]),
                    xytext=(5, -3), textcoords="offset points", fontsize=8)
    ax.axhline(20, color=GREY, lw=0.8, ls=":")
    ax.text(ax.get_xlim()[0], 20.1, " tropical-night threshold (20 °C)", fontsize=7, color=GREY, va="bottom")
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(f"Tropical nights, {args.heatwave_start} to {args.heatwave_end}")
    ax.set_xlabel(f"Mean land-surface temperature, Landsat, {heat_t:%d %b %Y} (°C)")
    ax.set_ylabel("Lowest air temperature the following night (°C)")
    ax.set_title(f"Hot surfaces by day, warm nights (r = {fit.rvalue:.2f}, n = {len(m)})")
    fig.tight_layout()
    fig.savefig("figures/07_day_heat_vs_night.png", bbox_inches="tight")
    plt.close(fig)

    # Figure 8: daily cycle, 3 hottest vs 3 coolest districts (by LST)
    hot = lst.nsmallest(3, "rank_hottest")["district"]
    cool = lst.nlargest(3, "rank_hottest")["district"]
    window = slice(day - pd.Timedelta(hours=6), day + pd.Timedelta(hours=30))
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for names, color in ((hot, HOT), (cool, COOL)):
        for n in names:
            s = series[n][0].sort_index()[window]
            ax.plot(s.index + pd.Timedelta(hours=2), s.values, color=color, lw=1.4, label=n)
    ax.set_xlabel("Local time (CEST)")
    ax.set_ylabel("Air temperature 2 m (°C)")
    ax.set_title(f"Hottest vs coolest districts through {day:%d %B %Y}")
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.3))
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig("figures/08_daily_cycle.png", bbox_inches="tight")
    plt.close(fig)

    print(m[["district", "hostrada_cells", "air_overpass_heatwave", "lst_mean_heatwave", "lst_minus_air_heatwave",
             "air_min_night_after_heat_day", "tropical_nights_heatwave"]].round(1).to_string(index=False))


if __name__ == "__main__":
    main()
