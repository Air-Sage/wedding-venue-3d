import { spawn } from 'node:child_process'
import {readFileSync,writeFileSync,rmSync,mkdtempSync} from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
const root=fileURLToPath(new URL('../',import.meta.url)),test=process.argv.includes('--draft')
const rush=process.argv.includes('--rushes'),single=process.argv.includes('--single')
const basepath=process.env.WEDDING_SCREENING_DIR || path.join(root,test?'check/local':rush?'output/先行版':'output')
const site=single?pathToFileURL(path.join(root,'output','剪辑素材','良辰_入席运镜.html')).href:pathToFileURL(path.join(basepath,rush?'良辰_观影预览.html':'良辰_观影与布景.html')).href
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
 if(single){
  for(let n=0;n<60;n++){await pause(110);if(await js('document.querySelectorAll(".marks button").length===5&&document.querySelector("video")?.readyState>=1'))break}
  const status=await js('[movie.duration,movie.videoWidth,movie.videoHeight,rail.length,$("#issue").hidden,marks.length,document.images.length,document.body.scrollWidth]')
  console.log("TAKE",status)
  assert.deepEqual(status.slice(0,6),[21,1920,1080,504,true,5])
  await js('document.documentElement.style.scrollBehavior="auto"')
  await shot('standaloneOpening')
  for(const w of [1312,1024,882,768,610,390,344]){
    await size(w,w<=610?822:886)
    const m=await js('[innerWidth,document.documentElement.scrollWidth,Math.round($("#cameraDrawing").getBoundingClientRect().height),Array.from(document.images).every(v=>v.complete&&v.naturalWidth>400)]')
    console.log("INLAY",...m)
    assert.equal(m[0],m[1]);assert.ok(m[2]>100&&m[3])
    if(w===1312||w===390){
      await js('marks[1].click()');await pause(440)
      assert.ok(await js('movie.currentTime>=4&&movie.currentTime<6&&!movie.paused&&liveFrame>=96'))
      await js('$("#onRail").click()');await pause(100)
      assert.ok(await js('movie.paused'))
      const index=w===1312?235:360
      await js('camScrub.value='+index+';camScrub.dispatchEvent(new Event("input"));window.scrollTo(0,0)')
      await pause(310)
      const state=await js('[movie.currentTime,liveFrame,$("#phaseName").textContent,$("#camAt").textContent,$("#bearing").getAttribute("transform")]')
      console.log('SCRUB',state)
      assert.ok(state[1]===index&&Math.abs(index/24-state[0])<.01&&!state[4].includes('NaN'))
      await shot(w===1312?'standaloneDesktop':'standalonePhone')
      await js('$("#rerun").click()');await pause(300)
      assert.ok(await js('movie.currentTime<2&&!movie.paused'))
      await js('movie.pause()')
    }
  }
  await js('play(20.71)');await pause(1030)
  assert.ok(await js('movie.ended&&liveFrame===503'))
  await js('$("#onRail").click()');await pause(400)
  assert.ok(await js('!movie.ended&&!movie.paused&&movie.currentTime<1.5'))
  console.log('BROWSER PROBLEMS',warnings)
  assert.equal(warnings.length,0)
 }else{
 for(let n=0;n<70;n++){await pause(160);if(await js('document.querySelectorAll(".chapter").length===8 && document.querySelector("video")?.readyState>=1'))break}
 const info=await js('({duration:movie.duration,ready:movie.readyState,local:location.protocol,post:movie.poster.length,issues:!$("#issue").hidden,n:buttons.length,frames:photos.length,trace:trace.length,width:movie.videoWidth})')
 console.log('METADATA',info)
 assert.equal(info.duration,60);assert.equal(info.issues,false);assert.equal(info.n,8);assert.equal(info.frames,10)
 await shot('webdesk')
 await js('document.documentElement.style.scrollBehavior="auto";start.click()')
 await pause(470)
 assert.ok(await js('movie.currentTime>0&&!movie.paused&&movie.controls'))
 await js('movie.pause();buttons[3].click()')
 await pause(480)
 console.log('CHAPTER',await js('[movie.currentTime,movie.paused,buttons[3].ariaCurrent]'))
 assert.ok(await js('movie.currentTime>=15&&movie.currentTime<17&&buttons[3].ariaCurrent==="true"'))
 async function railCheck(mobile){
    if(rush)return
    await js('movie.pause();$("#follow").click()')
    await pause(110)
    let early=await js('[!camPlan.hidden,toc.hidden,rail.length,whole,liveFrame,$("#follow").getAttribute("aria-pressed")]')
    assert.deepEqual(early.slice(0,3),[true,true,504])
    assert.ok(early[3]>338&&early[3]<345)
    assert.equal(early[5],"true")
    for (let x of [0,118,234,296,397,503]) {
       await js('camScrub.value='+x+';camScrub.dispatchEvent(new Event("input"))')
       await pause(120)
       const a=await js('[movie.paused,movie.currentTime,liveFrame,$("#bearing").getAttribute("transform"),$("#phaseName").textContent,document.documentElement.scrollWidth,innerWidth,camScrub.getAttribute("aria-valuetext")]')
       assert.ok(a[0]&&Math.abs(a[1]-(15+x/24))<.006)
       assert.equal(a[2],x)
       assert.ok(a[3].indexOf('NaN')<0&&a[3].includes("rotate("))
       assert.equal(a[5],a[6])
       assert.ok(a[7].includes(String(x+361)))
       if(x===118||x===296){
          await js("document.getElementById('film').scrollIntoView({block:'center'})")
          await pause(140)
          await shot('webcamera'+(mobile?'mobile':'desktop')+x)
       }
    }
    await js('$("#rerun").click()');await pause(260)
    assert.ok(await js('liveFrame>0&&liveFrame<32&&!movie.paused&&!camPlan.hidden'))
    await js('$("#onRail").click()');await pause(60);assert.ok(await js('movie.paused'))
    await js('$("#onRail").click()');await pause(150);assert.ok(await js('!movie.paused'))
    await js('movie.pause();$("#closePlan").click()')
    assert.ok(await js('camPlan.hidden&&!toc.hidden'))
    if(!mobile){
       await js('movie.currentTime=0')
       await pause(120);await js('$("#follow").click()')
       await pause(300)
       assert.ok(await js('!camPlan.hidden&&movie.currentTime>=15&&movie.currentTime<17'))
       await js('movie.currentTime=35.88')
       await pause(540)
       assert.ok(await js('camPlan.hidden&&!toc.hidden&&movie.currentTime>=36'))
       await js('movie.pause();buttons[3].click()')
       await pause(150)
    }
    console.log('FOLLOW',mobile?'phone':'desktop',early)
 }
 await railCheck(false)
 await js('movie.pause();$("#floor").scrollIntoView({block:"center"})')
 await pause(190)
 await shot('webmap')
 await js('hot[3].slot.click()')
 await pause(420)
 assert.ok(await js('movie.currentTime>=29&&movie.currentTime<31'))
 await js('movie.pause();$("#photos").scrollIntoView()')
 await pause(200)
 await shot('webgallery')
 await js('$(".gallery button").click();$("#next").click()')
 await pause(330)
 console.log('GALLERY',await js('[viewer.open,active,$("#enlarge").naturalWidth,document.querySelector("#title").textContent]'))
 await shot('weblarge')
 assert.equal(await js('$("#enlarge").naturalWidth'),test?480:rush?1920:3840)
 if(!rush){
   const view=await js('viewSize()')
   const mouse=(type,x,y)=>send('Input.dispatchMouseEvent',{type,x,y,button:'left',buttons:type==='mouseReleased'?0:1,clickCount:1})
   assert.ok(view.w>600&&view.h>300,JSON.stringify(view))
   await mouse('mousePressed',view.cx,view.cy)
   await mouse('mouseReleased',view.cx,view.cy)
   await pause(290)
   assert.ok(await js('zoom>2&&magnify.getAttribute("aria-pressed")==="true"&&viewer.open'))
   await mouse('mousePressed',view.cx,view.cy)
   await mouse('mouseMoved',view.cx-130,view.cy+70)
   await mouse('mouseReleased',view.cx-130,view.cy+70)
   await pause(150)
   console.log('PANNED',await js('[active,zoom,panX,panY]'))
   assert.ok(await js('active===1 && panX< -124 && panY>64'))
   await shot('webmagnified')
   await js('magnify.click()')
   assert.ok(await js('zoom===1&&panX===0&&panY===0'))
   await mouse('mousePressed',view.cx,view.cy)
   await mouse('mouseMoved',view.cx-100,view.cy)
   await mouse('mouseReleased',view.cx-100,view.cy)
   assert.equal(await js('active'),2)
   await js('$("#prev").click()')
   assert.equal(await js('active'),1)
 }
 if(!test&&!rush){
   assert.equal(info.local,'file:')
   assert.equal(info.width,1920)
   const guides=await js(`(async()=>{let ans=[];for(const link of document.querySelectorAll("a[download][href$='.jpg']")){const src=link.getAttribute("href"); if(!src.startsWith('良辰_')) continue; const im=new Image();im.src=src;await im.decode();ans.push([src,im.naturalWidth,im.naturalHeight])}return ans})()`)
   assert.deepEqual(guides,[['良辰_三处布景.jpg',1872,3642],['良辰_主舞台三种布光.jpg',1248,2428]])
   assert.ok(await js('document.querySelector("#light a").getAttribute("href")==="良辰_布光对照.html"'))
   const fnums=[1309,217,373,605,695,1001,1177,71,919,1387]
   for(let i=0;i<fnums.length;i++){
      const pic=await js(`(async()=>{show(${i});await $("#enlarge").decode();return [$("#save").getAttribute("href"),$("#enlarge").naturalWidth,$("#enlarge").naturalHeight,$("#position").textContent,photos[active].frame,$("#serial").textContent]})()`)
      const no=String(i+1).padStart(2,'0')
      assert.ok(pic[0].startsWith('4K布景/'+no+'_'),pic[0])
      assert.deepEqual(pic.slice(1),[3840,2160,'00:'+((fnums[i]-1)/24).toFixed(2).padStart(5,'0'),fnums[i],no+' / 10'])
   }
   await js('show(1)')
   console.log('Ten 4K files match index, saved paths, chapter time and dimensions')
 }
 await js('$("#go").click()');await pause(480)
 assert.ok(await js(rush?'!viewer.open && movie.currentTime>=2.91&&movie.currentTime<=4.2':'!viewer.open && movie.currentTime>=9&&movie.currentTime<=10.3'))
 await js('movie.pause();$("#light").scrollIntoView({block:"center"})')
 await pause(230)
 for(let n=0;n<4;n++){
   const val=await js('(async()=>{studies['+n+'].click();await Promise.all([$("#leftside").decode(),$("#rightside").decode()]);return [$("#leftside").naturalWidth,$("#rightside").naturalHeight,studies['+n+'].getAttribute("aria-pressed"),$("#plate h3").textContent]})()')
   assert.deepEqual(val.slice(0,3),[1264,711,"true"])
   console.log('PLATE',n,val[3])
 }
 await js('slider.value=55;slider.dispatchEvent(new Event("input"));')
 assert.equal(await js('$("#compare").style.getPropertyValue("--split")'),"55%")
 await shot("webstudio")
 await js('$("#plateplay").click()');await pause(520)
 assert.ok(await js('movie.currentTime>28.9&&movie.currentTime<30.6&&!movie.paused'))
 await js('movie.pause();window.scrollTo(0,0)')
 for(const w of [1024,891,768,610,390,344]){
    await size(w,w>650?795:844)
    const p=await js('[innerWidth,document.body.scrollWidth,document.documentElement.scrollWidth,Math.round($(".gallery img").getBoundingClientRect().width/ $(".gallery img").getBoundingClientRect().height*100),Math.round($("#floor").getBoundingClientRect().height)]')
    console.log('VIEW',...p)
    if(w===390){
        await js('movie.pause();movie.load();start.hidden=false;movie.controls=false;scrollTo(0,0)')
        await shot('webphone')
        await js('$("#route").scrollIntoView({block:"start"})')
        await shot('webmobilemap')
        await js('hot[2].pin.click()')
        await pause(600)
        assert.ok(await js('movie.currentTime>=25&&movie.currentTime<27'))
        await railCheck(true)
        await js('movie.pause();$("#photos").scrollIntoView({block:"start"})')
        await shot('webmobilegallery')
        await js('studies[1].click();$("#light").scrollIntoView({block:"end"})')
        await shot('webmobilelab')
        const v=await js('(()=>{const r=slider.getBoundingClientRect();return [r.left+r.width*.24,r.top+r.height*.5]})()')
        await send('Input.dispatchMouseEvent',{type:'mousePressed',x:v[0],y:v[1],button:'left',buttons:1,clickCount:1})
        await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:v[0],y:v[1],button:'left',clickCount:1})
        const amount=await js('Number(slider.value)')
        assert.ok(amount>22&&amount<26,amount)
    }
    if(w===344&&!rush){
       await js('$(".gallery button").click();show(8)')
       await pause(240)
       assert.ok(await js('viewer.open&&viewer.scrollWidth<=viewer.clientWidth+1&&$("#save").getBoundingClientRect().right<=innerWidth&&$("#go").getBoundingClientRect().right<=$("#save").getBoundingClientRect().left'))
       await shot('webdetail344')
       const {cx,cy}=await js('viewSize()')
       await send('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:2})
       const fingers=(type,span)=>send('Input.dispatchTouchEvent',{type,touchPoints:span?[{x:cx-span,y:cy,id:1},{x:cx+span,y:cy,id:2}]:[]})
       await fingers('touchStart',23)
       await fingers('touchMove',52)
       await fingers('touchMove',108)
       await fingers('touchEnd',0)
       await pause(150)
       console.log('PINCH',await js('[zoom,panX,panY,active,held.size]'))
       assert.ok(await js('zoom>3.9&&active===8&&held.size===0'))
       await shot('webpinch344')
       await js('$("#next").click()')
       assert.ok(await js('zoom===1&&active===9&&viewer.open'))
       await send('Emulation.setTouchEmulationEnabled',{enabled:false})
       await size(760,354)
       await js('$("#enlarge").decode()')
       const landscape=await js('[viewer.open,viewSize().h,viewer.scrollHeight-viewer.clientHeight,$("#save").getBoundingClientRect().bottom,zoom]')
       console.log('LANDSCAPE',landscape)
       assert.ok(landscape[0]&&landscape[1]>250&&landscape[2]<=1&&landscape[3]<=354&&landscape[4]===1)
       await shot('weblandscape')
       const keypress=async(key,code)=>{
          for(const type of ['keyDown','keyUp'])await send('Input.dispatchKeyEvent',{type,key,code:key,windowsVirtualKeyCode:code,nativeVirtualKeyCode:code})
          await pause(90)
       }
       await keypress('ArrowRight',39)
       assert.equal(await js('active'),0)
       await keypress('ArrowLeft',37)
       assert.equal(await js('active'),9)
       await js('magnify.click()')
       await keypress('ArrowRight',39)
       assert.ok(await js('zoom>2 && panX<0 && active===9'))
       await keypress('Escape',27)
       assert.ok(await js('viewer.open && zoom===1'))
       await keypress('Escape',27)
       assert.ok(await js('!viewer.open'))
       await size(320,710)
       const tiny=await js('[innerWidth,document.documentElement.scrollWidth,...Array.from(document.querySelectorAll(".extras")).map(e=>e.scrollWidth-e.clientWidth)]')
       console.log('SMALL SCREEN',tiny)
       assert.ok(tiny[0]===tiny[1]&&tiny.slice(2).every(x=>x<2))
       await js('$(".gallery button").click();show(5)')
       await pause(160)
       assert.ok(await js('viewer.open&&viewer.scrollWidth<=viewer.clientWidth+1&&$("#go").getBoundingClientRect().right<=$("#save").getBoundingClientRect().left'))
       await js('$("#close").click()')
    }
    assert.equal(p[0],p[1])
    assert.ok(p[3]>=177&&p[3]<=179)
 }
 console.log('BROWSER PROBLEMS',warnings)
 assert.equal(warnings.length,0)
 }
 sock.close()
}finally{
 child.kill('SIGTERM')
 await pause(250)
 try{rmSync(tmp,{recursive:true,force:true,maxRetries:4,retryDelay:90})}catch{}
}
