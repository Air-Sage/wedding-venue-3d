"""Gentle, symmetric temporal clean-up of true adjacent Cycles frames.
The current frame owns the edges. Moving glints and disocclusions bypass the filter.
Never synthesises a frame. Pair state is reset at every camera cut.
"""
from grade import *
from collections import deque
cuts=(1,109,253,361,865,973,1081,1225,1441)
def ordered_frames(folder,frames,denoise=True):
    """Three-frame buffer. Start/end of a take see only their single matching neighbour."""
    sizes=set()
    def source(i):
        img=read(folder/f'{i:04d}.jpg'); sizes.add(img.shape)
        if len(sizes)>1:raise ValueError('mixed frame sizes')
        return img
    def sections():
        keep=[]
        for i in frames:
            if keep and (i in cuts or i-keep[-1]!=1):
                yield keep;keep=[]
            keep.append(i)
        if keep:yield keep
    clean=None
    for segment in sections():
        if not denoise or len(segment)==1:
            for i in segment:yield i,source(i)
            continue
        cur=source(segment[0])
        if clean is None:clean=FlickerGuard(*cur.shape[:2])
        center=clean.mono(cur)
        acc=None
        for i,j in zip(segment,segment[1:]):
            nxt=source(j); right=clean.mono(nxt)
            fw=clean.dis.calc(center,right,None)
            bw=clean.dis.calc(right,center,None)
            ahead=clean.reproject(cur,nxt,fw,bw)
            if acc is None:acc=ahead
            else:acc+=ahead
            yield i,clean.merge(cur,acc)
            del acc,ahead
            acc=clean.reproject(nxt,cur,bw,fw)
            del fw,bw
            cur,center=nxt,right
        yield segment[-1],clean.merge(cur,acc)
        del cur,acc
class FlickerGuard:
    def __init__(self,h,w):
        self.shape=(w,h)
        lw=min(864,w);lh=round(h*lw/w)
        self.small=(lw,lh)
        self.scale=np.array([w/lw,h/lh],dtype='f')
        self.base=self.coords(w,h);self.low=self.coords(lw,lh)
        self.dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
        self.dis.setFinestScale(0)
        self.dis.setVariationalRefinementIterations(2)
        self.dis.setGradientDescentIterations(10)
    def coords(self,w,h):
        y,x=np.indices((h,w),dtype='f')
        return np.stack((x,y),axis=2)
    def mono(self,bgr):
        return cv2.resize(lum(bgr),self.small,interpolation=cv2.INTER_AREA)
    def reproject(self,here,other,fw,bw):
        co=self.low+fw
        inv=cv2.remap(bw,co,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(500,500))
        err=fw+inv
        certainty=1/(1+1.7*(err[:,:,0]**2+err[:,:,1]**2))
        coord=self.base+cv2.resize(fw*self.scale,self.shape)
        sample=cv2.remap(other,coord,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        diff=cv2.subtract(sample,here,dtype=cv2.CV_32F)
        peak=cv2.max(cv2.max(np.abs(diff[:,:,0]),np.abs(diff[:,:,1])),np.abs(diff[:,:,2]))
        photometric=1-smooth(5.0,17.0,peak)
        reliability=1-smooth(5.,15.,cv2.boxFilter(peak,-1,(5,5)))
        # Treat areas of high gradient conservatively, even if the flow happens to align.
        g=lum(here)
        detail=cv2.subtract(cv2.dilate(g,None),cv2.erode(g,None))
        matte=(.274*cv2.resize(certainty,self.shape)*photometric*reliability)*(1-.84*smooth(12.,61.,detail.astype('f')))
        return diff*matte[:,:,None]
    def merge(self,cur,delta):
        return np.clip(np.rint(cur+delta),0,255).astype('uint8')

if __name__=='__main__':
    cv2.setNumThreads(2)
    start=time.monotonic()
    for directory, lo, hi in [('frames',6,18),('tests/timing',694,696)]:
        a,b=[],[]
        for i,fin in ordered_frames(root/directory,range(lo,hi+1)):
            raw=read(root/directory/f'{i:04d}.jpg')
            delta=cv2.absdiff(raw,fin)
            print(i,round(float(delta.mean()),3),int(delta.max()),round(float((delta>2).mean())*100,4),'%',round(time.monotonic()-start,2))
            a.append(cv2.resize(lum(raw),(480,270),interpolation=cv2.INTER_AREA))
            b.append(cv2.resize(lum(fin),(480,270),interpolation=cv2.INTER_AREA))
            if i==695:
                parts=[]
                for u,v in [(580,330),(1210,606)]:
                    parts.append(np.hstack([j[v:v+336,u:u+468] for j in [raw,fin,delta*50]]))
                cv2.imwrite(str(root/'check'/'temporal.jpg'),np.vstack(parts),[cv2.IMWRITE_JPEG_QUALITY,98])
        print('raw vs filtered registered frame difference',*[round(float(np.abs(np.diff(np.array(x,dtype='f'),axis=0)).mean()),3) for x in (a,b)])
