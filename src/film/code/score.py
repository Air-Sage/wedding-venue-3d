"""An original through-composed 80 BPM miniature for piano, chamber strings and bowed glass.
The score runs 20 bars, 3s/bar. Uses only synthesised parts and the local acoustic piano library.
No audio clips from the venue or licensed songs.
"""
from keys import *
import random,time
from scipy import signal as sp
import scipy.io.wavfile as wav
import scipy.ndimage as ndi
rng=np.random.default_rng(517)
A=film/'audio'
N=48000;T=60;LEN=N*T
def blank():return np.zeros((LEN,2),dtype=np.float32)
piano,strings,glints=blank(),blank(),blank()
# Human placement is generated once before the score is mixed.
def smooth(x):
    y=np.clip(x,0,1)
    return (y*y*(3-2*y)).astype('f')
def seconds(length,sr=N):return np.arange(int(sr*length),dtype='f')*(1/sr)
def hz(midi):return 441.28*2**((midi-69)/12)
def put(dest,at,sound,gain=1,pan=0):
    start=round(at*N);i=max(start,0);j=min(LEN,start+len(sound))
    if j<=i:return
    src=sound[i-start:j-start]
    if src.ndim<2:src=src[:,None]
    dest[i:j,:]+=src*np.array([math.sqrt(max(0,1-pan)),math.sqrt(max(0,1+pan))],dtype='f')[None,:]*gain
def fil(x,f,kind='lowpass',sr=N,order=2):
    return sp.sosfilt(sp.butter(order,f,btype=kind,fs=sr,output='sos'),x,axis=0).astype('f')

bank=wavebank()
if not (A/'index.json').is_file():(A/'index.json').write_text(json.dumps(notes()))
ranges=json.loads((A/'index.json').read_text())
roots=[24,30,36,42,45,48,51,54,57,60,63,66,69,72,75,78,81,84,87,90]
cache={}
def note_audio(note,velocity):
    # Sample-layer selection, with deliberately soft action noise in the solo passages.
    layer=226 if velocity<.51 else 200 if velocity<.75 else 118
    if layer==118:
        table=[21,24,27,30,33,36,39,42,46,48,51,54,57,60,63,66,69,72,75,78,81,84,87,90]
    else:table=roots
    ix=int(np.argmin(np.abs(np.array(table)-note)))
    src=table[ix]
    key=(note,src,layer)
    if key in cache:return cache[key]
    i,j,pt,raw,attack,tail,skip=ranges[layer+ix]
    clip=bank[i:j].astype('f')/32768
    # Bring the two near mics into phase at each hammer attack. Keep the room width on the decay.
    test=clip[:13600]
    cross=sp.correlate(test[:,0],test[:,1],mode='full',method='fft')
    zero=len(test)-1
    lag=np.argmax(cross[zero-110:zero+111])-110
    if lag>0:
        clip[lag:,1]=clip[:-lag,1].copy()
        clip[:lag,1]=0
    if lag<0:
        clip[-lag:,0]=clip[:lag,0].copy()
        clip[:-lag,0]=0
    clip=.74*clip+.26*clip.mean(axis=1,keepdims=True)
    # Retune in equal temperament between source keys.
    M=int(len(clip)*N/rate*2**((src-note)/12))
    pos=(np.arange(M)*(len(clip)-1)/M)
    idx=pos.astype(np.int32)
    frac=(pos-idx).astype('f')[:,None]
    v=clip[idx]*(1-frac)+clip[idx+1]*frac
    v=fil(v,25,'highpass')
    # soft pedal, with less treble in the left hand
    v=fil(v,(2980 if note<=48 else 5260)+(layer==118)*1560)
    v*=.078/(np.sqrt(np.mean(v[:6200]**2))+.002)
    # Natural decay and a de-click on the tails.
    v[:95]*=np.linspace(.003,1,95,dtype='f')[:,None]
    cache[key]=v
    return v

events=[]
def play(at,note,vel,dur=1.72,part='piano'):
    t=max(.002,at+float(rng.normal(0,.009)))
    vel=vel*float(rng.uniform(.935,1.05))
    v=note_audio(note,vel)
    tail=.182+float(rng.random())*.238
    out=v[:int(N*(dur+tail))].copy()
    x=np.arange(len(out),dtype='f')/N
    eg=smooth((len(out)/N-x)/tail)
    # Tame the bass and promote the singing voice.
    out*=eg[:,None]
    pan=float(np.clip((note-59)*.009,-.29,.29))+.022
    put(piano,t,out,vel**1.32,pan)
    events.append([round(t,4),note,round(vel,4),round(dur,4),part])

