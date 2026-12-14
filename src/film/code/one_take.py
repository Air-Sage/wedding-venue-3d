"""A screening of just the procession with the corresponding camera position on the plan."""
from screening import root,thumb,cv2,Path,json
from camera_view import render_page
from urllib.parse import quote
import hashlib
code=root/'code';out=root/'output'/'剪辑素材'
img=root/'check'/'photography_04'
video=out/'良辰_入席长镜头_21秒.mp4'
page=out/'良辰_入席运镜.html'
stamp=root/'atelier'/'proof'/'procession.json'
cv2.setNumThreads(1)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def make():
    assert digest(video)==json.loads(stamp.read_text())['sha256']
    camera=json.loads((root/'atelier'/'proof'/'camera.json').read_text())
    template=(code/'screening.html').read_text()
    title=template[:template.index('<nav aria-label')]
    title=title.replace('良辰 · 香槟色婚礼','良辰 · 入席长镜头')
    title=title.replace('@FOLLOW_CSS@',"""@FOLLOW_CSS@
    nav a:last-child{display:flex}
    .marks{display:grid;grid-template-columns:repeat(5,1fr);gap:clamp(10px,1.4vw,23px);margin:26px 0 12px}
    .marks button{opacity:.82;transition:opacity .2s;text-align:left}
    .marks img{width:100%;height:auto;aspect-ratio:16/9;object-fit:cover}
    .marks .label{font:400 clamp(15px,1.4vw,21px) var(--serif);letter-spacing:.1em;display:flex;align-items:center;justify-content:space-between;color:#442b20;padding-block:12px}
    .marks time{font:15px var(--latin);color:#87543f}
    .marks button[aria-current=true],.marks button:hover{opacity:1}
    .marks button[aria-current=true] img{outline:2px solid #995537;outline-offset:3px}
    .marks button[aria-current=true] .label{color:#914829}
    .camtitle span{font:italic 17px var(--latin);color:#d5ad89}
    .note{gap:10px}
    .routeFoot{border-top:1px solid var(--line);padding:18px 0 35px;display:flex;align-items:flex-start;justify-content:space-between;gap:10px;flex-wrap:wrap;font-size:13px;color:#74594a;line-height:1.72}
    .routeFoot p:first-child{max-width:46em}
    @media(max-width:610px){.marks{margin-top:18px;gap:10px}.marks .label{font:13px var(--body);letter-spacing:0;text-align:center;display:block;padding-block:8px}.marks time{font-size:13px;display:block;margin-top:4px}.marks img{aspect-ratio:1.12}
      .note strong{font-size:17px}.note span{font-size:12px}.routeFoot{font-size:12px;padding-top:10px}.camtitle span{font-size:14px}}
    """)
    nav='<nav aria-label="影片"><a href="'+video.name+'" download>保存长镜头 ↓</a></nav></header>\n'
    body=template[template.index('<main>'):template.index('<div class="chapters"')]
    body=body.replace('良辰_婚礼穿越_1080p.mp4',video.name).replace('01:00','00:21').replace('播放影片','播放入席镜头').replace('@POSTER@',thumb(img/'0697.jpg',1540))
    body+="""
    @FOLLOW_VIEW@</div>
    <div class="note"><strong>香槟色婚礼</strong><span>连续穿越约 34 米</span><span class="spec">1920 × 1080　 /　24 FPS</span></div>
    <div class="marks" aria-label="选择位置开始播放">"""
    for idx,name in zip([361,457,553,697,793],['迎宾','入厅','过花门','循花径','近舞台']):
        t=(idx-361)//24
        body+=f'<button type="button" data-start="{t}"><img alt="" width="416" height="234" src="'+thumb(img/f'{idx:04}.jpg',416)+f'"><span class="label">{name}<time>00:{t:02d}</time></span></button>'
    body+="""</div></main>
    <div class="routeFoot"><p>圆点代表摄影机，扇形表示拍摄方向。拖动滑块可逐帧查看焦距和机位高度。场地尺寸按照片推算，门位和桌位采用本次方案。</p><p>选自主片 00:15 – 00:36　 ·　Blender 三维预演</p></div></div>
    <script>
    const $=s=>document.querySelector(s),movie=$('#movie'),start=$('#start')
    @FOLLOW_JS@
    </script></body></html>
    """
    html=render_page(title+nav+body,camera)
    html=html.replace('<aside id="cameraPlan" aria-label="入席镜头的摄影机走位" hidden>','<aside id="cameraPlan" aria-label="入席镜头的摄影机走位">')
    html=html.replace('<button id="closePlan" type="button">返回目录</button>','<span>00:21</span>')
    before,tail=html.split('function railClock()',1)
    before=before.replace("const followLabel=$('#follow span')","const marks=Array.from(document.querySelectorAll('.marks button'))")
    before=before.replace("const t=15+ix/24","const t=ix/24").replace("'00:'+ (Math.floor(t*10)/10).toFixed(1)","'00:'+ (Math.floor(t*10)/10).toFixed(1).padStart(4,'0')")
    before=before.replace("camScrub.value=String(ix)","camScrub.value=String(ix);marks.forEach((b,k)=>b.setAttribute('aria-current',String(t>=+b.dataset.start&&t<(marks[k+1]?+marks[k+1].dataset.start:21))))")
    body=before+"""
    function frame(){
        scheduled=0
        positionAt(Math.floor(movie.currentTime*24+.0001))
        $('#onRail').textContent=movie.paused?(movie.ended?'重播':'播放'):'暂停'
        if(!movie.paused)scheduled=requestAnimationFrame(frame)
    }
    function tick(){if(!scheduled)scheduled=requestAnimationFrame(frame)}
    function play(t){
        if(movie.error){onMovieError();return}
        start.hidden=true;movie.controls=true
        if(t!==undefined)movie.currentTime=t
        if(movie.ended)movie.currentTime=0
        movie.play().catch(()=>{movie.controls=true})
    }
    function onMovieError(){start.hidden=true;movie.controls=true;$('#issue').hidden=false}
    start.onclick=()=>play(0);movie.controls=false;start.hidden=false
    movie.addEventListener('error',onMovieError);if(movie.error)onMovieError()
    $('#rerun').onclick=()=>play(0)
    $('#onRail').onclick=()=>movie.paused?play():movie.pause()
    camScrub.oninput=()=>{
        movie.pause();start.hidden=true;movie.controls=true
        const k=Number(camScrub.value);movie.currentTime=(k+.06)/24;positionAt(k)
    }
    marks.forEach(b=>b.onclick=()=>{play(+b.dataset.start);if(innerWidth<=860)$('#film').scrollIntoView({block:'center'})})
    ;['play','pause','seeked','timeupdate','ended','loadeddata'].forEach(ev=>movie.addEventListener(ev,tick))
    frame()
    """+'</script>'+tail.split('</script>')[-1]
    assert 'file:///' not in body and '/Users/' not in body and 'src="良辰_入席长镜头_21秒.mp4"' in body
    work=page.with_suffix('.work.html')
    work.write_text(body);work.replace(page)
    (root/'atelier'/'proof'/'miniroom.json').write_text(json.dumps(dict(movie=digest(video),page=digest(page),positions=504),indent=1))
    print(page,len(body))
if __name__=='__main__':make()
