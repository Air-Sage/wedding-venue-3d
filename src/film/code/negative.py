"""Filmic trim after AgX. Exposure is deterministic and bound to the camera track."""
import cv2
import numpy as np
import math
def smooth(lo,hi,a):
    q=np.clip((a-lo)/(hi-lo),0.,1.)
    return q*q*(3.-2.*q)
def rgb(r,g,b):return np.float32((b,g,r)).reshape(1,1,3)
def mono(z):return cv2.cvtColor(z,cv2.COLOR_BGR2GRAY)
def resize(src,w,h):return cv2.resize(src,(w,h),interpolation=cv2.INTER_LINEAR)
def small(src,w,h):return cv2.resize(src,(w,h),interpolation=cv2.INTER_AREA)
def gauss(src,r):return cv2.GaussianBlur(src,(0,0),max(.393,r))
from functools import lru_cache
@lru_cache(maxsize=2)
def lens(h,w):
    # Slight falloff matching the optical centre of a full-frame lens. Roll off the corners gradually.
    x=np.linspace(-1.,1.,w,dtype='f')[None,:];y=np.linspace(-1.,1.,h,dtype='f')[:,None]
    r2=x*x+(.627*y)**2
    return np.clip(1.008-.0438*r2-.0585*r2*r2,.793,1.)[:,:,None]
def highlight_soft(a,mid=.894,top=.989):
    return np.where(a<mid,a,mid+(top-mid)*(1.-np.exp(-np.maximum(0.,a-mid)/(top-mid))))
@lru_cache(maxsize=6)
def linepsf(k,angle,decay):
    # Very low-energy diffraction tails from point sources across the aperture, at pixel rather than screen scale.
    y,x=np.mgrid[-k:k+1,-k:k+1]
    u=x*math.cos(angle)+y*math.sin(angle);v=y*math.cos(angle)-x*math.sin(angle)
    m=np.exp(-abs(u)/decay-v*v/.665)
    return np.float32(m/(m.sum()+.00001))
def photo(src,frame,grain=False,fade=False,version=4):
    h,w=src.shape[:2];scale=w/1920.
    a=src.astype('f')
    a*=np.float32(1./(65535. if src.dtype==np.uint16 else 255.))
    y=mono(a)
    sh2=(109<=frame<=252);sh1=frame<=108;sh3=253<=frame<=360;sh5=(865<=frame<973)
    warm=frame in range(865,973)
    # White balance: preserve candle colour, keep the grey-white ceiling and the net curtains neutral.
    L=y[:,:,None]
    warm_mask=smooth(.11,.462,L)*(1.-smooth(.651,.966,L))
    a*=rgb(.982,1.014,1.058)+warm_mask*rgb(-.023,.012,.045)
    a+=rgb(-.004,.003,.012)*(1.-smooth(.189,.678,L))
    del warm_mask
    y0=mono(a)
    saturation=.935+.12*smooth(.146,.456,L)-.204*smooth(.658,.952,L)
    if sh1:saturation-=.078
    if sh2 or sh3:saturation-=.038
    if warm:saturation+=.026
    a-=y0[:,:,None];a*=saturation;a+=y0[:,:,None]
    del saturation,L
    # Controlled fill behind the double doors, fixed temporal ramps. No adaptation to passing points of light.
    gain=1.064
    if sh2:gain=1.034
    elif sh3:gain=1.042
    elif sh5:gain=1.017
    elif sh1:gain=.989
    if 415<frame<582:gain+=.213*float(smooth(415.,470.,frame)*(1.-smooth(505.,582.,frame)))
    y1=y0+np.float32(gain-1.)*y0*(1.-y0)*1.52
    # Contrast in the lower middle without silvering the blacks.
    tone=1.118*(y1-.438)+.452+.012*smooth(.253,.666,y1)
    tone=np.maximum(.0,tone)+.0158*(1.-smooth(.021,.196,y1))
    if version==5:
        tone+=.0111+.0351*smooth(.06,.392,y0)*(1.-smooth(.48,.862,y0))
    shoulder=highlight_soft(tone,.832,.982)
    a+=(shoulder-y0)[:,:,None]
    del y1,tone,shoulder
    # Three radii of acutance, bounded to prevent specular zippering on the wires and hanging crystals.
    sca=max(.41,scale)
    w1=max(8,w//3);h1=max(8,h//3)
    mid=small(y0,w1,h1)
    detail=y0-gauss(y0,.78*sca)
    cloud=mid-gauss(mid,3.4*sca)
    low=gauss(mid,3.85*sca)-gauss(mid,11.84*sca)
    clarity=np.clip(detail,-.087,.083)*.311
    clarity+=resize(np.clip(.111*cloud+.064*low,-.027,.026),w,h)
    a+=clarity[:,:,None]
    del y0,detail,mid,cloud,low,clarity
    # Optical diffusion in bright, near-neutral parts. A warm red return to the left of a specular point.
    tiny=np.clip((y-.716)/.267,0,1)
    hot=small(tiny*tiny,w1,h1)
    halo=.093*gauss(hot,1.41*sca)+.224*gauss(hot,5.065*sca)+.205*gauss(hot,13.71*sca)
    far=small(hot,w1//2,h1//2);far=gauss(far,14.1*sca)
    halo+=resize(far,w1,h1)*.178
    a+=np.maximum(.0,1.-a)*resize(halo,w,h)[:,:,None]*rgb(1.,.823,.627)
    del halo,tiny,hot,far
    if not (sh5 or sh1) and w>=800:
        spots=small(smooth(.888,.989,y),w//2,h//2)
        dots=np.maximum(0.,spots-gauss(spots,1.54*sca))
        spikes=np.zeros_like(spots)
        k=max(3,round(7.4*scale))
        for j in (0,1,2):
            kernel=linepsf(k,math.pi*(.094+j/3),k*.511)
            spikes+=cv2.filter2D(dots,-1,kernel)
        a+=resize(spikes,w,h)[:,:,None]*np.maximum(.0,1.-a)*rgb(.162,.147,.122)
        del dots,spikes,spots
    if w>2200:
        for r in range(0,h,160):a[r:r+160]=highlight_soft(a[r:r+160],.931,.998)
    else:a=highlight_soft(a,.931,.998)
    np.maximum(a,0.,out=a);a*=lens(h,w)
    a*=rgb(.986,.984,.977);a+=rgb(.0151,.0123,.017)
    if grain:
        nr=np.random.default_rng(91974+frame)
        amp=(.00257+.00109*smooth(.09,.563,y))*(1.-.415*smooth(.735,.977,y))
        a+=nr.standard_normal((h,w),dtype='f')[:,:,None]*amp[:,:,None]
    if fade:
        a*=smooth(1.,16.,frame)*(1.-smooth(1407.,1440.,frame))
    a*=255.;a+=.5;np.clip(a,0.,255.,out=a)
    return np.uint8(a)
