from pathlib import Path
s=Path('v5.template').read_text()
for tag,f in [('TRACT_PACK','tracts'),('EXTRA_DATA','extra'),('LEAFJS','leaflet.js'),('LEAFCSS','leaflet.css'),('LICENSE_TEXT','license'),('PAYLOAD','multi')]:
 s=s.replace(tag,Path(f).read_text())
Path('EnviroTrace-v5.html').write_text(s)
