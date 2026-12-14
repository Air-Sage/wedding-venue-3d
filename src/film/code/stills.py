"""Still photography from the same Blender cameras at 3840 × 2160. Run after the animation."""
from grade import *
from PIL import Image
import argparse,subprocess,shutil
import importlib.util
spec=importlib.util.spec_from_file_location('atelier_shoot',root/'atelier'/'code'/'shoot.py')
reels=importlib.util.module_from_spec(spec)
spec.loader.exec_module(reels)
valid=reels.valid
choices={
    1309:'01_双环主舞台',217:'02_珍珠留影区',373:'03_签到与入场',605:'04_宴会厅全景',
    695:'05_花径与T台',1001:'06_桌花与水晶灯',1177:'07_舞台回望',71:'08_对戒',
    919:'09_烛光席间',1387:'10_双喜与金线'}
photo=root/'output'/'4K布景'
neg=root/'atelier'/'test'/'stills'
def shoot(frames,spp):
    if not all(valid(f) for f in range(1,1441)):raise RuntimeError('Finish rendering the film first')
    neg.mkdir(exist_ok=True)
    raw='atelier/source/光影母版.blend'
    args=['/Applications/Blender.app/Contents/MacOS/Blender','-b','--factory-startup','--python-exit-code','1','-P','film/atelier/code/studio.py','--','load='+raw,'frames='+','.join(map(str,frames)),
        'w=3840','h=2160','mb=0','ext=png','samples='+str(spp),'threshold=.029','dest=atelier/test/stills','floor=1260','skip','metalrt=ON']
    subprocess.run(args,check=True,cwd=root.parent)
def process(frames):
    photo.mkdir(exist_ok=True)
    for f in frames:
        path=neg/(f'{f:04d}.png')
        raw=read(path)
        assert raw.shape==(2160,3840,3),path
        a=shade(raw,f,4)
        dst=photo/(choices[f]+'.jpg')
        tmp=dst.with_suffix('.work.jpg')
        im=Image.fromarray(cv2.cvtColor(a,cv2.COLOR_BGR2RGB))
        im.save(tmp,quality=97,subsampling=0,dpi=(240,240),optimize=True)
        with Image.open(tmp) as im:
            assert im.size==(3840,2160)
            im.verify()
        tmp.replace(dst)
        print('STILL',f,dst.name,dst.stat().st_size,flush=True)
        del raw,a
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--only');p.add_argument('--shoot',action='store_true')
    p.add_argument('--samples',type=int,default=88)
    args=p.parse_args()
    seq=list(map(int,args.only.split(','))) if args.only else list(choices)
    assert set(seq)<=set(choices)
    if args.shoot:shoot(seq,args.samples)
    process(seq)
