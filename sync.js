// Fetch the same public files for every location. Neither searches nor shapes are sent.
const feedsRoot='https://raw.githubusercontent.com/2dd123/envirotrace/main/feeds/'
const fileHashes=FEED_HASHES
const dailyKeys=['tri','aqs','noaa','cdc','cdc_context','general','mo_sites','rcra','il_sites','superfund','brownfields']
let workingData,checking=false,checked=0,waiting=null,checkTimer,installing=false
const stamp=x=>Date.parse(x)||0
const shortTime=x=>new Date(x).toLocaleString(undefined,{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})
function syncText(msg){
 $('syncText').textContent=msg
 $('feedInfo').textContent=msg
}
async function readPublic(file,compressed=false){
 const controller=new AbortController(),alarm=setTimeout(()=>controller.abort(),compressed?22000:9500)
 try{
 const r=await fetch(feedsRoot+file,{credentials:'omit',referrerPolicy:'no-referrer',cache:compressed?'default':'no-store',signal:controller.signal})
 if(!r.ok)throw Error('Feed unavailable')
 if(!compressed)return await r.json()
 const buf=await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
 if(buf.byteLength>65000000)throw Error('File too large')
 const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buf)),b=>b.toString(16).padStart(2,'0')).join('')
 if(digest!==compressed)throw Error('Mismatched layer')
 return JSON.parse(new TextDecoder().decode(buf))
 }finally{clearTimeout(alarm)}
}
function validateAir(a){
 if(a?.schema!==1||!a.status?.importedAt||!Array.isArray(a.rows)||a.rows.length<50||!a.rows.every(r=>r&&Number.isInteger(r.aqi)&&r.aqi>=0&&r.aqi<=500&&Number.isFinite(r.lat)&&Math.abs(r.lat)<=90&&Number.isFinite(r.lon)&&Math.abs(r.lon)<=180&&typeof r.name==='string'&&stamp(r.observed)>0&&stamp(r.observed)<=Date.now()+1800000))throw Error('Invalid air observations')
 return a
}
async function getDaily(){
 const d=await readPublic('index.json')
 if(d?.schema!==1||!d.hashes||!d.status?.nci)throw Error('Invalid daily index')
 const changes={},meta={},hashes={}
 for(const k of [...dailyKeys,'nci']){
 const entry=d.status[k]
 if(!entry||stamp(entry.checkedAt)<=stamp(sourceMeta[k]?.checkedAt)||stamp(entry.importedAt)<stamp(sourceMeta[k]?.importedAt))continue
 const hash=d.hashes[k]
 if(k!=='nci'&&hash!==fileHashes[k]&&(hash||entry.importedAt)){
 if(!/^[0-9a-f]{64}$/.test(hash))throw Error('Missing data version')
 const layer=await readPublic(k+'.gz?v='+hash,hash)
 if(['general','cdc','cdc_context'].includes(k)?(!layer||!Object.keys(layer).length):!Array.isArray(layer)||!layer.length)throw Error('Empty layer')
 changes[k]=layer;hashes[k]=hash
 }
 meta[k]=entry
 }
 return {changes,meta,hashes}
}
function pendingMap(){
 if(!waiting||installing||drawing||peekState||!$('card').hidden||document.querySelector('dialog[open]'))return
 const {changes,hashes,meta,base}=waiting
 installing=true
 try{
 Object.assign(workingData,changes)
 Object.assign(sourceMeta,meta)
 if(Object.keys(changes).length)installLayers(workingData,base)
 Object.assign(fileHashes,hashes)
 waiting=null;renderSourceStatus()
 if(selection)fillSelection(selection,false)
 if(base)apply(false);else render()
 syncText(feedLabel)
 }finally{installing=false}
}
let feedLabel='Saved data'
async function checkFeeds(force=false){
 if(checking||!workingData)return
 pendingMap()
 if(waiting||(!force&&Date.now()-checked<900000))return
 checking=true;checked=Date.now();$('checkNow').disabled=true
 syncText('Checking for updates…')
 try{
 const [air,daily]=await Promise.allSettled([readPublic('air.json').then(validateAir),getDaily()])
 const {changes,hashes,meta}=daily.value||{changes:{},hashes:{},meta:{}}
 const a=air.value
 if(a&&stamp(a.status.importedAt)>stamp(sourceMeta.airnow?.importedAt)&&stamp(a.latest)>=Math.max(0,...airNow.map(v=>stamp(v.observed)))){
 changes.airnow=a.rows;meta.airnow=a.status
 }
 const base=['aqs','tri','noaa'].some(k=>changes[k])?(await originalRecords())[2]:null
 const failures=[air,daily].filter(x=>x.status==='rejected').length
 feedLabel=failures===2?'Offline check failed · saved data':failures?'Partial refresh · some saved data':'Feeds checked · '+shortTime(Date.now())
 if(Object.keys(changes).length||Object.keys(meta).length){
 waiting={changes,hashes,meta,base}
 pendingMap()
 }
 syncText(waiting?'Updates ready · close report to apply':feedLabel)
 }catch{syncText('Update unavailable · saved data')}
 finally{checking=false;$('checkNow').disabled=false}
}
function scheduleFeeds(){
 clearTimeout(checkTimer)
 checkTimer=setTimeout(()=>checkFeeds(),450)
}
function startFeeds(){
 map.on('moveend',scheduleFeeds)
 document.addEventListener('visibilitychange',()=>{if(!document.hidden){renderAQI();scheduleFeeds()}})
 window.addEventListener('online',()=>checkFeeds(true))
 new MutationObserver(()=>{if(waiting)scheduleFeeds()}).observe($('card'),{attributes:true,attributeFilter:['hidden']})
 document.querySelectorAll('dialog').forEach(d=>d.addEventListener('close',scheduleFeeds))
 setInterval(()=>{if(!document.hidden){renderAQI();checkFeeds()}},60000)
 checkFeeds()
}
