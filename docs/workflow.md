# Workflow

```mermaid
flowchart TD
    S[Step 0: real requests, terms, robots, counts] --> F[docs/data_feasibility.md]
    F --> O[fetch_assets: serial district Overpass chunks]
    O -->|complete cache| R[data/raw]
    O -->|failed mirrors| G[Geofabrik PBF fallback / original OSM IDs]
    G --> R
    B[geoBoundaries + Copernicus + WorldPop] --> P[prepare_sources]
    P --> R
    R --> C[clean_assets: repair, deduplicate, project, flags]
    C --> Q[docs/data_quality.md + clean.gpkg]
    C --> T[static_flood_index: elevation / slope / river distance]
    T --> ST[100 m rasters + static.gpkg]
    J[JPS Selangor public API] --> L[fetch_levels: timestamps, thresholds, online checks]
    L --> H[30-day real observation history]
    J -->|failure| N[National fallback robots/schema check]
    N -->|currently unavailable| K[Retain last good data + degraded badge]
    K --> A
    L --> A[analyse_exposure: metric 5 km radius + fresh status]
    ST --> A
    A --> D[District statistics + ranked priority CSV]
    A --> E[export: combined GeoPackage / Shapefile / GeoJSON]
    E --> W[web/data: bounded payload + 48-hour trend subset]
    E --> V[pipeline.validate + QGIS project]
    W --> UI[Static Leaflet dashboard / six-step story]
    W --> CI[GitHub Actions: commit complete snapshot to main]
    CI --> PG[Upload Pages artifact + production deployment]
    PG --> UI
    CI --> AR[7-day downloadable GIS artifacts and logs]
    CR[Scheduled at UTC minute 07 and 37] --> L
    UI --> EX[Browser expires old stations every minute]
```

## Build and refresh boundaries

- **Full rebuild:** source preparation → OSM cache → cleaning → terrain → levels → exposure → exports. Run after intentionally refreshing assets/static sources or changing terrain assumptions. DEM and PBF are cached; no repetitive downloads.
- **Routine refresh:** levels → exposure → export. Reads the tracked static inputs; does not download/recompute DEM every 30 minutes.
- **Source outage:** preserve last good observations and source times, record failed attempt, reanalyse freshness, publish degraded status. Do not treat old data as normal.
- **Build failure:** no new commit or deployment. Existing static site remains available and its browser freshness checks eventually mark old measurements unverified.
- **QGIS:** reads the exported GeoPackage through relative paths. Rebuilding `.qgz` styling is separate from routine data updates.

The backend is optional: FastAPI reads the same GeoPackage. The static site reads only `web/data`, so Pages hosting requires no Python server.

## Audit outputs

`logs/pipeline.log` records request statuses and stage counts; `quality.json`, `static_metadata.json`, `source_status.json`, `analysis_metadata.json`, `manifest.json` and `docs/validation.json` record machine-readable results. CI uploads logs even if a job fails. Raw source provenance includes the real PBF checksum and dataset-specific boundary/population metadata.

The local source checks and subsequent successful production refresh are recorded separately in [verification.md](verification.md) and [production.md](production.md). The public site is deployed through the included workflow; actual scheduled-run evidence is distinguished from its cron configuration. See [deployment.md](deployment.md) for setup and maintenance.
