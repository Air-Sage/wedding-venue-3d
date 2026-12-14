"""Verify references and digital deliverables before releasing the local wedding package."""
from pathlib import Path
import sys,os,hashlib,json,re,subprocess,urllib.parse,math
from html.parser import HTMLParser
base=Path(__file__).resolve().parents[2]
lab=base/'atelier'
sys.path.insert(0,str(base/'code'))
from finalize import OUT, basiccheck, probe, MASTER, SCORE
from stills import photo,choices
from PIL import Image
from PIL.JpegImagePlugin import get_sampling
check=base/'check'
proof=lab/'proof'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
class Links(HTMLParser):
    def __init__(self):super().__init__();self.refs={}
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k in ['href','src','poster'] and v and not v.startswith(('data:','#')):
                self.refs[v]=tag
def here(q):
    item=(OUT/urllib.parse.unquote(q)).resolve()
    assert item.is_relative_to(OUT) and item.exists(),q
    return item
def validate_pages():
    checks={}
    for view in ['良辰_布光对照.html','良辰_观影与布景.html']:
        page=here(view)
        p=Links()
        data=page.read_text()
        p.feed(data);p.close()
        for k in p.refs:
            assert not k.startswith(('http','/')),k
            here(k)
        assert '/Users/' not in data
        checks[view]=list(p.refs)
        if view.startswith('良辰_观影'):
            assert '良辰_布光对照.html' in p.refs and MASTER.name in p.refs
            for extra in ('良辰_三处布景.jpg','良辰_主舞台三种布光.jpg'):
                assert extra in p.refs
            for name in choices.values():assert name in data,name
        else:
            assert data.count('data:image/jpeg;base64,')==12
            for t in ('香槟仪式','明窗迎宾','暖烛晚宴'):assert t in data
    mini=here('剪辑素材/良辰_入席运镜.html')
    link=Links()
    html=mini.read_text()
    link.feed(html);link.close()
    assert set(link.refs)=={'良辰_入席长镜头_21秒.mp4'} and '/Users/' not in html
    checks[mini.name]=list(link.refs)
    miniMeta=json.loads((proof/'miniroom.json').read_text())
    assert miniMeta['positions']==504 and miniMeta['page']==digest(mini)
    assert miniMeta['movie']==digest(mini.parent/'良辰_入席长镜头_21秒.mp4')
    assert 'id="cameraPlan"' in here('良辰_观影与布景.html').read_text()
    print('PAGES',checks,flush=True)
    return checks
def video_checks():
    screens=[]
    for path,size,sound in [(MASTER,(1920,1080),True),(OUT/'良辰_手机分享_720p.mp4',(1280,720),True),(OUT/'剪辑素材'/'良辰_无配乐_1080p.mp4',(1920,1080),False)]:
        result=basiccheck(path,1440,size,sound)
        print(path.name,result['format']['size'],size,sound,flush=True)
        screens.append(result)
    from procession import dest as long_take,key
    from reels import files
    part=json.loads((proof/'procession.json').read_text())
    assert digest(long_take)==part['sha256'] and digest(SCORE)==part['music']
    assert key(long_take)==key(files(4)[0])==part['video']
    screens.append(basiccheck(long_take,504))
    test=json.loads((check/'master'/'checks.json').read_text())
    assert not test['issues'] and len(test['frame_data'])==1440
    assert int(test['format']['size'])==MASTER.stat().st_size
    assert test['sound']['dBTP']<0
    assert set(range(1,1441))==set(a[0] for a in test['frame_data'])
    snd=probe(SCORE)['streams'][0]
    assert snd['codec_name']=='pcm_s24le' and snd['channels']==2 and int(snd['sample_rate'])==48000
    assert math.isclose(float(snd['duration']),60.,abs_tol=.0001)
    return screens
