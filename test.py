"""Deterministic regression tests for the bundled EnviroTrace datasets."""
import csv
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright


def checkpoint(label):
    print(f"[EnviroTrace] {label}", flush=True)


def read_csv(download):
    with open(download.path(), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def screenshot(page, name):
    # Screenshots are optional diagnostics, not a dependency of the tests.
    if os.getenv("ENVIROTRACE_SCREENSHOTS") == "1":
        Path("test-screenshots").mkdir(exist_ok=True)
        page.screenshot(path=f"test-screenshots/{name}.png", timeout=10000)


def main():
    if os.getenv("ENVIROTRACE_SCREENSHOTS")=="1":
        import urllib.request, re
        from concurrent.futures import ThreadPoolExecutor
        def check_profile(pair):
            url,term=pair
            try:
                with urllib.request.urlopen(url,timeout=18) as page:
                    html=page.read(900000).decode("utf8","replace")
                    checkpoint(f"Profile {term}: {page.status} {page.url[:130]} match={term.lower() in html.lower()} title={re.findall('<title>(.*?)</title>',html,re.I)[:1]}")
            except Exception as e: checkpoint(f"Profile {term}: {e}")
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(check_profile,[("https://data.cdc.gov/resource/cwsq-ngmh.json?locationid=29510121200&measureid=GHLTH&year=2023","GHLTH"),("https://geopub.epa.gov/ArcGIS/rest/services/EMEF/efpoints/MapServer/5/query?where=pgm_sys_id%3D%27135202%27&outFields=*&returnGeometry=false&f=html","LUNT SILVERSMITH"),("https://ordspub.epa.gov/ords/cimc/f?p=CIMC:31::::Y,31,0:P31_ID:135202","Lunt"),("https://cumulis.epa.gov/supercpad/cursites/csitinfo.cfm?id=0100550","Nuclear Metals"),("https://incidentnews.noaa.gov/incident/11246","Manchester")]))
    server = ThreadingHTTPServer(("127.0.0.1", 0), SimpleHTTPRequestHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            checkpoint("Launch Chromium")
            b = p.chromium.launch(executable_path=os.getenv("ENVIROTRACE_CHROMIUM") or None, args=["--no-sandbox"], timeout=30000)
            try:
                checkpoint("Verify hosted build, deferred tracts, retry and two-place comparison")
                w=b.new_page(viewport={"width":390,"height":844},accept_downloads=True)
                w.set_default_timeout(13000)
                web_errors=[]
                w.on("pageerror",lambda err:web_errors.append(str(err)))
                w.route("https://**/*",lambda route:route.abort())
                requested=[]
                def track(route):
                    requested.append(route.request.url)
                    if 'tracts-26-' in route.request.url: route.abort()
                    else: route.continue_()
                w.route("**/data/tracts-*",track)
                try:
                    w.goto(f"http://127.0.0.1:{server.server_port}/web/index.html",wait_until="domcontentloaded",timeout=30000)
                    w.wait_for_function("()=>Boolean(lastScan)",timeout=35000)
                    assert not requested, requested
                    assert w.evaluate("Object.keys(censusDirectory.places).length>=30000 && Object.keys(censusDirectory.counties).length>3100")
                    assert w.evaluate("placeMatches('St Louis MO').exact.some(a=>a.gid==='2965000')")
                    assert w.evaluate("placeMatches('San Juan PR').partial.length>0 && placeMatches('Honolulu HI').exact.length>0")
                    assert w.evaluate("placeMatches('Detroit MI').exact.length===1 && placeMatches('Detroit MI').exact[0].gid==='2622000'")
                    assert not w.evaluate("aqiRecent({observed:new Date(Date.now()+3600000).toISOString(),aqi:80})")
                    w.click("#mobile")
                    w.fill("#q","Detroit MI")
                    w.press("#q","Enter")
                    w.wait_for_selector("#scoreQuick .missing")
                    assert "Try again" in w.inner_text("#scoreQuick")
                    assert all("tracts-26-" in url for url in requested)
                    w.unroute("**/data/tracts-*")
                    w.click("#scoreQuick button")
                    w.wait_for_selector("#scoreQuick .metricHead")
                    assert "Census place" in w.inner_text("#aboutCenter")
                    w.click("#compareHere")
                    assert w.is_visible("#pairPrompt") and w.evaluate("document.activeElement.id==='q'")
                    w.fill("#q","St Louis MO")
                    w.press("#q","Enter")
                    w.wait_for_selector("#pairCSV:enabled")
                    assert w.locator("#pairedData tbody").count()==7
                    assert w.evaluate("loadedRegions.size===2 && pairA.origin.gid==='2622000' && pairB.origin.gid==='2965000'")
                    assert w.evaluate("document.querySelector('#card').scrollWidth<=$('card').clientWidth+1")
                    screenshot(w,"mobile-compare")
                    w.select_option("#pairDistance","5")
                    w.wait_for_selector("#pairCSV:enabled")
                    with w.expect_download() as dl: w.click("#pairCSV")
                    comparison=read_csv(dl.value)
                    assert len(comparison)==14 and all(row['source_url'].startswith('https://') for row in comparison)
                    assert all(row['radius_miles']=='5' for row in comparison if row['scope']=='Radius')
                    assert len({row['place'] for row in comparison})==2
                    assert all(row['value'] and row['period_or_time'] for row in comparison if row['scope']=='Whole tract at point')
                    w.locator(".pairPlace").first.click()
                    assert w.is_visible("#returnPair")
                    w.click("#returnPair")
                    w.wait_for_selector("#pairCSV:enabled")
                    w.set_viewport_size({"width":1440,"height":940})
                    screenshot(w,"desktop-compare")
                    w.locator("#duoReport .pairBottom button").filter(has_text="Clear").click()
                    assert w.evaluate("!pairA&&!pairB&&$('pairPrompt').hidden")
                    assert not web_errors, web_errors
                    checkpoint("Hosted package and comparison passed. No tract file at startup. 14 labeled CSV rows, two states")
                except Exception:
                    checkpoint("Hosted errors "+str(web_errors))
                    screenshot(w,"web-diagnostic")
                    raise
                finally:
                    w.close()
                t = b.new_page(viewport={"width": 1440, "height": 940}, accept_downloads=True)
                t.set_default_timeout(18000)
                errors = []
                t.on("pageerror", lambda e: (errors.append(str(e)), checkpoint(f"Browser error: {e}")))
                # Data and Leaflet are bundled. Simulate a blank basemap so slow or
                # unreachable external tile servers cannot block offline regression.
                t.route("https://basemap.nationalmap.gov/**", lambda route: route.abort())
                # Simulate offline, then serve a newer validated feed during an open report.
                feed="https://raw.githubusercontent.com/2dd123/envirotrace/main/feeds/"
                t.route(feed+"**",lambda route:route.abort())
                checkpoint("Load standalone HTML and health context")
                t.goto(f"http://127.0.0.1:{server.server_port}/EnviroTrace-v5.html",
                       wait_until="domcontentloaded", timeout=45000)
                t.on("console", lambda m: checkpoint(f"Console error: {m.text}") if m.type=="error" and "Failed to load resource" not in m.text else None)
                # Wait for the complete render, not merely the first populated health card.
                t.wait_for_function("() => Boolean(lastScan) || document.querySelector('#recordCount').textContent.startsWith('Open this file')", timeout=30000)
                assert t.evaluate("Boolean(lastScan)"), t.inner_text("#recordCount")
                assert t.locator("#startup").count()==0 and t.locator("header[inert],main[inert]").count()==0
                screenshot(t, "initial")
                # Isolate the loading UI from the large inline dataset for this test.
                startup=b.new_page(viewport={"width":360,"height":720})
                try:
                    shell=Path("EnviroTrace-v5.html").read_text().split("function finishStartup(){",1)[0]
                    assert "reportStartIssue" in shell
                    startup.set_content(shell+"</script>")
                    assert startup.is_visible("#startup") and not startup.is_visible("#startRetry")
                    assert startup.locator("header[inert],main[inert]").count()==2
                    startup.evaluate("reportStartIssue(false)")
                    assert startup.is_visible("#startRetry") and "Still loading" in startup.inner_text("#startText")
                    screenshot(startup,"mobile-loading")
                    startup.evaluate("reportStartIssue(true)")
                    assert not startup.is_visible("#startup progress") and "could not load" in startup.inner_text("#startText")
                finally:
                    startup.close()
                checkpoint("Source directory, identity and information tab navigation")
                t.click("#sourcesBtn")
                assert t.locator("#sourceRows details").count()>=20
                assert t.locator("#sourceRows details").count()==t.locator("#sourceRows .sourceLinks").count()
                assert t.evaluate("[...$('sourceRows').querySelectorAll('a')].every(a=>a.href.startsWith('https://'))")
                screenshot(t,"sources-panel")
                t.fill("#sourceSearch","impaired")
                assert t.locator("#sourceRows details:visible").count()==1
                t.click("#sourceRows details:visible summary")
                assert "ATTAINS" in t.inner_text("#sourceRows")
                assert t.locator("#sourceRows a:visible").count()>=4
                t.click("#tabGuide")
                t.keyboard.press("ArrowRight")
                assert t.is_visible("#pagePolicy") and "exposure" in t.inner_text("#pagePolicy")
                t.keyboard.press("End")
                assert "2dautomatedsolutions@gmail.com" in t.inner_text("#pageAbout")
                t.keyboard.press("Escape")
                assert not t.is_visible("#sources")
                t.evaluate("()=>{history.replaceState(null,'','#brief');brandVariant()}")
                assert t.inner_text("#brandButton .appName")=="EnviroBrief"
                t.evaluate("()=>{history.replaceState(null,'',location.pathname);brandVariant()}")
                assert t.inner_text("#brandButton .appName")=="EnviroTrace"
                checkpoint("Scale prompts for eligible observations only, stable center, undo")
                t.evaluate("""()=>{window.savedObservations=airNow;airNow=[{name:'Test point',state:'IL',lat:38.64,lon:-90.04,observed:new Date().toISOString(),aqi:46,pollutant:'Ozone'}];map.setView([38.64,-90.22],15,{animate:false});render()}""")
                assert "Zoom out to view" in t.inner_text("#zoomAction")
                screenshot(t,"zoom-out")
                t.click("#zoomAction")
                assert t.evaluate("map.getBounds().contains([38.64,-90.04]) && map.distance(map.getCenter(),[38.64,-90.22])<100 && aqiLayer.getLayers().length===1")
                t.click("#zoomBack")
                assert t.evaluate("map.getZoom()===15")
                t.evaluate("()=>{airNow[0].observed=new Date(Date.now()-5*3600000).toISOString();render()}")
                assert not t.is_visible("#zoomAction")
                t.evaluate("()=>{airNow[0].observed=new Date().toISOString();airNow[0].lon=-110;render()}")
                assert not t.is_visible("#zoomAction")
                t.evaluate("()=>{airNow=savedObservations;home()}")
                t.click("#modeHealth")
                assert "Zoom in to view" in t.inner_text("#zoomAction")
                t.click("#zoomAction")
                assert t.evaluate("map.getZoom()>=7 && shade.getLayers().length>0")
                t.click("#usView")
                t.click("#layerBtn")
                t.check("#rcraToggle")
                assert "Corrective action" in t.inner_text("#menuZoom")
                t.click("#menuZoom")
                assert t.evaluate("rcraPins.getLayers().length>0")
                t.click("#usView")
                checkpoint("National entry, cross-border layers and cleanup programs")
                assert t.evaluate("map.getZoom()<7 && coverage.length>40 && stateViews.has('AK') && stateViews.has('HI')")
                assert t.evaluate("stateFips.every(x=>['DC','PR'].includes(x.slice(2))||cleanup.rcra.some(a=>a[7]===x.slice(2)))")
                checkpoint(t.evaluate("cleanup.rcra.length+' corrective action records, '+cleanup.il_sites.length+' Illinois records'"))
                assert t.evaluate("cleanup.il_sites.length>=100")
                t.click("#wideAir")
                assert t.evaluate("airFocus && !marks.getLayers().length && aqiLayer.getLayers().length>0")
                t.click("#wideAir")
                assert t.evaluate("!airFocus && marks.getLayers().length && !aqiLayer.getLayers().length")
                t.fill("#q","NY")
                t.click("#findBtn")
                assert t.evaluate("coverage.includes('NY') && coverage.length<20")
                t.click("#scopeBtn")
                t.fill("#stateSearch","Hawaii")
                t.click("[data-state=HI]")
                assert t.evaluate("coverage.includes('HI') && !coverage.includes('MO')")
                t.evaluate("()=>{selectState('AK')}")
                assert t.evaluate("coverage.includes('AK')")
                t.evaluate("()=>{map.setView([38.63,-90.175],11,{animate:false})}")
                assert t.evaluate("coverage.includes('MO')&&coverage.includes('IL')"),t.inner_text("#scopeName")
                t.click("#layerBtn")
                assert t.is_visible("#stateChoice") and "Illinois" in t.inner_text("#extraNames") and "Missouri" in t.inner_text("#extraNames")
                t.check("#rcraToggle")
                t.check("#moBounds")
                screenshot(t,"border-layers")
                t.click("#layerBox .x")
                t.locator("#mapKey > summary").click()
                assert "Corrective action" in t.inner_text("#mapKey")
                assert "Impaired waters" not in t.inner_text("#mapKey")
                screenshot(t,"border-key")
                t.evaluate("()=>{map.setView([41.88,-87.66],12,{animate:false})}")
                assert t.evaluate("coverage.join()==='IL' && $('mapKey').open")
                assert "MO cleanup" not in t.inner_text("#mapKey") and "IL Brownfields" in t.inner_text("#mapKey")
                t.evaluate("()=>{map.setView([34.05,-118.25],11,{animate:false})}")
                assert t.evaluate("coverage.join()==='CA' && !$('keyEntries').innerText.includes('IL Brownfields') && !$('keyEntries').innerText.includes('MO cleanup')")
                t.evaluate("()=>{let a=cleanup.rcra.find(x=>x[7]==='CA');map.setView([a[0],a[1]],12,{animate:false})}")
                assert t.evaluate("rcraPins.getLayers().length && !parcels.getLayers().length")
                t.click("#keyPrograms")
                t.select_option("#programFilter","rcra")
                sid=t.evaluate("localSites.rcra[0][3]")
                t.fill("#programSearch",sid)
                assert sid in t.inner_text("#programResults")
                assert "epa.gov/" in t.locator("#programResults a").first.get_attribute("href")
                t.locator("#programResults .locateBtn").first.click()
                t.click("#backReport")
                t.click("#card .x")
                t.evaluate("()=>{const a=cleanup.il_sites[0];map.setView([a[0],a[1]],13,{animate:false})}")
                assert t.evaluate("ilPins.getLayers().length && coverage.includes('IL')")
                t.evaluate("()=>{const a=cleanup.il_sites[0];radiusArea([a[0],a[1]],1)}")
                assert t.evaluate("selection.il_sites.length>0")
                t.wait_for_selector("#exportSelection:enabled",timeout=25000)
                with t.expect_download(timeout=10000) as il_export:
                    t.click("#exportSelection")
                ilrows=read_csv(il_export.value)
                assert any(r["Layer"]=="Illinois Brownfields" and "epa.illinois.gov" in r["Source"] for r in ilrows)
                assert t.evaluate("!$('sources').textContent.includes('stateFileLinks')")
                assert t.evaluate("!stateFileLinks(L.latLng(42.33,-83.05)).includes('Missouri')")
                assert t.evaluate("stateFileLinks(L.latLng(41.88,-87.66)).includes('Illinois')")
                t.evaluate("()=>{clearShape();history.replaceState(null,'','#stl');resetAll()}")
                checkpoint("Verified state coverage, moving key, CA and IL points and program links")
                assert not t.is_visible("#bar")
                t.click("#dates")
                assert t.is_visible("#start")
                t.keyboard.press("Escape")
                assert not t.is_visible("#bar")
                checkpoint("Imagery parent fallback and EPA line and area workflow")
                tiles="https://basemap.nationalmap.gov/**"
                t.unroute(tiles)
                t.evaluate("()=>{hide(); map.setView([38.64,-90.22],12,{animate:false})}")
                def parent(route):
                    if "/tile/11/" in route.request.url:
                        route.fulfill(body='<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><rect width="256" height="256" fill="#254154"/></svg>',content_type="image/svg+xml")
                    else:
                        route.abort()
                t.route(tiles,parent)
                t.evaluate("switchBase(true)")
                t.wait_for_function("()=>document.querySelectorAll('[data-quality=coarse] img[src*=USGSImageryOnly]').length>=4")
                assert t.evaluate("()=>[...document.querySelectorAll('[data-quality=coarse] img')].some(i=>i.style.width==='200%'&&i.style.left==='-100%')")
                t.unroute(tiles)
                t.route(tiles,lambda route:route.abort())
                t.evaluate("switchBase(false)")
                t.wait_for_function("()=>!$('tileStatus').hidden && $('tileStatus').textContent.includes('unavailable')")
                epa="https://gispub.epa.gov/arcgis/rest/services/OW/ATTAINS_Assessment/MapServer/**"
                backup="https://geopub.epa.gov/ArcGIS/rest/services/NEPAssist/Water/MapServer/**"
                hits=[]
                def water_rows(route):
                    hits.append(route.request.url)
                    area="/2/query" in route.request.url
                    info=dict(OBJECTID=22,organizationid='MDNR',assessmentunitidentifier='A2' if area else 'S1',assessmentunitname='Test basin' if area else 'Test creek',isimpaired='Y',state='MO',reportingcycle=2024,pathogens='Cause',mercury='Meeting Criteria',ecological_use='Not Supporting',waterbodyreportlink='https://mywaterway.epa.gov/waterbody-report/MDNR/S1/2024')
                    geometry={"rings":[[[-90.23,38.63],[-90.23,38.65],[-90.21,38.65],[-90.21,38.63],[-90.23,38.63]]]} if area else {"paths":[[[-90.32,38.64],[-90.12,38.64]]]}
                    rows=[dict(attributes=info,geometry=geometry)]
                    if 'returnGeometry=false' in route.request.url: rows=[dict(attributes=info)]
                    route.fulfill(headers={"Access-Control-Allow-Origin":"*"},json={"features":rows})
                t.route(epa,lambda route:route.abort())
                t.route(backup,water_rows)
                assert not hits and not t.is_checked("#impaired")
                t.click("#layerBtn")
                t.check("#impaired")
                t.wait_for_function("()=>$('streamStatus').textContent.includes('2 impaired')")
                t.click("#streamStatus")
                t.locator("#streamResults summary").filter(has_text='Test creek').click()
                assert "Pathogens" in t.inner_text("#streamResults") and "Mercury" not in t.inner_text("#streamResults")
                t.locator("#streamResults .streamFocus:visible").first.click()
                assert t.is_visible("#backReport")
                t.click("#backReport")
                t.click("#card .x")
                t.click("#layerBtn")
                t.click("#streamIndexBtn")
                t.select_option("#waterState","MO")
                t.locator("#stateUnits summary").filter(has_text='Test basin').click()
                t.locator("#stateUnits .streamFocus:visible").first.click()
                t.wait_for_selector("#backReport")
                assert "assessment area" in t.inner_text("#placeType")
                t.click("#backReport")
                t.click("#card .x")
                t.evaluate("()=>radiusArea([38.64,-90.22],1)")
                t.wait_for_selector("#areaWaterDetails")
                assert t.evaluate("selection.water.items.length===2")
                assert t.evaluate("!touchesLine(selection,[[-90.32,38.54],[-90.32,38.74],[-90.12,38.74]])")
                assert t.evaluate("parseWater({attributes:{isimpaired:'N'}},streamServices[0])===null")
                t.click("#areaWaterDetails summary")
                with t.expect_download(timeout=10000) as dl:
                    t.click("#waterGIS")
                import json
                lines=json.loads(dl.value.path().read_text())["features"]
                assert len(lines)==1 and lines[0]["geometry"]["type"]=="MultiLineString"
                with t.expect_download(timeout=10000) as dl:
                    t.click("#exportSelection")
                wr=read_csv(dl.value)
                assert len([r for r in wr if r['Layer'].startswith('EPA impaired')])==2
                t.get_by_role("button",name="Clear area",exact=True).click()
                t.unroute(epa)
                t.unroute(backup)
                t.evaluate("()=>{waterCache.clear();resetAll()}")
                assert not t.is_checked("#impaired") and t.evaluate("streams.getLayers().length===0")
                checkpoint("Both water geometry paths, report, export and alternate EPA endpoint passed")
                checkpoint("USGS overlay is off by default and resets after a failed request")
                assert not t.is_checked("#waterToggle")
                hydro=[]
                def intercept(route):
                    hydro.append(route.request.url)
                    route.abort()
                t.route("https://hydro.nationalmap.gov/**",intercept)
                t.evaluate("() => {map.setZoom(Math.max(12,map.getZoom()),{animate:false});syncWater()}")
                t.wait_for_timeout(450)
                assert not hydro
                t.evaluate("map.setZoom(10,{animate:false})")
                t.click("#layerBtn")
                t.check("#waterToggle")
                assert t.evaluate("map.getZoom()===10") and not hydro
                assert "Zoom in to view" in t.inner_text("#zoomAction")
                t.click("#zoomAction")
                assert t.evaluate("map.getZoom()>=11")
                t.wait_for_function("() => $('waterStatus').textContent.includes('unavailable')")
                assert len(hydro)==1 and "bboxSR=3857" in hydro[0]
                assert "3DHP_all" in hydro[0] and "show%3A50%2C60" in hydro[0]
                t.unroute("https://hydro.nationalmap.gov/**")
                t.unroute("https://basemap.nationalmap.gov/**")
                t.evaluate("syncWater()")
                t.wait_for_function("() => !$('waterStatus').textContent.startsWith('Loading')",timeout=18000)
                checkpoint("USGS layer: "+t.locator("#waterStatus").text_content())
                screenshot(t,"waterways")
                t.click("#layerBtn")
                t.uncheck("#waterToggle")
                t.click("#photoBtn")
                assert t.evaluate("basemap._url.includes('USGSImageryOnly')")
                t.check("#brown")
                t.wait_for_function("() => brownPins.getLayers().length>0")
                t.check("#moBounds")
                t.click("#layerBox .x")
                t.wait_for_function("() => parcels.getLayers().length>0")
                t.wait_for_selector("#scoreMain .metricHead")
                checkpoint("Tract measure, confidence bounds, and map return")
                assert t.evaluate("healthValue([2023,23.6])===76.4 && healthValue([2023,null])===null")
                assert t.evaluate("healthInterval([2023,23.6,'(21.2, 27)']).join(',')==='73,78.8'")
                assert t.evaluate("healthInterval([2023,23.6,'(26, 28)'])===null && healthMedian(1900)===null")
                assert t.evaluate("midpoint([55,62,63,90])===62.5 && midpoint([19,68,91])===68")
                assert t.evaluate("comparison(70,[68,74],{value:70}).includes('includes median')")
                assert t.evaluate("neighborhoodMarkup(null).includes('No health estimate')")
                assert t.evaluate("airCard([{observed:new Date().toISOString(),name:'Area',pollutant:'Ozone',aqi:105}]).includes('Why this air rating?')")
                t.click("#scoreMain .metricWhy summary")
                assert "confidence interval" in t.inner_text("#scoreMain")
                assert "measureid=GHLTH" in t.get_attribute("#scoreMain .metricLinks a:first-child","href")
                t.click("#scoreMain .traceTract")
                assert t.is_visible("#backReport") and t.evaluate("peekState.pin instanceof L.Polygon")
                assert not t.is_visible("#externalPlace")
                t.click("#backReport")
                assert not t.is_visible("#card")
                t.wait_for_selector("#scoreMain .metricHead")
                t.wait_for_timeout(1500)
                try:
                    t.wait_for_function("()=>document.querySelectorAll('.leaflet-tile img[src*=USGSImageryOnly]').length>=4",timeout=12000)
                    checkpoint("USGS imagery loaded %s visible tile images"%t.locator(".leaflet-tile img[src*=USGSImageryOnly]").count())
                except Exception: checkpoint("Live imagery unavailable")
                screenshot(t,"imagery-sites")
                t.evaluate("() => {brownPins.getLayers().find(m=>!m.getTooltip()?.options.permanent).fire('click')}")
                assert t.is_visible("#siteCheck")
                t.locator("#card .locateBtn").first.click()
                assert t.is_visible("#backReport") and t.evaluate("map.getZoom()===16")
                assert "query=" in t.get_attribute("#externalPlace","href")
                assert t.evaluate("map.distance(map.getCenter(),peekState.pin.getLatLng())<5")
                screenshot(t,"place-focus")
                t.click("#backReport")
                assert t.is_visible("#siteCheck")
                t.click("#card .x")
                t.click("#layerBtn")
                t.check("#superToggle")
                t.click("#layerBox .x")
                t.evaluate("() => {const a=cleanup.superfund[0];map.setView([a[0],a[1]],13,{animate:false});repaintSites();superPins.getLayers()[0].fire('click')}")
                assert "epa superfund" in t.inner_text("#card").lower() and "EPA ID" in t.inner_text("#card")
                t.locator("#card .locateBtn").first.click()
                assert t.is_visible("#placeName")
                t.click("#backReport")
                t.click("#card .x")
                t.route("https://basemap.nationalmap.gov/**",lambda route:route.abort())
                t.click("#reset")
                assert not t.is_checked("#waterToggle") and t.evaluate("!waterImage")
                t.wait_for_timeout(750)
                assert t.locator("#autoh .tract").count() == 0
                assert not t.locator("#recordDetails").evaluate("(el) => el.open")
                assert t.evaluate("mapMode")== "overview"
                assert t.evaluate("radius === null")
                assert t.evaluate("view.length > 0 && view.every(d => map.getBounds().contains(d.point))")
                assert "Visible map records" in t.locator("#overview").text_content()
                assert "Scanned" in t.locator("#scanStatus").text_content()
                assert t.evaluate("placeIndex.length") > 1000
                assert t.locator("#sourceRows .sourceRow").count() == 13
                assert t.evaluate("lastScan.rows === view.reduce((n,d)=>n+d.matches.length,0)")
                checkpoint("Draw, inspect and export custom selections")
                for kind in ["Circle","Square","Rectangle","Polygon"]:
                    t.click("#shapeBtn")
                    t.locator("#shapeChoices button").filter(has_text=kind).click()
                    rect=t.locator("#map").bounding_box()
                    x,y=rect['x']+rect['width']/2,rect['y']+rect['height']/2
                    if kind=="Polygon":
                        for a,b0 in [(-100,-80),(100,-80),(110,100),(-100,100)]:
                            t.mouse.click(x+a,y+b0)
                        t.click("#finishPen")
                    elif kind=="Rectangle":
                        t.mouse.click(x-108,y-63)
                        t.mouse.click(x+106,y+68)
                    else:
                        t.mouse.click(x,y)
                        t.mouse.click(x+102,y+40)
                    t.wait_for_selector("#exportSelection:enabled",timeout=25000)
                    assert t.evaluate("selection.kind")==kind and t.evaluate("selection.has([-90.22,38.64])")
                    assert not t.evaluate("selection.has([-85,41])")
                    if kind=="Rectangle":
                        assert t.evaluate("selection.xy.length===4 && selection.xy[0][0]===selection.xy[3][0] && selection.xy[0][1]===selection.xy[1][1]")
                        t.click("#areaHealth .metricWhy summary")
                        assert "middle estimate" in t.inner_text("#areaHealth")
                        t.click("#areaHealth .reviewTracts")
                        t.locator(".tractRow>summary").first.click()
                        t.locator("#tractList .traceTract").first.click()
                        assert t.is_visible("#backReport") and "census boundary" in t.inner_text("#placeType")
                        t.click("#backReport")
                        assert t.is_visible("#tractList")
                    if kind=="Polygon":
                        screenshot(t,"polygon-summary")
                        with t.expect_download(timeout=15000) as book:
                            t.click("#exportSelection")
                        data=read_csv(book.value)
                        assert len(data)>0 and any(row["Layer"]=="Brownfields" for row in data)
                        assert len([r for r in data if r["Layer"]=="RCRA corrective action"])==t.evaluate("selection.rcra.length")>0
                        assert len([r for r in data if r["Geographic scope"]=="Point inside"])==t.evaluate("selection.sites.reduce((n,d)=>n+d[7].length,0)")
                        assert all(len(r)==15 and None not in r and r["Source"].startswith("https") for r in data)
                        assert [r["Layer"] for r in data]==sorted(r["Layer"] for r in data)
                        t.click("#geoOptions summary")
                        with t.expect_download(timeout=15000) as gj:
                            t.click("#geoExport")
                        import json
                        coords=json.loads(gj.value.path().read_text())["geometry"]["coordinates"][0]
                        assert coords[0]==coords[-1] and len(coords)==5
                        with t.expect_download(timeout=15000) as points:
                            t.click("#pointExport")
                        fc=json.loads(points.value.path().read_text())
                        pts=[r for r in data if r["Latitude"] and r["Longitude"]]
                        assert fc["type"]=="FeatureCollection" and len(fc["features"])==len(pts)>0
                        for feature,row in zip(fc["features"],pts):
                            assert feature["geometry"]=={"type":"Point","coordinates":[float(row["Longitude"]),float(row["Latitude"])]}
                            assert feature["properties"]["layer"]==row["Layer"]
                        checkpoint(f"Export validated: {len(data)} CSV rows, {len(pts)} matching points, one closed polygon")
                        t.get_by_role("button",name="Full report",exact=True).click()
                        assert t.is_visible("#card .reportGroup")
                    t.get_by_role("button",name="Clear area",exact=True).click()
                checkpoint("Map group opens source summary without extra zoom")
                t.evaluate("() => { const group=marks.getLayers().find(m=>m.getTooltip()?.options.permanent); if(!group) throw Error('No grouped records in default map'); group.fire('click'); }")
                assert t.is_visible("#card")
                assert "Explore reported locations" in t.inner_text("#card")
                assert t.locator("#card .result").count() > 0
                assert t.is_visible("#clusterZoom")
                screenshot(t,"record-group")
                t.click("#card .x")
                checkpoint("Official AQI categories and progressive source details")
                assert t.evaluate("aqiCategory(50).label") == "Good"
                assert t.evaluate("aqiCategory(51).label") == "Moderate"
                assert t.evaluate("aqiCategory(151).label") == "Unhealthy"
                assert t.evaluate("aqiCategory(301).label") == "Hazardous"
                t.evaluate("""() => { const saved=airNow; airNow=[{name:'Test area',state:'MO',lat:38.64,lon:-90.22,aqi:154,pollutant:'PM2.5',observed:new Date().toISOString(),agency:'Test'}]; renderAQI(); window.restoreAQI=()=>{airNow=saved;renderAQI()}; }""")
                assert "Unhealthy" in t.inner_text("#aqiSummary")
                assert t.evaluate("aqiLayer.getLayers().length") == 1
                t.evaluate("() => { airNow[0].observed=new Date(Date.now()-5*3600000).toISOString();renderAQI(); }")
                assert "unavailable" in t.inner_text("#aqiSummary").lower()
                t.evaluate("restoreAQI()")
                t.click("#modeRecords")
                assert t.locator("#recordDetails").evaluate("(el) => el.open")
                assert t.is_visible("#overview") and "Visible map records" in t.inner_text("#overview")
                screenshot(t, "desktop-records")

                checkpoint("Export visible records")
                with t.expect_download(timeout=15000) as area:
                    t.click("#areaCSV")
                records = read_csv(area.value)
                assert records and all(r["Source"].startswith("https") for r in records)
                assert t.evaluate("view.reduce((n,d) => n+d.matches.length,0)") == len(records)
                checkpoint(f"Verified {len(records)} visible source rows")

                checkpoint("Pan to New York and return to St. Louis")
                # Do not return Leaflet’s large cyclic map object to Playwright.
                t.evaluate("() => { map.setView([40.71,-74.0],10,{animate:false}); }")
                assert t.evaluate("view.length > 0 && view.every(d=>map.getBounds().contains(d.point))")
                t.evaluate("() => { map.setView([38.64,-90.22],10,{animate:false}); }")
                assert t.evaluate("view.length > 0 && view.every(d=>map.getBounds().contains(d.point))")

                checkpoint("Offline city, county, ambiguous place and address-candidate navigation")
                t.fill("#q","Springfield")
                t.press("#q","Enter")
                assert t.locator(".place-result").count() > 1
                t.fill("#q","Detroit MI")
                t.press("#q","Enter")
                assert t.evaluate("Math.abs(map.getCenter().lat-42.33)<0.5")
                assert t.evaluate("Math.abs(map.getCenter().lng+83.05)<0.5")
                assert "detroit" in t.inner_text("#note").lower(), t.inner_text("#note")
                assert "detroit" in t.inner_text("#mapPlace").lower(), t.inner_text("#mapPlace")
                t.fill("#q","91, 181")
                t.press("#q","Enter")
                assert "Latitude must be" in t.inner_text("#note")
                t.fill("#q","Wayne County MI")
                t.press("#q","Enter")
                if t.locator(".place-result").count():
                    t.locator(".place-result").filter(has_text="Wayne").first.click()
                assert "wayne county" in t.inner_text("#note").lower(), t.inner_text("#note")
                # Contract test only: live service availability is tested separately.
                t.route("https://geocoding.geo.census.gov/**",lambda route:route.fulfill(headers={"Access-Control-Allow-Origin":"*"},json={"result":{"addressMatches":[{"matchedAddress":"Test address, Detroit, MI","coordinates":{"x":-83.05,"y":42.33}},{"matchedAddress":"Alternate match, Detroit, MI","coordinates":{"x":-83.06,"y":42.34}}]}}))
                t.fill("#q","100 fictional street, Detroit, MI")
                t.press("#q","Enter")
                t.click("#onlineLookup")
                t.wait_for_selector(".place-result")
                assert t.locator(".place-result").count() == 2
                t.locator(".place-result").first.click()
                assert abs(t.evaluate("map.getCenter().lat")-42.33)<.02
                t.evaluate("() => { map.setView([38.64,-90.22],10,{animate:false}); }")
                t.evaluate("hide()")
                checkpoint("Air concentration bubbles")
                t.select_option("#airMetric","pm25")
                t.select_option("#airYear","2024")
                assert t.evaluate("airLayer.getLayers().length")>0
                assert "not spread" in t.inner_text("#airLegend")
                t.select_option("#airMetric","")
                checkpoint("Theme and city-scale regional health markers")
                assert t.locator("body.dark").count()
                t.click("#theme")
                assert not t.locator("body.dark").count()
                t.click("#theme")
                t.click("#modeHealth")
                t.select_option("#metric", "0")
                assert t.evaluate("shade.getLayers().length") > 0
                screenshot(t, "dark")

                t.click("#modeRecords")
                checkpoint("ZIP navigation, substance filter and source detail")
                t.fill("#q", "63125")
                t.press("#q", "Enter")
                t.fill("#sub", "benzene")
                t.locator(".result").filter(has_text="Jd Streett").first.click()
                assert t.is_visible("#fullReport") and not t.is_visible("#trinfo")
                t.select_option("#radiusChoice","5")
                assert t.evaluate("rangeMiles") == 5
                screenshot(t,"quick-record")
                t.click("#fullReport")
                assert t.is_visible("#evidence")
                t.wait_for_selector("#trinfo .tract")
                screenshot(t, "source")
                checkpoint("Optional distance guide")
                t.select_option("#contextDistance", "1")
                assert abs(t.evaluate("contextRing.getRadius()") - 1609.344) < .01
                t.select_option("#contextDistance", "0")
                assert t.evaluate("contextRing===null")

                checkpoint("Filtered source CSV")
                t.click("#card .green")
                t.click("#viewerLocate")
                assert t.is_visible("#placeBar")
                t.click("#backReport")
                assert t.is_visible("#viewerBox")
                t.fill("#vq", "2023")
                assert t.locator("body.dark").count()
                with t.expect_download(timeout=15000) as dl:
                    t.click("#csvBtn")
                rows = read_csv(dl.value)
                assert len(rows) == 1 and rows[0]["Year"] == "2023" and rows[0]["Chemical"] == "Benzene"
                assert rows[0]["Source"].startswith("https")
                t.fill("#vq", "zzzzzzz")
                assert t.is_disabled("#csvBtn")
                t.keyboard.press("Escape")
                t.click("#reset")

                checkpoint("Mobile layout and health panel")
                t.set_viewport_size({"width": 390, "height": 844})
                t.wait_for_timeout(350)
                screenshot(t, "mobile-map")
                t.click("#shapeBtn")
                t.locator("#shapeChoices button").filter(has_text="Square").click()
                t.mouse.click(180,380)
                t.mouse.click(245,425)
                t.wait_for_selector("#exportSelection:enabled")
                screenshot(t,"mobile-area")
                t.get_by_role("button",name="Clear area",exact=True).click()
                t.click("#mobile")
                assert t.evaluate("""() => { const r=document.querySelector(".leaflet-control-zoom").getBoundingClientRect(); return Boolean(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest("#side")); }"""), "Map controls cover mobile search panel"
                t.fill("#q","Detroit")
                screenshot(t, "mobile-search")
                assert t.locator(".place-result").count()>0
                t.locator(".place-result").filter(has_text="Detroit, MI").first.click()
                assert not t.is_visible("#side")
                assert "detroit" in t.inner_text("#mapPlace").lower()
                assert t.is_visible("#fullReport")
                assert t.evaluate("() => {const r=$('fullReport').getBoundingClientRect();return r.bottom<=innerHeight && r.width>160}")
                t.wait_for_selector("#scoreQuick .metricHead")
                screenshot(t,"mobile-quick")
                t.click("#scoreQuick .metricWhy summary")
                assert "confidence interval" in t.inner_text("#scoreQuick")
                screenshot(t,"mobile-why")
                t.click("#scoreQuick .traceTract")
                assert t.is_visible("#backReport") and not t.is_visible("#externalPlace")
                t.click("#backReport")
                assert t.locator("#scoreQuick .metricWhy p").first.is_visible()
                t.click("#scoreQuick .metricWhy summary")
                t.locator("#quickLabel .locateBtn").click()
                assert t.is_visible("#backReport")
                screenshot(t,"mobile-locate")
                t.click("#backReport")
                assert t.is_visible("#fullReport")
                t.click("#fullReport")
                assert t.is_visible("#evidence")
                t.click("#card .x")
                t.click("#modeHealth")
                t.click("#mobileHealth")
                t.wait_for_function("() => !!document.querySelector('#trinfo')?.textContent",timeout=15000)
                assert t.is_visible("#card")
                assert "Area health" in t.inner_text("#card")
                screenshot(t, "mobile-health")
                assert not errors, errors
                t.click("#card .x")
                t.click("#modeOverview")
                t.click("#shapeBtn")
                t.click("#centerRadius")
                t.select_option("#radiusChoice","3")
                t.click("#useRadius")
                t.wait_for_selector("#exportSelection:enabled")
                assert t.evaluate("selection.caption==='3 mi radius' && selection.kind==='Circle'")
                assert t.evaluate("Math.abs(map.distance(quickState.p,selection.ll[0])-3*1609.344)<.1")
                assert "CDC PLACES" in t.inner_text("#areaHealth")
                assert t.locator("#areaHealth .metricHead strong").evaluate("(el)=>el.offsetHeight<parseFloat(getComputedStyle(el).lineHeight)*1.2")
                assert t.locator("#areaHealth .metricHead").evaluate("(el)=>el.scrollWidth<=el.clientWidth+1")
                screenshot(t,"radius-check")
                checkpoint("Check feed integrity, deferred installation and offline behavior")
                import json, gzip, hashlib, datetime as dt
                later=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(minutes=5)).isoformat()
                old_air=t.evaluate("airNow[0].name")
                assert t.evaluate("!checking && !waiting")
                rows=t.evaluate("airNow.slice(0,60)")
                for row in rows:
                    row.update(name="Fixture area",observed=later)
                meta={"checkedAt":later,"importedAt":later,"summary":"Fixture"}
                sample={"schema":1,"rows":rows,"latest":later,"status":meta}
                center=t.evaluate("[quickState.p.lat,quickState.p.lng]")
                payload=json.dumps([[*center,"Fixture property","111","ACRES property","","","MI"],
                                    [center[0]+0.08,center[1],"Outside","112","ACRES property","","","MI"]]).encode()
                digest=hashlib.sha256(payload).hexdigest()
                daily={"schema":1,"hashes":{"brownfields":digest},"status":{"nci":{"checkedAt":later},"brownfields":meta}}
                t.unroute(feed+"**")
                def publish(route):
                    path=route.request.url.split("/")[-1]
                    body=gzip.compress(payload) if path.startswith("brownfields.gz") else json.dumps(sample if path=="air.json" else daily)
                    route.fulfill(body=body,headers={"Access-Control-Allow-Origin":"*"})
                t.route(feed+"**",publish)
                t.evaluate("checkFeeds(true)")
                assert t.evaluate("!!waiting") and t.evaluate("airNow[0].name")==old_air
                t.click("#card .x")
                t.wait_for_function("airNow[0].name==='Fixture area' && !waiting")
                assert t.evaluate("cleanup.brownfields[0][2]==='Fixture property'"),t.text_content("#syncText")
                assert t.evaluate("selection.brown.length===1 && selection.brown[0][3]==='111'")
                assert t.evaluate("readPublic('brownfields.gz','bad').then(()=>false,()=>true)")
                t.unroute(feed+"**")
                t.route(feed+"**",lambda route: route.abort())
                t.evaluate("checkFeeds(true)")
                assert t.evaluate("airNow[0].name==='Fixture area'") and "saved data" in t.inner_text("#syncText")
                assert not errors,errors
                t.get_by_role("button",name="My area",exact=True).click()
                t.get_by_role("button",name="Clear area",exact=True).click()
                checkpoint("All browser regression checks passed")
                # Restore real records before producing visual evidence.
                t.evaluate("async()=>{const saved=await originalUpdates();workingData=saved;sourceMeta=saved.status;applySecondary(saved);renderSourceStatus();render()}")
                t.unroute(feed+"**")
                if os.getenv("ENVIROTRACE_SCREENSHOTS")=="1":
                    status=t.evaluate("""async()=>{try{
                        const a=validateAir(await readPublic('air.json'))
                        return a.rows.length+' valid AirNow areas via public endpoint'
                    }catch(e){return 'Public feed diagnostic '+e.message}}""")
                    checkpoint(status)
                # Optional real-basemap design evidence. Network tile failures do not
                # invalidate the deterministic functional regression.
                if os.getenv("ENVIROTRACE_SCREENSHOTS") == "1":
                    t.evaluate("() => { hide();setMapMode('overview'); }")
                    t.unroute("https://basemap.nationalmap.gov/**")
                    t.evaluate("() => { basemap.redraw(); }")
                    try:
                        t.wait_for_function("() => [...document.querySelectorAll('.leaflet-tile img')].filter(i=>i.complete&&i.naturalWidth>0).length>=4",timeout=12000)
                        screenshot(t,"mobile-basemap")
                        t.set_viewport_size({"width":1440,"height":940})
                        t.wait_for_function("() => [...document.querySelectorAll('.leaflet-tile img')].filter(i=>i.complete&&i.naturalWidth>0).length>=4",timeout=12000)
                        screenshot(t,"desktop-basemap")
                    except Exception as e:
                        checkpoint("Live basemap screenshot unavailable")
                    t.set_viewport_size({"width":1440,"height":940})
                    t.evaluate("streamExample()")
                    t.wait_for_function("()=>!$('streamStatus').disabled",timeout=23000)
                    checkpoint("Live water overlay "+t.inner_text("#streamStatus"))
                    screenshot(t,"water-example")
                    if t.evaluate("streams.getLayers().length"):
                        t.click("#streamStatus")
                        t.locator("#streamResults summary").first.click()
                        screenshot(t,"water-details")
                        t.click("#card .x")
                    t.set_viewport_size({"width":390,"height":844})
                    t.wait_for_timeout(1100)
                    t.wait_for_function("()=>!$('streamStatus').disabled",timeout=23000)
                    screenshot(t,"mobile-water")
                    t.evaluate("nationalStreams()")
                    t.select_option("#waterState","FL")
                    t.wait_for_function("()=>!$('stateWaterResults').textContent.includes('Checking')",timeout=31000)
                    checkpoint("Florida state browser "+t.inner_text("#stateWaterResults")[:115])
                    screenshot(t,"mobile-index")
                    t.click("#card .x")
                    t.evaluate("()=>{cleanupExample()}")
                    t.wait_for_timeout(1200)
                    t.click("#layerBtn")
                    assert t.evaluate("$('layerBox').scrollWidth<=$('layerBox').clientWidth+1")
                    screenshot(t,"mobile-programs")
                    t.click("#layerBox .x")
                    t.locator("#mapKey > summary").click()
                    screenshot(t,"mobile-key")
                    t.locator("#mapKey > summary").click()
                    t.click("#siteStatus")
                    assert t.is_visible("#programSearch")
                    screenshot(t,"mobile-directory")
                    t.click("#card .x")
                    t.click("#usView")
                    assert t.evaluate("map.getZoom()<7 && coverage.length>40")
                    t.wait_for_timeout(1800)
                    screenshot(t,"mobile-us")
                    for width in [320,360,375,390,412,430,768,390]:
                        t.set_viewport_size({"width":width,"height":844})
                        assert t.evaluate("document.querySelector('header').scrollWidth<=innerWidth+1 && $('sourcesBtn').getBoundingClientRect().right<=innerWidth"),width
                    t.click("#sourcesBtn")
                    assert t.evaluate("$('infoScroll').scrollWidth<=$('infoScroll').clientWidth+1")
                    screenshot(t,"mobile-sources")
                    t.click("#tabPolicy")
                    screenshot(t,"mobile-terms")
                    t.click("#tabAbout")
                    screenshot(t,"mobile-about")
                    t.click("#sources .x")
                    t.click("#mobileHealth")
                    assert t.evaluate("airFocus")
                    screenshot(t,"mobile-air")
                    t.set_viewport_size({"width":1440,"height":940})
                    t.evaluate("()=>{home()}")
                    t.wait_for_timeout(2200)
                    screenshot(t,"desktop-us")
                    assert not errors,errors
            except Exception:
                screenshot(t, "failure-diagnostic")
                raise
            finally:
                b.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
