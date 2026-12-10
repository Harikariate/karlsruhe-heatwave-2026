# Karlsruhe's Hottest Summer: Mapping Urban Surface Heat During the June 2026 Heatwave

Satellite-based analysis of land-surface temperature (LST) across Karlsruhe's districts during the record heatwave of June 2026, compared with a typical summer day. Maps are made in QGIS; processing and statistics are scripted in Python.

> **Status:** analysis complete (first version). Maps made in Python; QGIS versions to follow.

## The study in three maps

**1. Where was the ground hottest?** Satellite surface temperature on 25 June 2026: roofs, roads and dry grass above 50 °C, forests near 35 °C.

![Where was the ground hottest?](figures/map1_surface_heat.png)

**2. Which districts were hottest?** The dense districts west and south of the centre were up to 9 °C hotter than the green districts at the city's edge.

![Which districts were hottest?](figures/map2_district_heat.png)

**3. Which districts got no relief at night?** The same hot districts had 13 tropical nights out of 14 during the heatwave; the hill districts in the south-east had 5–7.

![Which districts got no relief at night?](figures/map3_warm_nights.png)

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
| DWD HOSTRADA hourly air temperature, 2 m, 1 km grid | DWD Climate Data Center (opendata.dwd.de) | Air temperature vs surface temperature |
| Background map, green spaces, water | OpenStreetMap | Map context |

Two cloud-free scenes from the same orbit (WRS-2 path 195/row 26, overpass about 10:15 UTC) are compared:

| Role | Scene | Date | Cloud cover |
|---|---|---|---|
| Heatwave | Landsat 8, `LC08_L2SP_195026_20260625_02_T1` | 25 June 2026 | 0.2 % |
| Reference (normal summer) | Landsat 9, `LC09_L2SP_195026_20240729_02_T1` | 29 July 2024 | 0.1 % |

Both were clipped to Karlsruhe via Microsoft Planetary Computer (a copy of USGS Collection 2). District boundaries: *Stadtteile Stadt Karlsruhe* (27 districts, Transparenzportal, CC0). See [`data/README.md`](data/README.md) for download steps.

## Method

1. **LST and NDVI**: convert Landsat Level-2 surface temperature (ST_B10) to °C using the USGS scale factors, compute NDVI from red and near-infrared reflectance, and mask clouds and shadows using QA_PIXEL (`scripts/01_process_landsat.py`).
2. **District statistics**: mean and 90th-percentile LST, dense-vegetation share (NDVI > 0.7, a proxy for tree cover) and the heatwave-minus-reference increase for each district (`scripts/02_district_stats.py`). The NDVI > 0.7 threshold was chosen from the data: during the heatwave, grass and lawns (NDVI 0.4–0.6) were as hot as built-up surfaces, so a lower threshold would count dry grass as cooling greenery.
3. **Charts**: district ranking, green cover vs heat, temperature distributions (`scripts/03_make_charts.py`).
4. **Maps**: the three headline maps (`scripts/06_story_maps.py`), technical preview maps (`scripts/04_preview_maps.py`); QGIS versions planned (`qgis/README.md`).
5. **Air temperature**: DWD HOSTRADA hourly 2 m air temperature (1 km grid) per district, compared with LST at the overpass hour, plus the daily cycle and tropical nights (`scripts/05_hostrada_air_temp.py`).
6. **Checks**: geolocation verified at known sites (forests cool and green, Marktplatz hot); district means re-computed independently by polygon rasterisation (identical).

```
Landsat C2 L2 ──► 01_process_landsat.py ──► lst_*.tif, ndvi_*.tif ──┐
District polygons ───────────────────────────────────────────────────┼─► 02_district_stats.py ──► district_stats.csv, districts_heat.gpkg
                                                                     └─► QGIS maps        03_make_charts.py ──► charts
```

## All results

| Figure | What it shows |
|---|---|
| ![](figures/01_lst_heatwave.png) | **LST during the heatwave**, 25 June 2026 |
| ![](figures/02_lst_difference.png) | **Heatwave minus reference day**: where the surface warmed most |
| ![](figures/03_district_anomaly.png) | **District anomaly**: how much each district exceeds the city mean |
| ![](figures/04_district_ranking.png) | **District ranking** by mean LST |
| ![](figures/05_green_vs_heat.png) | **Tree cover vs heat** at district level |
| ![](figures/06_lst_distribution.png) | **Temperature distribution**, both dates |
| ![](figures/07_day_heat_vs_night.png) | **Hot surfaces by day, warm nights**: daytime LST vs the following night's lowest air temperature (HOSTRADA) |
| ![](figures/08_daily_cycle.png) | **Daily cycle** of air temperature, hottest vs coolest districts |

**Key findings**

