from pathlib import Path
import base64
import gzip
import json

s=Path('v5.template').read_text()
for tag,f in [('TRACT_PACK','tracts'),('EXTRA_DATA','extra'),('LEAFJS','leaflet.js'),('LEAFCSS','leaflet.css'),('LICENSE_TEXT','license'),('PAYLOAD','multi')]:
    s=s.replace(tag,Path(f).read_text())
updates=Path('source_updates.json')
payload=updates.read_bytes() if updates.exists() else b'{}'
import feeds
feeds.out.mkdir(exist_ok=True)
manifest=feeds.daily(json.loads(payload))
s=s.replace('MAP_GUIDE',Path('guide.js').read_text())
s=s.replace('REGION_JS',Path('regions.js').read_text())
s=s.replace('MAP_EXTENSIONS',Path('map-tools.js').read_text())
s=s.replace('SYNC_SCRIPT',Path('sync.js').read_text().replace('FEED_HASHES',json.dumps(manifest['hashes'])))
s=s.replace('SOURCE_UPDATES',base64.b64encode(gzip.compress(payload,mtime=0)).decode())
Path('EnviroTrace-v5.html').write_text(s)
