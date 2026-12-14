"""Select the natural keys for the score; all notes use the local acoustic-piano sampler on this Mac."""
from pathlib import Path
import numpy as np, sys, math, json
film=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(film/'deps'))
localbank=Path('/Library/Application Support/Logic/EXS Factory Samples/01 Acoustic Pianos/Steinway Piano_consolidated.caf')
rate=44100
def wavebank():
    return np.memmap(localbank,mode='r',dtype='>i2',offset=4096).reshape(-1,2)
def notes():
    a=wavebank()
    idx=np.flatnonzero(np.all(a==0,axis=1))
    groups=np.split(idx,np.flatnonzero(np.diff(idx)>1)+1)
    borders=[(int(x[0]),int(x[-1])+1) for x in groups if len(x)>32]
    ndx=[]
    for left,right in zip([0]+[x[1] for x in borders],[x[0] for x in borders]+[len(a)]):
        if right-left<rate//3:continue
        p=a[left:min(left+rate,right)].astype('f')
        n=min(int(rate*.62),len(p))
        s=p[:n].mean(axis=1)
        spec=np.abs(np.fft.rfft(s*np.hanning(n),n=2**16))
        f=np.arange(len(spec))*rate/65536
        loc=np.argmax(spec)
        raw=int(round(69+12*np.log2(max(.1,f[loc])/440)))
        keys=np.arange(20,110)
        ff=440*2**((keys-69)/12)
        score=np.zeros(len(keys))
        for k in range(1,13):
            pos=np.round((ff*k*65536/rate)).astype(int)
            amp=np.max(spec[(pos[:,None]+np.arange(-2,3)[None,:]).clip(0,len(spec)-1)],axis=1)
            score+=np.sqrt(amp/spec[loc])*(k**-.50)
        pitch=int(keys[np.argmax(score)])
        rms=np.sqrt(np.mean(np.square(p[:rate//5])))
        rms_tail=np.sqrt(np.mean(np.square(p[-rate//6:])))
        attack=int(np.argmax(np.abs(p).max(axis=1)>np.max(abs(p))*.09))
        ndx.append((left,right,pitch,raw,int(rms),int(rms_tail),attack))
    return ndx
