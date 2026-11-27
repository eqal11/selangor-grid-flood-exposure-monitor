# Methodology

## Purpose and boundary

This is a transparent screening exercise for a Web GIS portfolio. It combines terrain conditions with observed nearby river status to prioritise desk review of **OSM proxy substations**. It does not estimate flood depth, annual exceedance probability, outage likelihood or asset criticality.

Select Selangor (`MY-10`) from geoBoundaries ADM1. Select nine ADM2 districts by name, normalising `Ulu Langat`/`Ulu Selangor` to `Hulu Langat`/`Hulu Selangor`. Repair both and intersect districts with the state. Kuala Lumpur and Putrajaya are excluded. State/district generalisations do not perfectly align; preserve Unassigned rather than using a nearest-district guess. Initial data contain six such substations.

Use **EPSG:3168 (Kertau / RSO Malaya, metres)** for distances, lengths, terrain and buffers. Use EPSG:4326 for browser exports. Compute substation representative points after projection; keep original footprints separately. Line segments intersecting the state are clipped at its boundary. OSM IDs continue to identify the original source object, not an invented clipped asset ID.

## Acquisition, cleaning and quality

1. Overpass: query district bounding boxes with `power=substation`, `power=line`, `power=minor_line`, `power=tower` and waterways `river`, `stream`, `canal`. Request actual geometry, including outer rings for relation substations. Cache each chunk and reject incomplete responses. Deduplicate overlaps downstream.
2. All three tested Overpass endpoints failed in feasibility. Parse the verified dated Geofabrik PBF instead, preserving original tags and node/way/relation identities. The fallback is still OSM, not synthetic infrastructure.
3. Repair invalid geometry using GEOS `make_valid`. Reject null/empty geometries. Deduplicate stable OSM IDs, then exact normalised geometry within the same asset type. Nearby but different assets are retained because proximity alone does not prove duplication. The actual initial extract required no invalid-geometry repairs or duplicate removal; unit tests exercise both cases separately.
4. Trim name/operator strings. Retain missing names/operators as null, with explicit flags. Use the OSM ID as a display label for unnamed features. Never assign an assumed TNB operator.
5. Parse semicolon-separated OSM voltages as volts; permit explicitly suffixed `kV`, preserve all numeric voltage values in descending order and expose their maximum in kV. Flag missing, malformed and nonpositive values. Do not infer a voltage from location or asset type.
6. Assign districts using representative-point polygon intersection. A point on multiple polygon boundaries receives the first alphabetically sorted match for deterministic output. Keep Unassigned when there is no match. The separate quality report records counts and missing fields per district.

The initial 1,454 substations include 1,033 missing names, 1,327 missing/invalid voltage values and 704 missing operators. These are quality findings, not values filled by the project. Counts do not measure completeness against TNB’s real network, for which no public ground truth is available.

## Static terrain susceptibility

Source: three real Copernicus GLO-30 public GeoTIFF tiles covering Selangor, 2021 release. GLO-30 is a **digital surface model**, including vegetation and structures. Bilinearly reproject the approximately 30 m source to a **100 m** EPSG:3168 grid. The coarser analytical grid controls computation and payload; it also smooths local relief. Do not describe the resulting index as 30 m analysis.

Derive slope in degrees from projected elevation gradients using 100 m cell spacing. Rasterise the actual OSM waterways with all touched cells. Compute Euclidean distance to the nearest rasterised waterway using a metric distance transform. No channel graph or catchment connectivity is inferred.

For each valid state grid cell:

```text
E = clip(1 − elevation_m / 100, 0, 1)
S = clip(1 − slope_degrees / 15, 0, 1)
R = clip(1 − distance_to_waterway_m / 2000, 0, 1)
static_score = 100 × (0.45 E + 0.20 S + 0.35 R)
```

Elevation below sea level is capped at the maximum elevation component. Values at/above 100 m, 15° or 2,000 m contribute zero through their respective component; they do not imply immunity to flooding. Missing DEM values remain nodata, never zero elevation. The initial run covered all 793,904 state grid cells; coverage is recomputed in `static_metadata.json` on each full build.

Classes: Low <35, Medium 35–<65, High ≥65. Weights, scales and class boundaries are **heuristic portfolio assumptions**, chosen to express a lower/flatter/nearer-water screen. They have not been calibrated or validated against flood extents. They are not a susceptibility probability or return period. The same static surface remains separately inspectable when live data are unavailable.

Sample the raster at each substation representative point. For lines, sample at equally spaced intervals no greater than 250 m, including both ends, and use the 90th percentile of valid samples. This line score summarises terrain along a mapped segment; live line exposure, flood length, circuit topology and outages are not inferred. Web lines are simplified by 20 m; analytical geometry remains intact.

## Public river observations

