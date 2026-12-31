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

## V9.1 verification — 2026-12-29
Run 52615112991 at 0467fe06 passed all five parser tests and all browser regressions, including mobile drawer pointer interception and city selection. Preview artifact 18182639563 and screenshot artifact 18184436801 are available; preview job and snapshot persistence succeeded. NOAA, AQS and TRI refreshed; CDC cancer, asthma and COPD requests timed out, retaining prior verified snapshots. NCI reachable, incidence remains 2019–23. Pages configure step failed with Not Found; owner must enable GitHub Actions as Pages source. No live URL verified. Physical phone, live address lookup, live AQI, documented footprints and modeled exposure remain unverified or unimplemented. Next: activate Pages, verify deployment, improve CDC refresh resilience.

## V10 testing-only redesign
Public deployment disabled by owner direction. Overview is the default, with muted grouped historical records, reporting-area AQI categories from official AirNow observations, timestamp/staleness safeguards, concise area briefing, and separate Records/Health modes. County-rate quartiles compare available reporting counties, not personal risk; detailed county/tract estimates and sources remain on demand. Uses USGS basemap with softened colors. AirNow import runs in the daily refresh; only observations are accepted (not forecasts), prior verified data retained on failure, older than three hours labeled stale. The snapshot is not live; website remains unpublished. New browser and parser tests must pass before review.

Local six parser fixtures, Python compile and JS syntax checks passed; production basemap screenshot requested in CI but not yet verified. PM2.5 annual reference comparison is separate from AQI and regulatory compliance. No deployment job or Pages artifact.

## V10 first integration run
Run 52621435081 imported 660 AirNow reporting areas (latest observed 2026-12-29 21:00 UTC), NOAA 4,033 reports, AQS 2025–26, TRI 2025, CDC cancer 78,815 tracts, asthma and COPD. Six parser tests and HTML build succeeded. Browser test stopped at hidden Overview text assertion before artifacts/snapshot persistence. Follow-up uses full-render completion gate, checks collapsed text content separately from expanded visible content, collects diagnostic screenshots even on failure, and attempts desktop/mobile real-basemap screenshots. Public deployment remains disabled; candidate not yet release-verified.

## V10 verified test preview
Run 52622140946 passed six parser contracts and all browser checks (overview disclosure, AQI categories and stale fixture, 4,688 visible CSV rows, map pan, city/county/ZIP, mocked address, annual concentration, health mode, distance guide, source detail, mobile drawer). Actual AirNow 660 reporting areas; latest observation 2026-12-29 21:00 UTC. All NOAA/EPA/CDC imports succeeded, NCI 2019–23 retained. Snapshot persisted df24ad2. Tested HTML artifact 18188035633; screenshots 18188325738. Real USGS tiles rendered, but mobile photo captured during fade transition and desktop edges partially loading. V10 preview retained; no public deployment.

## V10.1 candidate
Tighten phone map overlays, show explicit current-map area label, improve full year input readability and county-source separation, disable tile fade transition, and wait for real tile and tract detail render before review screenshots. Python and JS syntax checks passed; new browser regression pending. Private testing only.

## V10.1 verified preview
Run 52622753636 succeeded, including all browser regression and six parser tests; artifacts 18188181780 (HTML) and 18186988336 (screenshots). Real USGS tiles fully rendered in desktop and phone viewport examples; phone year fields are readable. AirNow 660 reporting areas, latest observation 21:00 UTC; NOAA, TRI, AQS and CDC cancer succeeded, asthma refreshed and prior COPD retained. Registry 2019–23 unchanged. Snapshot persisted at 7652440. Delivered exact interactive HTML and representative screenshots for owner review. Public deployment remains disabled.

## V10.2 interactive usability candidate
Overview record-group clicks now open a plain-language summary, direct source locations and optional zoom, instead of forcing zoom. Soft separate facility/incident colors describe record types, not danger; active overview count reflects visible historical locations. Community health comparison explicitly describes reported county rates. Missing AQI states do not imply clean air. New group-click regression and screenshot; Python/JS syntax checks passed, browser regression pending. Preserve V10.1 as tested fallback. Testing only.

## V10.2 owner-only browser preview
Run 52627164070 passed; tested HTML artifact 18189162299. At owner request, an account-restricted ChatGPT Site preview was created from the exact tested build. Site source packages the unchanged application script in three sequential JS assets to fit static file limits. JS syntax validated and private deployment succeeded; owner-only access verified. No public launch or GitHub Pages deployment. The original GitHub repository is canonical; future versions should update the same restricted review Site only after passing CI. Site-hosted UI interaction still needs owner review; standalone release remains available.

V11 data integration test: EPA Envirofacts Superfund and ACRES reference points, optional NPL status dates. Validate coverage before review. No public deployment.

