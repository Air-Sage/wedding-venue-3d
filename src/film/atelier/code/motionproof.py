"""A moving offline screening copy. First 780 frames from native Cycles motion;
use the individual tracking frames from the previz at the tail, with bidirectional
optical flow at the in-betweens. Kept distinct from the 1080p native negative."""
import sys,math,subprocess,json
from pathlib import Path
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'code'))
from finalize import *
cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)
route=base/'tests'/'route'
media=base/'output'/'先行版'
tmp=base/'atelier'/'proof'/'mproof.work.mp4'
out=media/'良辰_完整运镜预览_60秒.mp4'
fine=(1280,720)
def getpos():
    y,x=np.indices((270,480),dtype=np.float32)
    return np.stack((x,y),2)
uv=getpos()
def source(path):
    v=cv2.VideoCapture(str(path),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
    assert v.isOpened()
    return v
def sample(img,coords):
    return cv2.remap(img,coords,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def smoothjs(x):x=np.clip(x,0.,1.);return x*x*(3.-2.*x)
def meter(img):
    val=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
    return cv2.GaussianBlur(val,(3,3),.56)
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
dis.setFinestScale(0)
dis.setGradientDescentIterations(22)
dis.setVariationalRefinementIterations(6)
dis.setUseSpatialPropagation(True)
def flow(x,y):
    f=dis.calc(x,y,None)
    return cv2.GaussianBlur(f,(5,5),.89)
def confidence(f,g,one,two):
    end=f+uv
    e=f+sample(g,end)
    diff=cv2.absdiff(one,sample(two,end)).astype('f')
    d=np.float32(1.)/(1.+np.sum(e*e,axis=2)*.36+diff*diff*.0024)
    return cv2.GaussianBlur(d,(3,3),.58)
def pair(a,b,length):
    yield a
    if length<=1:return
    x=meter(a);y=meter(b)
    f=flow(x,y);g=flow(y,x)
    ra=confidence(f,g,x,y);rb=confidence(g,f,y,x)
    for k in range(1,length):
        t=k/length;s=1.-t;mid=f*s-g*t
        p=uv-t*mid;q=uv+s*mid
        for j in range(2):
            ff=sample(f,p);gg=sample(g,q)
            wa=sample(ra,p)*s+.12;wb=sample(rb,q)*t+.12
            d=(ff*wa[:,:,None]-gg*wb[:,:,None])/(wa+wb)[:,:,None]
            mid=mid*.43+.57*d
            p=uv-t*mid;q=uv+s*mid
        col=sample(a,p);other=sample(b,q)
        delta=cv2.GaussianBlur(cv2.absdiff(sample(x,p),sample(y,q)).astype('f'),(3,3),.68)
        rate=smoothjs((delta-13.)/41.)
        ca=sample(ra,p);cb=sample(rb,q)
        first=(s*(.27+ca))**(1.+1.4*rate)
        second=(t*(.27+cb))**(1.+1.4*rate)
        weight=np.clip(first/(first+second+1.e-9),0.,1.)[:,:,None]
        blend=other+weight*(col.astype('f')-other)
        yield np.uint8(np.clip(blend+.5,0.,255.))
def finish(frame,raw,small=False):
    # Slightly lift the older, warmer interior exposure. Keep lit fabric off the shoulder.
    if small:
        raw=cv2.transform(raw,np.float32([[1.,0,0,-.6],[0,1.,0,-1.4],[0,0,1,-.6]]))
        raw=cv2.resize(raw,fine,interpolation=cv2.INTER_LANCZOS4)
        raw=cv2.addWeighted(raw,1.264,cv2.GaussianBlur(raw,(0,0),1.38),-.264,0)
    else:
        raw=cv2.resize(raw,fine,interpolation=cv2.INTER_AREA)
        if frame>764:
            q=cv2.resize(cv2.resize(raw,(480,270),interpolation=cv2.INTER_AREA),fine,interpolation=cv2.INTER_LANCZOS4)
            w=.8*float(smoothjs((frame-765)/16.))
            raw=cv2.addWeighted(raw,1-w,q,w,0)
    raw=cv2.transform(raw,np.float32([[1.098,.023,-.009,.7],[.011,1.036,.001,.5],[.004,.018,.963,.0]]))
    return shade(raw,frame,5,grain=True,fade=True)
def remaining():
    keys=sorted(int(p.stem) for p in route.glob('*.jpg') if p.stem.isdigit())
    for lo,hi in [(781,864),(865,972),(973,1080),(1081,1224),(1225,1440)]:
        group=[k for k in keys if lo<=k<=hi]
        assert group[0]==lo and group[-1]==hi
        prev=read(route/('%04d.jpg'%lo))
        for a,b in zip(group,group[1:]):
            nxt=read(route/('%04d.jpg'%b))
            for j,im in enumerate(pair(prev,nxt,b-a)):
                yield a+j,finish(a+j,im,True)
            prev=nxt
        yield hi,finish(hi,prev,True)
def first():
    for k in range(1,109):
        a=read(base/'atelier'/'frames'/('%04d.jpg'%k))
        yield k,shade(cv2.resize(a,fine,interpolation=cv2.INTER_AREA),k,4,grain=True,fade=True)
    vid=source(base/'atelier'/'proof'/'reference_first780.mp4')
    for k in range(1,781):
        if k<109:assert vid.grab();continue
        ok,im=vid.read();assert ok,k
        yield k,finish(k,im)
    vid.release()
def editorial():
    temp=base/'atelier'/'proof'/'screening_cut'
    temp.mkdir(exist_ok=True)
    cmd=[ffmpeg,'-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','bgr24','-video_size','1280x720','-framerate','24','-i','pipe:0','-i',str(SCORE),'-map','0:v:0','-map','1:a:0','-filter_threads','1','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int+bicubic,format=yuv420p,setsar=1,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709','-c:v','libx264','-pix_fmt','yuv420p','-preset','fast','-threads:v','1','-crf','15','-profile:v','high','-g','48','-force_key_frames','0,4.5,10.5,15,36,40.5,45,51','-x264-params','aq-mode=3:aq-strength=.88:deblock=-1,-1:ref=4:bframes=3:colorprim=bt709:transfer=bt709:colormatrix=bt709','-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart','-video_track_timescale','24000','-metadata','title=良辰 · 婚礼穿越 · 完整运镜预览','-metadata','comment=Blender / 预览剪辑 / 部分镜头由低分辨率动画预演补帧',str(tmp)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    now=time.monotonic()
    for j,(f,im) in enumerate(itertools.chain(first(),remaining()),1):
        assert j==f and im.shape==(720,1280,3)
        if f in [20,71,129,217,253,321,373,472,485,537,603,695,730,775,780,781,782,809,842,869,882,919,961,995,1032,1106,1153,1184,1234,1309,1391]:
            cv2.imwrite(str(temp/('%04d.jpg'%f)),im,[cv2.IMWRITE_JPEG_QUALITY,96])
        proc.stdin.write(memoryview(np.ascontiguousarray(im)).cast('B'))
        if f%60==0 or f==1:print('PROOF FRAME',f,round(time.monotonic()-now,2),flush=True)
    proc.stdin.close();assert proc.wait()==0 and f==1440
    print('ENCODED',flush=True)
    print(basiccheck(tmp,1440,(1280,720))['format'],flush=True)
    tmp.replace(out)
    print('SAVED',out,flush=True)
if __name__=='__main__':editorial()
