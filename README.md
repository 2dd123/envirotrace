# EnviroTrace
Explore U.S. environmental records and independent health statistics in a browser.

## Run locally
Run `python3 build.py` in the project directory. Open `EnviroTrace-v5.html` in a modern browser. The map tiles and source links require internet access. The records are bundled snapshots. Edit `v5.template` to change the interface. The packed files multi, extra and tracts contain the data used by the build. The license file covers Leaflet.

## Explore
Start with a ZIP or coordinates, or try an online Census address lookup. City-only matching is not guaranteed. The overview counts matching reporting locations by category. Purple health markers represent approximate county reference points inside the search circle, not patients. Affected areas are unknown unless documented by the original source.

## Advanced exploration
Click the map to set a pin. Choose a distance and filter by year, layer or substance. **Export radius CSV** includes one row per matching environmental record across the entire search circle. Each row gives a distance in miles and a source link. Open an individual site to inspect and export more fields. Multiple records can refer to the same site or measurement.

## Interpret the map
EPA TRI annual releases, EPA AQS monitor statistics and NOAA incident reports describe different phenomena. An incident can be a potential threat. Search circles measure proximity only. Missing records do not establish safety.

The health layer uses NCI and CDC county or independent city incidence for 2019–23. CDC PLACES gives modeled adult prevalence for 2023 by census tract. Health periods stay fixed when environmental dates change. Neither dataset locates patients or establishes individual exposure or causation. See Sources in the map for dataset links and limitations.

## Test on Linux
Run these commands after building the HTML.

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 test.py
```

## Hosted preview
Public GitHub Pages hosting is approved. Enable GitHub Actions as the Pages source in repository settings. The workflow builds and tests the app and saves a versioned preview artifact before attempting deployment.

## Development status
See [the current checkpoint](STATUS.md) and [project instructions](AGENTS.md).

Selecting a reporting location offers an optional source-centered distance guide (¼–5 miles). This is a user-selected geographic reference, not an estimated affected area. No guide is shown by default.
