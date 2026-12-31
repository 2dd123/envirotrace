import datetime as dt
import csv
import io
import unittest
import zipfile
from refresh_sources import parse_noaa, parse_aqs, parse_tri, parse_cdc, parse_airnow, validate, keep_years

STATES={"MO":"Missouri","MI":"Michigan","WA":"Washington"}

def csv_bytes(fields, rows):
    w=io.StringIO()
    writer=csv.DictWriter(w,fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    return w.getvalue().encode()

class RefreshTests(unittest.TestCase):
    def test_corrective_action(self):
        from refresh_sources import ca_points, il_point
        row = ["MOD000012345","Plant","","MO",38.2,-90.2,"Y","https://example.org/","2025-05-01"]
        points = ca_points([row,row,row[:4]+[95]+row[5:]],STATES)
        self.assertEqual(len(points),1)
        self.assertEqual(points[0][8],"rcra")
        self.assertIn("completion reported",points[0][4])
        self.assertTrue(points[0][6].startswith("https://www.epa.gov/"))
        record = {"attributes":{"OBJECTID":44,"IEPA_ID":"00991","Contaminant":"Petroleum","Completion":86400000},"geometry":{"x":-89.5,"y":38.2}}
        self.assertEqual(il_point(record)[3],"00991")
        self.assertEqual(il_point(record)[5],"1970-01-02")
        self.assertIn("Petroleum",il_point(record)[9])
        record["geometry"]["x"]=-81
        with self.assertRaises(ValueError): il_point(record)

    def test_noaa(self):
        base={"id":"123","open_date":"2025-01-03","name":"Reported response, Missouri","location":"St. Louis, MO","lat":"38.6","lon":"-90.2","threat":"Chemical","commodity":"Unknown material"}
        invalid=dict(base,id="124",location="Unknown",name="Unknown",lat="99")
        rows=parse_noaa(csv_bytes(base.keys(),[base,invalid]),STATES)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0][7],[["Unknown material","123","Chemical"]])
    def test_aqs(self):
        row={"State Code":"26","County Code":"163","Site Num":"1","Parameter Code":"88101","POC":"1","Latitude":"42.33","Longitude":"-83.05","Parameter Name":"PM2.5 - Local Conditions","Metric Used":"Quarterly Means of Daily Means","Pollutant Standard":"PM25 Annual 2024","Year":"2025","Units of Measure":"Micrograms/cubic meter (LC)","Event Type":"No Events","Completeness Indicator":"Y","Arithmetic Mean":"7.3","State Name":"Michigan","County Name":"Wayne","City Name":"Detroit","Address":"Example","Local Site Name":"Monitor A"}
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:z.writestr("annual.csv",csv_bytes(row.keys(),[row,dict(row,**{"Event Type":"Events Excluded"})]))
        data=parse_aqs(buf.getvalue(),STATES,2025)
        self.assertEqual(data[0][7][0][1],"26-163-0001")
        self.assertEqual(len(data[0][7]),1)
    def test_tri(self):
        row={"1. YEAR":"2025","2. TRIFD":"EXAMPLE","4. FACILITY NAME":"Example","5. STREET ADDRESS":"100 Example","6. CITY":"Detroit","7. COUNTY":"Wayne","8. ST":"MI","9. ZIP":"48201","LATITUDE":"42.33","LONGITUDE":"-83.05","DOC_CTRL_NUM":"1234567890123","CHEMICAL":"Benzene","CAS#":"71-43-2","UNIT OF MEASURE":"Pounds","ON-SITE RELEASE TOTAL":"4","5.1 - FUGITIVE AIR":"1","5.2 - STACK AIR":"2","5.3 - WATER":"1"}
        data=parse_tri(csv_bytes(row.keys(),[row,row]),STATES,2025)
        self.assertEqual(data[0][7],[["Benzene","1234567890123","71-43-2","Pounds",4.,3.,1.,"2025"]])
    def test_cdc(self):
        row={"locationid":"26163500100","year":"2023","measureid":"CANCER","data_value_type":"Crude prevalence","data_value":"5.3","low_confidence_limit":"4.2","high_confidence_limit":"6.5"}
        result=parse_cdc([row,dict(row,locationid="1"),dict(row,measureid="COPD"),dict(row,data_value="300")])
        self.assertEqual(result["26163500100"]["values"][0],5.3)
        self.assertEqual(len(result),1)
        self.assertEqual(len(parse_cdc([dict(row,measureid="COPD")],"COPD")),1)
    def test_airnow(self):
        base="05/28/19|05/28/19|20:00|MST|0|O|N|Example|MO|38.6|-90.2|PM10|18|Good|No||Agency"
        forecast=base.replace("|O|","|F|").replace("|18|","|200|")
        high=base.replace("|PM10|18|Good|","|PM2.5|154|Unhealthy|")
        old=base.replace("20:00","19:00").replace("|18|","|210|")
        bad=base.replace("|18|","|999|")
        timestamp=dt.datetime(2019,5,29,4,tzinfo=dt.timezone.utc)
        out=parse_airnow("\n".join([base,forecast,high,old,bad]).encode(),STATES,timestamp)
        self.assertEqual(len(out),1)
        self.assertEqual(out[0]["aqi"],154)
        self.assertEqual(out[0]["pollutant"],"PM2.5")
        self.assertEqual(out[0]["observed"],"2019-05-29T03:00:00+00:00")
        self.assertEqual(parse_airnow(base.encode(),STATES,timestamp+dt.timedelta(days=2)),[])
    def test_cleanup_points(self):
        import json
        from unittest.mock import patch
        from refresh_sources import cleanup_points
        sample={"OBJECTID":1,"latitude":38.6,"longitude":-90.2,"pgm_sys_id":"MO123","state_code":"MO","primary_name":"Sample","profile_url":"https://example.org/"}
        payload=json.dumps({"features":[{"attributes":sample},{"attributes":dict(sample,latitude=99)}]}).encode()
        with patch("refresh_sources.fetch",return_value=payload),patch("refresh_sources.npl_dates",return_value={"MO123":["Deleted","03/01/2020"]}),patch("refresh_sources.validate",side_effect=lambda data,*args:data):
            self.assertEqual(cleanup_points("superfund",STATES),[[38.6,-90.2,"Sample","MO123","Deleted","03/01/2020","","MO"]])
            self.assertEqual(cleanup_points("brownfields",STATES)[0][4],"ACRES property")
    def test_fail_closed(self):
        with self.assertRaises(ValueError):validate([],100,"source")
        self.assertEqual(keep_years([[1,"","","",0,0,"2024",[]],[1,"","","",0,0,"2025",[]]],[[1,"","","",0,0,"2025",["new"]]])[0][6],"2024")

if __name__=="__main__":
    unittest.main()
