"""Make a self-contained comparison of actual Blender exposures. No layered CSS 'colour' versions."""
from pathlib import Path
import sys,json,base64
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'code'))
from grade import *
lab=base/'atelier'
profile=json.loads((lab/'code'/'atmospheres.json').read_text())
camera=json.loads((lab/'proof'/'camera.json').read_text())
def build(folder,trial):
    files=[]
    for cam in profile['views']:
        f=cam['frame']
        c=camera[f-1]
        assert c[0]==f
        cam['lens']=round(c[4],1);cam['height']=round(c[2][2],2)
        pics=[]
        allimages=[]
        for look in profile['scenes']:
            p=folder/look['id']/f'{f:04d}.jpg'
            if trial and not p.exists():
                p=base/'output'/'先行版'/'摄影试帧'
                p=next(p.glob({1309:'01',1001:'06',217:'03',373:'04'}[f]+'*.jpg'))
                a=read(p)
            else:
                assert p.is_file(),p
                a=shade(read(p),f,4)
            h,w=a.shape[:2]
            if not trial:assert w>=960 and 9*w==16*h
            allimages.append(cv2.resize(lum(a),(320,180),interpolation=cv2.INTER_AREA))
            ok,j=cv2.imencode('.jpg',a,[cv2.IMWRITE_JPEG_QUALITY,93,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
            assert ok
            pics.append('data:image/jpeg;base64,'+base64.b64encode(j).decode())
        y=[round(float(x.mean()),1) for x in allimages]
        diff=[round(float(cv2.absdiff(x,allimages[1]).mean()),2) for x in [allimages[0],allimages[2]]]
        print(cam['name'],y,'differences',diff)
        if not trial:
            assert min(diff)>2 and max(diff)<95 and len(set(pics))==3
            assert y[0]>y[1]>y[2],y
        files.append(pics)
    html=(lab/'code'/'lightbook.html').read_text()
    dst=(base/'check'/'light_review.html') if trial else (base/'output'/'良辰_布光对照.html')
    page=html.replace('@@CUES@@',json.dumps(profile,ensure_ascii=False)).replace('@@FILES@@',json.dumps(files))
    assert '@@' not in page and page.count('data:image/jpeg;base64,')==12
    tmp=dst.with_suffix('.build')
    tmp.write_text(page)
    tmp.replace(dst)
    print('PUBLISHED',dst,len(page))
if __name__=='__main__':
    build(lab/'test'/(sys.argv[1] if len(sys.argv)>1 else 'light_1152_24'),'--test' in sys.argv)
