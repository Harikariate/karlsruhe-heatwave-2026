"""Three explanatory maps for readers new to the topic (README headline figures).

Usage (from the repo root, after 02 and 05):
    python scripts/06_story_maps.py --districts data/boundaries/karlsruhe_districts.geojson

Writes to figures/:
    map1_surface_heat.png     Where was the ground hottest? (Landsat LST, 25 June 2026, with landmarks)
    map2_district_heat.png    Which districts were hottest? (district averages, ranked)
    map3_warm_nights.png      Which districts got no relief at night? (tropical nights, HOSTRADA)
"""
import argparse
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from matplotlib.colors import BoundaryNorm, ListedColormap
from rasterio.features import geometry_mask
from rasterio.plot import plotting_extent

plt.rcParams.update({"figure.dpi": 170, "font.size": 9, "font.family": "DejaVu Sans"})
INK, MUTED = "#1f2933", "#6b7280"
HEAT = plt.get_cmap("RdYlBu_r")

# small central districts get a callout outside their polygon (target position in EPSG:25832 metres)
CALLOUTS = {
    "Innenstadt-West": (450300, 5435600),
    "Innenstadt-Ost": (463300, 5436700),
    "Oberreut": (448600, 5424300),
    "Beiertheim-Bulach": (449300, 5422500),
    "Weiherfeld-Dammerstock": (456300, 5421300),
    "Palmbach": (465200, 5420800),
}

LABEL_NUDGE = {"Grünwettersbach": (700, 0), "Hohenwettersbach": (500, -450)}  # metres

LANDMARKS = {  # name: (lon, lat, label offset in metres (dx, dy), note)
    "Hardtwald forest": (8.425, 49.045, (2500, 1800), "forest: coolest"),
    "Alter Flugplatz": (8.372, 49.030, (-5200, 2600), "dry grassland: very hot"),
    "Schloss & city centre": (8.404, 49.012, (3800, -600), ""),
    "Oberwald forest": (8.435, 48.982, (3800, -1800), "forest: cool"),
    "Rhine harbour": (8.325, 49.015, (-1200, -4600), "industry & water"),
}


