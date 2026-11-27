# Data dictionary

Analysis CRS: EPSG:3168, metres. Browser GeoJSON and Shapefile: EPSG:4326, longitude/latitude degrees. Timestamp strings are ISO 8601 UTC with offsets unless a column explicitly names raw JPS local time. Numeric null means unknown; zero is a real value, not a missing-data replacement.

## GeoPackage layers

| Layer | Geometry | Contents |
|---|---|---|
| substations | Point | OSM substation representative points with terrain and live exposure |
| footprints | MultiPolygon | Original OSM polygon substation footprints; no guessed circles |
| lines | MultiLineString | OSM line/minor_line segments clipped to Selangor, with terrain summary |
| towers | Point | OSM tower locations |
| stations | Point | JPS stations with matched actual coordinates; includes stale/offline locations |
| districts | MultiPolygon | Nine clipped district polygons and counts/population context |
| state | MultiPolygon | Selangor ADM1, excluding federal territories |
| rivers | MultiLineString | Clipped OSM rivers, streams and canals |
| susceptibility | MultiPolygon | Dissolved terrain classes from the 100 m raster; display simplified by 60 m |

## Asset fields

| Field | Type / unit | Meaning |
|---|---|---|
| osm_id | string | Original `node/ID`, `way/ID` or `relation/ID`; stable source identity |
| name | nullable string | Trimmed original OSM name; UI falls back to OSM ID |
| operator | nullable string | Original OSM operator, never assumed to be TNB |
| type | string | substation, line, minor_line or tower |
| voltage_raw | nullable string | Original tag preserved in analytical output |
| voltage | nullable string, volts | Normalised semicolon-separated values; malformed source text remains flagged |
| voltage_kv | nullable float, kV | Maximum successfully parsed tagged voltage |
| voltage_flag | boolean | Missing, invalid or nonpositive voltage tag |
| missing_name / missing_operator | boolean | Missing-field indicators |
| district | string | Named district or Unassigned; Ulu/Hulu aliases standardised |
| length_km | float, km (lines) | Length after clipping to the state |
| elevation | nullable float, m | Copernicus elevation sampled from the 100 m analytical grid |
| slope | nullable float, degrees | Slope derived on the projected 100 m grid |
| river_distance | nullable float, m | Distance to nearest rasterised mapped waterway cell; 100 m approximation |
| static_score | nullable float, 0–100 | Heuristic terrain score; line value is 90th percentile of samples |
| static_class | string | Low, Medium, High or Unknown |
| nearby_station_count | integer | All located stations within the configured projected radius |
| nearby_station_ids | semicolon string | All nearby internal IDs, including ineligible stations |
| fresh_station_count | integer | Eligible stations at analysis time |
| station_ids | semicolon string | Eligible nearby internal IDs at analysis time |
| live_status | string | Worst eligible status; unknown when none |
| worst_station | nullable string | Explanatory station name; nearest among equal worst statuses |
| station_distance_km | nullable float, km | Distance to that explanatory station |
| exposure_score | nullable float, 0–100 | Weighted terrain/live score; null is unverified |
| exposure_class | string | Low, Medium, High, Unverified |
| coverage | string | Human-readable evidence availability |
| score_as_of | ISO datetime | Analysis time; distinct from a station observation time |
| radius_km | float, km | Radius actually used by the analysis |
| rank | integer | Full pipeline review order; not a criticality or failure ranking |

## Station fields

| Field | Type / unit | Meaning |
|---|---|---|
| internal_id | integer | JPS internal ID, join observation `id` to map `stationId` |
| station_id | string | Public JPS identifier; leading zeros/suffixes retained |
| name / district / basin | strings | Actual source labels; basin nullable |
| latitude / longitude | nullable float | Actual source coordinates; unmatched records stay unlocated |
| located | boolean | Has plausible source coordinates; required for spatial use |
| level_m | nullable float, m | Gauge reading; station-local datum, not comparable absolute elevations |
| alert_m / warning_m / danger_m | nullable floats, m | Source thresholds; must be strictly ordered |
| observed_at | nullable ISO datetime | Source observation time converted from MYT to UTC |
| fetched_at | ISO datetime | Retrieval time; never used to refresh old observations |
| age_minutes | nullable float | Age relative to the latest analysis |
| observed_status | string | Threshold comparison before freshness/online checks |
| status | string | Eligible status or unknown; web recomputes expiry |
| fresh / online | booleans | Freshness qualification and source online state |
| quality | string | fresh, offline, invalid_thresholds_or_level, or stale_or_missing_time |
| source | string | JPS Selangor |

`data/processed/stations.json` retains unlocated records, while the spatial station layers omit them. `levels_history.csv` stores actual dated observations and source thresholds, unique by `(internal_id, observed_at)`, for 30 days. `web/data/history.json` contains the last 48 hours with only internal ID, time, level and three thresholds.

## Summaries, status and rasters

`district_stats.json`: district, substations, high, medium, low, unverified, static_high, mean_exposure, population_2025. Tabular output includes Unassigned; GeoPackage districts have nine geometries. Population is modelled WorldPop people, not customers served.

`source_status.json`: state (`ok`, `degraded`, `unavailable`), last_attempt, last_success, latest_observation, fresh_stations, total_records, unlocated, source, error, optional fallback_error and seed_run. `latest_observation` can reflect a rejected future source time; eligible latest time is calculated separately in the dashboard.

`analysis_metadata.json`: generated_at, radius_km, inventory/eligible/high/unverified counts and station counts. `manifest.json`: export time, file sizes and embedded source/analysis summary. Manifest export time is not a river observation timestamp.

GeoTIFFs: elevation (metres), slope (degrees), river_distance (metres), susceptibility (0–100); all EPSG:3168 at 100 m with **nodata −9999**. PNG overlay is reprojected to EPSG:4326; transparent pixels are outside valid data. The bounds are in `overlay.json` as Leaflet `[[south,west],[north,east]]`.

Historical context preserves basin, annual_events (2000–2010, nullable), reported_total and summed_annual independently. Weather retains the original MET warning schema and fetch/error metadata.

## Shapefile mapping

| Shapefile field | GeoPackage field |
|---|---|
| osm_id | osm_id |
| name | name |
| district | district |
| volt_kv | voltage_kv |
| exp_score | exposure_score |
| exp_class | exposure_class |

The Shapefile demonstrates format handling and deliberately carries a compact field subset to respect the 10-character name limit. Use GeoPackage for complete attributes, robust nulls and multiple layers.
