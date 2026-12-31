// Keep the originally selected map when a fine tile fails. Crop the matching
// quadrant of its coarser parent, without switching imagery providers.
const tileRoot='https://basemap.nationalmap.gov/arcgis/rest/services/'
const tileTemplate=photo=>tileRoot+(photo?'USGSImageryOnly':'USGSTopo')+'/MapServer/tile/{z}/{y}/{x}'
const AtlasTiles=L.TileLayer.extend({
 createTile(coords,done){
  const tile=document.createElement('div'),template=this._url
  tile.style.overflow='hidden'
  let stopped=false,timeout,img
  tile.stopLoad=()=>{stopped=true;clearTimeout(timeout);if(img){img.onload=img.onerror=null;img.removeAttribute('src')}}
  const tryLevel=depth=>{
   const scale=2**depth,level=coords.z-depth
   const image=img=new Image()
   image.alt='';image.draggable=false;image.referrerPolicy='no-referrer'
   image.style.cssText='position:absolute;max-width:none!important;max-height:none!important;width:'+scale*100+'%!important;height:'+scale*100+'%!important;left:'+(-100*(coords.x%scale))+'%;top:'+(-100*(coords.y%scale))+'%'
   function settle(ok){
    if(stopped||img!==image)return
    clearTimeout(timeout);image.onload=image.onerror=null
    if(ok){
     tile.dataset.quality=depth?'coarse':'native';tile.append(image);done(null,tile)
    }else if(depth<2&&level>0){image.removeAttribute('src');tryLevel(depth+1)}
    else{tile.dataset.quality='missing';done(new Error('Map tile unavailable'),tile)}
   }
   image.onload=()=>settle(image.naturalWidth===256&&image.naturalHeight===256)
   image.onerror=()=>settle(false)
   timeout=setTimeout(()=>settle(false),depth?4500:7000)
   image.src=L.Util.template(template,{x:Math.floor(coords.x/scale),y:Math.floor(coords.y/scale),z:level})
  }
  tryLevel(0);return tile
 }
})
const basemap=new AtlasTiles(tileTemplate(false),{minZoom:0,attribution:'USGS The National Map',maxNativeZoom:16,keepBuffer:1,updateWhenIdle:true})
function mapReadiness(){
 const tag=$('tileStatus'),mode=document.body.classList.contains('photo')?'Imagery':'Map'
 const shown=Object.values(basemap._tiles||{}).filter(t=>t.current&&t.coords.z===basemap._tileZoom)
 const absent=shown.filter(t=>t.el.dataset.quality==='missing').length
 const coarse=shown.some(t=>t.el.dataset.quality==='coarse')
 const loading=shown.some(t=>!t.el.dataset.quality)
 const message=loading?'Loading '+mode.toLowerCase()+'…':absent?mode+(absent===shown.length?' unavailable':' partly unavailable'):coarse?mode+' · reduced detail':''
 tag.hidden=!message
 tag.innerHTML=message+(message&&!loading?' <button onclick="basemap.redraw()">Retry</button>':'')
}
let tileFrame
function queueTileCheck(){cancelAnimationFrame(tileFrame);tileFrame=requestAnimationFrame(mapReadiness)}
basemap.on('tileunload tileabort',e=>e.tile.stopLoad?.()).on('load loading tileerror',queueTileCheck).addTo(map)
map.on('moveend',queueTileCheck)

