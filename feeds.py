"""Publish only public observations, never searches or credentials."""
import base64
import datetime as dt
import gzip
import hashlib
import json
import sys
from pathlib import Path
from refresh_sources import atomic, refresh_one

root = Path(__file__).resolve().parent
out = root / 'feeds'
layers = ('general','mo_sites','rcra','il_sites','superfund','brownfields','noaa','aqs','tri','cdc','cdc_context')

def air(rows, status, path):
    if len(rows) < 50 or not status.get('importedAt'):
        raise ValueError("Missing validated AirNow import")
    latest = max(r['observed'] for r in rows)
    if path.exists() and json.loads(path.read_bytes())['latest'] > latest:
        raise ValueError('AirNow timestamp regression')
    atomic(path,dict(schema=1,latest=latest,rows=rows,status=status))

def hourly():
    states=json.loads(gzip.decompress(base64.b64decode((root/'multi').read_bytes())))[0]
    rows,status=refresh_one('airnow',[],states,dt.datetime.now(dt.timezone.utc).year)
    air(rows,status,out/'air.json')

def daily(data):
    manifest=dict(schema=1,status=data['status'],hashes={})
    for key in layers:
        if not data.get(key): continue
        raw=json.dumps(data[key],ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        digest=hashlib.sha256(raw).hexdigest()
        path=out/(key+'.gz')
        if not path.exists() or gzip.decompress(path.read_bytes()) != raw:
            path.write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
        assert hashlib.sha256(gzip.decompress(path.read_bytes())).hexdigest()==digest
        manifest['hashes'][key]=digest
    atomic(out/'index.json',manifest)
    if not (out/'air.json').exists() and data.get('airnow'):
        air(data['airnow'],data['status']['airnow'],out/'air.json')
    return manifest

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    if '--air' in sys.argv: hourly()
    else: daily(json.loads((root/'source_updates.json').read_bytes()))
