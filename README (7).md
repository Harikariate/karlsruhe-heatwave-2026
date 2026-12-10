# Making the maps in QGIS

Save the project as `qgis/karlsruhe_heat.qgz` with **relative paths** (Project → Properties → General → Save paths: Relative), so it works when someone clones the repo.

Project CRS: **EPSG:25832** (ETRS89 / UTM 32N, the standard for Baden-Württemberg).

## Map 1: LST during the heatwave → `figures/01_lst_heatwave.png`

1. Add `data/processed/lst_heatwave.tif`.
2. Symbology → **Singleband pseudocolor**, color ramp **Spectral (inverted)** or **RdYlBu (inverted)**, interpolation Linear.
3. Set **Min/Max by hand** (e.g. 25 °C to 50 °C) and write them down: use the **same range** for the reference map so both are directly comparable.
4. Add `karlsruhe_districts.gpkg` on top: no fill, thin dark grey outline, labels with the district name (small, with a white buffer).
5. Optional: 50 % transparent OSM basemap underneath for orientation.

## Map 2: Heatwave minus reference → `figures/02_lst_difference.png`

1. Add `data/processed/lst_difference.tif`.
2. Singleband pseudocolor, ramp **Reds** (or RdBu inverted, centred on 0 if some areas cooled).
3. Legend title: "LST increase (°C)".

## Map 3: District anomaly → `figures/03_district_anomaly.png`

1. Add `data/processed/districts_heat.gpkg`.
2. Symbology → **Graduated** on `anomaly_vs_city`, ramp **RdBu (inverted)**, mode Pretty Breaks, and make the classes symmetric around 0.
3. Label with `district` plus the value: `"district" || '\n' || format_number("anomaly_vs_city", 1) || ' °C'`.

## Layout (all maps)

Project → New Print Layout, A4 landscape:

- Map item, plus a **legend** with a clear unit (°C)
- **Scale bar** (km) and **north arrow**
- Title, e.g. *Land-surface temperature, Karlsruhe, 26 June 2026 (Landsat 9)*
- Small source line: *Data: USGS Landsat 9 C2 L2; districts: Stadt Karlsruhe / © OpenStreetMap contributors*
- Export → **Export as Image**, 300 dpi, into `figures/`

Tip: once the first layout is done, duplicate it (Layout Manager → Duplicate) for the other maps, so all figures share the same frame and fonts.