def add_scalebar_north(ax):
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    bx, by = x0 + 0.04 * (x1 - x0), y0 + 0.04 * (y1 - y0)
    for i, c in enumerate(["black", "white", "black", "white"]):
        ax.add_patch(plt.Rectangle((bx + i * 1000, by), 1000, 250, fc=c, ec="black", lw=0.5, zorder=5))
    for k in (0, 2, 4):
        ax.text(bx + k * 1000, by + 450, f"{k}", ha="center", fontsize=7, zorder=5)
    ax.text(bx + 4400, by + 450, "km", fontsize=7, zorder=5)
    ax.annotate("N", xy=(0.955, 0.965), xycoords="axes fraction", ha="center", va="bottom", fontsize=12, fontweight="bold")
    ax.annotate("", xy=(0.955, 0.96), xytext=(0.955, 0.88), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", color="black", lw=1.5))


def setup(fig, ax, bounds, title, subtitle, source):
    minx, miny, maxx, maxy = bounds
    ax.set_xlim(minx - 800, maxx + 800)
    ax.set_ylim(miny - 800, maxy + 800)
    ax.set_axis_off()
    add_scalebar_north(ax)
    fig.text(0.04, 0.975, title, fontsize=15, fontweight="bold", color=INK, va="top")
    fig.text(0.04, 0.93, subtitle, fontsize=9.5, color=MUTED, va="top")
    fig.text(0.04, 0.015, source, fontsize=6.5, color=MUTED)


def map1(districts, lst_path, out, date_label):
    with rasterio.open(lst_path) as src:
        a = src.read(1)
        ext = plotting_extent(src)
        d = districts.to_crs(src.crs)
        outside = geometry_mask(d.geometry, out_shape=a.shape, transform=src.transform)
        crs = src.crs
    a = np.where(outside, np.nan, a)
    fig, ax = plt.subplots(figsize=(8, 7.6))
    fig.subplots_adjust(left=0.03, right=0.86, top=0.85, bottom=0.07)
    d.dissolve().plot(ax=ax, color="#e5e7eb", zorder=0)
    im = ax.imshow(a, extent=ext, cmap=HEAT, vmin=32, vmax=54, zorder=1, interpolation="nearest")
    d.boundary.plot(ax=ax, color="white", lw=0.7, zorder=2)
    d.dissolve().boundary.plot(ax=ax, color=INK, lw=1.0, zorder=2)
    lm = gpd.GeoDataFrame({"name": list(LANDMARKS)},
                          geometry=gpd.points_from_xy([v[0] for v in LANDMARKS.values()],
                                                      [v[1] for v in LANDMARKS.values()], crs=4326)).to_crs(crs)
    for (name, (_, _, (dx, dy), note)), pt in zip(LANDMARKS.items(), lm.geometry):
        label = name if not note else f"{name}\n({note})"
        ax.annotate(label, xy=(pt.x, pt.y), xytext=(pt.x + dx, pt.y + dy), fontsize=8, color=INK, ha="center",
                    bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#9ca3af", lw=0.6, alpha=0.92),
                    arrowprops=dict(arrowstyle="-", color=INK, lw=0.8), zorder=6)
    setup(fig, ax, d.total_bounds,
          "Where was the ground hottest?",
          f"Surface temperature measured from space by Landsat 8 on {date_label}, around midday, during\n"
          "the record heatwave. Each pixel is 30 m. Roofs, roads and dry grass reached 50 °C or more;\n"
          "forests stayed near 35 °C.",
          "Data: USGS Landsat 8 Collection 2 surface temperature (via Microsoft Planetary Computer) · Districts: Stadt Karlsruhe (CC0)")
    cax = fig.add_axes([0.88, 0.25, 0.025, 0.45])
    cb = fig.colorbar(im, cax=cax, extend="both")
    cb.set_label("Surface temperature (°C)", fontsize=9)
    cax.text(0.5, 1.06, "hotter", transform=cax.transAxes, ha="center", fontsize=7.5, color="#b91c1c")
    cax.text(0.5, -0.09, "cooler", transform=cax.transAxes, ha="center", fontsize=7.5, color="#1d4ed8")
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def choropleth(gdf, column, out, title, subtitle, source, cmap, bounds_vals, legend_label, fmt, highlight_top=None,
               highlight_label=None, low_label=None):
    g = gdf.to_crs(25832)
    cm = ListedColormap(cmap(np.linspace(0.08, 0.95, len(bounds_vals) - 1)))
    norm = BoundaryNorm(bounds_vals, cm.N)
    fig, ax = plt.subplots(figsize=(8, 7.6))
    fig.subplots_adjust(left=0.03, right=0.86, top=0.85, bottom=0.07)
    g.plot(column=column, cmap=cm, norm=norm, ax=ax, edgecolor="white", lw=1.2)
    g.dissolve().boundary.plot(ax=ax, color=INK, lw=1.0)
    ranked = g.sort_values(column, ascending=False).reset_index(drop=True)
    top = set(ranked.head(3)["district"]) if highlight_top else set()
    bottom = set(ranked.tail(3)["district"]) if highlight_top else set()
    for _, r in g.iterrows():
        p = r.geometry.representative_point()
        bold = r["district"] in top or r["district"] in bottom
        val = r[column]
        rgb = np.array(cm(norm(val))[:3])
        color = "white" if (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) < 0.5 else INK
        weight = "bold" if bold else "normal"
        if r["district"] in CALLOUTS:
            tx, ty = CALLOUTS[r["district"]]
            ax.annotate(f"{r['district']}\n{fmt(val)}", xy=(p.x, p.y), xytext=(tx, ty), ha="center", va="center",
                        fontsize=6.8, fontweight=weight, color=INK, zorder=6,
                        bbox=dict(boxstyle="round,pad=0.3", fc=cm(norm(val)), ec="#9ca3af", lw=0.6, alpha=1)
                        if color == INK else dict(boxstyle="round,pad=0.3", fc="white", ec=cm(norm(val)), lw=1.8),
                        arrowprops=dict(arrowstyle="-", color=INK, lw=0.7))
            ax.plot(p.x, p.y, "o", ms=2.5, color=INK, zorder=6)
            continue
        size = 7.5 if r.geometry.area > 4e6 else 6.3
        nx, ny = LABEL_NUDGE.get(r["district"], (0, 0))
        ax.text(p.x + nx, p.y + ny, f"{r['district']}\n{fmt(val)}", ha="center", va="center", fontsize=size,
                fontweight=weight, color=color, zorder=4)
    setup(fig, ax, g.total_bounds, title, subtitle, source)
    cax = fig.add_axes([0.88, 0.25, 0.025, 0.45])
    sm = plt.cm.ScalarMappable(cmap=cm, norm=norm)
    cb = fig.colorbar(sm, cax=cax, ticks=bounds_vals)
    cb.set_label(legend_label, fontsize=9)
    if highlight_top:
        fig.text(0.04, 0.045, f"Bold: the 3 {highlight_label} and the 3 {low_label} districts.", fontsize=8, color=INK)
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--districts", default=Path("data/boundaries/karlsruhe_districts.gpkg"), type=Path)
    p.add_argument("--name-column", default="NAME")
    p.add_argument("--heat-date", default="25 June 2026")
    args = p.parse_args()
    out = Path("figures")
    out.mkdir(exist_ok=True)
    districts = gpd.read_file(args.districts).rename(columns={args.name_column: "district"})

    map1(districts, "data/processed/lst_heatwave.tif", out / "map1_surface_heat.png", args.heat_date)

    stats = pd.read_csv("results/district_stats.csv")
    g = districts.merge(stats, on="district")
    city = stats["lst_mean_heatwave"].mean()
    choropleth(g, "lst_mean_heatwave", out / "map2_district_heat.png",
               "Which districts were hottest?",
               f"Average surface temperature of each district on {args.heat_date}. The dense districts west and south\n"
               "of the centre were up to 9 °C hotter than the green districts at the edge of the city.",
               "Data: USGS Landsat 8 Collection 2 surface temperature · Districts: Stadt Karlsruhe (CC0)",
               HEAT, [39, 41, 43, 45, 47, 49], "Average surface temperature (°C)",
               lambda v: f"{v:.1f} °C", highlight_top=True, highlight_label="hottest", low_label="coolest")

    air_path = Path("results/hostrada_districts.csv")
    if air_path.exists():
        air = pd.read_csv(air_path)
        g = districts.merge(air, on="district")
        choropleth(g, "tropical_nights_heatwave", out / "map3_warm_nights.png",
                   "Which districts got no relief at night?",
                   "Number of tropical nights (air never cooled below 20 °C) during the heatwave, 17–30 June 2026.\n"
                   "The districts with the hottest surfaces by day also stayed warm at night: 13 of 14 nights.",
                   "Data: DWD HOSTRADA hourly air temperature, 1 km grid (opendata.dwd.de) · Districts: Stadt Karlsruhe (CC0)",
                   plt.get_cmap("Purples"), [4, 6, 8, 10, 12, 14], "Tropical nights (out of 14)",
                   lambda v: f"{int(v)} nights", highlight_top=False)
    print("Story maps written to figures/")


if __name__ == "__main__":
    main()
