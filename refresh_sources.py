"""Refresh official public source files without replacing a good snapshot on failure.

NOAA response records, EPA annual TRI/AQS files, and CDC PLACES tract estimates.
County incidence is checked for availability only; its registry extract remains pinned.
The reported years are not the date an environmental exposure occurred.
"""
from __future__ import annotations
import base64
import csv
import datetime as dt
import gzip
import io
import json
import math
import re
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAX_DOWNLOAD = 180 * 1024 * 1024
NOAA = "https://incidentnews.noaa.gov/raw/incidents.csv"
AQS = "https://aqs.epa.gov/aqsweb/airdata/annual_conc_by_monitor_{}.zip"
TRI = "https://data.epa.gov/efservice/downloads/tri/mv_tri_basic_download/{}_US/csv"
CDC = "https://data.cdc.gov/resource/cwsq-ngmh.json"
CDC_PAGE = "https://data.cdc.gov/d/cwsq-ngmh"
NCI = "https://statecancerprofiles.cancer.gov/incidencerates/"
AIRNOW = "https://files.airnowtech.org/airnow/today/reportingarea.dat"
PARAMETERS = {"88101", "44201", "42401", "42101", "42602", "45201"}


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def fetch(url, limit=MAX_DOWNLOAD):
    request = urllib.request.Request(url, headers={"User-Agent": "EnviroTrace/9 public-data-refresh (https://github.com/2dd123/envirotrace)", "Accept": "*/*"})
    with urllib.request.urlopen(request, timeout=35) as response:
        if response.geturl().split(":")[0] != "https":
            raise ValueError("source redirected away from HTTPS")
        data = response.read(limit + 1)
    if not data or len(data) > limit:
        raise ValueError("empty response or download limit exceeded")
    return data


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def table(data):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    if not reader.fieldnames:
        raise ValueError("missing CSV headers")
    return reader


def require(reader, columns):
    if not set(columns).issubset(reader.fieldnames):
        missing = sorted(set(columns) - set(reader.fieldnames))
        raise ValueError("missing columns: " + ", ".join(missing))


def number(x):
    v = float(x)
    if not math.isfinite(v):
        raise ValueError("not finite")
    return v


def point(lat, lon):
    a, b = number(lat), number(lon)
    if not (-90 <= a <= 90 and -180 <= b <= 180) or (a == 0 and b == 0):
        raise ValueError("invalid coordinates")
    return a, b


def date(x):
    return dt.date.fromisoformat(x).isoformat()


def state_from_noaa(row, states):
    # Require a trailing state label in the reported locality or incident title.
    # This is a selection, not a comprehensive US spill inventory.
    for text in (row["location"], row["name"].rsplit(";", 1)[-1]):
        text = re.sub(r",\s*(USA|United States(?: of America)?)\s*$", "", text, flags=re.I)
        text = re.sub(r"\s+\d{5}(?:-\d{4})?\s*$", "", text).strip()
        for abbr, name in states.items():
            if re.search(r"(?:,\s*|^)" + re.escape(name) + r"\s*$", text, re.I) or re.search(r"(?:,\s*|^)" + abbr + r"\s*$", text):
                return abbr
    return None


def parse_noaa(data, states):
    reader = table(data)
    require(reader, {"id", "open_date", "name", "location", "lat", "lon", "threat", "commodity"})
    out = {}
    for r in reader:
        try:
            state = state_from_noaa(r, states)
            if not state or not r["id"].isdigit():
                continue
            lat, lon = point(r["lat"], r["lon"])
            # Exclude geographically implausible records from the contiguous US;
            # Alaska and territories may cross different longitude ranges.
            if state not in {"AK", "HI", "PR", "VI", "GU", "AS", "MP"} and not (20 <= lat <= 55 and -132 <= lon <= -60):
                continue
            opened = date(r["open_date"])
            threat = r["threat"].strip() or "Unspecified threat"
            out[r["id"]] = [2, r["name"].strip() or "NOAA incident", r["location"].strip(), state, lat, lon, opened, [[r["commodity"].strip() or threat, r["id"], threat]]]
        except (ValueError, TypeError, KeyError):
            continue
    return sorted(out.values(), key=lambda r: (r[6], r[7][0][1]), reverse=True)