V11 candidate includes quick place and source summaries, optional 1/3/5/10-mile cleanup point checks, full evidence and source controls, coverage warnings and supplemental EPA links. Seven parser fixtures and local syntax pass. Verify real imports and browser interaction before updating private preview. Prior tested version 10.2 retained.

V11.1 testing: optional USGS NHD MapServer export overlay, 350 ms after map movement at zoom 9+, up to 1440 px, no bundled features. EPA How's My Waterway and Missouri DNR E-Start links in full reports and sources. V11 run pending for over 10 minutes; new preview concurrency group. Local syntax and proximity fixtures pass. Verify imports, Chromium and USGS service before private review. No public deployment.

V11.2 supersedes 11.1: USGS retired NHD maintenance in 2023. Use 3DHP_all layers 50/60 only, zoom >=11 to respect min scale, blue rendering, no inference of pollution. Seven parser tests, HTML build, syntax, simulated off/zoom/20 rapid pans/size/load/error/cancellation passed locally. Chromium missing locally; GitHub runners queued. Check latest run only, confirm real Superfund & ACRES import counts, NPL matches, USGS layer log and waterways screenshot alongside mobile and desktop before owner-only preview. No public deployment. V10.2 remains last verified. Future research: USGS NLDI network navigation for upstream/downstream monitoring sites, not a transport model.

V12 UI: compact mode and date controls, mobile contrast, legible grouped locations, simplified sidebar and quick report actions. JS syntax checked. V11.2 CI passed. Verify V12 desktop/mobile screenshots, date interactions and source data before owner-only preview. No public deployment.

V12 review fix: preserve selected place label above phone summary. Parse CR-only EPA NPL rows via universal newlines. First V12 CI showed USGS overlay loaded, phone label hidden, CDC refresh issues. Rerun and check screenshots before review.

V12 passed run 52818947272 and owner-only preview deployed. V13 data check for CDC GHLTH and Missouri E-Start site boundaries. Verify data coverage, file sizes and browser tests before next private preview. Never publish publicly.

V13 data preflight imported 78,815 general health estimates and 352 Missouri cleanup polygons. Added map/imagery, water zoom and legacy NHD fallback, Brownfields groups, state outlines and tract summary. Check UI tests, including fallback and actual imagery, before private preview.

V14 custom circle, square and polygon selectors with all-layer reports, CSV and GeoJSON boundary downloads. Health figures for intersecting areas remain distinct. V13 diagnostics loaded imagery and state/EPA points but test returned a cyclic marker. Corrected test callback. Verify new interactions before private review.

V14 passed 52823749544 incl. selection, spatial CSV counts and closed GeoJSON. Screens show zoom competing with desktop Close and mobile sticky button covering summary. V14.1 isolates report scrolling, hides zoom under cards, adds phone selection test. Check and deploy privately after success.

V14.1 passed 52824212649 with mobile drawing, scrolling and zoom fixes. V14.2 adds consistent CSV sort order, separate record-point and boundary GeoJSON, and download parity assertions. Verify final screenshots and deploy only to owner preview.

V14.2 passed run 52827683108. Sample export verified 3,995 CSV rows, 3,030 matching GeoJSON points and one selection boundary. Reviewed desktop/mobile reports, imagery and older USGS NHD fallback. Tested JS preserved across three assets, syntax checked and owner-only preview updated. No public deployment. Area CSV provides selected source fields; GIS exports exclude underlying tract and cleanup polygons. Next: review field feedback and water service reliability.

V15 preflight: dark default retaining explicit preferences, sample official link diagnostics. Hold preview until location navigation and mobile review pass.

V15 candidate: default dark theme, map focus and return for reports, source table and area results, EPA lookup by ID, Superfund toggle, compact search and air-first information. Validate representative agency links, mobile/desktop location navigation and exports before owner-only preview.

V15 passed run 52857489084. Verified representative Superfund, Brownfields, ID query and NOAA pages, map focus and return, mobile layouts, default dark preference, source table, CSV and GeoJSON parity. Inspected screenshots, preserved tested JS across three files, and deployed to owner-only preview. No public release. Agency endpoint availability varies. Legacy NHD fallback observed. Next steps include monitoring link changes and collecting accessibility feedback.

V16 data preflight. Retain V15 owner preview during testing. Added an hourly AirNow workflow using the validated parser, regression guard and daily per-layer packaging helper. Check the hourly run, add client synchronization and test fixed radius and drawn reports before deployment.

V16 candidate. Hourly AirNow run 52860900397 saved 667 reporting areas. Daily tested feed manifest and compressed layers, optional 1/3/5/10 mile reports and health ranges for intersecting tracts. Validating outage, updates during review, hash mismatch, selection and GIS downloads before updating the private preview.

