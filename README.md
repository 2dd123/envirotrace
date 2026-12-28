# EnviroTrace V8
Explore historical US environmental records and independent regional health statistics.

## Use
Search a ZIP or coordinates to navigate; online Census address lookup is experimental and city-only matching may fail. Pan or zoom to update visible records automatically. No search radius is required. At city zoom and closer, purple county reference markers show regional cancer statistics, not patient locations. Select a source to see metadata, original records and an optional circular distance guide (not a spread estimate). No affected-area footprint is inferred from missing data. Export visible environmental records as CSV.

## Data and interpretation
EPA TRI and AQS snapshots 2022–24, selected NOAA incidents, NCI/CDC county incidence 2019–23, CDC PLACES modeled tract prevalence 2023. Proximity does not establish exposure or causation; missing records do not establish safety. Health periods remain fixed. Map tiles and online address lookup require internet.

## Build and test
Run `python3 build.py` then open EnviroTrace-v5.html (internal build filename). Edit v5.template. Run `python3 -m pip install playwright`, `python3 -m playwright install chromium`, then `python3 test.py`. GitHub Actions builds a versioned V8 preview and attempts Pages deployment after tests. See STATUS.md and AGENTS.md.
