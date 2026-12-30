# EnviroTrace V16

A U.S. map of environmental reports, cleanup programs and population health. The interactive test site is owner-only. The GitHub workflows publish data files and build artifacts only.

## Choosing a place

Search by city, ZIP, county or coordinates. City and ZIP results use reference points. Address lookup contacts the Census geocoder when requested. Map tiles and optional water layers require requests for the area being viewed. Feed checks use identical public file URLs regardless of location. They send no address, coordinates or custom geometry.

Pan to update the visible results and export filtered records. Search or choose **Check around map center** for a nearby summary. Select a radius of 1, 3, 5 or 10 miles to create a report that stays fixed as the map moves. **Select area** also supports a circle, square or polygon. Shape reports cover all loaded layers and years regardless of filters. CSV includes point records, site and tract information and source links. GeoJSON downloads provide the selection boundary and record points separately.

## Interpreting the report

* The AQI category belongs to the highest preliminary AirNow observation among reporting-area reference points inside the selection within the last three hours. Missing data leaves air quality unknown. Reporting points do not locate individual monitors or measure conditions at an address.
* EPA program listings, facility reports and selected NOAA cases describe different events. Site counts and user-drawn boundaries do not establish contamination, dispersion or exposure. Missouri E-Start polygons have limited geographic coverage.
* CDC PLACES health context shows estimates across whole intersecting tracts. General health is the rounded complement of fair or poor self-rated health. A range describes differences among tracts. It is not a population-weighted estimate for a custom area. County cancer incidence remains a separate 2019–23 registry snapshot.

## Source updates

The hourly AirNow job at minute 43 UTC validates reporting areas and protects against a backwards observation date. The daily preview workflow at 10:17 UTC attempts imports from EPA TRI, AirData, cleanup programs, CDC PLACES, Missouri DNR, AirNow and NOAA. NCI county incidence gets a reachability check only. Schedules may run late and source coverage varies. On a failed import the daily process retains existing records and records the attempted check.

The daily job packages gzip layers with SHA-256 digests and saves them to the existing public repository only after the parser and browser checks pass. The client starts from the bundled snapshot and checks the hourly file and daily manifest on load, periodically when visible, and after returning to the map. A 15-minute interval limits checks during pans. The Sources panel offers a manual check. Changed daily layers are fetched independently of app deployments. A malformed digest or unreachable service leaves the prior dataset available. Changes wait for open reports to close. Agency check dates, import times and reporting years are distinct. For a larger audience move the static feeds to a dedicated CDN before launch.

## Development

Edit v5.template and sync.js. Run python3 -m unittest -v test_refresh, python3 refresh_sources.py, python3 build.py and python3 test.py with Playwright Chromium installed. The internal standalone filename is EnviroTrace-v5.html. Actions retains the versioned HTML, status JSON and layout examples. The test suite simulates delayed updates and outages, checks radius and spatial filtering, and verifies CSV/GeoJSON parity. See AGENTS.md and STATUS.md for release constraints.
