# Selangor Grid Flood Exposure Monitor

A real-data Web GIS portfolio for a junior developer role at a power utility: Python acquisition and spatial cleaning, metric terrain analysis, a Leaflet dashboard, a six-step story map, QGIS, an optional FastAPI backend and a GitHub Actions refresh pipeline.

**Live:** [Open the monitor](https://eqal11.github.io/selangor-grid-flood-exposure-monitor/) · [Source repository](https://github.com/eqal11/selangor-grid-flood-exposure-monitor) · [Refresh workflow](https://github.com/eqal11/selangor-grid-flood-exposure-monitor/actions/workflows/refresh-and-deploy.yml). The first production run fetched real JPS readings, committed updated JSON/history and successfully deployed GitHub Pages on 27 November 2026. The 30-minute schedule is configured; scheduled-run evidence is recorded below once observed.

[Deployment and maintenance steps](docs/deployment.md).

![Dashboard with the actual dataset](docs/dashboard.jpg)

![Six-step story map](docs/story.jpg)

![QGIS overview generated from the delivered GeoPackage](docs/qgis_overview.png)

## Problem and honest scope

Which mapped grid assets warrant closer review when susceptible terrain coincides with elevated nearby river readings? This project combines a static terrain screen with real public JPS station measurements, and keeps their limitations visible.

**Assets are an OpenStreetMap proxy, not official or complete TNB asset data.** Names, operators and voltages are used only when actually tagged. An unmapped asset cannot be assessed. Public JPS readings are attributed observations, not an endorsement. **This is not an official warning system**, a flood-depth model, an outage predictor or an operational utility system.

The study includes Selangor’s nine districts. **Kuala Lumpur and Putrajaya are excluded.** Original asset footprints are preserved; interior points support substation analysis. Cross-border lines are clipped for display and length. Independently generalised boundaries leave six initial substations explicitly **Unassigned** rather than assigning them to a guessed district.

## What is real

- The actual 26 November 2026 Geofabrik extract contains **1,454 substations, 498 power lines, 14 minor lines and 5,474 towers** in the study boundary. These are OSM elements, not circuits or a verified asset inventory.
- JPS Selangor’s public API provides real levels, per-station thresholds and observation times. The acquisition snapshot has 198 station records, with 167 matched map coordinates. Missing locations are never fabricated. Freshness and online status determine how many are eligible at each run.
- Copernicus GLO-30 source tiles, OSM waterways, geoBoundaries districts, WorldPop population, MET weather warnings and the archived 2000–2010 flood CSV are downloaded or supplied as actual cached source data.
- The rolling station history contains only retrieved observations. A newly started station can have one point; the UI says so instead of fabricating a trend.

The initial source feasibility check was completed **before implementation**. It includes real request statuses, counts, schemas, terms, robots checks and fallback decisions: [data_feasibility.md](docs/data_feasibility.md).

## Features

The vanilla dashboard includes OSM/OpenTopoMap/minimal basemap switching, clustered substations coloured by exposure, voltage-styled lines, status-coloured river stations, terrain opacity, a district high-exposure choropleth, optional waterways and towers, attribute popups, name/OSM-ID search, district/voltage/exposure filters, four KPIs, stacked district charts, a top-20 review queue with zoom, CSV download and stored station trends. The story map moves through six evidence-led steps. A separate methods page explains the formulas and source qualifications.

All core data and JavaScript libraries are served statically. The optional backend is not required. Online basemap tiles are used only for the current view; the minimal canvas works without tiles. The browser rechecks freshness every minute and reloads published JSON every 30 minutes. These page behaviours do not activate the server-side GitHub schedule.

## Run locally (Python 3.12)

From this project directory, on Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pipeline.run
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m pipeline.validate
.venv\Scripts\python -m http.server 8765 --bind 127.0.0.1 --directory web
```

Open [the local monitor](http://127.0.0.1:8765/). `launch_dashboard.cmd` serves the existing snapshot without installing GIS dependencies. Do not open `index.html` via `file://`: browser fetches need HTTP.

Linux/macOS equivalents:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pipeline.run
.venv/bin/python -m pytest -q
.venv/bin/python -m http.server 8765 --bind 127.0.0.1 --directory web
```

`python -m pipeline.run` fetches current levels/weather, reanalyses exposure and exports. It uses the supplied static analytical inputs, making the normal refresh small. `python -m pipeline.run --full` also prepares source rasters, cleans assets and regenerates terrain. Source DEM tiles are cached in `data/raw` and ignored by Git. The source raster resolution is about 30 m; the analytical grid is explicitly **100 m**.

To refresh the asset inventory:

```bash
python -m pipeline.fetch_assets --refresh
# If public Overpass mirrors remain unavailable:
python -m pipeline.fetch_assets --extract
python -m pipeline.run --full
```

Overpass is queried serially by district bounding box; overlapping results are deduplicated and clipped. Failed/partial downloads cannot replace the complete inventory. The Geofabrik fallback downloads a roughly 254 MB PBF once and caches it. The source extract checksum and acquisition details are in `data/raw/osm_provenance.json`.

Set `GIS_USER_AGENT` to an identifying project URL/contact string when hosting. Requests are spaced at least three seconds apart, with bounded retries/backoff. Weather is limited well below its published four requests/minute. Keep certificate verification enabled. On managed networks that require an organisation CA, configure `REQUESTS_CA_BUNDLE` locally; no workstation certificate bundle or credentials are included.

## QGIS, formats and backend

Open **`qgis/selangor_grid.qgz`** in QGIS. It uses relative paths to `data/processed/selangor_grid.gpkg`, loads all nine vector layers, uses EPSG:3168 and saves a print layout. Substations use exposure colours, gauges use status colours, lines use actual maximum tagged voltage, and terrain classes are transparent. Footprints and towers start hidden. There is no ArcGIS dependency.

To rebuild the project, run `qgis/build_project.py` using QGIS’s bundled Python, for example:

```powershell
& 'C:\Program Files\QGIS 3.44.15\bin\python-qgis-ltr.bat' qgis\build_project.py
```

Adjust the installation path to your QGIS version. The project build was run with QGIS 3.44.15. The script needs the QGIS environment and is not part of the ordinary pip environment.

Exports: one combined **GeoPackage**, compact WGS84 **GeoJSON**, terrain **GeoTIFF/PNG**, ranked **CSV**, and a complete UTF-8 **Shapefile** bundle with `.shp/.shx/.dbf/.prj/.cpg`. Shapefile field names are deliberately shortened; see the dictionary. The GeoPackage preserves the richer field names and metric analysis CRS. CI publishes the latest GeoPackage/Shapefile as a downloadable run artifact rather than committing a changing binary every 30 minutes.

Optional local API:

```bash
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Swagger is at `http://127.0.0.1:8000/docs`. Endpoints: `/assets?kind=substations&district=Klang&limit=100`, `/stats/district`, `/priority?limit=20`, `/nearby?lat=3.05&lon=101.44&radius_km=5`. The service reads the GeoPackage and has bounded query sizes. GitHub Pages cannot run this Python service, and does not need it.

## Method and automation

Terrain = `100 × (0.45 × E + 0.20 × S + 0.35 × R)`, where `E=clip(1−elevation/100)`, `S=clip(1−slope/15°)`, and `R=clip(1−waterway_distance/2000 m)`, each clipped to [0,1].

Exposure = `0.70 × terrain + 0.30 × river`, using the highest fresh status within a configurable radius (default **5 km**). River values: normal 0, alert 35, warning 70, danger 100. Classes: Low <35, Medium 35–<65, High ≥65. No eligible station means **null / Unverified**, never “normal”. A station must be online, located, have valid ordered thresholds and be no older than 120 minutes; observations more than five minutes in the future are rejected.

The weights and cutoffs are stated assumptions, not statistically trained or calibrated values. Lines have a separate terrain-only 90th-percentile score from samples at ≤250 m spacing; their live flood or outage exposure is not inferred. WorldPop is district context, not people supplied by an asset. Historical basin records are context only.

The workflow runs at minute **07 and 37 of each UTC hour**, commits complete updated JSON and the rolling observation history to `main`, and deploys `web/` through the official Pages artifact actions in the same workflow. It preserves the last good cache on source failures, exports a degraded status, and lets stale readings expire. It retains 30 days of source history in CSV and sends only the last 48 hours of compact observations to the browser to control payload size. GitHub scheduling is best-effort; see deployment notes for delays and inactivity behaviour.

## Sources, licences and access dates

All accessed **27 November 2026** unless the embedded snapshot metadata says otherwise.

| Source | Use | Reuse terms / qualification |
|---|---|---|
| [OSM](https://www.openstreetmap.org/copyright), [Geofabrik](https://download.geofabrik.de/asia/malaysia-singapore-brunei.html), [Overpass](https://overpass-api.de/) | Proxy grid and waterways | © OpenStreetMap contributors, ODbL 1.0; Geofabrik distribution. |
| [JPS Selangor](https://infobanjirjps.selangor.gov.my/) / [public observations](https://infobanjirjps.selangor.gov.my/JPSAPI/api/StationRiverLevels/GetWLStationData/-1) | Real river measurements and thresholds | Public access; **explicit open-data licence not verified** in the checked terms. Observations are not relicensed by this project. |
| [National Public InfoBanjir](https://publicinfobanjir.water.gov.my/aras-air/data-paras-air/?state=SEL&lang=en) | Checked fallback | Public page available, robots endpoint 403; automatic extraction fails closed. No clear open licence verified. |
| [data.gov.my flood API](https://api.data.gov.my/flood-warning/) | Feasibility only | Has coordinates but returned February 2024 readings; not used as live data. Current licence declaration not verified. |
| [geoBoundaries ADM1](https://www.geoboundaries.org/api/current/gbOpen/MYS/ADM1/) / [ADM2](https://www.geoboundaries.org/api/current/gbOpen/MYS/ADM2/) | State and districts | ADM1 OSM/Wambacher, ODbL 1.0. ADM2 geoBoundaries / citypopulation.de, CC BY 3.0. Dataset-specific metadata retained. |
| [Copernicus GLO-30](https://registry.opendata.aws/copernicus-dem/) | Terrain | GLO-30-F free and open licence; actual source EULA copied to `docs/probes/copernicus_eula.pdf`. |
| [WorldPop](https://api.worldpop.org/v3/catalog) | 2025 R2025A 1 km modelled population | CC BY 4.0, WorldPop, University of Southampton; source citation and release metadata in `data/raw/worldpop_metadata.json`. |
| [MET Malaysia via data.gov.my](https://developer.data.gov.my/realtime-api/weather) | Optional national warning text | CC BY 4.0; warnings have valid times, no invented geometries. |
| [JPS archived flood records](https://archive.data.gov.my/data/dataset/2852abee-4440-4c98-ba14-105d5388065f) | 2000–2010 basin context | Archive catalogue declares Creative Commons Attribution. Annual cells and source totals are retained separately. |
| [OSM tiles](https://operations.osmfoundation.org/policies/tiles/) / [OpenTopoMap](https://opentopomap.org/about) | Interactive basemaps | OSM attribution; OpenTopoMap CC-BY-SA, elevation SRTM. No keys, prefetching, tile archives or paid service. Minimal canvas also available. |

The requested JPS feed has public access but no verified open licence. This qualification means the project cannot honestly claim that **every** input has an established open-data licence. It uses no purchased or private data, and no substitute fictional data. Resolve JPS reuse permission before a different use that requires a confirmed open licence.

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

## Project structure

```text
.github/workflows/refresh-and-deploy.yml
data/raw/          cached real source responses; original tags and provenance
data/processed/    metric analytical inputs, GeoPackage, rasters, history, CSV/Shapefile
pipeline/          acquisition, cleaning, terrain, live data, analysis, export, validation
backend/           optional FastAPI application
web/               buildless Leaflet dashboard, story and methods; pinned vendor libraries
qgis/              styled relative-path QGIS project and builder
docs/              feasibility, quality, dictionary, methods, workflow, deployment, QA
tests/             cleaning, thresholds, freshness, scoring and outage tests
```

[Dictionary](docs/data_dictionary.md) · [Methodology](docs/methodology.md) · [Workflow](docs/workflow.md) · [Quality](docs/data_quality.md) · [Verification](docs/verification.md).

## Limitations that matter

OSM is incomplete and 91% of initial substations have missing/invalid voltage. Copernicus is a surface model, and 100 m cells smooth local relief. Waterway mapping is incomplete. A proximity radius does not establish hydrological connection. The index omits rainfall-runoff, drainage, tides, embankments, local defences, asset platform heights and electrical connectivity. River source availability, future-dated observations and stale values affect coverage. Station status is ordinal, not a flood probability. A normal gauge or a low score does not establish safety.

The public site serves actual JPS observations collected by GitHub Actions. The delivered local snapshot will age until it is refreshed or synchronized again. Source failures and stale observations remain visible rather than being replaced with fictional data. See docs/production.md for deployment evidence.

Code is MIT-licensed; input data and derived databases retain the source obligations above. Third-party JavaScript licences are included in `web/vendor/`.

The compact project ZIP includes all source, processed GIS layers and the real web snapshot. Original Copernicus source tiles are cached in the working project but omitted from that ZIP; `pipeline.prepare_sources` downloads them again for a full rebuild. The normal refresh needs only the included static analytical inputs.
