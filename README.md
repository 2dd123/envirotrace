# EnviroTrace V20

A U.S. map of environmental reports, cleanup programs and population health. The interactive test site is owner-only. The GitHub workflows publish data files and build artifacts only.

## Choosing a place

The default view opens on the contiguous United States. Use the region button or type a state name or two-letter abbreviation to jump anywhere, including Alaska and Hawaii. The #cleanup and #streams links are St. Louis examples. Search by city, ZIP, county or coordinates. City and ZIP results use reference points. Address lookup contacts the Census geocoder when requested. Map tiles and optional water layers require requests for the area being viewed. Feed checks use identical public file URLs regardless of location. They send no address, coordinates or custom geometry.

Pan to update the visible results and export filtered records. Search or choose **Check this area** for a nearby summary. Select a radius of 1, 3, 5 or 10 miles to create a report that stays fixed as the map moves. **Select area** also supports a circle, square, rectangle or freeform polygon. Shape reports cover all loaded layers and years regardless of filters. CSV includes point records, site and tract information and source links. GeoJSON downloads provide the selection boundary and record points separately.

## Map views

**Overview** separates report markers and AirNow observations at broad zoom. Select Show air map to switch. Local views combine these and show a health estimate at the center when available. Use **Records** for the filterable list and exports. **Health** shades counties by a single selected cancer incidence measure, grouped by the lower quarter, middle half and upper quarter of available county rates. Select a county to read its reporting period, age-adjusted rate and confidence interval. These comparisons do not combine exposure and health data.

**Layers** switches between USGS topo and imagery. If a tile fails, the client requests its coarser parent tiles and crops the matching portion. A banner identifies reduced detail or missing coverage. Retry to request fresh tiles. These images can be from different dates.

## Cleanup records and map key

Map key stays open during navigation. It lists local record counts and enabled layers. Classification thresholds remain consistent across geographic areas. Select the region name to choose a state or territory. This moves the map without constraining cleanup searches to the selected state. Overlapping county boundaries identify relevant state supplements. Geography is approximate. The cleanup directory and area reports include programs independently of visible pins or historical filters. The directory lists records near the map center first and accepts property names, IDs and state codes.

