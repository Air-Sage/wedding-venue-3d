#!/usr/bin/env python3
"""Build the static film, galleries and both venue tours from the final masters.
Only named client exports and the public source allowlist are written. The
authoring kit, drafts and original site photographs are not web content.
"""
import argparse, base64, hashlib, json, re, shutil, subprocess
from pathlib import Path
from public_model import clean
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUTPUT = ROOT/'film/output'
HOME = 'https://air-sage.github.io/wedding-venue-3d/'
REPO = 'https://github.com/Air-Sage/wedding-venue-3d'
TAG = 'v2026.12.14'
ASSET = REPO+'/releases/download/'+TAG+'/'
MASTER = ASSET+'liangchen-1080p.mp4'
KIT = ASSET+'liangchen-offline.zip'
WALK = ASSET+'liangchen-tour.html'
JPG = re.compile(r'data:image/jpeg;base64,([A-Za-z0-9+/=]+)')
VIEWS = [('bird','俯看布局'),('foyer','前厅入口'),('photo','珍珠留影'),('signin','签到迎宾'),
         ('aisle','花门入席'),('tables','宾客席间'),('tstage','花径与 T 台'),('stage','舞台回望')]
NAV = '''<nav aria-label="页面">
<a class="tour-main" href="tour/#aisle"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.4"><path d="m12 2 9 5v10l-9 5-9-5V7zm0 10v10M3 7l9 5 9-5"/></svg>3D 漫游</a>
<a class="small-optional" href="#route">入席动线</a>
<a class="narrow-hide" href="#photos">4K 图集</a>
<a href="lighting/">布光对照</a>
<a class="mobile-hide" href="''' + MASTER + '''">保存原片 ↓</a></nav>'''
QUALITY = '''<label class="quality">画质<select id="resolution" aria-label="影片画质"><option value="1080">1080p</option><option value="720">720p</option></select></label>'''
TOUR = '''<section class="doors" id="tour" aria-label="十四桌婚礼漫游">
<div><a class="big" href="tour/#aisle">走进香槟婚礼 <span>↗</span></a>
<p>在 14 桌布景中自由走动，切换灯光或俯看动线。<br>漫游用于核对空间，花艺和光影以影片为准。</p>
<a class="offline-walk" href="'''+WALK+'''">下载离线漫游 · 24 MB ↓</a></div>
<div class="seats">'''+''.join('<a href="tour/#'+key+'">'+label+'</a>' for key,label in VIEWS)+'''</div></section>'''
FOOTER = '''<footer>
<p>根据现场照片重建的婚礼设计预演。T 台长 10 米、宽 2 米，留影区按宽 5 米、深 3 米设计。门位和通道请以现场复核为准。</p>
<a href="'''+MASTER+'''">全高清原片 · 248 MB ↓</a>
<a href="media/film-720.mp4" download="良辰_手机分享_720p.mp4">手机分享版 ↓</a>
<a href="'''+KIT+'''">离线影集 · 299 MB ↓</a>
<a href="assets/lighting.jpg" download="良辰_主舞台三种布光.jpg">布光长图 ↓</a>
<a href="classic.html">24 桌初稿 ↗</a><a href="#top">回到片头 ↑</a>
</footer>'''
def write(path,data):
    if isinstance(data,str):data=data.encode('utf-8')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)
def copy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if not src.name.startswith('decor1_') and dst.is_file() and (src.stat().st_size,src.stat().st_mtime_ns)==(dst.stat().st_size,dst.stat().st_mtime_ns):return
    shutil.copy2(src,dst)
def replace(txt,old,new):
    if old not in txt: raise RuntimeError('Template changed: '+old[:64])
    return txt.replace(old,new)
def page(source,dest,base):
    def thumb(m):
        jpg=base64.b64decode(m[1],validate=True)
        assert jpg[:2] == b'\xff\xd8'
        name='assets/p/'+hashlib.sha256(jpg).hexdigest()[:16]+'.jpg'
        write(dest/name,jpg)
        return base+name
    s=JPG.sub(thumb,source.read_text())
    assert 'base64,' not in s
    head='<link rel="icon" type="image/svg+xml" href="'+base+'assets/seal.svg"><meta name="theme-color" content="#f9f5ef">'
    s=s.replace('<link rel="icon" href="data:,">','').replace('</head>',head+'</head>')
    return s.replace('影片需要和本页放在同一目录。也可以','影片暂时无法载入，试试').replace('直接打开 MP4','打开视频文件')
def cinema(dest,enc):
    copy(HERE/'seal.svg',dest/'assets/seal.svg')
    for path,to in [(enc/'web-1080p.mp4','media/film-1080.mp4'),(enc/'web-take.mp4','media/entrance.mp4'),
                    (OUTPUT/'良辰_手机分享_720p.mp4','media/film-720.mp4')]:
        assert 0 < path.stat().st_size < 99*1024*1024
        copy(path,dest/to)
    s=page(OUTPUT/'良辰_观影与布景.html',dest,'')
    src=sorted((OUTPUT/'4K布景').glob('*.jpg'))
    assert len(src)==10
    for f in src:
        name='assets/4k/'+f.name[:2]+'.jpg'
        copy(f,dest/name)
        s=replace(s,'4K布景/'+f.name,name)
    for old,new in [('穿越动线','route'),('三处布景','venues'),('主舞台三种布光','lighting')]:
        file='良辰_'+old+'.jpg'
        copy(OUTPUT/file,dest/('assets/'+new+'.jpg'))
        s=replace(s,file,'assets/'+new+'.jpg')
    s=replace(s,'良辰_布光对照.html','lighting/')
    s=replace(s,'良辰_婚礼穿越_1080p.mp4','media/film-1080.mp4')
    take=page(OUTPUT/'剪辑素材/良辰_入席运镜.html',dest,'../')
    take=replace(take,'良辰_入席长镜头_21秒.mp4','../media/entrance.mp4')
    light=page(OUTPUT/'良辰_布光对照.html',dest,'../')
    take=re.sub(r'[ \t]+$', '',take,flags=re.M).rstrip()+'\n'
    pages=dest/'src/tools/portal/pages'
    for key,content in [('cinema',s),('take',take),('lighting',light)]:
        write(pages/(key+'.html.in'),content)
    fill_pages(dest,s,take,light)

