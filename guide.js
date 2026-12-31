// Scale controls. Only offer a wider view when a real, eligible observation exists.
const minZoom={county:7,annual:8,tract:9,impaired:10,streams:11}
let zoomReturn,changingScale=false
function nearestOutside(list,point,eligible,cap=50){
 const b=map.getBounds(),center=map.getCenter()
 let best=null
 for(const a of list){
  const p=point(a)
  if(!p||Math.abs(p[0]-center.lat)>cap/64||b.contains(p))continue
  const miles=map.distance(p,center)/1609.344
  if(!Number.isFinite(miles)||miles>cap||best&&miles>=best.miles||!eligible(a))continue
  best={p,miles}
 }
 if(!best)return null
 const size=map.getSize()
 for(let z=Math.floor(map.getZoom()-.01);z>=3;z--){
  const delta=map.project(best.p,z).subtract(map.project(center,z))
  if(Math.abs(delta.x)<size.x*.33&&Math.abs(delta.y)<size.y*.30)return {...best,z}
 }
 return null
}
function monitorRows(d,m,year){
 return d.matches.filter(r=>r[2]===m.code&&r[7]===m.standard&&r[5]===m.metric&&r[4]===m.unit&&r[9]===year&&r[8]==='No Events'&&Number.isFinite(Number(r[3]))&&Number(r[3])>=0)
}
function zoomNeeds(){
 const z=map.getZoom(),needs=[]
 const add=(name,target,focus)=>needs.push({name,z:target,focus})
 if(mapMode==='health'&&+$('metric').value>=0&&z<minZoom.county)add('County health',minZoom.county)
 if($('airMetric').value&&$('on1')?.checked&&z<minZoom.annual)add('Annual air monitors',minZoom.annual)
 if($('waterToggle').checked&&z<minZoom.streams)add('Waterways',minZoom.streams)
 if($('impaired').checked&&(z<minZoom.impaired||!streamExtent(map.getBounds()))){
  const center=map.getCenter()
  if(Math.abs(center.lng)<180&&z<17){
   let target=Math.max(minZoom.impaired,Math.floor(z)+1)
   while(target<17){
    const p=map.project(center,target),half=map.getSize().divideBy(2)
    if(streamExtent(L.latLngBounds(map.unproject(p.subtract(half),target),map.unproject(p.add(half),target))))break
    target++
   }
   add('Impaired waters',target)
  }
 }
 if(localSites.rcra)for(const k of activePrograms()){
  const target=prog[k][3],rows=localSites[k]
  if(z>=target||!rows.length)continue
  const center=map.getCenter()
  let closest=null,distance=Infinity
  for(const a of rows){
   const p=k==='mo_sites'?a[3].getCenter():[a[0],a[1]],d=map.distance(center,p)
   if(d<distance){distance=d;closest=p}
  }
  add(prog[k][0],target,closest)
 }
 return needs
}
function scalePlan(){
 const needs=zoomNeeds(),z=map.getZoom()
 if(needs.length){
  const first=needs[0]
  return {...first,more:needs.length-1,action:'Zoom in to view'}
 }
 const m=airModes[$('airMetric').value]
 if(m&&z>minZoom.annual&&$('on1')?.checked&&!airLayer.getLayers().length){
  const candidate=nearestOutside(F,d=>d[0]===1?d.point:null,d=>monitorRows(d,m,$('airYear').value).length>0)
  if(candidate&&candidate.z>=minZoom.annual)return {...candidate,action:'Zoom out to view',name:'Annual monitor'}
 }
 if(mapMode==='overview'&&z>=7&&!m){
  const eligible=a=>(!$('state').value||a.state===$('state').value)&&aqiRecent(a)
  if(!airNow.some(a=>eligible(a)&&map.getBounds().contains([a.lat,a.lon]))){
   const candidate=nearestOutside(airNow,a=>[a.lat,a.lon],eligible)
   if(candidate)return {...candidate,action:'Zoom out to view',name:'Recent AQI',air:true}
  }
 }
 return null
}
function takeScale(plan){
 if(!plan)return
 layerMenu(false);closeMenu();hide();datePanel(false);$('mapKey').open=false
 zoomReturn={center:map.getCenter(),z:map.getZoom(),air:airFocus}
 changingScale=true
 if(plan.air&&plan.z<7)airFocus=true
 try{map.setView(plan.focus||map.getCenter(),plan.z,{animate:false})}
 finally{changingScale=false}
 paintGuide()
}
function restoreScale(){
 if(!zoomReturn)return
 const p=zoomReturn
 clearZoomReturn();airFocus=p.air
 map.setView(p.center,p.z,{animate:false});paintGuide()
}
function clearZoomReturn(){zoomReturn=null;$('zoomBack').hidden=true}
map.on('movestart',()=>{if(!changingScale)clearZoomReturn()})
function paintGuide(){
 const plan=scalePlan(),el=$('zoomAction'),tip=$('menuZoom')
 const short=plan?plan.name+(plan.more?' + '+plan.more:plan.miles!=null?' · '+(plan.miles<.1?'<0.1':plan.miles.toFixed(1))+' mi':plan.focus?' · nearest':''):''
 el.hidden=!plan;tip.hidden=!plan||!!plan.miles
 $('zoomBack').hidden=!zoomReturn
 $('zoomCluster').hidden=!plan&&!zoomReturn
 if(plan){
  $('zoomReason').textContent=short
  $('zoomVerb').textContent=plan.action
  el.setAttribute('aria-label',plan.action+' · '+short)
  el.title=plan.miles?'Distance from map center to a reporting point':plan.focus?'Center the closest record in view':'Keep the map center'
  $('zoomGlyph').textContent=plan.miles?'−':'+'
  el.onclick=()=>takeScale(scalePlan())
  tip.textContent=plan.action+' · '+short
  tip.onclick=()=>takeScale(scalePlan())
 }
 $('mapSignal').classList.toggle('guided',!!plan?.air)
}
// The source directory is driven by the same metadata as the feed updater.
const sourceGroups=[
 ['Air & releases',[
  ['airnow','AirNow · current air quality','Preliminary AQI by reporting area','https://www.airnow.gov/',['Observations','https://files.airnowtech.org/airnow/today/reportingarea.dat'],['AQI categories','https://www.airnow.gov/aqi/aqi-basics/'],['Reporting areas','https://docs.airnowapi.org/docs/ReportingAreaFactSheet.pdf']],
  ['aqs','EPA AirData','Annual measurements at air monitoring sites'],
  ['tri','EPA Toxics Release Inventory','Facility reports by chemical and year','',['How to interpret releases','https://www.epa.gov/toxics-release-inventory-tri-program/tri-and-estimating-potential-risk']],
  ['noaa','NOAA IncidentNews','Selected oil spills and hazardous material responses','',['Incident file','https://incidentnews.noaa.gov/raw/incidents.csv']]
 ]],
 ['Cleanup sites',[
  ['superfund','EPA Superfund','National Priorities List reference points and status','',['Facility points','https://geopub.epa.gov/ArcGIS/rest/services/EMEF/efpoints/MapServer/0']],
  ['brownfields','EPA Brownfields','Federal ACRES program records','',['Facility points','https://geopub.epa.gov/ArcGIS/rest/services/EMEF/efpoints/MapServer/5']],
  ['rcra','EPA corrective action','RCRA hazardous waste facilities and remedy information','',['CIMC downloads','https://www.epa.gov/cleanups/cleanups-my-community-web-map-service-and-more']],
  ['il_sites','Illinois EPA Brownfields','State property records, including historical projects'],
  ['mo_sites','Missouri DNR E-Start','State cleanup boundaries across multiple programs']
 ]],
 ['Water',[
  ['attains','EPA ATTAINS','Impaired waters, assessment cycles, uses and reported causes','https://www.epa.gov/waterdata/attains',['Stream lines',streamServices[0]],['Areas',streamServices[0].replace('/1','/2')],['NEPAssist backup',streamServices[1]],['Water reports','https://mywaterway.epa.gov/']],
  ['hydro','USGS hydrography','Waterways from 3DHP with older NHD tiles as backup',hydroBase,['NHD backup',tileRoot+'USGSHydroCached/MapServer']]
 ]],
 ['Health',[
  ['general','CDC PLACES · general health','Adult self-rated health by census tract','',['Measure definition','https://www.cdc.gov/places/measure-definitions/health-status.html'],['Comparison guidance','https://www.cdc.gov/places/faqs/']],
  ['cdc','CDC PLACES · cancer history','Modeled adult prevalence by census tract','https://data.cdc.gov/d/cwsq-ngmh',['Bundled release','https://data.cdc.gov/d/yjkw-uj5s']],
  ['cdc_context','CDC PLACES · disease estimates','Asthma and COPD estimates by census tract','https://data.cdc.gov/d/cwsq-ngmh'],
  ['nci','NCI & CDC · State Cancer Profiles','New cases per 100,000 by county, 2019–23','',['Data use rules','https://statecancerprofiles.cancer.gov/help/data-use.html']],
  ['chem','National Cancer Institute','Health evidence for selected chemicals','https://www.cancer.gov/about-cancer/causes-prevention/risk/substances']
 ]],
 ['Maps & search',[
  ['gazetteer','Census places & counties','Reference points for city, town and county searches','https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.html'],
  ['tiles','USGS The National Map','Topographic basemap and aerial imagery',tileRoot+'USGSTopo/MapServer',['Imagery',tileRoot+'USGSImageryOnly/MapServer']],
  ['tract','U.S. Census Bureau · geography','Generalized census tract boundaries and ZIP area reference points','https://www2.census.gov/geo/tiger/GENZ2023/shp/',['ZIP areas','https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_zcta_national.zip']],
  ['geocoder','U.S. Census Geocoder','Optional online address lookup','https://geocoding.geo.census.gov/geocoder/'],
  ['boundaries','State and county boundaries','Generalized outlines via PublicaMundi and Plotly','https://github.com/PublicaMundi/MappingAPI/blob/master/data/geojson/us-states.json',['Counties','https://github.com/plotly/datasets/blob/master/geojson-counties-fips.json']],
  ['leaflet','Leaflet','Interactive map software. License under About.','https://leafletjs.com/']
 ]]
]
function renderSourceStatus(){
 const box=$('sourceRows')
 const wasOpen=new Set([...box.querySelectorAll('details[open]')].map(el=>el.dataset.key))
 box.replaceChildren()
 const link=(name,url)=>'<a href="'+attr(url)+'" rel="noopener noreferrer" target="_blank">'+esc(name)+'</a>'
 const stamp=v=>v?esc(new Date(v).toLocaleString(undefined,{dateStyle:'medium',timeStyle:'short'})):'Not recorded'
 for(const [label,items] of sourceGroups){
  const group=document.createElement('div')
  group.className='directoryGroup'
  group.innerHTML='<h3>'+esc(label)+'</h3>'
  for(const [k,title,description,url,...extras] of items){
   const def=sourceDefinitions.find(x=>x[0]===k),meta=sourceMeta[k],el=document.createElement('details')
   el.className=def?'sourceRow':'otherSource';el.dataset.key=k;el.open=wasOpen.has(k)
   if(k==='gazetteer'&&censusDirectory){
    const y=censusDirectory.year, base='https://www2.census.gov/geo/docs/maps-data/data/gazetteer/'+y+'_Gazetteer/'+y+'_Gaz_'
    extras.push([y+' places',base+'place_national.zip'],[y+' counties',base+'counties_national.zip'])
   }
   const status=k==='gazetteer'&&censusDirectory?('Census '+censusDirectory.year):!def?(['tiles','hydro','attains','geocoder'].includes(k)?'On request':'Reference'):!meta?'Bundled':/unsuccessful|failed/i.test(meta.summary)?'Check failed':k==='nci'?'2019–23':'Import'
   el.innerHTML='<summary><span><strong>'+esc(title)+'</strong><small>'+esc(description)+'</small></span></summary>'+
    '<div class=detailsBody><span class=sourceTag>'+status+'</span>'+
    (meta?'<p>'+esc(meta.summary)+'</p><small>Checked '+stamp(meta.checkedAt)+'</small>'+(meta.importedAt?'<small>Imported '+stamp(meta.importedAt)+'</small>':''):'')+
    '<div class=sourceLinks>'+link('Open source',url||def[3])+extras.map(([name,u])=>link(name,u)).join('')+'</div></div>'
   el.dataset.search=norm([title,description,label,def?.[1],def?.[2],extras.map(x=>x[0]).join(' '),k].join(' '))
   group.append(el)
  }
  box.append(group)
 }
 filterDirectory()
}
function filterDirectory(){
 const terms=norm($('sourceSearch').value).split(' ').filter(Boolean)
 let n=0
 for(const group of $('sourceRows').children){
  let count=0
  for(const row of group.querySelectorAll('details')){
   row.hidden=!terms.every(term=>row.dataset.search.includes(term))
   if(!row.hidden)count++
  }
  group.hidden=!count;n+=count
 }
 $('sourceMatch').textContent=n?fmt(n)+(n===1?' source':' sources')+' · Select a name for links and details':'No matches. Try EPA, water or health.'
}
const infoButtons=[...$('infoTabs').querySelectorAll('button')]
function chooseInfo(key,focus=false){
 const next=$('tab'+key)||infoButtons[0]
 for(const btn of infoButtons){
  const on=btn===next
  btn.setAttribute('aria-selected',String(on));btn.tabIndex=on?0:-1
  $(btn.getAttribute('aria-controls')).hidden=!on
 }
 $('infoScroll').scrollTop=0
 if(focus)next.focus({preventScroll:true})
}
function openInfo(key='Sources'){
 const dialog=$('sources')
 if(key==='Sources'){$('sourceSearch').value='';filterDirectory()}
 chooseInfo(key)
 if(!dialog.open)dialog.showModal()
 chooseInfo(key,true)
}
infoButtons.forEach((btn,i)=>{
 btn.onclick=()=>chooseInfo(btn.id.slice(3))
 btn.onkeydown=e=>{
  const index=({ArrowRight:i+1,ArrowLeft:i-1,Home:0,End:infoButtons.length-1})[e.key]
  if(index===undefined)return
  e.preventDefault();chooseInfo(infoButtons[(index+infoButtons.length)%infoButtons.length].id.slice(3),true)
 }
})
$('sourceSearch').oninput=filterDirectory
for(const a of $('sources').querySelectorAll('a[href^="https"]')){a.target='_blank';a.rel='noopener noreferrer'}
function brandVariant(){
 const name=location.hash==='#brief'?'EnviroBrief':'EnviroTrace'
 for(const el of document.querySelectorAll('.appName'))el.textContent=name
 document.title=name+' V21 • United States'
}
function infoHash(){
 brandVariant()
 const key=({'#sources':'Sources','#policies':'Policy','#guide':'Guide','#about':'About'})[location.hash]
 if(key)openInfo(key)
 else if($('sources').open)$('sources').close()
}
window.addEventListener('hashchange',infoHash)
brandVariant()