def parse_aqs(data, states, year):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        files = [i for i in z.infolist() if i.filename.lower().endswith(".csv")]
        if len(files) != 1 or files[0].file_size > MAX_DOWNLOAD:
            raise ValueError("unexpected AQS ZIP")
        reader = table(z.read(files[0]))
    cols = {"State Code","County Code","Site Num","Parameter Code","POC","Latitude","Longitude","Parameter Name","Metric Used","Pollutant Standard","Year","Units of Measure","Event Type","Completeness Indicator","Arithmetic Mean","State Name","County Name","City Name","Address","Local Site Name"}
    require(reader, cols)
    names = {norm(v): k for k, v in states.items()}
    sites = {}
    for r in reader:
        try:
            if r["Year"] != str(year) or r["Parameter Code"] not in PARAMETERS or r["Completeness Indicator"] != "Y" or "Excluded" in r["Event Type"]:
                continue
            state = names.get(norm(r["State Name"]))
            if not state:
                continue
            lat, lon = point(r["Latitude"], r["Longitude"])
            number(r["Arithmetic Mean"])
            sid = "-".join((r["State Code"].zfill(2),r["County Code"].zfill(3),r["Site Num"].zfill(4)))
            row = [r["Parameter Name"],sid,r["Parameter Code"],r["Arithmetic Mean"],r["Units of Measure"],r["Metric Used"],r["POC"],r["Pollutant Standard"],r["Event Type"],str(year)]
            name = r["Local Site Name"].strip() or r["City Name"].strip() or "Monitor "+sid
            addr = " · ".join([r["Address"],r["City Name"],r["County Name"]])
            sites.setdefault(sid,[1,name,addr,state,lat,lon,str(year),[]])[7].append(row)
        except (ValueError, TypeError, KeyError):
            continue
    return sorted(sites.values(),key=lambda d:d[7][0][1])


def tri_header(s):
    # EPA numbered Basic files and legacy EFService names use variant punctuation.
    return norm(re.sub(r"^\s*\d+\.\s+", "", s))


def parse_tri(data, states, year):
    reader = table(data)
    headers = {tri_header(k): k for k in reader.fieldnames}
    aliases = {
        "year": ("year","reportingyear","reporting_year"),
        "facility": ("trifd","trifid","tri facility id","tri_facility_id","trifacilityid"),
        "name": ("facility name","facilityname"),
        "street": ("street address","streetaddress","address"),
        "city": ("city",), "county": ("county",), "state": ("st","state"), "zip": ("zip","zipcode"),
        "lat": ("latitude",), "lon": ("longitude",),
        "doc": ("doc_ctrl_num","document control number","documentcontrolnumber"),
        "chemical": ("chemical","chemicalname"), "cas": ("cas#","cas number","casnumber","cas"),
        "unit": ("unit of measure","unitofmeasure","unit"),
        "total": ("on-site release total","onsitereleasetotal","total on site release","totalonsiterelease"),
        "fugitive": ("5.1 - fugitive air","5.1 fugitive air","fugitive air"),
        "stack": ("5.2 - stack air","5.2 stack air","stack air"),
        "water": ("5.3 - water","5.3 water","water"),
    }
    fields = {}
    for name, variants in aliases.items():
        col = next((headers[norm(x)] for x in variants if norm(x) in headers), None)
        if not col:
            raise ValueError("missing TRI column: "+name)
        fields[name] = col
    sites = {}
    documents = set()
    for raw in reader:
        r = {k:raw[v].strip() for k,v in fields.items()}
        try:
            if r["year"] != str(year) or r["state"] not in states or not r["facility"] or not r["doc"] or r["doc"] in documents or not r["chemical"]:
                continue
            lat, lon = point(r["lat"],r["lon"])
            if r["unit"].lower() not in {"pounds","grams"}:
                continue
            # Blank quantity is not inferred as zero; require each field.
            total, air, water = number(r["total"]), number(r["fugitive"])+number(r["stack"]), number(r["water"])
            addr = f'{r["street"]}, {r["city"]}, {r["county"]} County · {r["zip"]}'
            d = sites.setdefault(r["facility"],[0,r["name"],addr,r["state"],lat,lon,str(year),[]])
            d[7].append([r["chemical"],r["doc"],r["cas"],r["unit"],total,air,water,str(year)])
            documents.add(r["doc"])
        except (ValueError,TypeError):
            continue
    return sorted(sites.values(),key=lambda d:(d[3],d[1],d[4],d[5]))


