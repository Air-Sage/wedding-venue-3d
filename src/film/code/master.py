"""Warm room, piano soundboard, dynamic control and a stereo 48 kHz master."""
import sys
from pathlib import Path
import numpy as np,math
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'deps'))
from scipy.io import wavfile as wav
from scipy import signal as dsp,ndimage
import gc
rng=np.random.default_rng(4711);N=48000
directory=root/'audio'
def read(name):
    return wav.read(directory/(name+'.wav'))[1].astype('f')
def rms(a):return float(np.sqrt(np.mean(a*a)))
def DB(a):return 20*math.log10(float(a)+1e-9)
def filter_sound(a,frequency,kind,order=2):
    return dsp.sosfilt(dsp.butter(order,frequency,fs=N,btype=kind,output='sos'),a,axis=0).astype('f')
def roomtail(a,decay,early,wet,delay):
    out=np.zeros_like(a)
    # Two decorrelated reflection paths; the very late tail is progressively band-limited.
    for c in (0,1):
        other=1-c
        for t,k in [(.012,.21),(.021,.16),(.033,.12),(.045,.14),(.067,.09),(.102,.076),(.138,.059)]:
            p=int(N*t*rng.uniform(.89,1.11))
            out[p:,c]+=k*early*(a[:-p,c]*.48+a[:-p,other]*.52)
        L=int(N*decay*1.22)
        w=rng.normal(0,1,L).astype('f')
        t=np.arange(L,dtype='f')/N
        ir=filter_sound(w,[170,7240],'bandpass')*np.exp(-t*9.8/decay)+filter_sound(w,[213,2844],'bandpass')*np.exp(-t*6.3/decay)*1.27
        ir*=np.minimum(1,t/.041)
        ir/=np.sqrt(np.sum(ir*ir))
        ir=np.r_[np.zeros(int(N*delay),dtype='f'),ir]
        x=.68*a[:,c]+.32*a[:,other]
        out[:,c]+=dsp.oaconvolve(x,ir,mode='full')[:len(a)]*wet
    return out
def pk(a):
    return np.max(np.abs(a),axis=1)
def dynamic_bus(a,target=-17.7):
    # Stereo-linked compression with a slow release, fine peak limiting only on the hardest hammer transients.
    pad=np.pad(np.mean(a*a,axis=1),(0,255))
    blocks=np.sqrt(np.maximum(1e-9,np.mean(pad[:len(pad)//256*256].reshape(-1,256),axis=1)))
    rms_env=ndimage.maximum_filter1d(blocks,24)
    rms_env=ndimage.gaussian_filter1d(rms_env,12)
    delta=20*np.log10(rms_env+1e-8)+24
    knee=np.logaddexp(0,delta*.6)/.6
    gain=10**(-knee*.29/20)
    a*=np.interp(np.arange(len(a))/256,np.arange(len(gain)),gain)[:,None].astype('f')
    a*=10**((target-DB(rms(a)))/20)
    peak=ndimage.maximum_filter1d(pk(a),780)
    g=np.minimum(1,.782/np.maximum(peak,.0001))
    gl=ndimage.gaussian_filter1d(g[::32],8)
    a*=np.minimum(g,np.interp(np.arange(len(a))/32,np.arange(len(gl)),gl)).astype('f')[:,None]
    return a
piano=read('piano');strings=read('strings')
piano=filter_sound(piano,38,'highpass')
# small piano hall and the slightly deeper string tail
x=piano+roomtail(piano,2.31,.78,.321,.026)
del piano;gc.collect()
strings=filter_sound(strings,42,'highpass')
x+=strings*1.267+roomtail(strings,2.92,.655,.437,.035)*1.267
del strings;gc.collect()
glass=read('glass')
x+=glass*1.39+roomtail(glass,3.11,.63,.58,.042)
x+=read('air')*.828
x=filter_sound(x,30,'highpass')
x+=filter_sound(x,1476,'highpass')*.315
x-=filter_sound(x,[171,373],'bandpass')*.108
# Balance the acoustic stereo channels, retaining the soundboard's natural width.
target=rms(x)
for i in (0,1):x[:,i]*=(target/rms(x[:,i]))**.72
x=dynamic_bus(x,target=-17.9)
x[:round(.14*N)]*=np.sin(np.linspace(0.,math.pi/2,round(.14*N)))[:,None]
x[-round(1.721*N):]*=np.cos(np.linspace(0.,math.pi/2,round(1.721*N)))[:,None]**1.53
x[-48:]=0
print('MIX',DB(rms(x)),DB(abs(x).max()),[round(DB(rms(v)),2) for v in np.split(x,20)],'correlation',np.corrcoef(x.T)[0,1])
wav.write(directory/'mix.wav',N,x)