def photos():
    hashes={}
    for frame,name in choices.items():
        pic=photo/(name+'.jpg')
        receipt=json.loads((proof/f'plate_{frame}.json').read_text())
        assert receipt['frame']==frame and receipt['samples']>=48
        assert digest(pic)==receipt['sha256']
        with Image.open(pic) as img:
            assert img.size==(3840,2160) and img.format=='JPEG'
            assert img.info['icc_profile'] and get_sampling(img)==0
            assert 'Blender' in img.getexif()[305]
            img.load()
        hashes[pic.name]=receipt
    assert len(hashes)==10 and len(set(i['sha256'] for i in hashes.values()))==10
    for name in ['良辰_画面预览.jpg','良辰_穿越动线.jpg','良辰_同机位对照.jpg']:
        p=here(name)
        with Image.open(p) as img:
            assert img.width>=1480 and img.height>=720
            img.verify()
    for name,expected in [('良辰_主舞台三种布光.jpg',(1248,2428)),('良辰_三处布景.jpg',(1872,3642))]:
        with Image.open(here(name)) as img:
            assert img.size==expected,name
            img.load()
    print('CHECKED',len(hashes),'native 4K captures, 3 studies and 2 mobile sheets',flush=True)
    return hashes
def doc_check():
    source=check/'photographic_release.md'
    doc=source.read_text()
    references=re.findall(r'\]\(([^\)]+)\)',doc)
    for q in references:
        if not q.startswith('https:'):here(q)
    assert '/Users/' not in doc and '00 氛围' in doc and '1,440' in doc
    rail=json.loads((proof/'camera.json').read_text())
    assert [r[0] for r in rail]==list(range(1,1441))
    length=sum(math.dist(a[2],b[2]) for a,b in zip(rail[360:863],rail[361:864]))
    assert f'{length:.1f} 米' in doc
    for f in (361,490,550,601,755,864):
        _,_,(_,_,z),_,mm,_=rail[f-1]
        matches=[s for s in doc.splitlines() if s.startswith(f'| {(f-1)/24:.2f} 秒 | {f} | ')]
        assert len(matches)==1 and matches[0].endswith(f'| {z:.2f} 米 | {mm:.1f} mm |'),(f,matches)
    for f,n in choices.items():
        prefix=f'](4K布景/{n}.jpg) | {(f-1)/24:.2f} 秒 | {f} | {rail[f-1][4]:.1f} mm |'
        assert prefix in doc,prefix
    print('CAMERA',round(length,2),'m in 504 frames. Six waypoints and ten images verified.',flush=True)
    return doc
def main():
    sys.path.insert(0,str(lab/'code'))
    report={'pages':validate_pages(),'pictures':photos()}
    doc=doc_check()
    delivery=here('良辰_摄影版_可调光.blend')
    data=json.loads((proof/'smart_lights.json').read_text())
    assert data['sha256']==digest(delivery)
    casting=json.loads((proof/'bronze_ready.json').read_text())
    assert casting['center']['validated'] and casting['package']==digest(delivery)
    assert digest(lab/'code'/'cast_bronze.py')==casting['mesh']
    report['metalwork']=casting
    if (proof/'inlay_ready.json').exists():
        checkinlay=json.loads((proof/'inlay_ready.json').read_text())
        assert digest(proof/'inlay_inspected.json')==checkinlay['sha256']
        assert digest(proof/'photography_04.json')==checkinlay['manifest']
        assert digest(check/'photography_04.mp4')==checkinlay['video']
        report['inlay']=checkinlay
    report['movies']=video_checks()
    mobile=json.loads((proof/'mobile_quality.json').read_text())
    for item in (MASTER,SCORE,OUT/'良辰_手机分享_720p.mp4',OUT/'剪辑素材'/'良辰_无配乐_1080p.mp4'):
        assert digest(item)==mobile['hashes'][item.name]
    assert mobile['scaled_ssim']['n']==1440 and mobile['stereo']['sampleframes']==2880000
    report['share_quality']=mobile
    print('MASTER VERIFIED',flush=True)
    (OUT/'交付说明.md').write_text(doc)
    files=sorted(q for q in OUT.rglob('*') if q.is_file() and '先行版' not in q.parts and not q.name.startswith('.'))
    report['files']={str(q.relative_to(OUT)):{'sha256':digest(q),'size':q.stat().st_size} for q in files}
    (proof/'release.json').write_text(json.dumps(report,ensure_ascii=False,indent=1))
    print('RELEASE',len(files),'files',sum(x.stat().st_size for x in files),'bytes',flush=True)
if __name__=='__main__':main()