* EPA Superfund and EPA Brownfields use national program reference points. The latest available location does not define an affected parcel.
* [EPA Cleanups in My Community](https://www.epa.gov/cleanups/cleanups-my-community-about-data) supplies public RCRA corrective action baseline facilities in all 50 states. The importer uses the EPA baseline flag and handler ID. A missing completion flag is not proof that cleanup is ongoing. See individual EPA profiles for details.
* [Missouri DNR E-Start](https://gis.dnr.mo.gov/host/rest/services/e_start/e_start/MapServer/2) outlines and [Illinois EPA Brownfields](https://geoservices.epa.illinois.gov/arcgis/rest/services/Land/BrownfieldsService/MapServer/0) points are separate state supplements. Illinois dates describe program completion where available. The same property may appear in both federal and state lists. Do not sum program records as unique sites. Other states retain federal sources.
* Select several programs in Layers, then Done. At a broad scale the map reports counts before it draws markers. Zoom to 7 for Superfund, 9 for RCRA, 11 for Brownfields and state supplements. Loaded records are available through Browse cleanup records even at broad scales.

## Water records

**All waterways** is a USGS reference overlay. **Impaired waters** adds EPA ATTAINS assessment lines and area polygons at local zoom. Pink lines are stream units. Shading indicates an assessment boundary, sometimes including land. Select a feature or use the list in the map status button. **Browse U.S. records** supports state or territory and optional name or ID search, with up to 12 records per geometry type per page. The #streams example opens a St. Louis view with aerial imagery.

The app queries the [ATTAINS assessment service](https://gispub.epa.gov/arcgis/rest/services/OW/ATTAINS_Assessment/MapServer) and falls back to [EPA NEPAssist](https://geopub.epa.gov/ArcGIS/rest/services/NEPAssist/Water/MapServer). Both report assessment decisions by cycle. Only positive impairment flags are included and only fields labeled Cause are displayed as reported causes. A listing alone cannot establish current contamination, severity, travel paths or individual exposure. Missing assessments leave conditions unknown.

Checking an area sends a rounded bounding rectangle to EPA. State record searches send the selected code and search term. Local map requests are delayed during pans, canceled on movement and bounded to 400 results per geometry type. Warnings mark incomplete results. The browser checks higher-resolution paths against the drawn shape locally. Use **Check impaired waters** or enable the overlay before drawing. The area CSV includes retrieved assessments. The separate stream GeoJSON contains complete intersecting line paths and excludes area polygons. Line counts, assessment areas and point exports use different units.

## Interpreting the report

* The AQI category belongs to the highest preliminary AirNow observation among reporting-area reference points inside the selection within the last three hours. Missing data leaves air quality unknown. Reporting points do not locate individual monitors or measure conditions at an address.
* EPA program listings, facility reports and selected NOAA cases describe different events. Site counts and user-drawn boundaries do not establish contamination, dispersion or exposure. Missouri E-Start polygons have limited geographic coverage.
* The neighborhood measure describes one whole census tract at the search point or map center. It can cross municipal or neighborhood boundaries. Zooming alone does not change the underlying geography. Use **See tract on map** to see the approximate boundary. County cancer incidence remains a separate 2019–23 registry snapshot.
* CDC PLACES models the share of adults reporting fair or poor health. Subtracting from 100% gives good or better health. The 95% confidence interval is transformed by subtracting the upper and lower limits from 100% in that order. **Why this number?** opens the calculation and links to the tract record. The comparison uses the median of available tract estimates for that same year, requiring at least 50,000 estimates. Above or below is shown only when the entire local interval lies on one side of the reference point. This is descriptive, with no adjustment for population differences or benchmark uncertainty. See [CDC guidance](https://www.cdc.gov/places/faqs/).
* A drawn selection includes intersecting whole tracts, even if only a small portion overlaps. For one year of data the summary uses the median of available estimates, weighting each tract equally. Different years are kept separate and no pooled median is shown. See **View tract data** to explore individual estimates. These values cannot establish a custom population rate, overall neighborhood health ranking, exposure or causation.

## Zoom guidance and source information

When a selected layer needs a closer view, choose **Zoom in to view**. For a program marker the button can center on the closest available record. For an eligible air reading just outside the screen, **Zoom out to view** keeps the center and widens the map. **Return to view** restores the original map until you move it again.

| Layer | Minimum map zoom |
| --- | --- |
| County health, Superfund | 7 |
| Annual air monitors | 8 |
| Tract summary, RCRA corrective action | 9 |
| Impaired waters | 10, sometimes closer to meet query size limits |
| Waterways, Brownfields, state programs | 11 |

Recent AirNow suggestions require a reporting point within 50 miles of the center, outside the viewport, within the past three hours and consistent with the state filter. Annual monitor suggestions use the selected pollutant, standard, year and units. Distances describe map navigation only. Missing coverage provides no evidence of safety.

Open **Sources** for the searchable catalog, feed status and links. The **Guide** explains the scope of the overview, radius and custom shape. **Policies** describes limitations and external requests. **About** identifies 2D Automated Solutions LLC and provides a correction contact. Direct links use #sources, #guide, #policies and #about. Arrow keys, Home and End move between tabs. Escape closes the dialog. The #brief link previews the alternate title without renaming files or datasets.

The initial loading screen prevents interactions while the offline snapshot initializes and shows a retry option after 18 seconds or on failure. Full nationwide data can still take time to load on slower connections.

## Source updates

The hourly AirNow job at minute 43 UTC validates reporting areas and protects against a backwards observation date. The daily preview workflow at 10:17 UTC attempts imports from EPA TRI, AirData, cleanup programs, CDC PLACES, Missouri DNR, AirNow and NOAA. NCI county incidence gets a reachability check only. Schedules may run late and source coverage varies. On a failed import the daily process retains existing records and records the attempted check.

The daily job packages gzip layers with SHA-256 digests and saves them to the existing public repository only after the parser and browser checks pass. The client starts from the bundled snapshot and checks the hourly file and daily manifest on load, periodically when visible, and after returning to the map. A 15-minute interval limits checks during pans. The Sources panel offers a manual check. Changed daily layers are fetched independently of app deployments. A malformed digest or unreachable service leaves the prior dataset available. Changes wait for open reports to close. Agency check dates, import times and reporting years are distinct. For a larger audience move the static feeds to a dedicated CDN before launch.

## Development

Edit v5.template, regions.js, guide.js, map-tools.js and sync.js. Run python3 -m unittest -v test_refresh, python3 refresh_sources.py, python3 build.py and python3 test.py with Playwright Chromium installed. The internal standalone filename is EnviroTrace-v5.html. Actions retains the versioned HTML, status JSON and layout examples. The test suite simulates delayed updates and outages, checks radius and spatial filtering, and verifies CSV/GeoJSON parity. See AGENTS.md and STATUS.md for release constraints.