def fill_pages(dest,s,take,light):
    s=re.sub(r'<nav aria-label="页面">.*?</nav>',NAV,s,count=1,flags=re.S)
    s=re.sub(r'<footer>.*?</footer>',FOOTER,s,count=1,flags=re.S)
    s=replace(s,'<span class="spec">1920 × 1080　 /　24 FPS</span>',QUALITY)
    s=replace(s,'if(camPlan.hidden)return','if(camPlan.hidden||movie.dataset.switching)return')
    s=replace(s,'<section id="route">',TOUR+'\n<section id="route">')
    s=replace(s,'查看完整动线图 ↗</a>','完整动线图 ↗</a><a href="take/">21 秒独立运镜 ↗</a>')
    s=replace(s,"$('#save').href=p.file;","$('#save').href=p.file;$('#save').download='良辰_'+pad(active+1)+'_'+p.label+'.jpg';")
    s=replace(s,'<a download href="assets/venues.jpg">','<a download="良辰_三处布景.jpg" href="assets/venues.jpg">')
    poster=re.search('poster="(.*?)"',s)[1]
    head=('<meta name="description" content="良辰 · 60 秒婚礼空间影片。沿着香槟色花径入席，浏览十张 4K 布景图、灯光对照及 14 桌三维漫游。">'
          '<meta property="og:title" content="良辰 · 香槟色婚礼">'
          '<meta property="og:description" content="从对戒到双环舞台，一分钟走进婚礼。">'
          '<meta property="og:image" content="'+HOME+poster+'"><meta property="og:type" content="website">'
          '<meta property="og:url" content="'+HOME+'"><meta name="twitter:card" content="summary_large_image">')
    css='<style>\n'+(HERE/'cinema.css').read_text()+'\n</style>'
    s=replace(s,'</head>',head+css+'</head>')
    s=replace(s,'</body>','<script>\n'+(HERE/'cinema.js').read_text()+'\n</script>\n</body>')
    assert '3D 漫游' in s and MASTER in s and KIT in s
    take=replace(take,'<nav aria-label="影片">','<nav aria-label="影片"><a class="home" href="../">‹ 回到主片</a>')
    take=replace(take,'download>保存长镜头','download="良辰_入席长镜头_21秒.mp4">保存长镜头')
    take=replace(take,'</head>','<style>@media(max-width:425px){#top nav{font-size:12px;gap:12px}}@media(max-width:356px){#top nav a:last-child{display:none}}</style></head>')
    write(dest/'take/index.html',take)
    light=replace(light,'<span>布光对照</span></header>','<a href="../" style="color:#80412d;font-size:14px;text-decoration:none;padding-block:12px">‹ 回到主片</a></header>')
    write(dest/'lighting/index.html',light)
    write(dest/'index.html',s)
def tours(dest):
    subprocess.run(['node',str(HERE/'compile_tours.mjs'),str(dest)],check=True,cwd=ROOT)
    tour=dest/'tour'
    src=ROOT/'webgl/site'
    for rel in json.loads((src/'files.json').read_text()):
        assert not Path(rel).is_absolute() and '..' not in Path(rel).parts
        if rel not in ('index.html','app.js','model/scene.json','model/venue.json'):
            copy(src/rel,tour/rel)
    venue='model/venue.json'
    clean(src/venue,tour/venue)
    desc=json.loads((src/'model/scene.json').read_text())
    subprocess.run(['node',str(HERE/'rebake_board.cjs'),str(tour)],check=True,cwd=ROOT)
    for rel in desc['bake']['sizes']:
        if (tour/rel).is_file():desc['bake']['sizes'][rel]=(tour/rel).stat().st_size
    write(tour/'model/scene.json',json.dumps(desc,ensure_ascii=False,separators=(',',':')))
    for directory in ('lib','draco'):
        for p in (ROOT/'web'/directory).rglob('*'):
            if p.is_file() and p.suffix in {'.js','.wasm'}:copy(p,dest/p.relative_to(ROOT/'web'))
    for f in ('model/venue_glb.wasm','model/summary.json'):
        if f.endswith('.wasm'):clean(ROOT/'web'/f,dest/f)
        else:copy(ROOT/'web'/f,dest/f)
    copy(ROOT/'tools/node_modules/three/LICENSE',dest/'lib/THREE-LICENSE.txt')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--media',type=Path,default=ROOT/'film/web')
    parser.add_argument('--to',type=Path,default=ROOT/'deploy')
    args=parser.parse_args()
    site=args.to.resolve()
    assert site!=ROOT
    tours(site)
    cinema(site,args.media.resolve())
    from sources import publish_source
    publish_source(ROOT,site)
    write(site/'.nojekyll','')
    print('Built',site)
