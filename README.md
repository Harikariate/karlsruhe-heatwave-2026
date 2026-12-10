# Karlsruhe's Hottest Summer: Mapping Urban Surface Heat During the June 2026 Heatwave

Satellite-based analysis of land-surface temperature (LST) across Karlsruhe's districts during the record heatwave of June 2026, compared with a typical summer day. Maps are made in QGIS; processing and statistics are scripted in Python.

> **Status:** work in progress. The results sections are filled in as each step is completed.

![Heatwave LST map](figures/01_lst_heatwave.png)

## Why this project

In June 2026, the Upper Rhine Valley set new temperature records: the DWD measured 41.4 °C in Waghäusel-Kirrlach, just north of Karlsruhe, a new record for Baden-Württemberg. Summer 2026 was provisionally the state's warmest since 1881. Karlsruhe adopted a heat action plan in 2025, which makes it useful to know **where** in the city heat stress is highest.

**Research questions**

1. How much hotter was Karlsruhe's surface during the heatwave than on a typical summer day?
2. Which districts are the hottest, and by how much do they exceed the city average?
3. How strongly does green cover reduce surface temperature at district level?

## Data

| Dataset | Source | Use |
|---|---|---|
| Landsat 8/9 Collection 2 Level-2 (bands ST_B10, SR_B4, SR_B5, QA_PIXEL) | USGS EarthExplorer | LST, NDVI, cloud mask |
| Karlsruhe district boundaries (Stadtteile) | Transparenzportal Stadt Karlsruhe / OpenStreetMap | District statistics |
| Background map, green spaces, water | OpenStreetMap | Map context |

Two cloud-free scenes are used: one **during the heatwave** (late June 2026) and one **reference day** from a normal summer (2024 or 2025, similar time of year). See [`data/README.md`](data/README.md) for how to find and download them.

## Method

1. **LST and NDVI**: convert Landsat Level-2 surface temperature (ST_B10) to °C using the USGS scale factors, compute NDVI from red and near-infrared reflectance, and mask clouds and shadows using QA_PIXEL (`scripts/01_process_landsat.py`).
2. **District statistics**: mean and 90th-percentile LST, green-cover share (NDVI > 0.4) and the heatwave-minus-reference increase for each district (`scripts/02_district_stats.py`).
3. **Charts**: district ranking, green cover vs heat, temperature distributions (`scripts/03_make_charts.py`).
4. **Maps**: produced in QGIS with a shared color scale for both dates (`qgis/README.md`).

```
Landsat C2 L2 ──► 01_process_landsat.py ──► lst_*.tif, ndvi_*.tif ──┐
District polygons ───────────────────────────────────────────────────┼─► 02_district_stats.py ──► district_stats.csv, districts_heat.gpkg
                                                                     └─► QGIS maps        03_make_charts.py ──► charts
```

## Results

| Figure | What it shows |
|---|---|
| ![](figures/01_lst_heatwave.png) | **LST during the heatwave**, *(date)* |
| ![](figures/02_lst_difference.png) | **Heatwave minus reference day**: where the surface warmed most |
| ![](figures/03_district_anomaly.png) | **District anomaly**: how much each district exceeds the city mean |
| ![](figures/04_district_ranking.png) | **District ranking** by mean LST |
| ![](figures/05_green_vs_heat.png) | **Green cover vs heat** at district level |
| ![](figures/06_lst_distribution.png) | **Temperature distribution**, both dates |

**Key findings** *(fill in from `results/`)*

- City-wide mean LST was **__ °C** during the heatwave vs **__ °C** on the reference day (+__ °C).
- The hottest district was **__** (mean __ °C, __ °C above the city average); the coolest was **__**.
- Each additional 10 % of green cover was associated with **__ °C** lower mean LST (R² = __).

## Limitations

- LST is the temperature of **surfaces** (roofs, roads, trees) at about 10:30 local time (Landsat overpass), not the air temperature people feel. It is a proxy for heat stress, not a measurement of it.
- Landsat's thermal band has a native resolution of 100 m (delivered at 30 m), so small parks and streets are smoothed.
- Two single dates are compared; weather on the day (wind, humidity, preceding days) affects the difference.
- The green-cover relationship is a correlation between districts, not proof of cause.

## Reproduce

```bash
git clone https://github.com/Harikariate/karlsruhe-heatwave-2026.git
cd karlsruhe-heatwave-2026
pip install -r requirements.txt          # or: conda env create -f environment.yml

# put the data in place as described in data/README.md, then:
python scripts/01_process_landsat.py --scene-dir data/raw/<heatwave_scene> --label heatwave
python scripts/01_process_landsat.py --scene-dir data/raw/<reference_scene> --label reference
python scripts/02_district_stats.py --name-column <district name column>
python scripts/03_make_charts.py --heat-date "26 June 2026" --ref-date "2 July 2024"
```

Then open `qgis/karlsruhe_heat.qgz` to export the maps.

## Repository structure

```
├── data/
│   ├── raw/            Landsat scenes (not in git, see data/README.md)
│   ├── boundaries/     district polygons
│   └── processed/      LST, NDVI and difference rasters, districts_heat.gpkg
├── figures/            maps (QGIS) and charts (Python)
├── qgis/               QGIS project and map-making guide
├── results/            district_stats.csv, scene summaries, fit statistics
└── scripts/            processing pipeline (01 → 03)
```

## Tools

Python (rasterio, GeoPandas, NumPy, pandas, Matplotlib) · QGIS 3 · Landsat 8/9 · Git/GitHub

## Author

**Harikrishnan Kariate Suryan** · M.Sc. Remote Sensing and Geoinformatics, Karlsruhe Institute of Technology (KIT)
[LinkedIn](https://www.linkedin.com/in/harikrishnan-kariate-suryan/) · [GitHub](https://github.com/Harikariate)

Related work: *Urban Heat Island Analysis – Berlin* (Lab Rotation, KIT IPF) using crowd-sourced Netatmo air temperatures and Local Climate Zones.

## License and data credits

Code: MIT License. Landsat data courtesy of the U.S. Geological Survey. District boundaries: Stadt Karlsruhe (check the dataset's license) or © OpenStreetMap contributors (ODbL).