def parse_airnow(data, states, at=None):
    """Latest observed AQI per reporting area, not forecast or point exposure."""
    at = at or dt.datetime.now(dt.timezone.utc)
    offset = {"UTC":0,"GMT":0,"AST":-4,"ADT":-3,"EST":-5,"EDT":-4,"CST":-6,"CDT":-5,
              "MST":-7,"MDT":-6,"PST":-8,"PDT":-7,"AKST":-9,"AKDT":-8,"HST":-10,
              "HAST":-10,"HADT":-9,"ChST":10,"CHST":10,"SST":-11}
    areas = {}
    for row in csv.reader(io.StringIO(data.decode("utf-8-sig", errors="replace")), delimiter="|"):
        try:
            if len(row)<15 or row[5]!="O" or row[8] not in states or row[3] not in offset:
                continue
            observed = dt.datetime.strptime(row[1]+" "+row[2],"%m/%d/%y %H:%M").replace(
                tzinfo=dt.timezone(dt.timedelta(hours=offset[row[3]]))).astimezone(dt.timezone.utc)
            if observed > at+dt.timedelta(minutes=30) or observed < at-dt.timedelta(hours=24):
                continue
            value=int(row[12]); lat,lon=point(row[9],row[10])
            if not 0<=value<=500 or not row[7].strip() or not row[11].strip():
                continue
            item={"name":row[7].strip(),"state":row[8],"lat":lat,"lon":lon,
                  "aqi":value,"pollutant":row[11].strip(),"observed":observed.isoformat(),
                  "agency":row[16].strip() if len(row)>16 else ""}
            key=(item["name"],item["state"],lat,lon)
            prior=areas.get(key)
            if prior is None or (item["observed"],value)>(prior["observed"],prior["aqi"]):
                areas[key]=item
        except (ValueError,TypeError,IndexError):
            continue
    return sorted(areas.values(),key=lambda a:(a["state"],a["name"]))


def parse_cdc(rows, measure="CANCER"):
    out = {}
    for r in rows:
        try:
            if str(r.get("measureid","")).upper() != measure or "crude" not in str(r.get("data_value_type","")).lower():
                continue
            tract = str(r["locationid"])
            year = int(r["year"])
            value, lo, hi = [number(r[key]) for key in ("data_value","low_confidence_limit","high_confidence_limit")]
            if not re.fullmatch(r"\d{11}",tract) or not (2000<=year<=dt.date.today().year and 0<=lo<=value<=hi<=100):
                continue
            old=out.get(tract)
            if old is None or year>=old["year"]:
                out[tract]={"year":year,"values":[value,f"({lo:g}, {hi:g})"],"source":CDC_PAGE}
        except (ValueError,TypeError,KeyError):
            continue
    return out


def cdc_download(measure="CANCER"):
    rows=[]
    for offset in range(0,150000,20000):
        query=urllib.parse.urlencode({"$where":f"measureid='{measure}'","$order":"locationid,year,data_value_type","$limit":20000,"$offset":offset,
          "$select":"locationid,year,measureid,data_value_type,data_value,low_confidence_limit,high_confidence_limit"})
        page=json.loads(fetch(CDC+"?"+query,30*1024*1024))
        if not isinstance(page,list):
            raise ValueError("unexpected CDC response")
        rows.extend(page)
        if len(page)<20000:
            break
    else:
        raise ValueError("CDC result exceeded safe page limit")
    return parse_cdc(rows,measure)


def keep_years(previous, replacements):
    years={d[6] for d in replacements}
    return [d for d in previous if d[6] not in years]+replacements


def validate(data, minimum, label):
    if len(data)<minimum:
        raise ValueError(f"{label}: only {len(data)} records, expected at least {minimum}")
    return data


EPA_POINTS="https://geopub.epa.gov/ArcGIS/rest/services/EMEF/efpoints/MapServer/"
NPL_FILES={"Proposed":"2023-03/nplproposedbydate","Listed":"2023-08/nplfinalbydate","Deleted":"2023-08/npldeletionsbydate"}

def npl_dates():
    result={}
    for status,path in NPL_FILES.items():
        try:
            data=fetch("https://www.epa.gov/system/files/other-files/"+path+".txt")
            rows=list(csv.reader(io.StringIO(data.decode("cp1252",errors="replace"),newline="")))
            if "DATE" not in rows[0][6]: raise ValueError("date column changed")
            for row in rows[1:]:
                if len(row)>6: result[row[0].strip().upper()]=[status,row[6]]
            print("[Cleanup]",status,len(rows)-1,flush=True)
        except Exception as e: print("[Cleanup]",status,str(e)[:110],flush=True)
    return result