// The two EPA line services share the ATTAINS assessment schema. Only
// positive impairment flags are rendered. Never infer safety from a gap.
const streamServices=[
 'https://gispub.epa.gov/arcgis/rest/services/OW/ATTAINS_Assessment/MapServer/1',
 'https://geopub.epa.gov/ArcGIS/rest/services/NEPAssist/Water/MapServer/1'
]
const streams=L.layerGroup().addTo(map),waterCache=new Map()
const uses={recreation_use:'Recreation',ecological_use:'Aquatic life',fishconsumption_use:'Fish consumption',drinkingwater_use:'Drinking water supply',cultural_use:'Cultural use',other_use:'Other uses'}
const causeLabels={pathogens:'Pathogens',pfas:'PFAS',oxygen_depletion:'Low oxygen',metals_other_than_mercury:'Metals other than mercury',polychlorinated_biphenyls_pcbs:'PCBs',solids_chlorides_sulfates:'Solids, chlorides or sulfates',ph_acidity_caustic_conditions:'Acidity or alkalinity',cause_unknown:'Cause unknown'}
function parseWater(feature,service,noGeometry=false){
 const a=Object.fromEntries(Object.entries(feature.attributes||{}).map(([k,v])=>[k.toLowerCase(),v]))
 const area=service.endsWith("/2"),paths=area?feature.geometry?.rings:feature.geometry?.paths
 if(a.isimpaired!=='Y'||!a.assessmentunitidentifier||(!noGeometry&&(!Array.isArray(paths)||!paths.length||!paths.every(path=>Array.isArray(path)&&path.length>1&&path.every(p=>Number.isFinite(p[0])&&Number.isFinite(p[1])&&Math.abs(p[0])<=180&&Math.abs(p[1])<=90)))))return null
 let url='https://mywaterway.epa.gov/'
 try{const u=new URL(a.waterbodyreportlink);if(u.protocol==='https:'&&u.hostname==='mywaterway.epa.gov'&&u.pathname.startsWith('/waterbody-report/'))url=u.href}catch{}
 const causes=Object.keys(a).filter(k=>a[k]==='Cause'&&!uses[k]).map(k=>causeLabels[k]||k.replaceAll('_',' ').replace(/^./,x=>x.toUpperCase()))
 return {area,oid:a.objectid,name:a.assessmentunitname||a.assessmentunitidentifier,org:a.organizationid||'',id:a.assessmentunitidentifier,cycle:a.reportingcycle||'',state:a.state||'',stage:a.cyclestatus||'',causes,uses:Object.keys(uses).filter(k=>a[k]==='Not Supporting').map(k=>uses[k]),url,service,paths}
}
function touchesLine(s,path){
 // A polyline is open. Never connect its last coordinate to its first.
 for(let i=0;i<path.length;i++){
  const p=path[i]
  if(s.has(p))return true
  if(!i)continue
  const q=path[i-1]
  if(Math.max(p[0],q[0])<s.bounds.getWest()||Math.min(p[0],q[0])>s.bounds.getEast()||Math.max(p[1],q[1])<s.bounds.getSouth()||Math.min(p[1],q[1])>s.bounds.getNorth())continue
  if(s.xy.some((v,j)=>intersects(v,s.xy[(j+1)%s.xy.length],p,q)))return true
 }
 return false
}
function streamUnits(dataset,shape){
 const byId=new Map()
 for(const item of dataset.rows){
 const paths=shape?(item.area?(touches(shape,item.paths)?item.paths:[]):item.paths.filter(path=>touchesLine(shape,path))):item.paths
 if(!paths.length)continue
 const key=JSON.stringify([item.area,item.org,item.id,item.cycle])
 if(!byId.has(key))byId.set(key,{...item,paths:[]})
 byId.get(key).paths.push(...paths)
 }
 return [...byId.values()].sort((a,b)=>String(a.name).localeCompare(String(b.name)))
}
function streamExtent(b){
 if(b.getEast()-b.getWest()>1.6||b.getNorth()-b.getSouth()>1.3||b.getWest()<-180||b.getEast()>180)return null
 return [Math.floor(b.getWest()*1000)/1000,Math.floor(b.getSouth()*1000)/1000,Math.ceil(b.getEast()*1000)/1000,Math.ceil(b.getNorth()*1000)/1000].join(',')
}
async function fetchStreams(b,signal,precise=false,area=false){
 const bbox=streamExtent(b),key=bbox+'|'+precise+'|'+area
 const cached=waterCache.get(key)
 if(cached&&Date.now()-cached.time<600000)return cached
 const params=new URLSearchParams({where:"isimpaired='Y'",geometry:bbox,inSR:4326,geometryType:'esriGeometryEnvelope',spatialRel:'esriSpatialRelIntersects',outFields:'*',outSR:4326,geometryPrecision:precise?6:5,resultRecordCount:400,f:'json'})
 if(!precise)params.set('maxAllowableOffset',Math.min(.00015,(b.getEast()-b.getWest())/2200).toFixed(7))
 for(const endpoint of streamServices){
  const service=area?endpoint.slice(0,-1)+'2':endpoint
  if(signal.aborted)throw Error('Cancelled')
  const controller=new AbortController(),cancel=()=>controller.abort()
  signal.addEventListener('abort',cancel,{once:true})
  const timer=setTimeout(cancel,8500)
  try{
   const r=await fetch(service+'/query?'+params,{signal:controller.signal,referrerPolicy:'no-referrer',credentials:'omit'})
   if(!r.ok)throw Error('No response')
   const d=await r.json()
   if(!Array.isArray(d.features)||d.error)throw Error('Invalid assessment')
   const rows=d.features.map(f=>parseWater(f,service)).filter(Boolean)
   if(signal.aborted)throw Error('Cancelled')
   if(d.features.length&&!rows.length)throw Error('No usable lines')
   const result={rows,time:Date.now(),service,partial:!!d.exceededTransferLimit||d.features.length>=400||rows.length!==d.features.length}
   if(waterCache.size>=4)waterCache.delete(waterCache.keys().next().value)
   waterCache.set(key,result)
   return result
  }catch{}finally{clearTimeout(timer);signal.removeEventListener('abort',cancel)}
 }
 throw Error('EPA stream service unavailable')
}
function streamCount(items,partial){
 return (partial?'Partial · ':'')+(items.length?items.length+' impaired water '+(items.length===1?'record':'records'):'No records returned')
}
const streamNote='Impaired means a water quality standard was not met for at least one use. Pink lines mark stream records. Shading shows assessment areas, which may include land. Missing data does not establish clean water.'
function streamLine(item){return item.paths.map(path=>path.map(([x,y])=>[y,x]))}
function streamInfo(item){
 const link=item.url==='https://mywaterway.epa.gov/'?'Open EPA water search':'Open EPA waterbody report'
 return '<div class=streamInfo><div class=cap>EPA · '+(item.area?'Assessment area':'Stream')+' · '+esc(item.state)+' · '+esc(item.cycle||'Cycle unavailable')+'</div><b>Reported causes</b><p>'+esc(item.causes.join(' · ')||'See the agency report for details')+'</p>'+(item.uses.length?'<b>Uses affected</b><p>'+esc(item.uses.join(' · '))+'</p>':'')+'<small>'+esc(item.org)+' · '+esc(item.id)+' · '+esc(item.stage)+'</small><a target="_blank" rel="noopener noreferrer" href="'+attr(item.url)+'">'+link+'</a></div>'
}
function inspectStream(item){
 closeMenu();hide()
 panel(item.name,'<div class=impLabel>'+(item.area?'Impaired water · assessment area':'Impaired stream')+'</div>'+streamInfo(item)+'<button class=streamFocus id=followWater>Show on map</button><p class=hint>'+streamNote+'</p><a target="_blank" rel="noopener" href="'+item.service+'">EPA assessment layer</a>')
 $('followWater').onclick=e=>focusStream(e.currentTarget,item)
}
function focusStream(button,item){
 leavePeek()
 const v=peekState={button,center:map.getCenter(),zoom:map.getZoom(),top:$('card').scrollTop,inner:0}
 $('card').hidden=true;closeMenu();datePanel(false)
 v.pin=(item.area?L.polygon:L.polyline)(streamLine(item),{pane:'selectedPlace',interactive:false,color:'#ff4878',weight:item.area?3:6,fillOpacity:.16}).addTo(map)
 map.fitBounds(v.pin.getBounds(),{paddingTopLeft:[30,25],paddingBottomRight:[30,160],maxZoom:15,animate:false})
 $('placeName').textContent=item.name;$('placeType').textContent=(item.area?'EPA assessment area · ':'EPA impaired stream · ')+(item.cycle||'Cycle unavailable')
 $('externalPlace').hidden=true;$('placeBar').hidden=false;$('backReport').focus({preventScroll:true})
}
function streamList(el,items){
 el.innerHTML=items.map((a,i)=>'<details class=streamRow><summary>'+esc(a.name)+' <small>'+(a.area?'Area':'Stream')+' · '+esc(a.state)+' · '+esc(a.cycle)+'</small></summary>'+streamInfo(a)+'<button class=streamFocus data-stream="'+i+'">Show on map</button></details>').join('')
 el.onclick=async e=>{const b=e.target.closest('[data-stream]');if(!b)return;let item=items[+b.dataset.stream];if(!item.paths){b.disabled=true;b.textContent='Locating…';try{const d=await epaQueryRows(item.service,{objectIds:item.oid,outFields:'*',outSR:4326,geometryPrecision:6,maxAllowableOffset:.00005});const full=parseWater(d.features[0],item.service);if(!full||full.id!==item.id)throw Error('Changed record');item=full}catch{b.textContent='Map unavailable · Retry';b.disabled=false;return}b.disabled=false;b.textContent='Show on map'}if(b.isConnected&&!$('card').hidden)focusStream(b,item)}
}
let streamTimer,viewRequest,areaRequest
function syncStreams(){
 clearTimeout(streamTimer);viewRequest?.abort();streams.clearLayers()
 const el=$('streamStatus')
 el.hidden=!$('impaired').checked;el.disabled=false;el.onclick=null
 if(el.hidden)return
 const b=map.getBounds()
 if(map.getZoom()<10||!streamExtent(b)){
 el.hidden=true;if(Math.abs(map.getCenter().lng)>=180){el.hidden=false;el.textContent='Move inside the water service area'}return
 }
 const job=viewRequest=new AbortController()
 el.textContent='Checking EPA waters…';el.disabled=true
 streamTimer=setTimeout(async()=>{
 try{
 const result=await fetchWaters(b,job.signal)
 if(job.signal.aborted)return
 const items=streamUnits(result)
 for(const a of items){
 const line=streamLine(a)
 if(a.area){
 L.polygon(line,{weight:2,color:'#eb5483',fillOpacity:.12,dashArray:'6 4',bubblingMouseEvents:false}).bindTooltip(esc(a.name)+' · Assessment area').on('click',()=>{if(!drawing&&!peekState)inspectStream(a)}).addTo(streams).bringToBack()
 continue
 }
 L.polyline(line,{interactive:false,color:'#341729',weight:7,opacity:.72}).addTo(streams).bringToBack()
 L.polyline(line,{interactive:false,color:'#ff6888',weight:4,opacity:1}).addTo(streams)
 L.polyline(line,{color:'#ff6888',weight:14,opacity:0,bubblingMouseEvents:false}).bindTooltip(esc(a.name)+' · Impaired').on('click',()=>{if(!drawing&&!peekState)inspectStream(a)}).addTo(streams)
 }
 el.disabled=false;el.textContent=streamCount(items,result.partial)+(items.length?' · View':' · About')
 el.onclick=()=>{hide();panel('Impaired waters','<p>'+streamNote+'</p><small>'+esc(streamCount(items,result.partial))+' in this view. '+(result.partial?'Zoom in to narrow the search.':'')+'</small><div id=streamResults></div><a href="https://www.epa.gov/waterdata/attains" target="_blank" rel="noopener">About EPA ATTAINS</a>');streamList($('streamResults'),items)}
 }catch{if(job.signal.aborted)return;el.disabled=false;el.textContent='Water data unavailable · Retry';el.onclick=syncStreams}
 },400)
}
$('impaired').onchange=()=>{setOverlay('impaired');syncStreams()}
map.on('moveend resize',syncStreams)