def bell(at,note,amp,pan=.07,length=3.4):
    t=seconds(length)
    f=hz(note);s=np.zeros_like(t)
    for i,(mul,w,d) in enumerate([(1,.84,1.05),(1.00125,.26,.82),(2.001,.26,.8),(2.76,.067,.244),(4.12,.023,.13),(5.43,.009,.065)]):
        s+=w*np.sin(t*(2*math.pi*f*mul)+i*.23)*np.exp(-t/d)
    s*=smooth(t/.007)*smooth((length-t)/.74)
    put(glints,at,s,amp,pan)
    events.append([at,note,amp,length,'glass'])

# Hand-voiced harmony. The upper line moves only by step where possible to let the camera supply the motion.
# The bass for each measure, open chord, and voicing of the chamber ensemble.
changes=[
 (0,[37,44,53,63,65,68],[49,56,63,65]),               # Db add9
 (3,[36,44,51,60,63,68],[48,56,60,63]),              # Ab/C
 (4.5,[30,42,49,58,65,68],[42,49,58,65]),            # Gbmaj9
 (7.5,[41,48,56,61,65,68],[41,49,56,61]),            # Db/F
 (9,[34,41,49,56,61,65],[46,53,56,61]),
 (10.5,[39,46,54,61,65,70],[39,46,54,61]),           # Ebm9
 (12,[32,44,51,58,61,65],[44,51,58,61]),
 (13.5,[32,44,51,58,60,63],[44,51,58,60]),
 (15,[37,44,53,56,63,65],[37,49,56,65]),             # door opens
 (18,[36,44,51,56,60,63],[36,51,56,63]),
 (21,[34,41,49,53,60,61],[34,49,56,61]),
 (24,[30,42,49,53,58,65],[42,49,58,65]),             # floral arch
 (27,[41,48,53,56,61,68],[41,49,56,68]),
 (30,[39,46,54,58,61,65],[39,46,54,65]),             # first step
 (33,[32,44,51,58,61,65],[32,44,58,61]),
 (34.5,[32,44,51,56,60,63],[32,44,56,60]),
 (36,[34,41,53,56,61,65],[46,53,56,61]),             # candle
 (39,[44,51,56,61,65,68],[44,51,56,65]),
 (40.5,[30,42,49,58,65,68],[42,49,58,65]),
 (42,[41,48,51,56,60,63],[41,48,56,63]),
 (43.5,[34,41,49,53,60,65],[34,49,60,65]),
 (45,[39,46,54,58,61,65],[39,46,58,66]),             # look back
 (48,[32,44,51,58,61,65],[32,51,58,65]),
 (49.5,[32,44,51,56,60,63],[32,51,56,63]),
 (51,[41,48,53,56,61,68],[41,49,56,61]),             # last dolly
 (54,[30,42,49,53,58,65],[42,49,58,65]),
 (55.5,[32,44,51,56,60,63],[44,51,56,63]),
 (57,[37,44,49,56,63,65],[37,49,56,65])
]
phrase=[
 (0.11,77,.62,1.95),(1.35,75,.40,1.0),(2.24,68,.435,1.43),(3.03,72,.46,1.40),
 (4.55,73,.56,2.24),(5.96,70,.34,.99),(6.67,68,.36,1.52),(7.57,65,.44,1.26),
 (8.63,68,.42,1.23),(9.45,73,.44,1.36),(10.58,75,.54,1.33),(11.66,77,.425,1.18),
 (12.14,73,.409,1.39),(13.50,72,.335,1.33),(14.62,68,.273,.60),
 (15.09,77,.61,1.58),(16.18,75,.495,.865),(16.94,73,.48,.99),(17.65,68,.41,.62),
 (18.06,72,.52,1.105),(19.13,70,.419,.806),(19.9,68,.436,.86),(20.62,63,.363,.75),
 (21.04,65,.516,1.39),(21.79,68,.41,1.03),(22.50,73,.477,1.43),(23.26,75,.44,.815),
 (23.69,77,.42,.43),(24.11,80,.653,2.21),(25.65,77,.415,1.1),(26.28,75,.492,1.11),
 (27.07,73,.535,1.20),(27.76,77,.535,1.06),(28.57,80,.554,1.23),(29.33,84,.472,.88),
 (30.06,82,.702,1.70),(31.27,80,.47,1.05),(31.88,78,.536,.92),(32.64,77,.455,.79),
 (33.04,75,.55,1.64),(34.46,72,.435,1.26),(35.32,68,.327,.88),
 (36.06,73,.44,2.40),(37.64,65,.352,1.6),(38.69,68,.362,1.02),(39.43,73,.42,1.06),
 (40.53,77,.525,1.10),(41.26,78,.46,1.21),(42.11,75,.49,1.05),(42.82,72,.44,1.41),
 (43.6,73,.48,1.42),(44.34,77,.404,.8),(45.05,78,.629,1.515),(46.21,77,.412,1.09),
 (47.01,75,.51,1.18),(47.64,70,.40,1.1),(48.11,73,.519,1.32),(49.52,72,.503,1.28),
 (50.25,75,.406,.66),(51.10,80,.657,1.981),(52.25,77,.46,1.207),(52.94,75,.45,1.13),
 (53.31,73,.468,.99),(54.07,70,.492,1.35),(54.82,73,.527,.96),(55.63,75,.52,1.19),
 (56.20,72,.368,.65),(57.13,73,.588,2.52),(58.02,80,.27,1.86),(58.48,85,.21,1.50)
]
def score_keys():
    for t,k,v,d in phrase:play(t,k,v,d,'melody')
    for ix,(start,ch,vl) in enumerate(changes):
        span=(changes[ix+1][0] if ix+1<len(changes) else 60)-start
        dyn=np.interp(start,[0,4.5,10.5,13.5,15,22,25,30,33,36,39,45,49,51,54,57],[.635,.74,.714,.571,.879,.88,1,1.06,.89,.62,.67,.877,.802,1,.98,.73])
        # Three variants of rolled voicings keep the piano breathed, with rest around the door and the place setting.
        if start==57:seq=[(.003,0,.72),(.037,1,.46),(.087,2,.60),(.137,3,.47),(.198,5,.48),(.57,4,.379),(1.23,3,.201)]
        elif start<15 or start in (36,39):
            seq=[(.038,0,.56),(.125,2,.386),(.382,3,.336),(1.51,1,.395),(1.84,2,.244),(2.22,4,.28)]
            if start in (3,7.5,9,13.5):seq=[(.032,0,.464),(.128,2,.313),(.387,3,.26)]
        elif ix%3==0:seq=[(.017,0,.61),(.39,1,.415),(.75,2,.421),(1.13,3,.338),(1.55,4,.365),(1.96,3,.271),(2.29,2,.365),(2.69,1,.242)]
        elif ix%3==1:seq=[(.025,0,.572),(.10,1,.45),(.56,2,.35),(.812,3,.335),(1.48,1,.465),(1.89,2,.35),(2.25,3,.373),(2.593,4,.29)]
        else:seq=[(.017,0,.66),(.363,1,.387),(.78,2,.379),(1.10,4,.327),(1.505,3,.388),(1.893,2,.313),(2.24,1,.33),(2.67,2,.251)]
        for off,i,vel in seq:
            if off>span-.067:continue
            length=min(2.86,span-off+.218)
            if i<2 and start<56:length*=.93
            play(start+off,ch[i],float(vel*dyn),length,'bass' if i==0 else 'harmony')
    # A small counterphrase in the highest octave, heard twice.
    for t,k,v in [(4.63,85,.0065),(6.85,80,.0027),(15.155,89,.0045),(24.735,85,.0057),(26.39,80,.0042),(30.22,89,.0041),(36.26,85,.0055),(40.64,82,.0038),(51.25,89,.0075),(53.56,85,.0039),(57.18,85,.0069)]:
        bell(t,k,v,float(rng.uniform(-.5,.5)))
    (A/'partitura.json').write_text(json.dumps(sorted(events),indent=1,ensure_ascii=False))
    print('KEYS',len(events),flush=True)
def note_print(name,mix):
    print(name,'peak',round(20*math.log10(float(abs(mix).max())+1e-9),2),'rms',round(20*math.log10(float(np.mean(mix**2))**.5+1e-9),2),flush=True)
if __name__=='__main__':
    score_keys();cache.clear()
    note_print('keys',piano)
    wav.write(A/'piano.wav',N,piano);wav.write(A/'glass.wav',N,glints)
