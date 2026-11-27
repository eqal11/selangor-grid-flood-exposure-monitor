# Production deployment evidence

The monitor is published at **https://eqal11.github.io/selangor-grid-flood-exposure-monitor/** from the public [source repository](https://github.com/eqal11/selangor-grid-flood-exposure-monitor).

## First successful production refresh

[Actions run 45982792377](https://github.com/eqal11/selangor-grid-flood-exposure-monitor/actions/runs/45982792377), triggered by the initial push on 27 November 2026, completed both the `refresh` and `deploy` jobs successfully. The Ubuntu runner installed the pinned dependencies, passed all seven tests, fetched the real public JPS API, recomputed exposure, exported GIS/web data, committed the new snapshot and deployed the Pages artifact in the same run.

- Successful JPS fetch: **2026-11-27 10:31:53 UTC / 18:31:53 MYT**.
- Analysis: **10:32:06 UTC / 18:32:06 MYT**; 1,454 substations, 1,320 with eligible nearby observations, 134 unverified and 151 classified High at that instant.
- Located stations: 167; fresh eligible stations: 136. Eligibility excludes offline, stale, future-dated and invalid-threshold observations.
- The workflow pushed data commit `d79a861` and uploaded `qgis-latest-data`, `pipeline-logs` and the Pages artifact.
- Public HTTPS requests returned 200 for the dashboard, story, methods page, source status, analysis metadata and manifest. See [production_http_check.json](production_http_check.json).

These counts describe a particular real acquisition and will change. The browser additionally expires observations against its current clock.

## Scheduled operation

The default-branch workflow has `schedule: 7,37 * * * *` (UTC), with serial concurrency and last-good source retention. A successful push-triggered run establishes the production acquisition/deployment path; the actual scheduled-run result is recorded here separately after it is observed. GitHub schedules are a 30-minute target, not a timing guarantee.

## Maintenance

Use [Actions](https://github.com/eqal11/selangor-grid-flood-exposure-monitor/actions/workflows/refresh-and-deploy.yml) to inspect source attempts and deploy outcomes, trigger an on-demand run, or download the latest QGIS GeoPackage/Shapefile artifact. The binary GIS artifact expires after seven days; the public web data and rolling source-observation history are committed to `main`.

The setup is documented in [deployment.md](deployment.md). No paid service, hosted Python backend, API secret or proprietary GIS software is required. JPS is publicly accessible, but an explicit open-data reuse licence was not verified; this qualification remains visible in the site and README.