function areaWaterUI(s){
 const el=$('areaWater')
 if(!el||selection!==s)return
 if(!streamExtent(s.bounds)){el.innerHTML='<small>Choose a smaller area to check impaired streams.</small>';return}
 if(s.streamBusy)el.textContent='Checking EPA stream assessments…'
 else if(s.water){
 const w=s.water
 el.innerHTML='<details class=reportGroup id=areaWaterDetails><summary>'+streamCount(w.items,w.partial)+'</summary><small>'+streamNote+' '+(w.partial?'Partial data. Select a smaller area for better coverage.':'')+'</small><div id=areaWaterList></div>'+(w.items.some(i=>!i.area)?'<button id=waterGIS onclick="streamFile()">Stream lines · GeoJSON</button><small>Stream lines extend beyond your selection. The CSV includes both streams and assessment areas.</small>':'')+'<small>EPA ATTAINS · checked '+shortTime(w.time)+'</small></details>'
 streamList($('areaWaterList'),w.items)
 }else el.innerHTML='<button id=checkWaterArea onclick="areaStreams(selection)">'+(s.streamError?'Streams unavailable · Retry':'Check impaired waters')+'</button>'
 $('exportSelection').disabled=s.streamBusy||s.progress.startsWith('Checking')
}
async function areaStreams(s){
 if(!s||s.streamBusy||s.water||!streamExtent(s.bounds))return
 areaRequest?.abort()
 const job=areaRequest=new AbortController()
 s.streamBusy=true;areaWaterUI(s)
 try{
 const result=await fetchWaters(s.bounds,job.signal,true)
 if(selection!==s||job.signal.aborted)return
 s.water={items:streamUnits(result,s),time:result.time,partial:result.partial}
 }catch{s.streamError=true}
 finally{s.streamBusy=false;areaWaterUI(s)}
}
function streamFile(){
 const {items,partial,time}=selection.water
 const features=items.filter(a=>!a.area).map(({paths,...fields})=>({type:'Feature',properties:{...fields,causes:fields.causes.join(' | '),uses:fields.uses.join(' | '),partial,checked:new Date(time).toISOString(),scope:'Full intersecting paths'},geometry:{type:'MultiLineString',coordinates:paths}}))
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify({type:'FeatureCollection',features})],{type:'application/geo+json'}))
 a.download='EnviroTrace-impaired-streams.geojson';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}

