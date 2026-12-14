"""Compare the actual, moving full-frame reference with a bounded-memory exposure."""
from pathlib import Path
import sys,os,fcntl,time,collections
from memory_brake import run_one,headroom
from shoot import resources
base=Path(__file__).resolve().parents[2]
lab=base/'atelier'
fp=lab/'logs'/'serial.lock'
def shoot_variant(name,frame,args):
    app='/Applications/Blender.app/Contents/MacOS/Blender'
    fo=lab/'test'/name
    fo.mkdir(exist_ok=True)
    opts=[app,'-b','--factory-startup','-t','4','--python-exit-code','1','-P','film/atelier/code/studio.py','--',
          'load=atelier/source/光影母版.blend','frames='+str(frame),'w=1920','h=1080','dest='+str(fo.relative_to(base)),'quality=98','floor=1390','master','skip',
          'grid=36,32,32,36,42,38,36,42','threshold=.051','min=9','set=4','trim','metalrt=ON','threads=4','fast']+list(args)
    current=fo/f'{frame:04d}.jpg'
    if not current.exists():
        a,b=resources()
        print('RESOURCES',a,b,flush=True)
        if a<1520 or a+b<3160:return 82
        code=run_one(opts,cwd=base.parent,minimum=1440)
        if code or not current.is_file():return code or 83
    sys.path.insert(0,str(base/'code'))
    from grade import read,lum,cv2,np
    cv2.setNumThreads(1)
    A=read(lab/'frames'/current.name)
    B=read(current)
    assert A.shape==B.shape==(1080,1920,3)
    a,b=lum(A),lum(B)
    err=cv2.absdiff(a,b)
    region_delta=np.abs(cv2.resize(a.astype('f')-b.astype('f'),(32,18),interpolation=cv2.INTER_AREA))
    print('MEAN',a.mean(),b.mean(),'RAW E',err.mean(),np.percentile(err,[50,95,99]),'TILE MELT',region_delta.mean(),region_delta.max())
    border=np.mean(err[:,950:970])
    cent=np.mean(err[530:550,:])
    print('CENTER LINES',border,cent,'RGB',cv2.absdiff(A,B).mean(axis=(0,1)))
    print('MATCHED',np.corrcoef(a.ravel(),b.ravel())[0,1], 'FREE MiB',headroom())
    report=np.vstack([cv2.resize(p,(650,366),interpolation=cv2.INTER_AREA) for p in (A,B,np.clip(cv2.absdiff(A,B).astype('f')*12,0,255).astype('uint8'))])
    cv2.imwrite(str(fo/'integrity.jpg'),report)
    return 0
if __name__=='__main__':
    with fp.open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        sys.exit(shoot_variant(sys.argv[1],int(sys.argv[2]),sys.argv[3:]))
