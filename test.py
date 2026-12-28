import csv,shutil
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import threading
h=ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler);threading.Thread(target=h.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);t=b.new_page(ignore_https_errors=True,viewport={'width':1440,'height':940})
 t.set_default_timeout(20000);t.on('pageerror',lambda e:print(str(e)[:220]))
 t.goto('http://127.0.0.1:'+str(h.server_port)+'/EnviroTrace-v5.html',wait_until='domcontentloaded',timeout=30000)
 t.wait_for_selector('#autot .tract',timeout=15000);print(t.inner_text('#autoh'));t.wait_for_timeout(1200);t.screenshot(path='/tmp/l3.jpg')
 with t.expect_download() as area: t.click('#areaCSV')
 with open(area.value.path(),encoding='utf-8-sig') as f: records=list(csv.DictReader(f))
 assert records and all(r['Source'].startswith('https') for r in records)
 assert t.evaluate('view.every(d=>map.getBounds().contains(d.point))')
 assert t.evaluate('radius===null')
 t.evaluate('map.setView([40.71,-74.0],10,{animate:false})')
 assert t.evaluate('view.every(d=>map.getBounds().contains(d.point))')
 t.evaluate('map.setView([38.64,-90.22],10,{animate:false})')
 print('Verified visible rows',len(records))
 assert 'Visible map records' in t.inner_text('#overview')
 t.click('#theme');t.select_option('#metric','0');t.wait_for_timeout(500);assert t.evaluate('shade.getLayers().length') > 0;t.screenshot(path='/tmp/d3.jpg')
 t.fill('#q','63125');t.press('#q','Enter');t.fill('#sub','benzene');t.locator('.result').first.click();t.wait_for_selector('#trinfo .tract');print(t.inner_text('#card')[:535]);t.screenshot(path='/tmp/c3.jpg')
 t.select_option('#contextDistance','1');assert abs(t.evaluate('contextRing.getRadius()')-1609.344)<.01
 t.select_option('#contextDistance','0');assert t.evaluate('contextRing===null')
 t.click('#card .green');t.fill('#vq','2023');print(t.inner_text('#vbody')[:120]);assert t.locator('body.dark').count()
 with t.expect_download() as dl: t.click('#csvBtn')
 with open(dl.value.path(),encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
 assert len(rows)==1 and rows[0]['Year']=='2023' and rows[0]['Chemical']=='Benzene' and rows[0]['Source'].startswith('https')
 t.fill('#vq','zzzzzzz')
 assert t.is_disabled('#csvBtn')
 t.keyboard.press('Escape');t.click('#reset')
 t.set_viewport_size({'width':390,'height':844});t.wait_for_timeout(600);t.screenshot(path='/tmp/p3.jpg');t.click('#mobileHealth');print(t.inner_text('#card')[:140]);b.close()
