"""Check availability and schema of official cleanup datasets before enabling imports."""
import json, sqlite3, io, zipfile, tempfile, urllib.parse
from refresh_sources import fetch
from pathlib import Path

def check():
    params=urllib.parse.urlencode(dict(where="OBJECTID>0",orderByFields="OBJECTID ASC",outFields="OBJECTID,IEPAID,SiteName,SiteActive,SiteCity",outSR=4326,resultRecordCount=2,f="json"))
    url="https://geoservices.epa.illinois.gov/arcgis/rest/services/Land/SrpSites/MapServer/0/query?"
    try:
        print("Illinois EPA",json.loads(fetch(url+params)).get('features'))
        print("Illinois count",fetch(url+"where=1%3D1&returnCountOnly=true&f=json")[:160])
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
            for name, in db.execute("select table_name from gpkg_contents"):
                q='"'+name.replace('"','""')+'"'
                count=db.execute('select count(*) from '+q).fetchone()
                cursor=db.execute('select * from '+q+' limit 1')
                row=cursor.fetchone()
                print("CIMC", name,count,{col[0]:str(val)[:135] for col,val in zip(cursor.description,row or []) if not isinstance(val,bytes)})
                for col in cursor.description:
                    if col[0].lower() in ('program','site_type','pgm_sys_acrnm','program_name','program_type','pgm_sys','pgm'):
                        print(db.execute('select "'+col[0]+'",count(*) from '+q+' group by 1 limit 20').fetchall())

if __name__=="__main__": check()