async function fetchWaters(b,signal,precise=false){
 const jobs=await Promise.allSettled([fetchStreams(b,signal,precise,false),fetchStreams(b,signal,precise,true)])
 const data=jobs.filter(x=>x.status==='fulfilled').map(x=>x.value)
 if(!data.length)throw Error('No water layers')
 return {rows:data.flatMap(d=>d.rows),partial:data.length<2||data.some(d=>d.partial),time:Math.min(...data.map(d=>d.time))}
}
async function epaQueryRows(endpoint,params){
 const c=new AbortController(),alarm=setTimeout(()=>c.abort(),13000)
 try{
 const r=await fetch(endpoint+'/query?'+new URLSearchParams({...params,f:'json'}),{credentials:'omit',referrerPolicy:'no-referrer',signal:c.signal})
 if(!r.ok)throw Error('Service unavailable')
 const d=await r.json()
 if(!Array.isArray(d.features)||d.error)throw Error('Unavailable')
 return d
 }finally{clearTimeout(alarm)}
}
function nationalStreams(){
 closeMenu();hide()
 panel('U.S. impaired waters','<p class=hint>Explore EPA records by state. States use different boundaries and reporting cycles.</p><label class=waterLabel for=waterState>State or territory</label><select class=waterChoice id=waterState><option value="">Choose a state</option>'+Object.keys(stateNames).sort((a,b)=>stateNames[a].localeCompare(stateNames[b])).map(k=>'<option value="'+attr(k)+'">'+esc(stateNames[k])+'</option>').join('')+'</select><form id=waterForm><label for=waterTerm class=waterLabel>Waterbody name or ID (optional)</label><div class=waterSearch><input id=waterTerm type=search maxlength=75 placeholder="River, creek or ID"><button class=green>Find</button></div></form><div id=stateWaterResults aria-live=polite></div><p class=hint>'+streamNote+'</p><a target="_blank" rel="noopener" href="https://mywaterway.epa.gov/">EPA How’s My Waterway</a>')
 const el=$('stateWaterResults'),select=$('waterState'),input=$('waterTerm')
 let request=0,term=''
 async function search(page=0){
  const n=++request,state=select.value
  if(!/^[A-Z]{2}$/.test(state)){el.textContent='Choose a state first.';return}
  el.textContent='Checking EPA records…'
  const clean=term.toUpperCase().replace(/[^A-Z0-9 '._-]/g,' ').trim().replaceAll("'","''")
  const where="isimpaired='Y' AND state='"+state+"'"+(clean?" AND (UPPER(assessmentunitname) LIKE '%"+clean+"%' OR UPPER(assessmentunitidentifier) LIKE '%"+clean+"%')":"")
  const results=await Promise.allSettled([1,2].map(async layer=>{
    for(const root of streamServices){
     const service=root.slice(0,-1)+layer
     try{
     const d=await epaQueryRows(service,{where,outFields:'*',returnGeometry:'false',orderByFields:'assessmentunitname,OBJECTID',resultOffset:page*12,resultRecordCount:12})
     return {items:d.features.map(x=>parseWater(x,service,true)).filter(Boolean),more:d.exceededTransferLimit||d.features.length===12}
     }catch{}
    }
    throw Error('Unavailable')
  }))
  if(n!==request||!el.isConnected)return
  const groups=results.filter(r=>r.status==='fulfilled').map(r=>r.value)
  if(!groups.length){el.textContent='EPA records unavailable. Try again or open How’s My Waterway below.';return}
  const items=groups.flatMap(g=>g.items).sort((a,b)=>a.name.localeCompare(b.name))
  el.innerHTML='<small>'+(groups.length<2?'Partial coverage · ':'')+(items.length?'Page '+(page+1)+' · '+items.length+' records · '+esc(state):'No matching records on this page.')+'</small><div id=stateUnits></div><div class=indexActions>'+(page?'<button id=prevWater>Previous</button>':'')+(groups.some(g=>g.more)?'<button id=nextWater>Next</button>':'')+'</div>'
  streamList($('stateUnits'),items)
  if($('prevWater'))$('prevWater').onclick=()=>search(page-1)
  if($('nextWater'))$('nextWater').onclick=()=>search(page+1)
  $('card').scrollTop=0
 }
 select.onchange=()=>{term=input.value.trim();search()}
 $('waterForm').onsubmit=e=>{e.preventDefault();term=input.value.trim();search()}
}
function streamExample(){
 resetAll();switchBase(true);map.setView([38.606,-90.321],12,{animate:false})
 $('impaired').checked=true;syncStreams();repaintSites()
}
window.addEventListener('hashchange',()=>{if(location.hash==='#streams'&&lastScan)streamExample()})
