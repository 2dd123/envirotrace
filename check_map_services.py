"""Optional live diagnostics for public map data availability and schema."""
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen, Request
from urllib.parse import urlencode
import json

bbox = '-90.38,38.50,-90.10,38.78'
def check(url):
    try:
        with urlopen(Request(url,headers={'Origin':'https://localhost'}),timeout=18) as r:
            body=r.read(4500000)
            label=url.split('?')[0]
            if 'tile/' in label:
                assert body.startswith((b'\x89PNG',b'\xff\xd8'))
                print(label, r.status, 'image',len(body))
            else:
                data=json.loads(body)
                rows=data.get('features',[])
                print(label,r.status,'CORS',r.headers.get('Access-Control-Allow-Origin'),len(body),'bytes',len(rows),'rows',data.get('error',''))
                assert rows
                props=[{k.lower():v for k,v in row['attributes'].items() if v is not None} for row in rows]
                print(label,'example',json.dumps(props[0])[:1500])
                print(label,'categories',sorted({str(a[k]) for a in props for k in ['pathogens','metals_other_than_mercury','mercury','nutrients','recreation_use','ecological_use','sediment'] if k in a}))
                assert all(x['isimpaired']=='Y' for x in props)
            return True
    except Exception as e:
        print('Unavailable',url.split('?')[0],type(e).__name__,str(e)[:160])
        return False

if __name__=='__main__':
    params=urlencode(dict(where="isimpaired='Y'",geometry=bbox,inSR=4326,geometryType='esriGeometryEnvelope',spatialRel='esriSpatialRelIntersects',outFields='*',outSR=4326,geometryPrecision=5,maxAllowableOffset=0.00015,resultRecordCount=200,f='json'))
    urls=[s+'/1/query?'+params for s in ['https://gispub.epa.gov/arcgis/rest/services/OW/ATTAINS_Assessment/MapServer','https://geopub.epa.gov/ArcGIS/rest/services/NEPAssist/Water/MapServer']]
    urls+=['https://basemap.nationalmap.gov/arcgis/rest/services/'+s+'/MapServer/tile/11/785/510' for s in ['USGSImageryOnly','USGSImageryTopo','USGSTopo']]
    with ThreadPoolExecutor(5) as pool:
        ok=list(pool.map(check,urls))
    if not (any(ok[:2]) and any(ok[2:4])):
        raise SystemExit('Check available map sources')
