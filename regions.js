// Separate the geographic window from record filters. A border view can touch several states.
const stateFips='01AL 02AK 04AZ 05AR 06CA 08CO 09CT 10DE 11DC 12FL 13GA 15HI 16ID 17IL 18IN 19IA 20KS 21KY 22LA 23ME 24MD 25MA 26MI 27MN 28MS 29MO 30MT 31NE 32NV 33NH 34NJ 35NM 36NY 37NC 38ND 39OH 40OK 41OR 42PA 44RI 45SC 46SD 47TN 48TX 49UT 50VT 51VA 53WA 54WV 55WI 56WY 72PR'.split(' ')
const stateOf=Object.fromEntries(stateFips.map(s=>[s.slice(0,2),s.slice(2)]))
const stateViews=new Map()
const rcraPins=L.layerGroup().addTo(map),ilPins=L.layerGroup().addTo(map)
const prog={
 superfund:['Superfund','#8155ce','superToggle',7],
 brownfields:['Brownfields','#ab5722','brown',11],
 rcra:['Corrective action','#0876a3','rcraToggle',9],
 mo_sites:['MO cleanup outlines','#ce5daa','moBounds',11],
 il_sites:['IL Brownfields','#327d43','moBounds',11]
}
let coverage=[],localSites={},currentScope=''
function indexRegions(){
 for(const f of C){
  const code=stateOf[f.properties.STATE]
  if(!code)continue
  const [x,y,X,Y]=f.box
  if(!stateViews.has(code))stateViews.set(code,L.latLngBounds([]))
  stateViews.get(code).extend([y,x]).extend([Y,X])
 }
 stateViews.set('AK',L.latLngBounds([[51,-178],[71.5,-130]]))
 stateViews.set('HI',L.latLngBounds([[18.8,-160.4],[22.4,-154.7]]))
 for(const [k,pt] of Object.entries({GU:[13.45,144.76],VI:[18.15,-64.8],AS:[-14.3,-170.72],MP:[15.17,145.75]}))stateViews.set(k,L.latLng(pt).toBounds(95000))
}
function regionCodes(b){
 const l=b.getWest(),r=b.getEast(),s=b.getSouth(),n=b.getNorth(),codes=new Set()
 const win={xy:[[l,s],[r,s],[r,n],[l,n]],has:([x,y])=>x>=l&&x<=r&&y>=s&&y<=n}
 for(const f of C){
  const code=stateOf[f.properties.STATE]
  if(!code||codes.has(code))continue
  const [x,y,X,Y]=f.box
  if(x>r||X<l||y>n||Y<s)continue
  if((x>=l&&X<=r&&y>=s&&Y<=n)||f.polys.some(p=>touches(win,p)))codes.add(code)
 }
 return [...codes].sort()
}
function confirmScope(b,z){
 coverage=regionCodes(b)
 currentScope=coverage.length===1?stateNames[coverage[0]]:coverage.length>3?(coverage.length>40?'U.S. overview':coverage.length+' regions in view'):coverage.join(' · ')||'Explore U.S.'
 $('inspectText').textContent=z<7?'Explore by state':'Check this area'
 if(z>=9&&coverage.length===1){
  const county=locateCounty(map.getCenter())
  if(county)currentScope=county.properties.NAME+(county.properties.LSAD?' '+county.properties.LSAD:'')+', '+coverage[0]
 }
 $('scopeName').textContent=currentScope
 $('scopeBtn').title='Browse states and territories · '+currentScope
 $('scopeBtn').setAttribute('aria-label',currentScope+'. Choose a state or territory')
 $('scopeBtn').hidden=false
 $('healthHero').hidden=z<9
 $('surface').classList.toggle('wideView',z<7)
}
function statePicker(){
 closeMenu();hide();datePanel(false)
 const active=coverage.length<=8?coverage:[]
 panel('Explore the U.S.','<p class=hint>Move to a state or territory. Your layers stay on. Counts follow the visible map, including across borders.</p><input type=search autocomplete=off id=stateSearch placeholder="State name or code" aria-label="Find a state or territory"><div id=stateResults></div>')
 const box=$('stateSearch'),list=$('stateResults')
 function update(){
  const term=box.value.trim().toLowerCase()
  const states=[...stateViews.keys()].filter(k=>stateNames[k]&&[k,stateNames[k]].some(s=>s.toLowerCase().includes(term))).sort((a,b)=>Number(active.includes(b))-Number(active.includes(a))||Number(b.toLowerCase()===term)-Number(a.toLowerCase()===term)||stateNames[a].localeCompare(stateNames[b]))
  list.innerHTML=states.map(k=>'<button class=regionRow data-state="'+k+'"><strong>'+k+'</strong>'+esc(stateNames[k])+(active.includes(k)?'<small>In view</small>':'')+'</button>').join('')||'<p>No matches. Try a two-letter code.</p>'
 }
 list.onclick=e=>{const b=e.target.closest('[data-state]');if(b)selectState(b.dataset.state)}
 box.oninput=update;box.onkeydown=e=>{if(e.key==='Enter')list.querySelector('button')?.click()}
 update();if(innerWidth>750)box.focus()
}
function selectState(code){
 if(!stateViews.has(code))return
 closeMenu();hide();datePanel(false);cancelSearch()
 $('state').value='';$('q').value='';$('placeChoices').replaceChildren();$('note').textContent='';lastSearch=null
 map.invalidateSize({pan:false})
 map.fitBounds(stateViews.get(code),{paddingTopLeft:[18,60],paddingBottomRight:[18,90],maxZoom:11,animate:false})
 apply(false)
}
function sampleView(){return ['#streams','#cleanup','#stl'].includes(location.hash)}
function nationalView(){
 map.fitBounds([[24.4,-125],[49.6,-66]],{paddingTopLeft:[10,48],paddingBottomRight:[10,66],animate:false})
}
function cleanupExample(){
 resetAll()
 map.setView([38.63,-90.175],11,{animate:false})
 for(const id of ['superToggle','moBounds','rcraToggle'])$(id).checked=true
 repaintSites()
 $('mapKey').open=innerWidth>750
}
function keySwatch(key){
 const c=prog[key][1]
 return '<i aria-hidden="true" class="programDot '+key+'" style="--swatch:'+c+'"></i>'
}
function programRow(a,key){
 const blurb=key==='rcra'?'EPA ID ':key==='il_sites'?'Illinois ID ':'ID '
 return '<div class=programRow><strong>'+esc(a[2])+'</strong><small>'+esc(a[7]+' · '+blurb+a[3])+'</small><span>'+esc([a[4],a[5]].filter(Boolean).join(' · '))+'</span>'+(a[9]?'<small>'+esc(a[9])+'</small>':'')+siteActions(a)+'</div>'
}
function stateRow(a){
 return '<div class=programRow><strong>'+esc(a[0])+'</strong><small>Missouri DNR · '+esc(a[1])+'</small><div class=placeActions>'+locateButton(a[3].getCenter(),a[0],'Site bounds center',14)+'<a href="https://dnr.mo.gov/waste-recycling/data-e-services/environmental-site-tracking-research-tool-e-start" target="_blank" rel="noopener">E-Start files</a></div></div>'
}
function programNote(key){
 return key==='il_sites'?'Illinois EPA program records can also appear in the federal Brownfields layer. Completion refers to a program record.':key==='rcra'?'EPA’s RCRA program tracks work to address releases at hazardous waste facilities. Records can include completed remedies.':'A listing or site outline alone cannot establish current contamination or exposure.'
}
function extraMarkers(key,layer,z){
 const groups=new Map()
 for(const a of localSites[key]){
  const p=map.project([a[0],a[1]]),cell=z>=15?a[0]+','+a[1]:Math.floor(p.x/35)+','+Math.floor(p.y/35)
  if(!groups.has(cell))groups.set(cell,[])
  groups.get(cell).push(a)
 }
 for(const group of groups.values()){
  const a=group[0],n=group.length
  const marker=L.circleMarker([a[0],a[1]],{radius:n>1?13:8,color:'#fff',weight:2,fillColor:prog[key][1],fillOpacity:1,bubblingMouseEvents:false}).addTo(layer)
  if(n>1)marker.bindTooltip(String(n),{permanent:true,direction:'center',className:'num'})
  else marker.bindTooltip(esc(a[2]))
  marker.on('click',()=>{
   hide()
   panel(prog[key][0],'<p class=hint>'+programNote(key)+'</p>'+group.map(x=>programRow(x,key)).join('')+'<button class=green id=siteCheck>Check nearby records</button>')
   $('siteCheck').onclick=()=>quick([a[0],a[1]],a[2])
  })
 }
}
function relevant(k){
 return k==='mo_sites'?coverage.includes('MO')||localSites.mo_sites.length>0:k==='il_sites'?coverage.includes('IL')||localSites.il_sites.length>0:true
}
function inScope(key){
 const rows=key==='mo_sites'?moSites:cleanup[key]
 return rows?.length?fmt(localSites[key].length):'Unavailable'
}
function activePrograms(){return Object.keys(prog).filter(k=>$(prog[k][2]).checked&&relevant(k))}
function cleanupDirectory(){
 const entries=Object.keys(prog).filter(relevant)
 const center=map.getCenter()
 const copy=Object.fromEntries(entries.map(k=>[k,localSites[k]]))
 const initial=activePrograms()
 closeMenu();hide()
 panel('Cleanup records','<p class=hint>All programs in this map window, including hidden layers. Closest to the center first. One property can have several records.</p><select aria-label="Cleanup program" id=programFilter><option value="">All programs</option>'+entries.map(k=>'<option value="'+k+'">'+prog[k][0]+' · '+inScope(k)+'</option>').join('')+'</select><input id=programSearch type=search placeholder="Site name, ID or state code" aria-label="Search cleanup records"><div id=programSummary role=status></div><div id=programResults></div><button class=briefLink id=morePrograms>Show more</button>')
 const sel=$('programFilter'),search=$('programSearch'),list=$('programResults'),more=$('morePrograms')
 const all=entries.flatMap(k=>copy[k].map(a=>({k,a})))
 function refresh(){
  const q=norm(search.value.trim()),key=sel.value
  const results=all.filter(({k,a})=>(!key||k===key)&&(!q||norm(k==='mo_sites'?a[0]+' '+a[1]+' MO':a[2]+' '+a[3]+' '+a[7]).includes(q)))
  for(const x of results)x.d=map.distance(center,x.k==='mo_sites'?x.a[3].getCenter():[x.a[0],x.a[1]])
  results.sort((x,y)=>x.d-y.d)
  $('programSummary').textContent=fmt(results.length)+' matching records'+(key?' · '+programNote(key):' · All reporting years')
  let cursor=0;list.replaceChildren()
  function next(){
   for(const {k,a} of results.slice(cursor,cursor+15)){
    list.insertAdjacentHTML('beforeend','<div class=programType>'+keySwatch(k)+prog[k][0]+'</div>'+(k==='mo_sites'?stateRow(a):programRow(a,k)))
   }
   cursor+=15;more.hidden=cursor>=results.length
  }
  next();more.onclick=next
 }
 if(initial.length===1)sel.value=initial[0]
 search.oninput=refresh;sel.onchange=refresh;refresh()
}
function repaintSites(){
 parcels.clearLayers();brownPins.clearLayers()
 const b=map.getBounds(),z=map.getZoom()
 superPins.clearLayers();rcraPins.clearLayers();ilPins.clearLayers()
 if(!C||!cleanup.superfund)return
 confirmScope(b,z)
 const inBox=a=>b.contains([a[0],a[1]])
 const win={xy:[b.getSouthWest(),b.getNorthWest(),b.getNorthEast(),b.getSouthEast()].map(p=>[p.lng,p.lat]),has:([x,y])=>b.contains([y,x])}
 localSites={superfund:cleanup.superfund.filter(inBox),rcra:cleanup.rcra.filter(inBox),brownfields:cleanup.brownfields.filter(inBox),il_sites:cleanup.il_sites.filter(inBox),mo_sites:moSites.filter(a=>a[3].intersects(b)&&(b.contains(a[3])||touches(win,a[4])))}
 if($('rcraToggle').checked&&z>=9)extraMarkers('rcra',rcraPins,z)
 if($('moBounds').checked&&z>=11)extraMarkers('il_sites',ilPins,z)
 if($('superToggle').checked&&z>=7){
 const hits=localSites.superfund
 for(const a of hits){
 const site=L.circleMarker([a[0],a[1]],{radius:z<8?5:9,color:'#fff',weight:2,fillColor:'#8155ce',fillOpacity:1,bubblingMouseEvents:false}).addTo(superPins)
 site.bindTooltip(esc(a[2])).on('click',()=>{hide();panel(a[2],'<div class=cap>EPA Superfund · '+esc(a[7])+'</div><div class=box>'+esc(a[4]+' '+a[5])+'<small>EPA ID '+esc(a[3])+'</small>'+siteActions(a)+'</div><p class=hint>An EPA reference point does not indicate the extent of contamination.</p><button id=siteCheck class=green>Check nearby records</button>');$('siteCheck').onclick=()=>quick([a[0],a[1]],a[2])})
 }
 }
 if($('brown').checked){
 if(z>=11){
 const list=localSites.brownfields
 const groups=new Map()
 for(let a of list){let p=map.project([a[0],a[1]]),key=z>=16?a[0]+','+a[1]:Math.floor(p.x/34)+','+Math.floor(p.y/34);if(!groups.has(key))groups.set(key,[]);groups.get(key).push(a)}
 for(const group of groups.values()){
 let a=group[0],n=group.length
 const marker=L.circleMarker([a[0],a[1]],{radius:n>1?13:7,color:'#fff',weight:2,fillColor:'#ab5722',fillOpacity:1,bubblingMouseEvents:false}).addTo(brownPins)
 if(n>1)marker.bindTooltip(String(n),{permanent:true,direction:'center',className:'num'})
 else marker.bindTooltip(esc(a[2]))
 marker.on('click',()=>{layerMenu(false);if(n>1&&z<16){map.setView([a[0],a[1]],Math.min(16,z+2));return}
 hide();panel(n>1?'Brownfields at this point':a[2],'<div class=cap>EPA Brownfields</div><p>Program records alone do not establish current contamination or cleanup status.</p>'+group.map(x=>'<div class=box><strong>'+esc(x[2])+'</strong><small> · '+esc(x[7])+' · '+esc(x[3])+'</small>'+siteActions(x)+'</div>').join('')+'<button class=green id=siteCheck>Check nearby records</button>');$('siteCheck').onclick=()=>quick([a[0],a[1]],a[2])})
 }
 }}
 if($('moBounds').checked&&z>=11&&relevant('mo_sites')){
 for(const [name,id,rings,box] of localSites.mo_sites){
 if(!b.intersects(box))continue
 L.polygon(rings,{color:'#ce5daa',weight:2,dashArray:'6 3',fillOpacity:.11,bubblingMouseEvents:false}).addTo(parcels).bindTooltip(esc(name)).on('click',()=>{hide();panel(name,'<div class=cap>Missouri DNR · '+esc(id)+'</div>'+locateButton(box.getCenter(),name,'Site bounds center',14)+'<p>State cleanup site boundary. This layer includes several programs. It does not delineate contamination.</p><a href="https://dnr.mo.gov/waste-recycling/data-e-services/environmental-site-tracking-research-tool-e-start" target="_blank" rel="noopener">Check E-Start files</a>')})
 }
 }
 const enabled=activePrograms()
 const all=enabled.reduce((n,key)=>n+localSites[key].length,0)
 const listed=enabled.filter(k=>z>=prog[k][3]).reduce((n,k)=>n+localSites[k].length,0)
 const badge=$('siteStatus')
 const missing=enabled.some(k=>inScope(k)==='Unavailable')
 badge.textContent=enabled.length?(fmt(all)+' cleanup records'+(missing?' · Partial':all>listed?' · Zoom in':' · View')):''
 badge.hidden=!enabled.length
 $('stateChoice').hidden=!(relevant('mo_sites')||relevant('il_sites'))&& !$('moBounds').checked
 const captions=[]
 if(relevant('mo_sites'))captions.push('Missouri outlines · '+inScope('mo_sites'))
 if(relevant('il_sites'))captions.push('Illinois Brownfields · '+inScope('il_sites'))
 $('extraNames').style.whiteSpace='pre-line'
 $('extraNames').textContent=captions.join('\n')||'No state supplement in this window'
 $('stateChoice').classList.toggle('paused',!captions.length)
 $('scopeCaption').textContent=currentScope
 for(const k of ['superfund','brownfields','rcra'])$('hits_'+k).textContent=inScope(k)
 let total=Number($('superToggle').checked)+Number($('brown').checked)+Number($('rcraToggle').checked)+Number($('moBounds').checked&&captions.length>0)+Number($('impaired').checked)+Number($('waterToggle').checked)
 $('layerBtn').classList.toggle('enabled',!!total||document.body.classList.contains('photo'))
 $('layerTotal').textContent=total||''
 $('layerTotal').hidden=!total
 $('browsePrograms').textContent='Browse cleanup records'
 updateKey()
}

