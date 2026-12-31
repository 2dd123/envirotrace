"""Check availability and schema of official cleanup datasets before enabling imports."""
import json, sqlite3, io, zipfile, tempfile, urllib.parse
from refresh_sources import fetch
from pathlib import Path

def check():
    params=urllib.parse.urlencode(dict(where="OBJECTID>0",orderByFields="OBJECTID ASC",outFields="OBJECTID,IEPAID,SiteName,SiteActive,SiteCity",outSR=4326,resultRecordCount=2,f="json"))
    il="https://geoservices.epa.illinois.gov/arcgis/rest/services/"
    for route in ["Environmental", "Environmental/IEPA_BOL_SiteRemediationProgram/MapServer","Land","Land/SrpSites/MapServer"]:
        try:
            service=il+route
            desc=json.loads(fetch(service+"?f=json"))
            print("IL schema",route,desc.get("error",desc.get("services",desc.get("layers"))) )
            for layer in desc.get("layers",[])[:4]:
                url=service+"/"+str(layer["id"])+"/query?"
                print("IL rows",json.loads(fetch(url+params)).get("features"))
                print("IL total",fetch(url+"where=1%3D1&returnCountOnly=true&f=json")[:140])
                query=urllib.parse.urlencode(dict(where="1=1",outFields="*",outSR=4326,resultRecordCount=1,f="json"))
                data=json.loads(fetch(url+query))
                print("IL fields",[a["name"] for a in data.get("fields",[])][:44],data.get("error"))
        except Exception as e: print("IL",e)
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
