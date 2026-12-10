"""Quick preview maps in Python (the final, polished maps are made in QGIS, see qgis/README.md).

Usage (from the repo root, after 02_district_stats.py):
    python scripts/04_preview_maps.py --districts data/boundaries/karlsruhe_districts.geojson --heat-date "25 June 2026" --ref-date "29 July 2024"

Writes to figures/:
    01_lst_heatwave.png      LST on the heatwave day, district outlines
    02_lst_difference.png    heatwave minus reference LST
    03_district_anomaly.png  district mean LST minus city mean, heatwave day
"""
import argparse
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from matplotlib.colors import TwoSlopeNorm
from rasterio.plot import plotting_extent

plt.rcParams.update({"figure.dpi": 150, "font.size": 9})
SOURCE = "Data: USGS Landsat 8/9 C2 L2 (via Microsoft Planetary Computer); districts: Stadt Karlsruhe (CC0)"


def frame(ax, title):
    ax.set_title(title, fontsize=11, loc="left")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    # scale bar: 2 km
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    bx, by = x0 + 0.05 * (x1 - x0), y0 + 0.05 * (y1 - y0)
    ax.plot([bx, bx + 2000], [by, by], color="black", lw=3)
    ax.text(bx + 1000, by + 0.015 * (y1 - y0), "2 km", ha="center", fontsize=8)
    ax.annotate("N", xy=(0.95, 0.93), xycoords="axes fraction", ha="center", fontsize=11, fontweight="bold")
    ax.annotate("", xy=(0.95, 0.92), xytext=(0.95, 0.84), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", color="black"))


def raster_map(path, districts, title, label, cmap, out, vmin, vmax, norm=None):
    with rasterio.open(path) as src:
        a = src.read(1)
        ext = plotting_extent(src)
        d = districts.to_crs(src.crs)
    fig, ax = plt.subplots(figsize=(7, 7.4))
    im = ax.imshow(a, extent=ext, cmap=cmap, vmin=None if norm else vmin, vmax=None if norm else vmax, norm=norm)
    d.boundary.plot(ax=ax, color="black", lw=0.6)
    for _, r in d.iterrows():
        p = r.geometry.representative_point()
        ax.text(p.x, p.y, r["district"], fontsize=5.5, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.6))
    minx, miny, maxx, maxy = d.total_bounds
    ax.set_xlim(minx - 500, maxx + 500)
    ax.set_ylim(miny - 500, maxy + 500)
    frame(ax, title)
    cb = fig.colorbar(im, ax=ax, shrink=0.7, pad=0.02)
    cb.set_label(label)
    fig.text(0.01, 0.01, SOURCE, fontsize=6, color="grey")
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--districts", default=Path("data/boundaries/karlsruhe_districts.gpkg"), type=Path)
    p.add_argument("--name-column", default="NAME")
    p.add_argument("--heat-date", default="")
    p.add_argument("--ref-date", default="")
    args = p.parse_args()
    out = Path("figures")
    out.mkdir(exist_ok=True)
    districts = gpd.read_file(args.districts).rename(columns={args.name_column: "district"})

    raster_map("data/processed/lst_heatwave.tif", districts,
               f"Land-surface temperature, Karlsruhe, {args.heat_date} (heatwave)",
               "Land-surface temperature (°C)", "RdYlBu_r", out / "01_lst_heatwave.png", 30, 55)

    with rasterio.open("data/processed/lst_difference.tif") as src:
        diff = src.read(1)
    hi = float(np.nanpercentile(diff, 99))
    raster_map("data/processed/lst_difference.tif", districts,
               f"Surface warming: {args.heat_date} minus {args.ref_date}",
               "LST increase (°C)", "Reds", out / "02_lst_difference.png", float(np.nanpercentile(diff, 1)), hi)

    heat = gpd.read_file("data/processed/districts_heat.gpkg").to_crs(25832)
    lim = float(np.nanmax(np.abs(heat["anomaly_vs_city"])))
    fig, ax = plt.subplots(figsize=(7, 7.4))
    heat.plot(column="anomaly_vs_city", cmap="RdBu_r", norm=TwoSlopeNorm(0, -lim, lim), ax=ax,
              edgecolor="black", lw=0.6, legend=True,
              legend_kwds={"label": "District mean LST minus city mean (°C)", "shrink": 0.7, "pad": 0.02})
    for _, r in heat.iterrows():
        pnt = r.geometry.representative_point()
        ax.text(pnt.x, pnt.y, f"{r['district']}\n{r['anomaly_vs_city']:+.1f}", fontsize=5.5, ha="center", va="center")
    frame(ax, f"Hotter and cooler districts, {args.heat_date}")
    fig.text(0.01, 0.01, SOURCE, fontsize=6, color="grey")
    fig.tight_layout()
    fig.savefig(out / "03_district_anomaly.png", bbox_inches="tight")
    plt.close(fig)
    print("Maps written to figures/")


if __name__ == "__main__":
    main()
