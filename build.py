"""Generate a portable HTML file and a lighter, same-origin web edition."""
from pathlib import Path
import base64
import gzip
import json
import hashlib
import feeds

web = Path("web")
(web / "data").mkdir(exist_ok=True, parents=True)
feeds.out.mkdir(exist_ok=True)
payload = Path("source_updates.json").read_bytes()
manifest = feeds.daily(json.loads(payload))
template = Path("v5.template").read_text()
for tag, f in [("LEAFJS","leaflet.js"), ("LEAFCSS","leaflet.css"), ("LICENSE_TEXT","license"),
               ("MAP_GUIDE","guide.js"), ("REGION_JS","regions.js"), ("MAP_EXTENSIONS","map-tools.js"),
               ("PLACE_BRIEFS","brief.js"), ("SYNC_SCRIPT","sync.js")]:
    template = template.replace(tag, Path(f).read_text())
template = template.replace("FEED_HASHES", json.dumps(manifest["hashes"]))
data = {"EXTRA_DATA": ("counties", base64.b64decode(Path("extra").read_text())),
        "PAYLOAD": ("history", base64.b64decode(Path("multi").read_text())),
        "SOURCE_UPDATES": ("updates", gzip.compress(payload,mtime=0)),
        "GAZETTEER_DATA": ("places", gzip.compress(Path("census_points.json").read_bytes(),mtime=0))}
tracts = json.loads(Path("tracts").read_text())
regions = {}
for gid, encoded in tracts.items():
    regions.setdefault(gid[:2], {})[gid] = encoded
assert len(regions) >= 51 and len(tracts) > 3000


def asset(name, body, extension):
    short = hashlib.sha256(body).hexdigest()[:12]
    path = f"data/{name}-{short}.{extension}"
    (web / path).write_bytes(body)
    return "./" + path


def compact(obj):
    return json.dumps(obj, separators=(",", ":"))


portable = template.replace("TRACT_PACK", compact(tracts))
bundle_index = {gid: True for gid in tracts}
urls = {state: asset("tracts-" + state, compact(rows).encode(), "json") for state, rows in regions.items()}
portable = portable.replace("TRACT_URLS", "null")
app = template.replace("TRACT_PACK", compact(bundle_index)).replace("TRACT_URLS", compact(urls))
for tag, (name, body) in data.items():
    assert template.count(tag) == 1, tag
    portable = portable.replace(tag, base64.b64encode(body).decode("ascii"))
    app = app.replace(tag, asset(name, body, "bin"))
Path("EnviroTrace-v5.html").write_text(portable)
(web / "index.html").write_text(app)
startup = len(app.encode()) + sum(len(b) for _, b in data.values())
print("Web startup",startup,"bytes. Portable",len(portable.encode()),"bytes.",len(urls),"tract files")
assert startup < len(portable.encode()) * .55
