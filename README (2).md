# Data guide

Large files (Landsat scenes, rasters) are **not** stored in git (see `.gitignore`). Anyone can download them again with these steps.

## 1. Landsat scenes

**Used in this project:** `LC08_L2SP_195026_20260625_02_T1` (heatwave) and `LC09_L2SP_195026_20240729_02_T1` (reference). They were clipped to Karlsruhe (8.26–8.56 °E, 48.93–49.11 °N, UTM 32N) with the Microsoft Planetary Computer data API, `.../api/data/v1/item/crop/{bbox}.tif?collection=landsat-c2-l2&item=<scene id>&assets=<lwir11|red|nir08|qa_pixel>&dst_crs=epsg:32632`, and saved as `<scene id>_ST_B10.TIF`, `_SR_B4.TIF`, `_SR_B5.TIF` and `_QA_PIXEL.TIF`. Alternatively, download the full scenes from USGS EarthExplorer:


1. Create a free account at <https://earthexplorer.usgs.gov>.
2. **Search Criteria**: set the area to Karlsruhe (search "Karlsruhe" or draw a box around the city).
   - Heatwave scene: dates **15 June 2026 – 31 July 2026**.
   - Reference scene: a normal summer, e.g. **15 June – 15 August 2024** (or 2025).
   - Cloud cover: **0–10 %**.
3. **Data Sets**: Landsat → Landsat Collection 2 Level-2 → **Landsat 8–9 OLI/TIRS C2 L2**.
4. **Results**: open the browse image and check that Karlsruhe itself is cloud-free (scene-wide cloud % can hide a cloud over the city). Karlsruhe is covered by WRS-2 path 195 and path 196; both work.
5. Download the **product bundle** or just these files:
   - `*_ST_B10.TIF` (surface temperature)
   - `*_SR_B4.TIF`, `*_SR_B5.TIF` (red, near-infrared)
   - `*_QA_PIXEL.TIF` (cloud mask)
   - `*_MTL.txt` (metadata, keep for reference)
6. Put each scene in its own folder:
   ```
   data/raw/LC09_L2SP_195026_20260626_..._02_T1/
   data/raw/LC08_L2SP_195026_20240702_..._02_T1/
   ```

**Choosing the dates**: pick the heatwave scene as close to the peak as possible (the peak around Karlsruhe was 26–27 June 2026). Pick a reference scene from the same season and, if possible, the same path, so the time of day and viewing geometry match. Note both dates in the README.

`01_process_landsat.py` prints the share of cloud-free pixels over Karlsruhe and warns below 90 %.

## 2. District boundaries

**Option A: Karlsruhe open data portal**
Search for "Stadtteile" on <https://transparenz.karlsruhe.de>, download it as GeoJSON and save it as `data/boundaries/karlsruhe_districts.gpkg` (or keep the .geojson and pass `--districts` / `--aoi`). Note the license shown on the dataset page.

**Option B: OpenStreetMap via QGIS**
Install the **QuickOSM** plugin → key `boundary`, value `administrative` → "In" `Karlsruhe` → run. Keep features with `admin_level = 10` (Stadtteile), then export as GeoPackage. The district name column is `name`.

In both cases, open the attribute table to see which column holds the district name and pass it to `02_district_stats.py --name-column ...`.

## 3. Air temperature: DWD HOSTRADA (for `05_hostrada_air_temp.py`)

1. Open <https://opendata.dwd.de/climate_environment/CDC/grids_germany/hourly/hostrada/air_temperature_mean/>.
2. Download the monthly NetCDF files for the months of both Landsat dates (June 2026 and July 2024). Each file covers all of Germany for every hour, so it is large; the script cuts out Karlsruhe first.
3. Put them in `data/raw/hostrada/` (any file names ending in `.nc`).
4. Read the dataset description PDF in the same folder to confirm the variable name and grid; the script auto-detects both, and `--var` / `--grid-crs` override them.

## 4. Map context (optional, QGIS)

- Basemap: XYZ Tiles → OpenStreetMap, or CartoDB Positron for a calmer background (add the URL in XYZ Tiles).
- Parks, forest and water: QuickOSM with `leisure=park`, `landuse=forest`, `natural=water`.
