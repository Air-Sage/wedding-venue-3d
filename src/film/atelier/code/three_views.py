"""A vertical companion sheet, in the order of the three reference designs."""
from pathlib import Path
import sys, json, hashlib
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'code'))
from folio import Print, INK, TAUPE, GOLD, HAIR, cv2, Image
from stills import choices
cv2.setNumThreads(1)
out=base/'output'
target=out/'良辰_三处布景.jpg'
page=Print(1248,2428,2)
t=page.txt
page.stamp(85,64)
t(153,59,'良辰','cn',49,INK,ls=7)
page.line([(296,42),(296,88)],HAIR,1)
t(330,64,'The Wedding','swing',44,TAUPE)
t(1200,61,'香槟色婚礼  ·  三处布景','cn',31,INK,'right',ls=3)
page.line([(48,122),(1200,122)],HAIR,1)
rows=[(217,'留影区','珍珠与褶幔','宽 5 米  ×  深 3 米'),
      (695,'仪式 T 台','双环与烛光花径','宽 2 米  ×  长 10 米'),
      (373,'签到区','花枝垂落桌角','第四道厅门旁')]
for j,(f,title,caption,side) in enumerate(rows):
    photo=out/'4K布景'/(choices[f]+'.jpg')
    record=json.loads((base/'atelier'/'proof'/f'plate_{f}.json').read_text())
    assert hashlib.sha256(photo.read_bytes()).hexdigest()==record['sha256']
    y=132+j*738
    t(48,y+31,'0'+str(j+1),'em',33,GOLD)
    t(112,y+27,title,'cn',37,INK,ls=2)
    page.line([(307,y+18),(307,y+44)],HAIR,1)
    t(339,y+29,caption,'cn',28,TAUPE,ls=2)
    t(1200,y+29,side,'cn',28,INK,'right',ls=1)
    with Image.open(photo) as im:
        assert im.size==(3840,2160)
        page.photo(im,48,y+67,1152,648)
        icc=im.info['icc_profile']
page.line([(48,2344),(1200,2344)],HAIR,1)
t(48,2381,'三维设计预演  ·  位置与尺寸请现场复核','cn',24,TAUPE,ls=1)
t(1200,2382,'BLENDER   /   CYCLES','en',18,GOLD,'right',ls=3)
tmp=target.with_suffix('.working.jpg')
page.im.resize((1872,3642),Image.Resampling.LANCZOS).save(tmp,quality=95,subsampling=0,optimize=True,dpi=(200,200),icc_profile=icc)
with Image.open(tmp) as im: im.load();assert im.size==(1872,3642)
tmp.replace(target)
print(target,target.stat().st_size)