Use JPS Selangor’s public map API for coordinates and the public water-level data endpoint for numeric readings/thresholds. Join **internal integer `StationRiverLevels.stationId` to observation `id`**. Keep the public station identifier as a string so leading zeros and letter suffixes survive. Do not join on the similarly named fields blindly, and never geocode an uncertain station by guesswork.

The feasibility snapshot has 198 observation records and 167 coordinate records. Unmatched observations are retained in station/history metadata but excluded from spatial scoring. JPS exposes old and offline records in the same response. Source local timestamps (`DD/MM/YYYY HH:MM:SS`) are interpreted as Malaysia time UTC+08 and stored as timezone-aware UTC ISO 8601. The web displays MYT.

Threshold status, using raw numeric values without display rounding:

| Level condition | Observed status | Numerical live component |
|---|---|---:|
| level < alert | normal | 0 |
| alert ≤ level < warning | alert | 35 |
| warning ≤ level < danger | warning | 70 |
| level ≥ danger | danger | 100 |
| null/nonfinite/sentinel level or thresholds not strictly alert < warning < danger | unknown | null |

A station contributes only when online, located, valid and observed between **five minutes in the future and 120 minutes in the past** relative to the analysis time. Larger future offsets are rejected and retained as a quality problem, not corrected. The tolerance accommodates small clock skew and is a documented assumption. Fetching an old measurement does not refresh its source time. `observed_status` preserves threshold comparison; `status` becomes unknown when ineligible.

Store only actual observations, unique by internal station ID and source observation time. Deduplicate repeated polls. Retain a rolling **30-day CSV** based on source time; export only **48 hours** and the six fields needed for browser trends. This bounds web payload growth. Trend timestamps use a linear time axis; thresholds are those stored with each observation. One point stays one point.

## Exposure score and ranking

For each substation, compute projected straight-line distances to all located river stations. Keep stations within `station_radius_km` (default **5 km**). From eligible fresh stations, take the highest ordinal status. Ties select the nearest station for the explanatory name. The full nearby ID list is exported so the browser can expire individual observations without another spatial analysis.

```text
exposure_score = 0.70 × static_score + 0.30 × highest_fresh_live_component
```

Classify with the same <35 / 35–<65 / ≥65 cutoffs. If static terrain is missing, or no eligible fresh station lies inside the radius, score is **null** and class is **Unverified**. Unknown status is never assigned the numerical value for normal. A very high terrain index can remain High even with a normal gauge; this is a consequence of the stated formula, not an event prediction.

Rank valid scores descending, then static score descending and OSM ID for stable tie-breaking. Unverified assets follow scored assets, ordered by static score. The top-20 table respects UI filters; the downloadable CSV contains the full pipeline ranking at its analysis time. Browser freshness reconciliation can make its displayed ranking differ from an older CSV snapshot.

District summaries include mapped substation counts, classes, unverified count, high static count and mean valid exposure. An Unassigned record is included in the tabular summaries. Only the nine real district polygons can be drawn as a choropleth. Browser district charts and the choropleth follow filters.

## Context and presentation

WorldPop R2025A 2025 1 km modelled population is summed using raster pixel centres within district polygons. Boundary pixels, model assumptions and the generalised district source affect estimates. Population is context only, is not included in the exposure score and is not an estimate of customers connected to an asset.

The archived JPS CSV requires skipping multirow headers, carrying forward sparse Negeri labels, selecting the Selangor section and the `No. of Flood Event` rows. Preserve year-cell blanks as null and source TOTAL separately from the 2000–2010 sum. In the initial Selangor records, source totals match the 2001–2010 sums and exclude the 2000 value; the UI displays both, without altering either. No historical data are used for model fitting or validation.

MET warnings are a valid-time-filtered national text panel. They have no source geometry, so the project does not manufacture warning polygons or claim that every displayed national warning applies to Selangor.

## Failure behaviour and reproducibility

Requests identify the project, run serially with ≥3-second spacing, use verified HTTPS, bounded timeouts and backoff, and cache source data. Check JPS robots. The national robots request currently returns 403, so that fallback deliberately fails closed. Its HTML page is not treated as a verified numeric feed. The data.gov.my flood endpoint returned 2024 data and is never used as a live substitute.

Primary download/schema failure, empty response, severe unexpected truncation or no usable fresh readings retains the last good processed cache and its original observation times. Log the attempt/error separately and publish degraded/unavailable status. Analysis rechecks freshness on every run; the browser also rechecks once per minute. A pipeline failure before export/commit leaves the previously published site intact. JSON writes and the final GeoPackage replacement are atomic; only a fully successful export is committed by CI.

The provided workflow refreshes only levels, exposure and exports. Assets/terrain are intentionally static between explicit rebuilds. A default-branch schedule and a successful production deployment must be activated before describing unattended production operation as live. See [deployment.md](deployment.md) and [verification.md](verification.md).