def cleanup_points(key,states):
    layer="0" if key=="superfund" else "5"
    dates=npl_dates() if layer=="0" else {}
    sites={}
    cursor=-1
    for page in range(60):
        params={"where":f"OBJECTID > {cursor}","orderByFields":"OBJECTID ASC","resultRecordCount":5000,
                "outFields":"*","returnGeometry":"false","f":"json"}
        url=EPA_POINTS+layer+"/query?"+urllib.parse.urlencode(params)
        obj=json.loads(fetch(url))
        if "error" in obj: raise ValueError(str(obj["error"])[:160])
        batch=obj["features"]
        if not batch: break
        for f in batch:
            a={k.lower():v for k,v in f["attributes"].items()}
            cursor=max(cursor,int(a["objectid"]))
            try:
                lat,lon=point(a["latitude"],a["longitude"])
                sid=str(a["pgm_sys_id"] or a["registry_id"]).strip()
                if not sid or a["state_code"] not in states: continue
                status,when=dates.get(sid.upper(),["Status unverified" if layer=="0" else "ACRES property",""])
                link=a.get("profile_url") or a.get("facility_url") or ""
                if not re.match(r"^https://([a-z0-9-]+\.)*epa\.gov/",link,re.I): link=""
                sites[sid]=[round(lat,6),round(lon,6),a["primary_name"] or sid,sid,status,when,link,a["state_code"]]
            except (KeyError,ValueError,TypeError): continue
        if not obj.get("exceededTransferLimit") and len(batch)<5000: break
    else: raise ValueError("EPA page limit")
    print("[Cleanup]",key,len(sites),"dated",sum(bool(r[5]) for r in sites.values()),flush=True)
    return validate(list(sites.values()),500 if layer=="0" else 5000,key)