V16 run 52861262033 verified GIS exports and mobile radius, then correctly excluded a test point 3.6 mi from a 3 mi selection. Use paired in/out fixtures tied to the actual center and exercise the public AirNow path. Retained prior CDC cancer estimates after a connection timeout. Await rerun.

V16 passed 52861662533. Read back the nine-layer index, verified 667 AirNow areas, delayed application, invalid digest rejection, offline retention, 3 mi inclusion and exclusion, desktop and mobile flows, 3,995 CSV rows and 3,030 matching GeoJSON points. CDC retry succeeded. Inspected screenshots and independently saw the USGS basemap and successful feed check on the packaged build. Tested JS verified byte-for-byte and syntax checked. Deployed same owner-only preview. No public site release. Registry incidence remains 2019–23. Older USGS water fallback observed. Next steps include physical mobile testing, monitoring refresh lag and moving feeds to a dedicated CDN before scaling.

V17 candidate. Individual CDC measure with confidence interval and same-year tract median, separate AQI explanation, fixed shape tract summaries, rectangle selection and returnable boundary preview. Pending CI, live source diagnostics and screenshot review. V16 remains the last verified owner-only release.

V17 run 52866989671 passed numeric and geographic tests, 3,995 CSV rows and 3,030 point features. Verified sample CDC measure query. Screenshot review found a wrapping percentage in the area header. Added one-line metric layout, rounded displayed median and mobile layout assertions. Verify before private release.

V17 run 52867460059 passed. Verified CDC GHLTH query, neighborhood calculation, confidence bounds, boundary return paths, rectangle and polygon selections, 3,995 CSV rows and 3,030 record points. Reviewed desktop and phone screenshots including single-line percentage, selected-area summary and USGS imagery. Live topo screenshot timed out, and a Brownfields profile was unreachable on the final run after passing the prior one. EPA ID query succeeded. Verified byte equality and node --check on the split scripts. Updated the owner-only preview. No public release. Next steps include device testing and continued external source reliability checks.

V18 map service preflight. Added a read-only diagnostic for USGS imagery and two EPA stream services. Check availability and field semantics before implementing a viewport layer. Keep V17 owner-only preview during testing.

V18 map check. Both EPA services returned impaired lines, cycle fields and cause metadata. USGS imagery and topo returned tiles. Avoid unavailable imagery-topo endpoint. Check additional regions and national state counts.

National stream check ran across five regional samples. The EPA line service returned 48 state codes plus DC and Guam. Check area and point geometry for states with no line records before finalizing coverage.

V18 candidate. EPA area records cover the two missing state codes in line results, yielding all 50 states across both geometry types. Added local queries with EPA failover, evidence and export, state record browser, coarser USGS tile fallback, county comparison view and stream example. Validate real and simulated services, mobile and desktop usability before private preview.

V18 run 52933224726 passed desktop and phone viewport tests. Live browser loaded 25 USGS imagery tiles, 41 St. Louis impaired water records and a first page of 12 Florida records. Verified deterministic outage recovery, water GIS exports and state lookup, baseline 3,995 CSV records and 3,030 points. All 50 state codes across line and polygon data in service diagnostic 52932820658. Inspected screenshots and split the tested standalone file with byte equality and syntax checks. Updated same owner-only preview. No public release. Standalone topo screenshot timed out and older USGS NHD fallback was used for reference hydrography. Next steps include physical mobile usability testing and continued source reliability checks.

Isolate live map testing from offline route mocks. Check the split site on fresh phone and desktop browser contexts, including direct water example and both map switch directions.

V18 live diagnostics 52933952623 passed in clean Chromium contexts with the split scripts. Fresh 390px #streams view loaded 17 records and all 12 imagery tiles, retained 17 after switching to all 12 topo tiles. Fresh 1440px map loaded all 25 topo tiles and then all 25 imagery tiles. Native resolution on all four views. Confirmed visually. This resolves the earlier optional screenshot uncertainty. Repeated EPA service check found 50 states across line and area results. No changes to the deployed preview. Physical-device user testing remains open.

V19 preflight. The current key has fixed entries and state boundaries are Missouri only. Verify EPA national corrective action and Illinois SRP data before integrating. Keep national layers available and adapt local sources and counts to visible records. V18 remains owner-only during tests.

EPA's CIMC GeoPackage contains 3,968 distinct corrective-action IDs before geographic validation, including entries for 50 states. The Illinois SRP map service has no queryable layer in the tested directory. Verify the separate Illinois EPA Brownfields service and keep the state program separate from federal ACRES. Program enrollment is not a hazard designation.

V19 candidate. National entry and state picker, intersecting state program overlays, live map key and program counts, searchable cleanup list, EPA CIMC corrective action baseline and Illinois EPA property points, nearby and drawn report integration with point exports. Eight parser tests and syntax checks passed locally. Pending source refresh and Chromium tests. Keep V18 owner-only until verified.

