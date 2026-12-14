// Run against a locally built site or its public mirror. Chrome profile is disposable.
import {mkdtempSync,writeFileSync,rmSync,mkdirSync} from 'node:fs';
import {spawn} from 'node:child_process';
import path from 'node:path';
import os from 'node:os';
import assert from 'node:assert/strict';
const [url,out,mode]=process.argv.slice(2);
const base=(url||'http://127.0.0.1:8186/').replace(/\/?$/,'/');
const port=13100+Math.floor(Math.random()*1800),tmp=mkdtempSync(path.join(os.tmpdir(),'lc-screen-'));
if(out)mkdirSync(out,{recursive:true});
const chrome=process.env.CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const p=spawn(chrome,['--headless=new','--disable-extensions','--disable-gpu','--disable-background-networking','--disable-sync','--no-first-run','--mute-audio','--remote-debugging-port='+port,'--user-data-dir='+tmp,'about:blank'],{stdio:'ignore'});
const pause=ms=>new Promise(done=>setTimeout(done,ms));
let ws;
const timer=setTimeout(()=>{console.error('Chrome check timed out');p.kill();process.exit(1)},250000);
try{
  let tab;
  for(let i=0;!tab&&i<50;i++){
    await pause(100);
    try{tab=(await(await fetch('http://127.0.0.1:'+port+'/json/list')).json()).find(t=>t.type==='page')}catch{}
  }
  assert(tab);
  ws=new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((r,e)=>{ws.onopen=r;ws.onerror=e});
  let n=0;const pending=new Map(),bad=[];
  ws.onmessage=({data})=>{
    const r=JSON.parse(data);
    if(r.id&&pending.has(r.id)){pending.get(r.id)(r.result||r.error);pending.delete(r.id)}
    if(r.method==='Runtime.exceptionThrown')bad.push(r.params.exceptionDetails.exception?.description||r.params.exceptionDetails.text)
    if(r.method==='Log.entryAdded'&&r.params.entry.level==='error')bad.push([r.params.entry.url?.split('?')[0],r.params.entry.text])
  };
  const send=(method,params={})=>new Promise(ok=>{pending.set(++n,ok);ws.send(JSON.stringify({id:n,method,params}))});
  const js=async expression=>{
    const r=await send('Runtime.evaluate',{expression,awaitPromise:true,userGesture:true,returnByValue:true});
    if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);
    return r.result?.value;
  };
  const shot=async name=>{
    if(!out)return;await pause(270);
    const r=await send('Page.captureScreenshot',{format:'jpeg',quality:88});assert(r.data);
    writeFileSync(path.join(out,name+'.jpg'),Buffer.from(r.data,'base64'));
  };
  const wait=async (cond,secs=50)=>{
    const stop=Date.now()+secs*1000;
    while (Date.now()<stop){try{if(await js(cond))return}catch{}await pause(130)}
    const info=await js('[document.title,location.href,document.querySelector("video")?.error?.message,document.querySelector("video")?.readyState]').catch(()=>false);
    throw Error('Timeout for '+cond+' / '+JSON.stringify([info,bad]));
  };
  const size=async(width,height)=>{await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<=610});await pause(180)};
  const widths=async(selector)=>{
    for(const w of [1290,1024,861,768,610,390,360,320]){
      await size(w,w>610?824:844);
      const d=await js('({w:document.documentElement.scrollWidth,inner:innerWidth,over:[...document.querySelectorAll('+JSON.stringify(selector)+')].filter(a=>a.getBoundingClientRect().right>innerWidth+2).map(a=>a.textContent.slice(0,30))})');
      assert(d.w<=w+1&&!d.over.length,w+' px '+JSON.stringify(d));
    }
  };
  const go=async (suffix,cond)=>{
    await send('Page.navigate',{url:base+suffix});await pause(240);
    await wait('location.href==='+JSON.stringify(base+suffix)+'&&('+cond+')');
  };
  for(const m of ['Runtime','Page','Log'])await send(m+'.enable');
  await size(1440,918);
  const movieOK='document.querySelector("video")?.readyState>=1&&document.querySelector("#issue")?.hidden';
  const q='document.querySelector("#resolution")';
  if(mode!=='second'){
    await go('',movieOK+'&&'+q);
    const state=await js('[movie.duration,movie.videoWidth,movie.videoHeight,buttons.length,photos.length,rail.length,document.querySelectorAll(".seats a").length,document.querySelectorAll(".slabs button").length]');
    console.log('Film / chapters / plates / rail / destinations / compare',state);assert.deepEqual(state,[60,1920,1080,8,10,504,8,4]);
    await wait('document.querySelector("#movie").poster.length>5');await pause(410);
    await shot('film');
    await widths('#top a,.note button,.seats a');
    await size(390,844);await shot('mobile');
    await size(1340,855);await js('buttons[3].click()');
    await wait('!movie.paused&&movie.currentTime>=15.03&&movie.readyState>=2');await js('movie.pause();');
    const switchQ=async(res,playing)=>{
      const t=await js('movie.currentTime');
      await js(q+'.value="'+res+'";'+q+'.dispatchEvent(new Event("change"));');
      await wait('movie.videoHeight==='+res+'&&movie.readyState>=2&&movie.currentTime>='+Number(t-.08)+'&&movie.paused==='+(!playing));
      const t2=await js('movie.currentTime');assert(Math.abs(t2-t)<3,[t,t2]);console.log('Playback switch',res,t.toFixed(2),t2.toFixed(2),playing);
    };
    await switchQ(720,false);await js('movie.play()');await wait('!movie.paused');await switchQ(1080,true);
    await js('movie.pause();document.getElementById("follow").click()');
    await wait('!camPlan.hidden&&movie.paused&&liveFrame>=0');
    await js('document.getElementById("onRail").click()');await wait('!movie.paused&&liveFrame>=1');
    await js('movie.pause();movie.currentTime=25;');await wait('Math.abs(liveFrame-240)<=1');
    console.log('Rail',await js('[liveFrame,document.getElementById("phaseName").textContent]'));
    await shot('rail');
    await js('document.getElementById("closePlan").click();document.querySelector(".gallery button").click()');
    await wait('viewer.open&&large.naturalWidth===3840');await shot('still');
    await js('magnify.click()');await wait('zoom>1');await js('magnify.click();document.querySelector("#next").click()');await wait('active===1&&large.complete');
    const list=await js('(async()=>{let list=[];for(let i=0;i<photos.length;i++){show(i);await large.decode();list.push([large.naturalWidth,large.naturalHeight,document.querySelector("#save").getAttribute("href")])}return list})()');
    for(let i=0;i<list.length;i++)assert.deepEqual(list[i],[3840,2160,'assets/4k/'+String(i+1).padStart(2,'0')+'.jpg']);
    await js('document.querySelector("#go").click()');await wait('!viewer.open&&movie.currentTime>=57.7&&!movie.paused');await js('movie.pause()');
    console.log('Zoom, playback link and 10 originals OK');
    await js('document.querySelectorAll(".slabs button")[1].click();document.querySelector("#splitter").value=73;document.querySelector("#splitter").dispatchEvent(new Event("input"));document.querySelector("#light").scrollIntoView({behavior:"instant"})');
    await shot('split');
    await go('?photo=03','document.querySelector("dialog")?.open&&document.querySelector("#enlarge")?.naturalWidth===3840');assert.equal(await js('active'),2);
    await js('viewer.close()');await wait('location.search===""');
    await go('?t=36',movieOK+'&&document.querySelector("video").currentTime>=35.95');console.log('Direct links OK');
  }
  if(mode!=='first'){
    await size(1440,880);
    await go('lighting/','document.querySelectorAll("#looks button").length===3');
    const sample=await js('(async()=>{let set=new Set();for(const btn of document.querySelectorAll("#cameras button")){btn.click();for(const x of document.querySelectorAll("#looks button")){x.click();const img=document.querySelector("#base");await img.decode();set.add(img.src)}}return [set.size,document.querySelectorAll("#areas .row").length]})()');
    assert.deepEqual(sample,[12,10]);console.log('Lights / control areas',sample);
    await js('document.querySelector("#compare").click();document.querySelector("#split").value=37;document.querySelector("#split").dispatchEvent(new Event("input"))');
    await wait('document.querySelector("#stage").classList.contains("comparing")');await shot('lighting');
    await widths('#cameras button,#looks button,header a');await size(390,844);await shot('lighting-mobile');
    await size(1360,860);await go('take/',movieOK+'&&document.querySelectorAll(".marks button").length===5');
    assert.deepEqual(await js('[document.querySelector("video").duration,rail.length]'),[21,504]);
    await js('document.querySelectorAll(".marks button")[2].click()');await wait('!movie.paused&&movie.currentTime>=8&&liveFrame>=192');
    await js('movie.pause()');await shot('take');
    await widths('#top nav a,.marks button');await size(390,844);await shot('take-mobile');console.log('Single take OK');
  }
  if(bad.length)throw Error('Page errors '+JSON.stringify(bad));
  console.log('PASS',base)
}finally{
  clearTimeout(timer);ws?.close();p.kill();await pause(570);
  try{rmSync(tmp,{force:true,recursive:true,maxRetries:4})}catch{}
}
