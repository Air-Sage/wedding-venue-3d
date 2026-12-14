"""The digital finish. All transforms are fixed per reel to keep exposure and hue constant between frames."""
from pathlib import Path
import sys,os,json,math,time
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'deps'))
import cv2
cv2.setNumThreads(3);cv2.ocl.setUseOpenCL(False)
def read(f):
    a=cv2.imread(str(f),cv2.IMREAD_COLOR)
    if a is None:raise ValueError(f)
    p=Path(f)
    if p.parent==root/'atelier'/'frames' and p.suffix=='.jpg' and p.stem.isdigit() and 540<=int(p.stem)<=864:
        if os.environ.get('LIANGCHEN_PROOF_CAST')=='yes' or (root/'atelier'/'proof'/'inlay_ready.json').is_file():
            from inlay import apply_stamp
            a=apply_stamp(a,int(p.stem))
    return a
def lum(a):return cv2.cvtColor(a,cv2.COLOR_BGR2GRAY)
cache={}
def optics(h,w):
    if (h,w) not in cache:
        y,x=np.mgrid[0:h,0:w].astype('f')
        ux=2*x/(w-1)-1;uy=2*y/(h-1)-1
        d=ux**2+.761*uy**2
        cache[h,w]=np.maximum(.772,1-.039*d-.054*d*d)[:,:,None]
    return cache[h,w]
def smooth(a,b,x):
    x=np.clip((x-a)/(b-a),0.,1.)
    return x*x*(3-2*x)
def c(x,y,z):return np.array([z,y,x],dtype=np.float32)[None,None,:]
def shade(src,frame,mode=1,grain=False,fade=False,verbose=False):
    if mode in (4,5):
        from negative import photo
        return photo(src,frame,grain,fade,mode)
    h,w=src.shape[:2]
    # Work in AgX display-referred space. The mild top-weighted diffusion never uses global shot statistics.
    a=src.astype('f')*(1/255.)
    if mode==0:return src
    y=lum(a)[:,:,None]
    sat=.76+.19*smooth(.16,.66,y)
    if mode==2:sat+=.07
    if mode==3:sat+=.084-.074*smooth(.62,.91,y)
    a=y+(a-y)*sat
    # Neutralise the excess tungsten cast without losing the copper, dusty pink and the gold speculars.
    a=a*c(.979,1.02,1.078)+c(-.006,.003,.019)*(1-smooth(.24,.97,y))
    mag=(a[:,:,2:3]-a[:,:,1:2])-(a[:,:,1:2]-a[:,:,0:1])
    pink=np.clip((mag+.025)*4.1,0,1)
    a+=c(.0182,-.0187,.0075)*pink*smooth(.12,.54,y)*(1-smooth(.7,.94,y))
    base=lum(a)[:,:,None]
    yg=((base-.41)*1.096+.430)+smooth(.21,.785,base)*.026
    # Low-to-mid separation for the hall, quieter closeups.
    if mode==2:
        yg=((base-.36)*1.16+.414)+smooth(.22,.72,base)*.015
    if mode==3:
        yg=((base-.36)*1.148+.409)+smooth(.22,.72,base)*.017
        # Restore colour differences in the champagne mid-tones without pushing the ivory and pearls pink.
        a+=c(-.001,.004,.007)*smooth(.51,.91,base)
        yg+=.006*(1.-smooth(.11,.31,base))
    curve=np.maximum(.012,np.where(yg>.887,.887+.111*(1-np.exp(-(yg-.887)*8.5)),yg))
    a+=(curve-base)
    # A very small optical sharpening pass, no boost to isolated noise or lamp hotspots.
    l=lum(a); detail=l-cv2.GaussianBlur(l,(0,0),max(.65,w/1710))
    a+=(np.clip(detail,-.087,.073)*.318)[:,:,None]
    glowmap=smooth(.776,.998,y[:,:,0])
    if mode==2:glowmap=smooth(.719,.985,y[:,:,0])
    if mode==3:glowmap=smooth(.734,.988,y[:,:,0])
    small=cv2.resize(glowmap,(w//4,h//4),interpolation=cv2.INTER_AREA)
    halation=np.zeros_like(small)
    for rad,mix in [(5.6,.190),(22,.259),(62,.234)]:
        rr=max(.7,w/1920*rad/4)
        halation+=cv2.GaussianBlur(small,(0,0),rr)*mix
    halo=cv2.resize(halation,(w,h),interpolation=cv2.INTER_LINEAR)[:,:,None]
    a+=(1-np.minimum(1.,a))*halo*c(1.105,.719,.467)
    # A soft shoulder for the high values with no hue inversion.
    a=np.where(a>.917,.917+.081*(1-np.exp(-np.maximum(a-.917,0)*12.35)),a)
    a=np.maximum(0,a)
    a=a*optics(h,w)
    a=a*c(.995,.994,.982)+c(.018,.0145,.020)
    if mode==3 and 419<frame<587:
        # A controlled lift behind the dark doors; no scene-auto exposure or feedback hunting.
        k=np.float32(.265*smooth(419.,465.,frame)*(1-smooth(505.,587.,frame)))
        a+=k*np.maximum(a-.034,0)*(1-a)*(1-a)
    if grain:
        ng=np.random.default_rng(237+int(frame)).standard_normal((h,w),dtype='f')
        a+=ng[:,:,None]*(.0020+.0011*smooth(.14,.6,y))
    if fade:
        f0=smooth(1.,17.,frame)
        f1=1.-smooth(1405.,1439.,frame)
        a*=f0*f1
    return np.clip(255*a+.5,0,255).astype(np.uint8)

if __name__=='__main__':
    if sys.argv[1]=='test':
        folder=root/sys.argv[2];testframes=[int(s) for s in sys.argv[3].split(',')]
        tw=int(sys.argv[4]) if len(sys.argv)>4 else 510
        rows=[]
        for f in testframes:
            frame=read(folder/f'{f:04d}.jpg')
            views=[cv2.resize(shade(frame,f,mode),(tw,round(tw*9/16)),interpolation=cv2.INTER_AREA) for mode in (0,2,3)]
            rows.append(np.hstack(views))
        cv2.imwrite(str(root/'tests'/'grade.jpg'),np.vstack(rows),[cv2.IMWRITE_JPEG_QUALITY,95])
