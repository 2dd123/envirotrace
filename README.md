# EnviroTrace V17

A U.S. map of environmental reports, cleanup programs and population health. The interactive test site is owner-only. The GitHub workflows publish data files and build artifacts only.

## Choosing a place

Search by city, ZIP, county or coordinates. City and ZIP results use reference points. Address lookup contacts the Census geocoder when requested. Map tiles and optional water layers require requests for the area being viewed. Feed checks use identical public file URLs regardless of location. They send no address, coordinates or custom geometry.

Pan to update the visible results and export filtered records. Search or choose **Check around map center** for a nearby summary. Select a radius of 1, 3, 5 or 10 miles to create a report that stays fixed as the map moves. **Select area** also supports a circle, square, rectangle or freeform polygon. Shape reports cover all loaded layers and years regardless of filters. CSV includes point records, site and tract information and source links. GeoJSON downloads provide the selection boundary and record points separately.

## Interpreting the report

* The AQI category belongs to the highest preliminary AirNow observation among reporting-area reference points inside the selection within the last three hours. Missing data leaves air quality unknown. Reporting points do not locate individual monitors or measure conditions at an address.
* EPA program listings, facility reports and selected NOAA cases describe different events. Site counts and user-drawn boundaries do not establish contamination, dispersion or exposure. Missouri E-Start polygons have limited geographic coverage.
* The neighborhood measure describes one whole census tract at the search point or map center. It can cross municipal or neighborhood boundaries. Zooming alone does not change the underlying geography. Use **See tract on map** to see the approximate boundary. County cancer incidence remains a separate 2019–23 registry snapshot.
* CDC PLACES models the share of adults reporting fair or poor health. Subtracting from 100% gives good or better health. The 95% confidence interval is transformed by subtracting the upper and lower limits from 100% in that order. **Why this number?** opens the calculation and links to the tract record. The comparison uses the median of available tract estimates for that same year, requiring at least 50,000 estimates. Above or below is shown only when the entire local interval lies on one side of the reference point. This is descriptive, with no adjustment for population differences or benchmark uncertainty. See [CDC guidance](https://www.cdc.gov/places/faqs/).
* A drawn selection includes intersecting whole tracts, even if only a small portion overlaps. For one year of data the summary uses the median of available estimates, weighting each tract equally. Different years are kept separate and no pooled median is shown. See **View tract data** to explore individual estimates. These values cannot establish a custom population rate, overall neighborhood health ranking, exposure or causation.

## Source updates

The hourly AirNow job at minute 43 UTC validates reporting areas and protects against a backwards observation date. The daily preview workflow at 10:17 UTC attempts imports from EPA TRI, AirData, cleanup programs, CDC PLACES, Missouri DNR, AirNow and NOAA. NCI county incidence gets a reachability check only. Schedules may run late and source coverage varies. On a failed import the daily process retains existing records and records the attempted check.

The daily job packages gzip layers with SHA-256 digests and saves them to the existing public repository only after the parser and browser checks pass. The client starts from the bundled snapshot and checks the hourly file and daily manifest on load, periodically when visible, and after returning to the map. A 15-minute interval limits checks during pans. The Sources panel offers a manual check. Changed daily layers are fetched independently of app deployments. A malformed digest or unreachable service leaves the prior dataset available. Changes wait for open reports to close. Agency check dates, import times and reporting years are distinct. For a larger audience move the static feeds to a dedicated CDN before launch.

## Development

Edit v5.template and sync.js. Run python3 -m unittest -v test_refresh, python3 refresh_sources.py, python3 build.py and python3 test.py with Playwright Chromium installed. The internal standalone filename is EnviroTrace-v5.html. Actions retains the versioned HTML, status JSON and layout examples. The test suite simulates delayed updates and outages, checks radius and spatial filtering, and verifies CSV/GeoJSON parity. See AGENTS.md and STATUS.md for release constraints.
