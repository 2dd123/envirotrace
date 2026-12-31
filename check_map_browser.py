"""Live smoke test. Run outside the offline test's request interception."""
from collections import Counter
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

# Serve the preview as separate scripts, using the same partition as the private site.
site = Path("tile-check")
site.mkdir(exist_ok=True)
html = Path("EnviroTrace-v5.html").read_text()
a = html.index("<script>", html.index("</script>")+9)
b = html.index("</script>", a)
lines = html[a+8:b].splitlines(keepends=True)
n = next(i for i, line in enumerate(lines) if line.startswith("const tracts="))
tags = ""
for name, body in [("app-core", "".join(lines[:n])), ("tract-data", lines[n]), ("app-ui", "".join(lines[n+1:]))]:
    (site / (name+".js")).write_text(body)
    tags += f'<script src="./{name}.js"></script>'
(site / "index.html").write_text(html[:a]+tags+html[b+9:])
http = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=site))
Thread(target=http.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{http.server_port}/"
errors = []
with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    for width, height, anchor in [(390,844,"#streams"), (1440,940,"")]:
        ctx = browser.new_context(viewport={"width": width, "height":height}, has_touch=width<500)
        tab = ctx.new_page()
        codes = Counter()
        tab.on("response", lambda r: codes.update([r.status]) if "basemap.nationalmap.gov" in r.url else None)
        tab.on("pageerror", lambda error: errors.append(str(error)[:180]))
        tab.goto(base+anchor, wait_until="domcontentloaded")
        for step, photo in enumerate([bool(anchor), not anchor]):
            kind = "USGSImageryOnly" if photo else "USGSTopo"
            if step:
                tab.locator("#layerBtn").click()
                tab.locator("#photoBtn" if photo else "#streetBtn").click()
                if tab.locator("#layerBox").is_visible():
                    tab.locator("#layerBox .x").click()
            try:
                tab.wait_for_function("""kind => {
                  const v = Object.values(basemap._tiles).filter(t=>t.current && t.coords.z===basemap._tileZoom)
                  return v.length>=4 && v.every(t=>t.el.dataset.quality && (t.el.dataset.quality==='missing'||t.el.querySelector('img')?.src.includes(kind)))
                }""",arg=kind, timeout=23000)
                if anchor:
                    tab.wait_for_function("()=>!$('streamStatus').disabled",timeout=23000)
            except Exception as ex:
                print(str(ex)[:120])
            tab.wait_for_timeout(800)
            counts = tab.evaluate("""kind => Object.values(basemap._tiles).filter(t=>t.current && t.coords.z===basemap._tileZoom).map(t=>t.el.querySelector('img')?.src.includes(kind)?t.el.dataset.quality:'missing')""",kind)
            print("[Tile check]",width,kind,Counter(counts),dict(codes),tab.inner_text("#streamStatus")[:70],flush=True)
            tab.screenshot(path=f"tile-{width}-{kind}.png",timeout=10000)
            if len(counts)<4 or "missing" in counts:
                errors.append(f"{width} {kind}: incomplete")
            codes.clear()
        ctx.close()
    browser.close()
http.shutdown()
assert not errors, errors
