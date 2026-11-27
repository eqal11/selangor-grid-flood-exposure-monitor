# Verification record

Verified locally on **27 November 2026**, Windows, Python 3.12 and QGIS 3.44.15. The initial checks below were local. GitHub publishing subsequently resumed after account connection; production evidence is recorded in [production.md](production.md).

## Pipeline and actual data

`python -m pipeline.run --full` completed successfully at **17:50 MYT** with real source data and cached licensed static inputs. Source preparation, raw OSM cache selection, cleaning, terrain, live JPS/MET acquisition, exposure and GIS/web export all ran in order. See `logs/pipeline.log` in the working project and the supplied `docs/build_log.txt` excerpt.

| Check | Result |
|---|---|
| Substations / line segments / towers | 1,454 / 512 / 5,474 |
| Original substation polygon footprints | 1,301 retained |
| Clipped valid waterway segments | 4,217 |
| District polygons | 9; 6 substations explicitly Unassigned |
| DEM state-cell coverage | 793,904 / 793,904 valid cells |
| Actual JPS observation records / located stations | 198 / 167 |
| Full-run eligible station count at 17:49 MYT | 131 (later browser times can qualify previously future-dated readings) |
| Full-run substations with live coverage | 1,316; 138 unverified |
| Full-run high-exposure substations | 53 at that analysis time; time-dependent UI can differ |
| Real accumulated history | 350 unique source observations after two acquisitions |
| Web data | About 4.78 MB, below 25 MB; includes bounded 48-hour trend subset |
| Combined GeoPackage | 9 expected layers; valid geometries; EPSG:3168 |
| Shapefile | 1,454 features, complete sidecars and UTF-8 encoding |
| Ranked CSV HTTP check | HTTP 200, 1,454 rows, 347,776 bytes; checksum in `csv_http_check.json` |

`python -m pipeline.validate` passed after the final source changes. It cross-checks actual GeoPackage/GeoJSON/Shapefile counts, nine districts, score bounds/null classification, district totals, history uniqueness, JSON parsing, web budget, nonempty web source files and the QGIS archive. HTML references were checked for existing, nonempty local files.

## Automated logic checks

`python -m pytest -q`: **7 passed**. Tests cover multi-voltage parsing and unknowns; invalid-geometry repair and duplicate removal; exact threshold boundaries and inconsistent thresholds; stale/offline/future exclusion; internal station-ID joins and missing coordinates; terrain score monotonicity/bounds; and retaining a last-good observation/timestamp during a simulated source outage. Synthetic fixtures exist only inside unit tests; no fixture is used in the deliverable data.

All three application JavaScript files passed `node --check`. The workflow YAML parsed successfully, including the 07/37 UTC cron and deployment dependency. A subsequent production workflow installed these dependencies and passed all seven tests on Ubuntu; see production.md.

## Browser checks with the actual exported dataset

The dashboard was opened over local HTTP and checked at **1440 × 1000** and **390 × 844**. Desktop and mobile document widths stayed within their viewport after fixing a grid minimum-width overflow. The final browser inspection reported no application console errors/warnings.

| Feature | Observed check |
|---|---|
| Search | Real named Tanjong Karang substation found and zoomed; nonexistent query returns 0 and an explicit empty state |
| Filters / KPIs / chart / table | Klang + High returned 21 real assets at the checked time; tagged ≥132 kV filter narrowed the result; Reset restored the inventory |
| Asset popup / priority zoom | Real `way/315285266` opened with 132000 V, source operator, sampled terrain and actual nearby alert station |
| Station popup / trend | Teluk Penyamun selected; true gauge value and thresholds displayed; stored observations only |
| Stale/offline handling | Actual KG. JAWA (F2), internal ID 1101, remained unknown with its 2025 source date, no current level and no recent history |
| Empty / one-point history | Explicit messages shown; initial one-point state verified before the second real fetch accumulated more observations |
| Layers | Substations, lines, stations, terrain, districts, waterways and towers toggled through the Leaflet control |
| Basemaps | CARTO key watermark detected and removed; OSM displayed; OpenTopoMap tile verified directly; minimal canvas selected successfully |
| Terrain slider / legend | Opacity changed, value label updated; exposure/river/voltage keys provided, including mobile access |
| Source refresh | Published JSON reloaded and the source/analysis times stayed distinct; client expiry reconciliation implemented |
| CSV download | Browser download-event instrumentation was interrupted by the browser tool. The exact linked CSV was independently verified over HTTP with all 1,454 rows; no false browser-download success is claimed |
| Story | All six sections traversed via their Continue links; map labels changed for inventory, terrain, stations, proximity buffer, district queue and limitations; no story console errors |
| Methods / history / weather | Source/licence table, formulas, seven real Selangor basin summaries and valid-time-filtered national warning text displayed |

Screenshots: [dashboard](dashboard.jpg), [story](story.jpg), [mobile](mobile.jpg), [QGIS](qgis_overview.png). The images show real build-session snapshots and should not be interpreted as current readings after they age.

## QGIS and optional backend

The actual QGIS Python runtime built `qgis/selangor_grid.qgz`, verified nine valid layers, saved relative GeoPackage paths, assigned renderers and saved a print layout. The archive XML was inspected to confirm `../data/processed/selangor_grid.gpkg` sources. The overview PNG was rendered through QGIS and visually inspected. The project was not merely an XML filename placeholder.

The four FastAPI route functions were exercised against the real GeoPackage: assets returned three requested Klang features, district stats returned nine districts plus Unassigned, priority returned 20, and a 5 km nearby query around the actual Bandar Klang station returned 19 assets. Local HTTP service checks are recorded in `backend_http_check.json`.

## Verification limits

- Production deployment subsequently succeeded. Scheduled operation is verified separately in production.md; a YAML file alone is not treated as proof.
- National fallback extraction remains unavailable under the checked robots/schema conditions. Last-good retention is the working outage path.
- The index is heuristic; no flood-extent, depth, outage or statistical validation is claimed. The archived basin CSV is context only.
- JPS public access does not establish an open-data licence. This unresolved reuse qualification is visible in the documentation and UI.
- Live counts change as measurements arrive, age or cease to be future-dated. The CSV/GeoPackage are analysis-time exports; the browser additionally applies current freshness checks.
