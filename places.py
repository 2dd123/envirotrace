"""Cache validated Census internal points for offline place and county lookup."""
import csv
import io
import json
from pathlib import Path
import urllib.request
import zipfile

OUT = Path("census_points.json")
ROOT = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/"


def fetch(year, kind):
    url = f"{ROOT}{year}_Gazetteer/{year}_Gaz_{kind}_national.zip"
    with urllib.request.urlopen(url, timeout=22) as res:
        blob = res.read(6000000)
    with zipfile.ZipFile(io.BytesIO(blob)) as files:
        data = files.read(next(n for n in files.namelist() if n.endswith(".txt")))
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252")
    reader = csv.DictReader(io.StringIO(text), delimiter="|" if "|" in text.splitlines()[0] else "\t")
    rows = {}
    for entry in reader:
        r = {k.strip(): v.strip() for k, v in entry.items() if k and v}
        state, gid, name = r["USPS"], r["GEOID"], r["NAME"]
        lat, lon = float(r["INTPTLAT"]), float(r["INTPTLONG"])
        if (len(state) != 2 or not gid.isdigit() or len(gid) != (7 if kind == "place" else 5)
                or not -90 <= lat <= 90 or not -180 <= lon <= 180 or gid in rows):
            raise ValueError("Unexpected Census geography")
        rows[gid] = [state, name, lat, lon]
    if len(rows) < (30000 if kind == "place" else 3100) or len({r[0] for r in rows.values()}) < 51:
        raise ValueError(f"Incomplete {kind} coverage")
    print(year, kind, len(rows), "records", flush=True)
    return rows


def refresh():
    prior = json.loads(OUT.read_text()) if OUT.exists() else {}
    for year in (2026, 2025, 2024):
        if prior.get("year", 0) >= year:
            print("Reusing validated gazetteer", prior["year"])
            return
        try:
            places = fetch(year, "place")
            counties = fetch(year, "counties")
            doc = {"year": year, "places": places, "counties": counties}
            OUT.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")))
            return
        except (OSError, KeyError, ValueError, StopIteration, zipfile.BadZipFile) as err:
            print(year, "gazetteer unavailable", str(err)[:180], flush=True)
    if not prior:
        raise SystemExit("A validated national place file is required for the new search index.")


if __name__ == "__main__":
    refresh()