CIMC = "https://dmap-prod-oms-edc.s3.amazonaws.com/OLEM/OLEM-OPM/cimc_export.gpkg.zip"
ILLINOIS_BF = "https://geoservices.epa.illinois.gov/arcgis/rest/services/Land/BrownfieldsService/MapServer/0"
US_STATES = set("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split())


def ca_points(rows, states):
    # Some properties are in several programs. Use EPA's baseline flag, not map symbol.
    sites = {}
    for sid, name, fallback, state, latitude, longitude, complete, link, refreshed in rows:
        sid = (sid or "").strip()
        if state not in states or not re.fullmatch(r"[A-Za-z0-9-]{2,25}", sid):
            continue
        try:
            lat, lon = point(latitude, longitude)
        except (ValueError, TypeError):
            continue
        if not re.match(r"^https://([a-z0-9-]+\.)*epa\.gov/", link or "", re.I):
            link = "https://www.epa.gov/hwcorrectiveactioncleanups"
        flag = "Remedy completion reported" if complete == "Y" else "See EPA for remedy status"
        sites[sid] = [round(lat,6),round(lon,6),name or fallback or sid,sid,flag,"",link,state,
                      "rcra", "EPA data refresh " + (str(refreshed or "")[:10] or "undated")]
    return list(sites.values())


def corrective_action(states):
    import sqlite3, tempfile
    payload = fetch(CIMC, 60*1024*1024)
    with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(io.BytesIO(payload)) as z:
        info = z.getinfo("cimc_export.gpkg")
        if info.file_size > 420*1024*1024:
            raise ValueError("Unexpected GeoPackage size")
        path = Path(td) / "sites.gpkg"
        path.write_bytes(z.read(info))
        db = sqlite3.connect(path.as_uri()+"?immutable=1", uri=True)
        try:
            db.execute("PRAGMA trusted_schema=OFF")
            rows = db.execute("""SELECT RCRA_HANDLER_ID,RCRA_HANDLER_NAME,PRIMARY_NAME,
                 STATE_CODE,LATITUDE,LONGITUDE,RCRA_REMEDY_COMPLT_IND,RCRA_DRUPAL_SITE_NODEID,
                 DATA_REFRESH_DT FROM cimc_all_sites WHERE RCRA_GPRA_CA='Y' ORDER BY OBJECTID""")
            sites = ca_points(rows, states)
        finally:
            db.close()
    if not US_STATES.issubset({a[7] for a in sites}):
        raise ValueError("RCRA baseline lost state coverage")
    print("[Cleanup] RCRA",len(sites),"50 states",flush=True)
    return validate(sites,3000,"EPA RCRA")


def il_point(item):
    a = item["attributes"]
    lat,lon = point(item["geometry"]["y"],item["geometry"]["x"])
    if not (36.9<lat<42.6 and -91.6<lon<-87.3):
        raise ValueError("Outside Illinois extent")
    oid = int(a["OBJECTID"])
    name = (a.get("Property_Name") or "Illinois property").strip()
    sid = str(a.get("IEPA_ID") or "").strip()
    acres = str(a.get("ACRES_ID_") or "").strip()
    date_ms = a.get("Completion")
    completed = dt.datetime.fromtimestamp(date_ms/1000,dt.timezone.utc).date().isoformat() if date_ms else ""
    label = "Program completion reported" if completed else "Completion date not listed"
    note = " · ".join(x for x in [a.get("Contaminant"), "ACRES "+acres if acres else ""] if x)
    query = urllib.parse.urlencode(dict(where="OBJECTID="+str(oid),outFields="*",returnGeometry="false",f="html"))
    return [round(lat,6),round(lon,6),name,sid or ("Object "+str(oid)),label,completed,
            ILLINOIS_BF+"/query?"+query,"IL","il_sites",note]


def illinois_sites():
    params = dict(where="OBJECTID>0",orderByFields="OBJECTID ASC",outFields="OBJECTID,IEPA_ID,Property_Name,ACRES_ID_,Contaminant,Completion",outSR=4326,resultRecordCount=1000,f="json")
    data = json.loads(fetch(ILLINOIS_BF+"/query?"+urllib.parse.urlencode(params)))
    if data.get("exceededTransferLimit"):
        raise ValueError("Illinois page incomplete")
    items = []
    for f in data["features"]:
        if not f.get("geometry"):
            continue
        try:
            items.append(il_point(f))
        except (ValueError,TypeError):
            continue
    if len(items)<.90*len(data["features"]):
        raise ValueError("Unexpected Illinois location coverage")
    return validate(items,100,"Illinois Brownfields")


def refresh_one(key, previous, states, current):
    checked=now()
    if key in ("il_sites","rcra"):
        data = illinois_sites() if key=="il_sites" else corrective_action(states)
        if len(data)<len(previous)*.85: raise ValueError("Cleanup coverage drop")
        source = "Illinois EPA Brownfields records" if key=="il_sites" else "EPA corrective action points · all 50 states represented"
        return data,{"checkedAt":checked,"importedAt":now(),"summary":f"{len(data):,} {source}."}
    if key=="general":
        rows=validate(cdc_download("GHLTH"),50000,"CDC general health")
        data={k:[v["year"],*v["values"]] for k,v in rows.items()}
        return data,{"checkedAt":checked,"importedAt":now(),"summary":f"{len(data):,} tracts · fair or poor self-rated health."}
    if key=="mo_sites":
        data=[]
        cursor=-1
        for _ in range(50):
            params=urllib.parse.urlencode(dict(where=f"OBJECTID>{cursor}",orderByFields="OBJECTID ASC",outFields="OBJECTID,SITE_FACILITY_NAME,SMARS_ID",outSR=4326,geometryPrecision=5,resultRecordCount=500,f="json"))
            resp=json.loads(fetch("https://gis.dnr.mo.gov/host/rest/services/e_start/e_start/MapServer/2/query?"+params))
            if "error" in resp: raise ValueError(str(resp["error"])[:120])
            if not resp["features"]: break
            for item in resp["features"]:
                a=item["attributes"]
                cursor=max(cursor,int(a["OBJECTID"]))
                rings=(item.get("geometry") or {}).get("rings",[])
                if rings and all(-96<x<-88 and 35<y<41 for r in rings for x,y,*_ in r):
                    data.append([a["SITE_FACILITY_NAME"] or "Cleanup site",a["SMARS_ID"],rings])
            if not resp.get("exceededTransferLimit") and len(resp["features"])<500: break
        else: raise ValueError("DNR paging limit")
        if len(data)<max(1,.85*len(previous)): raise ValueError("DNR coverage drop")
        return data,{"checkedAt":checked,"importedAt":now(),"summary":f"{len(data):,} Missouri cleanup boundaries · multiple programs."}
    if key in {"superfund","brownfields"}:
        data=cleanup_points(key,states)
        if previous and len(data)<len(previous)*.85: raise ValueError("Unexpected drop in EPA coverage")
        return data,{"checkedAt":checked,"importedAt":now(),"summary":f"{len(data):,} EPA reference points. Program coverage only."}
    if key=="nci":
        fetch(NCI,5*1024*1024)
        return None, {"checkedAt":checked,"summary":"Registry source reachable; bundled incidence remains 2019–23. New release import pending."}
    if key=="airnow":
        data=validate(parse_airnow(fetch(AIRNOW,8*1024*1024),states),50,"AirNow")
        summary=f"Imported observed AQI for {len(data):,} reporting areas; latest observation {max(a['observed'] for a in data)}. Preliminary snapshot, not a live feed."
    elif key=="noaa":
        data=validate(parse_noaa(fetch(NOAA,15*1024*1024),states),1000,"NOAA")
        summary=f"Imported {len(data):,} selected incident reports · latest opening date {max(d[6] for d in data)}. Not a live spill census."
    elif key=="aqs":
        data=previous
        imported=[]
        errors=[]
        for year in (current-1,current):
            try:
                x=validate(parse_aqs(fetch(AQS.format(year),25*1024*1024),states,year),100,"AQS")
                data=keep_years(data,x)
                imported.append(year)
            except Exception as e:
                errors.append(f"{year}: {str(e)[:85]}")
        if not imported:
            raise ValueError("; ".join(errors))
        summary=f"Imported annual summaries for {', '.join(map(str,imported))}. Current-year files may be provisional; not live AQI."
        if errors:
            summary+=" Other year unavailable; prior data retained."
    elif key=="tri":
        year=current-1
        data=keep_years(previous,validate(parse_tri(fetch(TRI.format(year)),states,year),1000,"TRI"))
        summary=f"Imported reporting year {year} facility releases (annual reports, not live detections)."
    elif key=="cdc_context":
        data=dict(previous)
        imported=[]
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs={measure:pool.submit(cdc_download,measure) for measure in ("CASTHMA","COPD")}
            for measure,job in jobs.items():
                try:
                    data[measure]=validate(job.result(),50000,measure)
                    imported.append(measure)
                except Exception as e:
                    print(f"[Sources] CDC {measure}: {str(e)[:120]}",flush=True)
        if not imported:
            raise ValueError("no disease context measure passed validation")
        summary="Imported separate CDC modeled tract prevalence for "+", ".join(imported)+". Prior valid measures preserved."
    elif key=="cdc":
        data=validate(cdc_download(),50000,"CDC PLACES")
        summary=f"Imported modeled cancer-history estimates for {len(data):,} tracts · observation year(s) {', '.join(map(str,sorted({v['year'] for v in data.values()})))}."
    else:
        raise ValueError("unknown source")
    return data,{"checkedAt":checked,"importedAt":now(),"summary":summary}


def atomic(path, obj):
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False)+"\n")
    temp.replace(path)


