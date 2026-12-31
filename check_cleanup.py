"""Check availability and schema of official cleanup datasets before enabling imports."""
import json, sqlite3, io, zipfile, tempfile, urllib.parse
from refresh_sources import fetch
from pathlib import Path

def check():
    layer="https://geoservices.epa.illinois.gov/arcgis/rest/services/Land/BrownfieldsService/MapServer/0/query?"
    params=urllib.parse.urlencode(dict(where="OBJECTID>0",orderByFields="OBJECTID ASC",outFields="OBJECTID,IEPA_ID,Property_Name,ACRES_ID_,Contaminant,Completion",outSR=4326,resultRecordCount=1000,f="json"))
    try:
        data=json.loads(fetch(layer+params))
        print("Illinois",data.get("error"),len(data.get("features",[])),data.get("exceededTransferLimit"))
        print("IL sample",data.get("features",[])[:2])
        print("IL total",fetch(layer+"where=1%3D1&returnCountOnly=true&f=json")[:150])
    except Exception as e: print("Illinois",e)
    data=fetch("https://dmap-prod-oms-edc.s3.amazonaws.com/OLEM/OLEM-OPM/cimc_export.gpkg.zip")
    print("EPA",len(data))
    with tempfile.TemporaryDirectory() as td,zipfile.ZipFile(io.BytesIO(data)) as z:
        print(z.namelist()[:10])
        info=next(f for f in z.infolist() if f.filename.endswith(".gpkg") and f.file_size<500000000)
        path=Path(td)/"sites.gpkg"
        path.write_bytes(z.read(info))
        with sqlite3.connect(path.as_uri()+"?immutable=1",uri=True) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            print("EPA state counts",db.execute("select STATE_CODE,count(distinct RCRA_HANDLER_ID) from cimc_all_sites where RCRA_GPRA_CA='Y' group by 1").fetchall())
            print("EPA status",db.execute("select RCRA_CURRENT_IND,RCRA_REMEDY_COMPLT_IND,RCRA_GPRA_CA,count(*),count(distinct RCRA_HANDLER_ID) from cimc_all_sites where RCRA_HANDLER_ID<>'' group by 1,2,3").fetchall())
            print("EPA profile",db.execute("select RCRA_HANDLER_ID,RCRA_DRUPAL_SITE_NODEID from cimc_all_sites where RCRA_GPRA_CA='Y' limit 3").fetchall())
            url=db.execute("select RCRA_DRUPAL_SITE_NODEID from cimc_all_sites where RCRA_GPRA_CA='Y' and RCRA_DRUPAL_SITE_NODEID like 'https://cimc.epa.gov/%' limit 1").fetchone()[0]
            try: print("Profile bytes",len(fetch(url)))
            except Exception as e: print("Profile",e)

if __name__=="__main__": check()
