import { spawn } from 'node:child_process'
import {readFileSync,writeFileSync,rmSync,mkdtempSync} from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
const root=fileURLToPath(new URL('../../',import.meta.url)),test=process.argv.includes('--draft')
const rush=process.argv.includes('--rushes')
const site=pathToFileURL(process.env.WEDDING_SCREENING_DIR?path.join(process.env.WEDDING_SCREENING_DIR,'良辰_布光对照.html'):path.join(root,test?'check/light_review.html':'output/良辰_布光对照.html')).href
const port=11300+Math.floor(Math.random()*1200), tmp=mkdtempSync(path.join(os.tmpdir(),'wedding-screen-'))
const child=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless=new','--disable-gpu','--disable-extensions','--no-first-run','--disable-sync','--mute-audio','--autoplay-policy=no-user-gesture-required','--disable-background-networking','--remote-debugging-port='+port,'--user-data-dir='+tmp,'about:blank'],{stdio:'ignore'})
const pause=ms=>new Promise(r=>setTimeout(r,ms))
try{
 let tab
 for(let j=0;j<40&&!tab;j++){
    await pause(160)
    try{tab=await(await fetch('http://127.0.0.1:'+port+'/json/new?'+encodeURIComponent(site),{method:'PUT'})).json()}catch{}
 }
 if(!tab)throw Error('Unable to open headless page')
 const sock=new WebSocket(tab.webSocketDebuggerUrl)
 await new Promise((r,e)=>{sock.onopen=r;sock.onerror=e})
 let id=0
 const queue=new Map(),warnings=[]
 sock.onmessage=({data})=>{
    const r=JSON.parse(data)
    if(r.id&&queue.has(r.id)){queue.get(r.id)(r.result||r.error);queue.delete(r.id)}
    if(r.method==='Runtime.exceptionThrown')warnings.push(r.params.exceptionDetails.exception?.description||r.params.exceptionDetails.text)
    if(r.method==='Log.entryAdded'&&r.params.entry.level==='error')warnings.push(r.params.entry.text)
 }
 const send=(method,params={})=>new Promise(ok=>{queue.set(++id,ok);sock.send(JSON.stringify({id,method,params}))})
 const js=async expression=>{
   const r=await send('Runtime.evaluate',{expression,awaitPromise:true,userGesture:true,returnByValue:true})
   if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text)
   return r.result?.value
 }
 const shot=async name=>{
    await pause(280)
    const {data}=await send('Page.captureScreenshot',{format:'jpeg',quality:87})
    writeFileSync(path.join(root,'check',name+'.jpg'),Buffer.from(data,'base64'))
 }
 const size=async(width,height)=>{await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<620});await pause(250)}
 await send('Runtime.enable');await send('Page.enable');await send('Log.enable')
 await size(1312,820);await send('Page.reload')

 for(let i=0;i<50;i++){
  if(await js('document.querySelectorAll("#areas .row").length===10'))break
  await pause(150)
 }
 assert.equal(await js('document.querySelectorAll("#areas .row").length'),10)
 const testView=async(c,k)=>{
  let facts=await js('(async()=>{document.querySelectorAll("#cameras button")['+c+'].click();document.querySelectorAll("#looks button")['+k+'].click();await Promise.all([$("base").decode(),$("topImg").decode()]);return [$("base").naturalWidth,$("base").naturalHeight,$("chosen").innerText,$("base").alt,$("base").src!==$("topImg").src,$("areas").children.length]})()')
  console.log(c,k,facts)
  assert(facts[0]>=960&&facts[1]>=540&&facts[0]*9===facts[1]*16)
  assert(facts[3].includes(facts[2])&&facts[5]===10)
  if(!test)assert.equal(facts[4],true)
 }
 for(let i=0;i<4;i++)for(let k=0;k<3;k++)await testView(i,k)
 await testView(0,2)
 await shot('light_desk')
 await js('$("compare").click();$("split").value=32;$("split").dispatchEvent(new Event("input"))')
 assert.equal(await js('$("stage").style.getPropertyValue("--pct")'),'32%')
 assert.equal(await js('getComputedStyle($("topImg")).display'),'block')
 await shot('light_split')
 await js('$("large").click()');await pause(150)
 assert.ok(await js('$("zoom").open && $("zoomImg").naturalWidth>=960'))
 await js('$("close").click()');assert.ok(await js('!$("zoom").open'))
 await js('$("compare").click()')
 for(let w of [1200,1024,945,820,700,665,610,460,390,340,320]){
  await size(w,w<=650?844:876)
  const p=await js('[innerWidth,document.documentElement.scrollWidth,Math.max(0,...Array.from(document.querySelectorAll("button,.row,.technical,header,nav,.photoFoot,.label,.hdr,.sep")).map(x=>x.scrollWidth-x.clientWidth)),document.querySelector("#base").getBoundingClientRect().width]')
  console.log('WIDTH',w,p)
  assert.equal(p[0],p[1])
  assert.ok(p[2]<4)
  if(w===390){await testView(2,0);await shot('light_phone')}
  if(w===945){await testView(1,1);await shot('light_tablet')}
 }
 console.log('BROWSER PROBLEMS',warnings)
 assert.equal(warnings.length,0)
 sock.close()
}finally{
 child.kill('SIGTERM')
 await pause(250)
 try{rmSync(tmp,{recursive:true,force:true,maxRetries:4,retryDelay:90})}catch{}
}
