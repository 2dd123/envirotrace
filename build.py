from pathlib import Path
import base64
import gzip
import json

s=Path('v5.template').read_text()
for tag,f in [('TRACT_PACK','tracts'),('EXTRA_DATA','extra'),('LEAFJS','leaflet.js'),('LEAFCSS','leaflet.css'),('LICENSE_TEXT','license'),('PAYLOAD','multi')]:
    s=s.replace(tag,Path(f).read_text())
updates=Path('source_updates.json')
payload=updates.read_bytes() if updates.exists() else b'{}'
json.loads(payload)
s=s.replace('SOURCE_UPDATES',base64.b64encode(gzip.compress(payload,mtime=0)).decode())
Path('EnviroTrace-v5.html').write_text(s)