V19 run 52995041701 passed browser tests and imported 3,966 RCRA points and 162 Illinois records. A concurrent AirNow commit blocked snapshot persistence. Added a guarded fast-forward over independent hourly and documentation changes only. Fixed conditional program links in detail, added state search and separate air display at broad zoom, extended export and phone tests. No public release.

The workflow parser rejected the fast-forward condition before any jobs ran. Corrected the expression and verified the workflow and Bash syntax locally. Rerun all tests.

V19 run 52995771304 passed including snapshot persistence. The build imported 3,966 EPA RCRA records across 50 states plus selected jurisdictions, 162 Illinois program records, 352 Missouri outlines, 1,313 Superfund points and 44,762 ACRES records. Confirmed actual U.S. entry, state picker, AK/HI, IL/MO, CA, directory navigation, state-aware links, multi-program CSV and GeoJSON. Selection contained 4,018 CSV rows and 3,053 matching points. Reviewed desktop and mobile program lists, key, national and AQI views. The isolated early screenshot timed out but later mobile and desktop topo images and 25 imagery tiles loaded. USGS reference waterways used the legacy fallback. Browser review also verified an OR/WA border search. Split scripts match tested build and passed node syntax checks. Updated the existing owner-only test preview, no public release. Additional state-specific layers require verified agency sources. Next test on physical phones and investigate startup cost on slower connections.

V20 candidate. Contextual scale actions, return to view, 50-mile limit for suggesting nearby air observations, source catalog with check dates and references, map guide, private preview terms and privacy, company identity and optional naming study. Syntax checks passed. Test both empty coverage and zoom-limited views, keyboard and phone layouts before owner-only deployment.

V20 phone QA caught a clipped Sources button at 390 px. Tightened spacing, adjusted the 2D mark on the narrowest screens, and added 320–768 px header checks before private delivery.

V20 header regression passed on 320, 360, 375, 390, 412, 430 and 768 px. The private package still has a large offline dataset. Added a first-load status, disabled inactive controls during startup, and provided a retry for slow or failed loads. Validate the recovery UI before updating the owner preview.

V20 run 52999115867 passed the eight parser tests and Chromium suite. Saved the versioned HTML and source-status artifacts. Confirmed the private site packaging matches the tested application script, checked the split JavaScript files and deployed version 9 to the existing owner-only site. Owner-only access verified after deployment. No public deployment.

Validated scale actions including undo, stale and distant observation exclusions, water geometry, state transitions, data update fallback, tabs, catalog search, initial load recovery, seven narrow widths (320–768 px) and CSV/GeoJSON (4,018 rows, 3,053 matching points and one shape). Reviewed the updated desktop and mobile examples. The U.S. topo and air views rendered after an earlier basemap diagnostic timeout. Live checks loaded 25 imagery tiles and 41 impaired water records. USGS waterways used the older NHD fallback. The test runner could not reach a sample EPA Brownfields profile, but EPA data by ID returned the matching property. National Cancer Institute incidence data still covers 2019–23. State supplements still cover Missouri and Illinois only. First-load data weight remains a limitation. Next test on physical phones, check alternate data links and confirm branding and policy wording before any release.

V21 data preparation. The existing site remains at V20. Added validation for Census place and county internal points with prior-year fallback. Confirm the release and coverage before integrating the index. Next implement search provenance, faster startup and simpler neighborhood comparisons.

Census 2026 validation passed for 32,363 places and 3,222 county equivalents. Integrated reference points, matched-radius comparison with CSV, compact reports, source disclosure, and separate web and portable builds. Web tests include failed region recovery and phone layout. Browser validation and owner-only deployment pending.

V21 run 53008790266 passed parser, hosted and standalone browser regressions and snapshot persistence. Inspected phone and desktop examples; exact tested web artifact 18347348438 was deployed to the existing owner-only preview (version 10). All 56 artifact file hashes matched the deployment package; embedded JS syntax and 55 asset hashes verified. An independent browser check loaded topo tiles and compared Census reference points in Missouri and Illinois using the same 3-mile radius; exported 14 rows with source, scope, coordinates, dates and absent AQI correctly blank. Counts cannot establish personal risk or rank safety. CI exported 4,018 area CSV rows, 3,053 matching points and one closed boundary; live imagery loaded 25 tiles and impaired-water service returned 41 records. One optional live basemap screenshot timed out in CI; local topo loaded. A sample EPA Brownfields profile was unreachable, while EPA data-by-ID returned the correct property. USGS reference hydrography used older NHD fallback. State-specific supplements remain limited to MO and IL; physical phone, assistive technology and keyboard-only custom shape entry remain to verify. Public launch remains on hold.
