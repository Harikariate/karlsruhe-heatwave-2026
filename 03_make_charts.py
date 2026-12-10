"""Charts for the README (maps are made in QGIS, see qgis/README.md).

Usage (from the repo root, after 02_district_stats.py):
    python scripts/03_make_charts.py

Writes to figures/:
    04_district_ranking.png       districts ranked by mean LST during the heatwave
    05_green_vs_heat.png          district tree-cover share vs mean LST, with linear fit
    06_lst_distribution.png       LST histograms, heatwave vs reference day
    results/green_vs_heat_fit.txt slope, intercept and R^2 of the fit
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio

plt.rcParams.update({"figure.dpi": 150, "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
HOT, COOL, GREY = "#c0392b", "#2e86c1", "#7f8c8d"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--heat", default="heatwave")
    p.add_argument("--ref", default="reference")
    p.add_argument("--heat-date", default="", help="date shown in titles, e.g. 26 June 2026")
    p.add_argument("--ref-date", default="", help="e.g. 2 July 2024")
    args = p.parse_args()
    out = Path("figures")
    out.mkdir(exist_ok=True)
    stats = pd.read_csv("results/district_stats.csv")
    heat_label = f"Heatwave {args.heat_date}".strip()
    ref_label = f"Reference {args.ref_date}".strip()

    # 1. District ranking
    s = stats.sort_values(f"lst_mean_{args.heat}")
    fig, ax = plt.subplots(figsize=(7, max(4, 0.28 * len(s))))
    ax.barh(s["district"], s[f"lst_mean_{args.ref}"], color=COOL, alpha=0.5, label=ref_label)
    ax.barh(s["district"], s[f"lst_mean_{args.heat}"] - s[f"lst_mean_{args.ref}"],
            left=s[f"lst_mean_{args.ref}"], color=HOT, label=f"Extra heat on the {heat_label[0].lower()+heat_label[1:]}")
    ax.set_xlim(np.floor(s[f"lst_mean_{args.ref}"].min() - 2), np.ceil(s[f"lst_mean_{args.heat}"].max() + 1))
    ax.set_xlabel("Mean land-surface temperature (°C)")
    ax.set_title("Karlsruhe districts ranked by surface heat")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    fig.tight_layout()
    fig.savefig(out / "04_district_ranking.png", bbox_inches="tight")
    plt.close(fig)

    # 2. Green share vs heat
    x = stats[f"green_share_{args.heat}"] * 100
    y = stats[f"lst_mean_{args.heat}"]
    ok = x.notna() & y.notna()
    slope, intercept = np.polyfit(x[ok], y[ok], 1)
    r2 = np.corrcoef(x[ok], y[ok])[0, 1] ** 2
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    ax.scatter(x, y, color=HOT, s=30, zorder=3)
    xs = np.linspace(x.min(), x.max(), 50)
    ax.plot(xs, slope * xs + intercept, color=GREY, lw=1.5)
    for _, row in stats.loc[ok].nlargest(3, f"lst_mean_{args.heat}").iterrows():
        ax.annotate(row["district"], (row[f"green_share_{args.heat}"] * 100, row[f"lst_mean_{args.heat}"]),
                    xytext=(4, 4), textcoords="offset points", fontsize=8)
    ax.set_xlabel("Dense vegetation / tree cover (% of pixels with NDVI > 0.7)")
    ax.set_ylabel("Mean land-surface temperature (°C)")
    ax.set_title(f"Tree cover vs surface heat: {slope * 10:+.1f} °C per 10 % tree cover (R² = {r2:.2f})")
    fig.tight_layout()
    fig.savefig(out / "05_green_vs_heat.png", bbox_inches="tight")
    plt.close(fig)
    Path("results/green_vs_heat_fit.txt").write_text(
        f"slope_c_per_percent_green={slope:.4f}\nintercept_c={intercept:.2f}\nr2={r2:.3f}\nn_districts={int(ok.sum())}\n")

    # 3. Distributions
    fig, ax = plt.subplots(figsize=(6.5, 4))
    for label, name, color in ((args.ref, ref_label, COOL), (args.heat, heat_label, HOT)):
        with rasterio.open(f"data/processed/lst_{label}.tif") as src:
            v = src.read(1)
        v = v[np.isfinite(v)]
        ax.hist(v, bins=80, density=True, alpha=0.55, color=color, label=f"{name} (median {np.median(v):.1f} °C)")
    ax.set_xlabel("Land-surface temperature (°C)")
    ax.set_ylabel("Density")
    ax.set_title("How much hotter the whole city surface was")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=1)
    fig.tight_layout()
    fig.savefig(out / "06_lst_distribution.png", bbox_inches="tight")
    plt.close(fig)
    print("Charts written to figures/")


if __name__ == "__main__":
    main()
