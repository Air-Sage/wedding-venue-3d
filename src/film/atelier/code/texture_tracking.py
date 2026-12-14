"""Quantify temporal residuals in matching low-frequency regions on consecutive frames.
Reports per-pair raw, filtered, near-edge change and expected flicker in dark backgrounds.
"""
import sys,os,statistics,math,argparse
from pathlib import Path
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'code'))
from flow import *
cv2.setNumThreads(2)
def test(first,last):
    assert not [i for i in cuts if first<i<=last]
    path=base/'atelier'/'frames';cl=FlickerGuard(1080,1920)
    a=b=None
    rows=[]
    for i,clean in ordered_frames(path,range(first,last+1)):
        raw=read(path/f'{i:04d}.jpg')
        raw=lum(raw);clean=lum(clean)
        change=cv2.absdiff(raw,clean)
        if a is not None:
            a0=cv2.resize(a,cl.small,interpolation=cv2.INTER_AREA)
            a1=cv2.resize(raw,cl.small,interpolation=cv2.INTER_AREA)
            fw=cl.dis.calc(a0,a1,None);bw=cl.dis.calc(a1,a0,None)
            err=fw+cv2.remap(bw,cl.low+fw,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(500,500))
            confidence=cv2.resize(np.sum(err*err,axis=2),cl.shape)
            coord=cl.base+cv2.resize(fw*cl.scale,cl.shape)
            def delta(z,t):return cv2.absdiff(z,cv2.remap(t,coord,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
            p=delta(a,raw);q=delta(b,clean)
            grad=cv2.subtract(cv2.dilate(a,None),cv2.erode(a,None))
            stable=(grad<13)&(confidence<.3)&(p<14)
            detail=grad>60
            edge=change[detail].mean() if detail.sum() else 0
            rows.append((p[stable].mean(),q[stable].mean(),p[stable].std(),q[stable].std(),stable.mean(),edge,change.max(),change.mean()))
        a,b=raw,clean
    r=np.array(rows)
    v=r.mean(axis=0)
    print(first,last,'stable %',round(v[4]*100,2),'luma MAE before/after',np.round(v[:2],3),'std dev before/after',np.round(v[2:4],3),'edge delta',round(v[5],3),'max absolute edit',int(r[:,6].max()),'mean',round(v[-1],3))
    return r
if __name__=='__main__':
    for pair in sys.argv[1:]:test(*map(int,pair.split('-')))
