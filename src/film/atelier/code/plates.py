"""Guarded native 3840x2160 exposures, directly from the cameras in the cinema project."""
from pathlib import Path
import sys,os,time,json,hashlib,argparse,subprocess,fcntl,datetime
proj=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(proj/'atelier'/'code'))
import shoot
assert Path(shoot.__file__).parent==proj/'atelier'/'code'
sys.path.insert(0,str(proj/'code'))
from stills import choices,photo
from grade import read,shade
import cv2,numpy as np
from PIL import Image
from subframe import cuts_for,sizepng
from PIL.TiffImagePlugin import IFDRational
from flow import cuts
from reels import inspect
cv2.setNumThreads(2)
base=proj/'atelier';logs=base/'logs';temp=base/'test'/'exposures'
def msg(*args):print(datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S'),*args,flush=True)
def getshot(f):
    return max(k+1 for k,c in enumerate(cuts) if f>=c)
def widthmask(a,b,l,h,guard):
    x=np.arange(a,b,dtype=np.float32)+.5
    m=np.ones(len(x),dtype='f')
    feather=guard*.601
    if a<l:m*=np.clip((x-l+feather)/(2*feather),0,1)
    if b>h:m*=np.clip((h+feather-x)/(2*feather),0,1)
    return m*m*(3.-2.*m)
def combine(w,h,bounds,files,g):
    raw=np.zeros((h,w,3),dtype='f')
    weights=np.zeros((h,w),dtype='f')
    diffs=[]
    for i,(tile,inside,pad) in enumerate(bounds):
        x,y,u,v=pad
        a,b,c,d=inside
        path=files[i]
        pixels=cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
        assert pixels.shape==(v-y,u-x,3) and pixels.dtype==np.uint16,(pixels.shape,pixels.dtype)
        c1=widthmask(x,u,a,c,g);c2=widthmask(y,v,b,d,g)
        mask=c1[None,:]*c2[:,None]
        alive=weights[y:v,x:u]
        field=raw[y:v,x:u]
        shared=(mask>.162)&(alive>.162)
        if np.any(shared):
            delta=np.abs(field[shared]/alive[shared,None]-pixels[shared])/257.
            diffs.append((float(delta.mean()),float(np.percentile(delta,96))))
        field+=pixels*mask[:,:,None];alive+=mask
        del pixels,mask,shared,c1,c2,field,alive
    if diffs:
        msg('OVERLAP',[(round(e,3),round(h,3)) for e,h in diffs])
        assert all(e<8.0 and h<34. for e,h in diffs),diffs
    assert np.abs(weights-1.).max()<.0001
    raw/=weights[:,:,None]
    del weights
    raw+=.5;np.clip(raw,0.,65535.,out=raw)
    return raw.astype(np.uint16)
def publish(f,folder,options):
    w,h=options.width,options.width*9//16
    bounds=list(cuts_for(w,h,options.parts,options.margin))
    filenames=[folder/f'{f:04d}_{tile}.png' for tile,_,_ in bounds]
    raw=combine(w,h,bounds,filenames,options.margin)
    msg('PLATE',f,raw.shape,raw.dtype)
    pixels=shade(raw,f,4)
    del raw
    name=choices[f]
    file=(photo if not options.test else folder)/(name+'.jpg')
    tmp=file.with_suffix('.progress.jpg')
    im=Image.fromarray(cv2.cvtColor(pixels,cv2.COLOR_BGR2RGB))
    del pixels
    import io
    from PIL import ImageCms
    icc=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    ex=Image.Exif()
    ex[305]='Blender 5.3 / Cycles'
    ex[270]='The Wedding / '+f'F{f:04d} / Cycles'
    cam=json.loads((base/'proof'/'camera.json').read_text())[f-1]
    ex[37386]=IFDRational(round(cam[4]*100),100)
    im.save(tmp,quality=97,optimize=True,subsampling=0,icc_profile=icc,dpi=(240,240),exif=ex)
    with Image.open(tmp) as v:
        assert v.size==(w,h)
        v.verify()
    verify=read(tmp)
    assert verify.shape==(h,w,3) and verify.std()>8.
    msg('FINAL PHOTO',file.name,tmp.stat().st_size,round(float(verify.mean()),2))
    tmp.replace(file)
    if not options.test:
        receipt=dict(frame=f,pixels=[w,h],samples=options.spp,threshold=options.threshold,parts=options.parts,margin=options.margin,sha256=hashlib.sha256(file.read_bytes()).hexdigest())
        (base/'proof'/('plate_'+str(f)+'.json')).write_text(json.dumps(receipt))
    if not options.keep and not options.test:
        # Only temporary guard-band tiles from this exposure, after the final JPEG has decoded.
        assert file.is_file() and file.stat().st_size>100000
        for p in filenames:
            assert p.parent==folder and p.name.startswith(f'{f:04d}_')
            p.unlink()
def stage(f,opt):
    folder=temp/('%04d_%d_%d_%d_%d'%(f,opt.width,opt.spp,opt.parts,opt.margin))
    folder.mkdir(exist_ok=True,parents=True)
    if not opt.test:
        existing=photo/(choices[f]+'.jpg')
        proof=base/'proof'/('plate_'+str(f)+'.json')
        if existing.is_file() and proof.exists() and not opt.replace:
            report=json.loads(proof.read_text())
            assert report['sha256']==hashlib.sha256(existing.read_bytes()).hexdigest()
            msg('PRESERVED',f,existing.name)
            return
    bds=list(cuts_for(opt.width,opt.width*9//16,opt.parts,opt.margin))
    def missing():
        return [k for k,_,(x,y,x2,y2) in bds if sizepng(folder/f'{f:04d}_{k}.png')!=(x2-x,y2-y)]
    lanes='2' if opt.cpu else '6'
    args=[shoot.app,'-b','--factory-startup','-t',lanes,'--python-exit-code','1','-P','film/atelier/code/studio.py',
        '--','load=atelier/source/光影母版.blend',f'frames={f}',f'w={opt.width}','mb=0','ext=png',f'samples={opt.spp}',
        f'threshold={opt.threshold}',f'dest={folder.relative_to(proj)}',f'floor={opt.floor}','skip',('cpuonly' if opt.cpu else 'metalrt=ON'),
        f'set={getshot(f)}','trim','threads='+lanes,'until='+str(opt.until),f'quilt={opt.parts}',f'guard={opt.margin}']
    logfile=logs/('plate_%04d.log'%f)
    fails=0
    msg('BEGIN',f,choices[f],'samples',opt.spp)
    while missing():
        if opt.join_only:raise RuntimeError('Missing tiles '+str(missing()))
        if time.time()>=opt.until:
            msg('PAUSED',f,'left',missing()); return False
        if (folder/'STOP').exists() or (temp/'STOP').exists():
            msg('CHECKPOINT',f,'remaining',missing())
            return False
        f0,v0=shoot.resources()
        if f0<opt.reserve or f0+v0<opt.reserve+980:
            msg('RESERVE',int(f0),int(v0));time.sleep(28);continue
        n=len(missing())
        with logfile.open('a') as fs:rc=shoot.run_one(args,cwd=proj.parent,fp=fs,minimum=2510)
        delta=n-len(missing())
        msg('FINISHED PARTS',f,delta,'remaining',missing(),'exit',rc)
        if not missing():break
        if (folder/'STOP').exists() or (temp/'STOP').exists():
            msg('CHECKPOINT',f,'remaining',missing())
            return False
        if rc==shoot.PRESSURE:time.sleep(60);continue
        fails=fails+1 if delta==0 and rc else 0
        if fails>1:raise RuntimeError('Inspect '+str(logfile))
        time.sleep(18)
    while shoot.resources()[0]<opt.floor+120:
        if time.time()>=opt.until:msg('PAUSED BEFORE JOIN',f);return False
        time.sleep(16)
    publish(f,folder,opt)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--advance',action='store_true',help='CPU stills from the locked camera master while film production is paused')
    p.add_argument('--only',default=','.join(map(str,choices)));p.add_argument('--parts',type=int,default=2)
    p.add_argument('--margin',type=int,default=88);p.add_argument('--spp',type=int,default=96)
    p.add_argument('--threshold',type=float,default=.026);p.add_argument('--width',type=int,default=3840)
    p.add_argument('--floor',type=int,default=3000);p.add_argument('--reserve',type=int,default=3720)
    p.add_argument('--cpu',action='store_true');p.add_argument('--join-only',action='store_true')
    p.add_argument('--until',type=float,default=3e10)
    p.add_argument('--test',action='store_true');p.add_argument('--keep',action='store_true');p.add_argument('--replace',action='store_true')
    opt=p.parse_args()
    seq=list(map(int,opt.only.split(',')))
    assert set(seq)<=set(choices) and opt.width%16==0 and opt.parts in (1,2,3,4)
    assert opt.margin<opt.width*9//16//opt.parts*.45
    lock=(logs/'serial.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if not opt.test:
        assert opt.width==3840 and opt.spp>=48
        if opt.advance:
            # The full still camera is in the original scene, independent of the movie exposures.
            # During a pause share the exact same source, camera indices and serial lock.
            assert opt.cpu and (base/'frames'/'STOP').is_file()
            with shoot.motion.open('rb') as fd:
                assert hashlib.file_digest(fd,'sha256').hexdigest()=='a4b741f85211a242327276cce30346354accdfe4ff306bb12a8f6caad2708f91'
            cameras=json.loads((base/'proof'/'camera.json').read_text())
            for frame in seq:
                ix,title,*_=cameras[frame-1]
                assert ix==frame and int(title.split()[0])==getshot(ix)
            msg('INDEPENDENT STILL CAMERAS',seq)
        else:
            for k in sorted(set(map(getshot,seq))):
                a,b=cuts[k-1],cuts[k]
                if not all(shoot.valid(f) for f in range(a,b)):inspect(k,False)
    photo.mkdir(exist_ok=True)
    for f in seq:
        if stage(f,opt) is False:return
    msg('COMPLETE',seq)
if __name__=='__main__':main()
