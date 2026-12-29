# EnviroTrace V9
A location-first US environmental record explorer with independent population-health context.

## Explore
Search ZIP, city, county or coordinates. Choose among ambiguous matches; local city references are approximate. Street address lookup uses the Census geocoder when requested and requires network access. Pan or zoom to immediately rescan the loaded records; the map shows the actual elapsed local processing time and last scan. The Recent filter selects recent reports, not a live incident feed. Select a layer or substance, inspect original source details, and export visible environmental records. The optional distance guide is not a modeled footprint.

Annual AQS concentration bubbles compare like pollutant, unit, year and metric at monitoring locations. They are not current AQI, area-wide averages or dispersion predictions. County cancer incidence and CDC PLACES tract prevalence are independent statistics; neither identifies individual cases nor establishes a relationship to nearby releases.

## Source updates
Bundled snapshots: EPA TRI/AQS 2022–24, selected NOAA incidents, NCI/CDC county incidence 2019–23, CDC PLACES modeled tract prevalence 2023. The GitHub Actions workflow attempts a daily public source refresh (10:17 UTC; scheduling can be delayed), validates data, preserves previous good imports on failure, and builds and tests a versioned preview before pushing the refreshed snapshot or deploying. Source status distinguishes attempted checks, successful imports, and original observation/reporting periods. NOAA, TRI, AQS and CDC PLACES have import adapters; NCI county incidence remains a dated snapshot with a reachability check. More recent data may be provisional. Availability and completeness vary by source. No live AirNow AQI ingestion or hazard plume model is claimed.

## Build and test
Run `python3 -m unittest -v test_refresh` and `python3 build.py` then serve EnviroTrace-v5.html (internal build filename). Edit v5.template. Run `python3 -m pip install playwright`, `python3 -m playwright install chromium`, then `python3 test.py`. Set ENVIROTRACE_SCREENSHOTS=1 for viewport examples. The daily/push/dispatch workflow uploads the tested HTML, source-status JSON and screenshots. Enable GitHub Pages with GitHub Actions as the source to make the tested preview publicly accessible. See STATUS.md and AGENTS.md.