function updateKey(){
 const key=$('mapKey')
 if(!key||!localSites.rcra)return
 const healthMode=mapMode==='health'
 const over=mapMode==='overview'
 const b=map.getBounds(),z=map.getZoom()
 const program=activePrograms()
 const items=[]
 const row=(icon,label,count='')=>items.push('<div>'+icon+'<span>'+label+'</span><b>'+esc(count)+'</b></div>')
 if(!healthMode&&!(wideOverview()&&airFocus)){
 const tally=[0,0,0]
 for(const d of view)tally[d[0]]++
 types.forEach((name,i)=>{
  if((over&&i===1)||!tally[i])return
  const color=over?['#247d81','','#42658d'][i]:colors[i]
  row('<i class=dot style="background:'+color+'"></i>',name,fmt(tally[i]))
 })
 if(hasMixed)row('<i class=dot style="background:'+(over?'#63778b':'#183f50')+'"></i>','Mixed group')
 }
 for(const k of program){
  const label=z<prog[k][3]&&localSites[k].length?'Zoom in':inScope(k)
  row(keySwatch(k),prog[k][0],label)
 }
 if($('waterToggle').checked)row('<i class=sampleWater></i>','Waterways',z<11?'Zoom in':'')
 if($('impaired').checked)row('<i class=sampleImpaired></i>','Impaired waters',z<10?'Zoom in':'')
 $('aqiLegend').hidden=healthMode&&!items.length
 if(wideOverview()&&airFocus)row('<i class=dot style="background:#278b52"></i>','AirNow readings')
 $('keyScope').textContent=currentScope
 $('keyEntries').innerHTML=items.join('')||'<small>No matching locations in view</small>'
 $('keyBlurb').textContent=wideOverview()&&airFocus?'One reading per group. Numbers show AQI. Gray readings are older than three hours.':$('impaired').checked?'Pink shading is an assessment area. Numbers on grouped pins count records.':'Numbers on grouped pins count records. Programs can overlap.'
 $('keyAir').hidden=!over||(wideOverview()&&!airFocus)||!airNow.some(a=>(!$('state').value||a.state===$('state').value)&&b.contains([a.lat,a.lon]))
 if(!$('keyAir').children.length)$('keyAir').innerHTML='<b>Air quality · AQI</b><div class=aqiScale>'+aqiScale.map(c=>'<span style="background:'+c.color+'"></span>').join('')+'</div><div class=line><small>Good</small><small>Hazardous</small></div><small class=legendExplanation>Gray = older than 3h · reporting-area reference points.</small><details id=airSteps><summary>AQI categories</summary>'+aqiScale.map(c=>'<div class="hrow"><i class=dot style="background:'+c.color+'"></i><span>'+esc(c.label)+'</span><b>'+c.max+'</b></div>').join('')+'<small>AQI upper limits. <a href="https://www.airnow.gov/aqi/aqi-basics/" target="_blank">EPA</a></small></details>'
 $('keyPrograms').hidden=!program.length
}
let hasMixed=false,airFocus=false
function wideOverview(){return mapMode==='overview'&&map.getZoom()<7}
function toggleWideAir(){airFocus=!airFocus;render()}
function resetLayers(){
 for(const id of ['impaired','waterToggle','superToggle','brown','rcraToggle','moBounds'])$(id).checked=false
 syncStreams();syncWater();repaintSites()
}

function stateFileLinks(p){
 const codes=regionCodes(L.latLng(p).toBounds(rangeMiles*3218.688))
 return (codes.includes('MO')?'<a href="https://dnr.mo.gov/waste-recycling/data-e-services/environmental-site-tracking-research-tool-e-start" target="_blank" rel="noopener">Missouri E-Start</a> · ':'')+(codes.includes('IL')?'<a href="https://epa.illinois.gov/topics/cleanup-programs/bol-database.html" target="_blank" rel="noopener">Illinois Bureau of Land</a> · ':'')
}