- **The whole city surface was about 12 °C hotter.** Mean LST was **42.7 °C** on 25 June 2026 vs **30.6 °C** on the reference day (+12.1 °C); every district warmed by 10.5–14.1 °C.
- **The dense western and southern districts were the hottest.** **Nordweststadt** (48.8 °C, +6.1 °C above the city mean), **Südstadt** (48.5 °C, +5.8 °C) and **Weststadt** (48.0 °C, +5.4 °C) ranked highest; **Daxlanden** (39.6 °C), **Waldstadt** and **Grünwettersbach** (39.9 °C each) were the coolest: a 9 °C spread between districts.
- **Trees cool, dry grass does not.** Each additional 10 % of dense vegetation (NDVI > 0.7) went with **1.1 °C** lower district mean LST (R² = 0.62, p < 0.001, n = 27). Pixels with dense vegetation averaged **38.8 °C** vs **46.3 °C** for built-up surfaces, while grass and lawns (NDVI 0.4–0.6) were nearly as hot as buildings. The Alter Flugplatz grassland in Nordweststadt reached 47–50 °C.

- **Hot surfaces by day meant warm nights.** Districts with higher daytime LST stayed warmer the following night (r = 0.75, n = 27): the night after 25 June bottomed out at **25.5 °C** in Südweststadt and **25.3 °C** in Weststadt, but **20.0 °C** in Palmbach. The dense inner districts had **13 tropical nights** (minimum ≥ 20 °C) out of 14 between 17 and 30 June; the hill districts in the south-east (Palmbach, Hohenwettersbach, Stupferich, Grünwettersbach) had **5–7**.
- **Surfaces were far hotter than the air.** At the Landsat overpass (12:15 local time) the air was about **35 °C** almost everywhere on the plain, while district surface temperatures ranged from 40 to 49 °C: surfaces were **5–14 °C (mean 9 °C) hotter** than the air above them. At 1 km resolution, the air temperature hardly separates districts during the day; the differences show up at night.
- **Check against an independent measurement:** HOSTRADA gives 40.7 °C for central Karlsruhe on 27 June 2026 at 18:00 local time; the city's own weather station recorded 40.82 °C at 18:01.

Full tables: [`results/district_stats.csv`](results/district_stats.csv), [`results/hostrada_districts.csv`](results/hostrada_districts.csv).

## Limitations

- LST is the temperature of **surfaces** (roofs, roads, trees) at about 10:30 local time (Landsat overpass), not the air temperature people feel. It is a proxy for heat stress, not a measurement of it.
- Landsat's thermal band has a native resolution of 100 m (delivered at 30 m), so small parks and streets are smoothed.
- Two single dates are compared; weather on the day (wind, humidity, preceding dry days) and the season (late June vs late July sun angle) both contribute to the +12 °C difference, not the heatwave alone.
- Scenes were clipped and resampled to a 30 m UTM grid by the Planetary Computer data API, which can shift edges by up to one pixel.
- The green-cover relationship is a correlation between districts, not proof of cause.
- HOSTRADA is interpolated from weather stations on a 1 km grid; small districts (Weststadt, Innenstadt-West/Ost, Palmbach, Wolfartsweier) contain only one grid cell, so their air temperatures are less certain.

## Reproduce

```bash
git clone https://github.com/Harikariate/karlsruhe-heatwave-2026.git
cd karlsruhe-heatwave-2026
pip install -r requirements.txt          # or: conda env create -f environment.yml

# put the data in place as described in data/README.md, then:
python scripts/01_process_landsat.py --scene-dir data/raw/LC08_L2SP_195026_20260625_02_T1 --label heatwave --aoi data/boundaries/karlsruhe_districts.geojson
python scripts/01_process_landsat.py --scene-dir data/raw/LC09_L2SP_195026_20240729_02_T1 --label reference --aoi data/boundaries/karlsruhe_districts.geojson
python scripts/02_district_stats.py --districts data/boundaries/karlsruhe_districts.geojson --name-column NAME
python scripts/03_make_charts.py --heat-date "25 June 2026" --ref-date "29 July 2024"
python scripts/04_preview_maps.py --districts data/boundaries/karlsruhe_districts.geojson --heat-date "25 June 2026" --ref-date "29 July 2024"
python scripts/05_hostrada_air_temp.py --districts data/boundaries/karlsruhe_districts.geojson --heat-time 2026-06-25T10:00 --ref-time 2024-07-29T10:00 --heatwave-start 2026-06-17 --heatwave-end 2026-06-30
python scripts/06_story_maps.py --districts data/boundaries/karlsruhe_districts.geojson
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
└── scripts/            processing pipeline (01 → 06)
```

## Tools

Python (rasterio, GeoPandas, xarray, NumPy, pandas, SciPy, Matplotlib) · QGIS 3 · Landsat 8/9 · Git/GitHub

## Author

**Harikrishnan Kariate Suryan** · M.Sc. Remote Sensing and Geoinformatics, Karlsruhe Institute of Technology (KIT)
[LinkedIn](https://www.linkedin.com/in/harikrishnan-kariate-suryan/) · [GitHub](https://github.com/Harikariate)

Related work: *Urban Heat Island Analysis – Berlin* (Lab Rotation, KIT IPF) using crowd-sourced Netatmo air temperatures and Local Climate Zones.

## License and data credits

Code: MIT License. Landsat data courtesy of the U.S. Geological Survey. District boundaries: Stadt Karlsruhe (check the dataset's license) or © OpenStreetMap contributors (ODbL).