def main():
    baseline=json.loads(gzip.decompress(base64.b64decode((ROOT/"multi").read_text())))
    states=baseline[0]
    path=ROOT/"source_updates.json"
    previous=json.loads(path.read_text()) if path.exists() else {}
    updated=dict(previous)
    status=dict(previous.get("status",{}))
    current=dt.datetime.now(dt.timezone.utc).year
    with ThreadPoolExecutor(max_workers=9) as pool:
        jobs={k:pool.submit(refresh_one,k,previous.get(k,{} if k in {"cdc","cdc_context"} else []),states,current) for k in ["rcra","il_sites","general","mo_sites","noaa","aqs","tri","cdc","cdc_context","nci","airnow","superfund","brownfields"]}
        for key,future in jobs.items():
            try:
                data,meta=future.result()
                if data is not None:
                    updated[key]=data
                status[key]=meta
            except Exception as e:
                print(f"[Sources] {key}: {type(e).__name__}: {str(e)[:180]}",flush=True)
                prior=status.get(key,{})
                status[key]={"checkedAt":now(),"summary":"Refresh unsuccessful; previous verified import or bundled snapshot retained."}
                if prior.get("importedAt"):
                    status[key]["importedAt"]=prior["importedAt"]
            print(f"[Sources] {key}: {status[key]['summary']}",flush=True)
    updated["status"]=status
    atomic(path,updated)


if __name__=="__main__":
    main()
