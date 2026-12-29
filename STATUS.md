# EnviroTrace checkpoint

**v5 · User testing · No public deployment**

Read AGENTS.md before continuing. The v5 build at ecdc1c0 adds radius CSV export. The latest change adds ongoing checkpoint instructions. Run the build and tests from README.md. Test the generated HTML through a local HTTP server.

Chromium passed the local server test including 1,318 default radius rows, ZIP 63125, benzene, a single 2023 source row, theme switching and mobile health panel interaction. Direct file navigation was blocked by the test browser policy. Real phone usability and user feedback remain open.

Next, collect feedback on finding a neighborhood, moving the pin, understanding search distance versus exposure, and distinguishing county counts from tract estimates. Check load time and small screen readability before release. Datasets are snapshots. No public launch has been approved.

## Next development checkpoint

Source commit `17435bb8bd85dd244ed0cc835af91830ad0c0b25` updates v5.template with search guidance, coordinate range validation, live search status, focus outlines and mobile input/touch sizing. Existing generated v5 HTML is unchanged and remains the last tested build. No new build or browser regression tests were run; no deployment. Next: build locally, run test.py, verify mobile layout and invalid coordinate handling, profile load time, then produce a versioned HTML and handoff. Street address geocoding remains unsupported.

## V7 location-first checkpoint

Source commit f9aab5a adds category counts, regional cancer reference markers, and experimental Census address lookup. ZIP and coordinates remain local. Address lookup is unverified and city-only lookup may fail; no dispersion model or impact boundaries added. County markers use bounding-box centers, not patient locations. V6 workflow run 52400575304 passed; subsequent Pages configuration failed after browser tests passed. Public Pages hosting is approved; repository settings may require enabling GitHub Actions as source. V7 regression checks and artifact-first workflow committed; results pending. Next: verify tests, address lookup and mobile usability, improve city search and source-specific impact documentation. No claim of live deployment until verified.

V7 verification: run 52403835958 completed build and test.py successfully; artifact 18095727349 exists (21,750,526 bytes). Deployment not yet verified. Address/city geocoding and physical mobile testing remain unverified.

Source-centered distance guide: commit adf0d515 adds optional dashed circular reference around selected records, hidden by default, with explicit unknown-impact wording. Regression checks added; new run pending. No modeled spread or documented footprint added.

## V8 viewport checkpoint
Source commits e396e0a and subsequent navigation refinements remove the default search circle, use visible map records for summary/export, enable regional health markers at zoom 8+, and retain optional source distance guides. Tests updated and V8 workflow triggered. Results pending; address/city lookup and live Pages deployment remain unverified. County reference points are approximate and no actual impact footprints are available in bundled data.

## V8 test-run reliability checkpoint
The original V8 run 52406669153 remained in test.py for approximately 20 minutes; its job logs were unavailable, so the exact cause is undetermined. Regression tests now block external basemap requests, use the Playwright-installed browser by default, print individual stage checkpoints, and preserve viewport/CSV, pan, ZIP, theme, health, distance-guide and mobile assertions. Screenshots are opt-in rather than required. The test process has a 180-second deadline, and the workflow has job/step timeouts and cancels superseded runs sharing its concurrency group. The current HTML rebuilt locally from repository-matching data blobs. Local browser execution was unavailable because Chromium is not installed correctly; CI verification is pending. External basemap/address lookup and physical mobile usability remain unverified. No deployment until tests pass; next check the replacement run and actual preview URL.

Follow-up: earlier completed V8 runs failed because the old radius CSV columns no longer exist; the current tests validate viewport exports. Scripted pan calls now return undefined rather than serializing the entire Leaflet map object through Playwright, a likely cause of the later stalls. The replacement workflow retains the hard deadline and will supersede the first revised run through concurrency. CI verification remains pending.

V8 verified: replacement run 52410411751 (commit 53198bab) completed all offline browser regression tests successfully. The preceding cancelled run reached viewport export (3,572 source rows) but stalled at the pan call with a Playwright protocol-validator traceback; avoiding serialization of the Leaflet object resolved the stall. Browser test checkpoints ran in ~3.5 seconds, covering viewport export, pan, ZIP/substance search, health markers, theme, source distance guide, filtered source CSV and mobile health panel. Versioned preview artifact 18097718950 (21,750,618 bytes) was uploaded. Pages deployment is queued and live URL not yet verified. Real basemap service, online address geocoding and physical phone use remain unverified. Next: verify deployment separately and collect user feedback.

Deployment outcome for 52410411751: preview job passed and artifact remains available; deploy job failed at actions/configure-pages@v5 with Pages site Not Found. Repository must have Pages enabled with GitHub Actions as the source. Browser settings require an authenticated owner session; existing connector does not expose the Pages settings mutation. No verified public URL. The downloadable HTML remains valid for offline/bundled data use; basemap requires network.

## V9 location-first and daily source-refresh checkpoint
Working code adds offline city/county search, ambiguous matches, explicit online Census address candidate lookup, viewport scan timing, source freshness panel, recent-report filter, independent CDC asthma/COPD context adapters, and comparable annual AQS monitor concentration bubbles. Mobile search and map controls are refined. Source refresh script validates NOAA, TRI, AQS and CDC PLACES downloads, preserves previous verified snapshots on failure, and checks NCI availability without changing incidence data. Daily Actions schedule, parser fixtures, browser regressions, screenshot artifacts and tested snapshot persistence added. Local HTML build and parser fixtures passed; real source downloads, CI browser regressions, screenshot inspection and Pages deployment are pending. No live AQI, source-confirmed impact footprints or modeled spread yet; annual concentrations and health prevalence are not exposure predictions. No public deployment claimed. Next: inspect CI source and browser outcomes, correct any failure, verify actual source periods and phone layout, add current AQI and source-documented footprint layers where reliable data is available.

V9 follow-up: run 52552163656 passed parser/build and viewport export/pan but failed Detroit confirmation assertion. Commit f0f95f3 restores selected location label after map refresh. New regression run pending; CDC timeout and Pages hosting remain open. No new release claimed.

## V9 regression verification
Run 52605612979 (9692a97) passed all five parser tests and all Chromium regressions, including map pan, confirmed city/county/ZIP navigation, mocked address candidates, PM2.5 bubbles, source details, CSV exports, distance guide, desktop and 390×844 mobile view. Actual import succeeded for NOAA (4,033 selected reports), annual AQS 2025–26, TRI 2025, CDC modeled cancer history (78,815 tracts, 2023), asthma and COPD. NCI incidence remains bundled 2019–23. Tested snapshot persisted at 4d29e75. Preview artifact 18179822599, screenshot artifact 18180082182. Deployment failed because Pages site not enabled/configured, not because browser checks failed. Physical phone and live Census address endpoint still unverified. Next: enable Pages and verify live URL; investigate current AQI and source-documented footprints, improve mobile load and layer usability.

## Mobile usability refinement
V9.1 candidate isolates the Leaflet pane behind the sidebar, keeps mobile header labels on one line, reduces legend text at phone sizes, exposes theme state to assistive technology, and adds mobile pointer interception and city-selection regression assertions. HTML build, JS syntax and Python compile checks passed locally. Local Chromium binary is unavailable; GitHub Actions must verify the candidate. Last tested V9 artifact is unchanged. Pages still requires activation.
