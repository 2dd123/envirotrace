// Place summaries and two-place comparisons live in memory only.
let pairA=null,pairB=null,pairTask=0
const nearbyDistance=n=>n<.05?'under 0.05 mi':n.toFixed(2)+' mi'
function describePoint(o){
 const parts=o.origin?.label?.split(' · ').slice(1).join(' · ')
 return parts|| (o.label==='Map center'?'Map center':'Selected point')
}
function pointName(o){
 return o.label==='Map center'||o.label==='Coordinate reference'?o.p.lat.toFixed(4)+', '+o.p.lng.toFixed(4):o.label
}
function pointMetadata(o){
 return '<details id=aboutCenter><summary>'+esc(describePoint(o))+'</summary><div>'+esc(o.p.lat.toFixed(5)+', '+o.p.lng.toFixed(5))+(o.origin?.gid?' · Census ID '+esc(o.origin.gid):'')+'<p>The radius starts here. A place or ZIP point represents a single location. Results can change across town.</p></div></details>'
}
function distanceControl(id,action){
 return '<select id="'+id+'" aria-label="Nearby search distance" onchange="'+action+'">'+[1,3,5,10].map(n=>'<option value="'+n+'" '+(rangeMiles===n?'selected':'')+'>'+n+' mi</option>').join('')+'</select>'
}
function updateRadius(n){
 rangeMiles=+n
 const o=quickState
 quick(o.p,o.label,o.d,o.origin)
 $('radiusChoice').focus({preventScroll:true})
}
function nearbyAir(p,radius){
 const recent=airNow.filter(aqiRecent).map(a=>({a,mi:map.distance(p,[a.lat,a.lon])/1609.344}))
 const inside=recent.filter(d=>d.mi<=radius).sort((a,b)=>b.a.aqi-a.a.aqi||a.mi-b.mi)
 return {inside,nearest:recent.filter(d=>d.mi>radius&&d.mi<=50).sort((a,b)=>a.mi-b.mi)[0]}
}
function quickAir(p){
 const {inside,nearest}=nearbyAir(p,rangeMiles),hit=inside[0],a=hit?.a,c=a&&aqiCategory(a.aqi)
 const meta=a?esc(a.name)+' · '+esc(a.pollutant)+' · '+nearbyDistance(hit.mi):nearest?'Closest recent reading is '+nearbyDistance(nearest.mi)+' away.':'No reporting point in range in the last 3 hours.'
 const headline=a?'<i class=dot style="background:'+c.color+'"></i>'+a.aqi+' AQI · '+esc(c.label):'No recent AQI within '+rangeMiles+' mi'
 const details=a?inside.map(({a,mi})=>'<small>'+esc(a.name)+' · '+nearbyDistance(mi)+' · '+a.aqi+' AQI · '+shortTime(a.observed)+'</small>').join(''):nearest?'<p>Outside this radius · '+esc(nearest.a.name)+' · '+nearest.a.aqi+' AQI · '+shortTime(nearest.a.observed)+'</p>'+locateButton([nearest.a.lat,nearest.a.lon],nearest.a.name,'AirNow reporting point',10):''
 return '<details class="atRow airPeek"><summary><span>Air quality</span><b>'+headline+'</b><small>'+meta+(a?' · '+shortTime(a.observed):'')+'</small></summary><div>'+details+'<p>Highest preliminary reading within the radius in the last three hours. Conditions at a particular address can differ.</p><a href="https://www.airnow.gov/aqi/aqi-basics/" target="_blank" rel="noopener">AirNow categories</a></div></details>'
}
function nearbyPrograms(sites){
 const groups=Object.entries(cleanupNames).filter(([k])=>k!=='il_sites'||sites[k].length)
 return groups.map(([k,title])=>{
  const hit=sites[k][0],available=cleanup[k]?.length
  const label=!available?'Unavailable':hit?fmt(sites[k].length)+' · '+nearbyDistance(hit.miles):'None listed'
  const preview=hit?'<small>'+esc(hit.a[2])+'</small>':''
  return '<details class="atRow sitePeek"><summary><span>'+title+'</span><b>'+label+'</b>'+preview+'</summary><div>'+
   (!available?'No data loaded for this program.':hit?'<p>Closest record · '+esc([hit.a[4],hit.a[5]].filter(Boolean).join(' · '))+'</p>'+siteActions(hit.a):'No point in this program falls within the radius. Coverage varies.')+
   (sites[k].length>1?'<button class=briefLink onclick="openProgram(\''+k+'\')">See all '+fmt(sites[k].length)+' records</button>':'')+'</div></details>'
 }).join('')
}
function openProgram(key){
 fullReport()
 const row=$('evidence').querySelector('[data-program="'+key+'"]')
 if(!row)return
 row.open=true;row.querySelector('summary').focus();row.scrollIntoView({block:'start'})
}
function copyPoint(o){
 return {p:o.p,label:o.label,origin:o.origin}
}
function pairPrompt(){
 const line=$('pairPrompt');line.hidden=!pairA
 if(!pairA){line.replaceChildren();return}
 line.innerHTML='<span>'+(pairB?'Comparing two places':'Compare with <b>'+esc(pointName(pairA))+'</b>')+'</span>'+
  (pairB?'<button onclick="showPair()">View</button>':'')+'<button onclick="forgetPair()">Clear</button>'
}
function forgetPair(){
 pairTask++;pairA=pairB=null;pairPrompt()
 if($('duoReport')&&!$('card').hidden)hide()
}
function startPair(o=quickState){
 pairA=copyPoint(o);pairB=null
 hide();pairPrompt()
 if(matchMedia('(max-width:750px)').matches){$('side').classList.add('show');$('mobile').textContent='Map'}
 $('q').value='';$('placeChoices').replaceChildren()
 $('note').textContent='Search for a second place, or move the map and check its center.'
 $('side').scrollTop=0;$('q').focus()
}
function pairCounts(o,r){
 const hit=p=>Math.abs(p[0]-o.p.lat)<r/65&&map.distance(o.p,p)<=r*1609.344
 const a=nearbyAir(o.p,r).inside[0]?.a
 const stats={air:a,industrial:0,incident:0}
 for(const k of ['superfund','brownfields','rcra']){
  const data=cleanup[k]
  if(!data?.length){stats[k]=null;continue}
  stats[k]=0
  for(const row of data)if(hit([row[0],row[1]]))stats[k]++
 }
 for(const row of D)if(hit(row.point)){
  if(row[0]===0)stats.industrial++
  if(row[0]===2)stats.incident++
 }
 return stats
}
async function pointStats(o,r){
 const stats=pairCounts(o,r)
 try{
  const t=await lookup(locateCounty(o.p),o.p)
  if(t){stats.id=t[0];stats.health=healthValue(general[t[0]]);stats.year=general[t[0]]?.[0]}
 }catch{stats.failed=true}
 return stats
}
function visitPair(index){
 const o=index?pairB:pairA
 if(!o)return
 map.setView(o.p,12,{animate:false})
 quick(o.p,o.label,null,o.origin,true)
}
async function showPair(){
 if(!pairA||!pairB)return
 const a=pairA,b=pairB,r=rangeMiles,ticket=++pairTask
 closeMenu()
 const headings=[a,b].map((o,i)=>'<button class=pairPlace onclick="visitPair('+i+')" aria-label="Open report for '+attr(pointName(o))+'"><b>'+esc(pointName(o))+'</b><small>'+esc(describePoint(o))+'</small></button>').join('')
 panel('Compare places','<div id=duoReport><div class=pairTools><label for=pairDistance>Same radius</label>'+distanceControl('pairDistance','rangeMiles=+this.value;showPair()')+'</div><div class=pairNames>'+headings+'</div><div id=pairedData role=status>Checking both places…</div><div class=pairBottom><button id=pairCSV disabled>Export CSV</button><button onclick="startPair(pairA)">Change place</button><button onclick="forgetPair()">Clear</button></div></div>')
 const target=$('pairedData')
 const stats=await Promise.all([pointStats(a,r),pointStats(b,r)])
 if(ticket!==pairTask||!target.isConnected||$('card').hidden||pairA!==a||pairB!==b)return
 const sources=Object.fromEntries(Object.entries({air:'airnow',superfund:'superfund',brownfields:'brownfields',rcra:'rcra',industrial:'tri',incident:'noaa',health:'general'}).map(([k,id])=>[k,sourceDefinitions.find(x=>x[0]===id)[3]]))
 const measures=[['air','Highest recent AQI'],['superfund','Superfund sites'],['brownfields','EPA Brownfields'],['rcra','EPA corrective action'],['industrial','Industrial facilities'],['incident','NOAA incident locations'],['health','Adults reporting good or better health']]
 const rows=[['place','reference','latitude','longitude','radius_miles','scope','measure','value','unit','period_or_time','source_detail','source_url','generated_utc']]
 const now=new Date().toISOString()
 const content=measures.map(([k,label])=>{
  const cells=stats.map((s,i)=>{
   const air=k==='air',health=k==='health',o=i?b:a
   const val=air?s.air?.aqi:s[k],unit=air?'AQI':health?'percent':'locations'
   const period=air?s.air?.observed:health?s.year:'All loaded years'
   const extra=air?s.air?.name:health?s.id:''
   const detail=val==null?(air?'No recent reading':'Unavailable'):air?aqiCategory(val).label+' · '+shortTime(period):health?'CDC · '+s.year:''
   rows.push([pointName(o),describePoint(o),o.p.lat,o.p.lng,health?'':r,health?'Whole tract at point':'Radius',label,val??'',unit,period||'',extra||'',health&&s.id&&s.year?healthRecord(s.id,s.year):sources[k],now])
   return '<td><b>'+(val==null?'—':fmt(val)+(health?'%':''))+'</b>'+(detail?'<small>'+esc(detail)+'</small>':'')+'</td>'
  }).join('')
  return '<tbody><tr><th colspan=2 scope=rowgroup>'+label+(k==='health'?' · tract at center':'')+'</th></tr><tr>'+cells+'</tr></tbody>'
 }).join('')
 target.innerHTML='<table><caption>All saved years · map filters excluded</caption><thead><tr><th scope=col>'+esc(pointName(a))+'</th><th scope=col>'+esc(pointName(b))+'</th></tr></thead>'+content+'</table>'
 const mismatch=stats[0].year&&stats[1].year&&stats[0].year!==stats[1].year
 target.insertAdjacentHTML('beforeend','<p class=hint>Air shows the past three hours. Site programs can overlap. Health estimates describe whole census tracts. '+(mismatch?'These estimates cover different years. ':'')+'Counts cannot establish personal exposure or rank safety.</p>'+(stats.some(s=>s.failed)?'<button onclick="showPair()">Retry neighborhood data</button>':''))
 $('pairCSV').disabled=false;$('pairCSV').onclick=()=>saveRows(rows,'place-comparison')
}
