# Activate the live project on free GitHub Pages

GitHub publishing resumed on 27 November 2026 after the owner connected the eqal11 account. The site is now [live on GitHub Pages](https://eqal11.github.io/selangor-grid-flood-exposure-monitor/); the verified outcome is recorded in [production.md](production.md). The steps below document the complete setup and remain useful for reproducing deployment.

## GitHub Pages: complete path

1. Create a **public** GitHub repository named `selangor-grid-flood-exposure-monitor`, with default branch **main**. Do not initialise it with a separate README when pushing this complete project. GitHub Free supports Pages for public repositories; standard hosted Actions runners are free for public repositories. [GitHub documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site).
2. From the **project directory containing this README**, push the supplied source and tracked static analytical inputs. The `.gitignore` excludes original large DEM/PBF files, credentials and changing GIS binary exports. Keep the supplied `clean.gpkg`, `static.gpkg`, `susceptibility.tif`, source JSON/CSV, observation history and `web/data`.

   ```bash
   git init
   git branch -M main
   git add .
   git commit -m "Build real-data Selangor grid flood exposure monitor"
   git remote add origin https://github.com/YOUR-USERNAME/selangor-grid-flood-exposure-monitor.git
   git push -u origin main
   ```

   Replace `YOUR-USERNAME` with your actual account. Authenticate using your normal GitHub credential flow; do not put tokens in files or remote URLs.
3. In repository **Settings → Actions → General**, allow the workflow’s actions. Under Workflow permissions, select **Read and write permissions** if the repository/organisation defaults prevent the refresh job from pushing. The workflow explicitly requests `contents: write` only for its refresh job. Branch protection must permit this bot push; if a repository policy disallows it, use a dedicated data branch and adjust checkout/push together rather than disabling protections indiscriminately.
4. In **Settings → Pages → Build and deployment → Source**, select **GitHub Actions**. Do not select `/docs`: the site entry point is in `web/`, and the workflow uploads that folder as a Pages artifact.
5. In **Actions**, choose **Refresh JPS and publish GIS dashboard → Run workflow → main**. The workflow installs pinned dependencies, runs the tests, fetches real observations, analyses/exposes, exports, commits complete JSON/history to `main`, uploads GIS artifacts, and deploys the Pages artifact.
6. Wait for both `refresh` and `deploy` to finish successfully. In **Settings → Pages**, open **Visit site**. The project URL follows `https://YOUR-USERNAME.github.io/selangor-grid-flood-exposure-monitor/`; record the actual verified URL in README.
7. Confirm the deployed monitor’s fetched and observation timestamps, status badge, a real station popup, a CSV download, story page and mobile layout. Check the next two scheduled runs in Actions and verify that history gains **new source timestamps**, not repeated copies of a measurement. Download `qgis-latest-data` to inspect the new GeoPackage if desired.

The cron expression is `7,37 * * * *` in UTC, a 30-minute target away from the busiest top-of-hour window. Scheduled workflows run only on the default branch and can be delayed or dropped under load; public-repository schedules can be disabled after 60 days without repository activity. Review Actions status periodically and re-enable when required. [Schedule documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

`GITHUB_TOKEN` pushes do not trigger another Pages build by themselves. That is why this workflow uploads/deploys the newly generated artifact **in the same run**, after committing the data. It does not rely on a second push-triggered build. Concurrency prevents overlapping refreshes.

## Optional Netlify hosting

The buildless site also works on Netlify: import the Git repository, use branch `main`, leave the build command empty and set publish directory to **web**. The supplied `netlify.toml` sets this path and a short cache policy for data. A manual folder upload publishes only a static snapshot and does not provide unattended data refresh.

Keep the GitHub `refresh` job to collect/commit data, remove the Pages artifact step and `deploy` job if using only Netlify, and let Netlify’s connected-repository deployment react to updated `main`. Verify that integration with a real run. Netlify’s current free-plan deploy/credit limits must support the selected frequency; use GitHub Pages for the documented fully free public-repository path. No Netlify account or plan was assumed or activated here.

## Failure and maintenance checks

- On a JPS outage, inspect the uploaded logs and `web/data/source_status.json`. Cached levels keep original times; the badge becomes degraded and old readings become unverified. Do not change timestamps to make the UI appear fresh.
- If JPS schema or robots rules change, fix the adapter against an actual saved response and rerun tests. The national fallback currently fails closed because robots returns 403; the data.gov.my 2024 flood feed is not a live backup.
- A new clone can run the normal refresh with tracked static inputs. A full terrain rebuild downloads the original Copernicus source tiles. A new asset extraction requires a free Geofabrik PBF or functioning Overpass chunks.
- Change radius/weights in `config.json`, regenerate the affected analysis/static layers and document the change. Asset/terrain updates are explicit operations, not part of the 30-minute loop.
- Keep source/licence attributions visible. JPS public access is not a verified open-data licence; the qualification remains in the UI and README.

## What proves “live”

A public URL plus an included YAML file is insufficient. The production condition is: successful real-source scheduled runs, committed refreshed JSON, newly accumulated source observation timestamps, and the published site serving those artifacts. Until those activation steps are completed, describe this deliverable as a **verified real-data local project with production automation ready to activate**.
