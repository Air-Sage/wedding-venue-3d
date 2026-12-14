"""Combine the camera-matched stage rendering with the original negative in film coordinates."""
from pathlib import Path
import hashlib,json
import numpy as np,cv2
lab=Path(__file__).resolve().parents[1]/'atelier'
patch=lab/'test'/'inlay'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def interval(x0,x1,x2,x3,far):
    x=np.arange(x0,x3,dtype='f')+.5
    v=np.ones_like(x)
    if x0>0:v*=np.clip((x-x1+20)/18,0,1)
    if x3<far:v*=np.clip((x2+20-x)/18,0,1)
    return v*v*(3.-2.*v)
def apply_stamp(raw,i,analyse=False,details=None):
    rec=patch/f'{i:04}.json'
    stamp=json.loads(rec.read_text())
    assert stamp['frame']==i
    if stamp['bounds'] is None:
        if details is not None:details.update(stamp)
        return raw
    path=rec.with_suffix('.png')
    if analyse:assert digest(path)==stamp['rgb']
    tile=cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
    x,y,u,v=stamp['region']
    a,b,c,d=stamp['bounds']
    assert raw.shape==(1080,1920,3)
    assert tile.dtype==np.uint16 and tile.shape==(v-y,u-x,3)
    m=interval(y,b,d,v,1080)[:,None]*interval(x,a,c,u,1920)[None,:]
    dest=raw[y:v,x:u]
    fresh=tile.astype('f')/257
    if analyse:
        diff=np.abs(fresh-dest).mean(axis=2)
        guard=diff[(m>.03)&(m<.9)]
        core=diff[(m>.99)]
        if guard.size==0:guard=diff[m<.1]
        if guard.size==0:raise ValueError('missing border check')
        if details is not None:
            details.update(stamp,guard_avg=round(float(guard.mean()),3),guard_95=round(float(np.percentile(guard,95)),3),
                           center_99=round(float(np.percentile(core,99)),3),recolored=int(np.sum((diff>13)&(m>.92))))
    alpha=m[:,:,None]
    dest[:]=np.floor(.5+dest*(1.-alpha)+fresh*alpha).astype('uint8')
    return raw
