"""Small indoor ensemble, long bows, piano resonator and room tail. All timing here is in seconds."""
from score import *
import gc
from scipy.fft import next_fast_len
room=blank()
def curve(ts,vs,t):
    vs=np.array(vs,dtype='f')
    idx=(np.searchsorted(ts,t)-1).clip(0,len(ts)-2)
    ts=np.array(ts,dtype='f')
    return vs[idx]+(vs[idx+1]-vs[idx])*smooth((t-ts[idx])/(ts[idx+1]-ts[idx]))
def raised_swell(at,dur,note,vol,pan,voice=1,parts=3,entry=.49,exit=.66):
    # A small physical string section. Independent bow envelopes, body resonances, phase drift, delayed vibrato.
    sr=24000
    x=seconds(dur+entry+exit,sr)
    n=len(x)
    freq=hz(note)
    section=np.zeros((n,2),dtype='f')
    for i in range(parts):
        ph=rng.uniform(.17,5.1)
        basecents=(i-(parts-1)*.5)*4.15+rng.uniform(-1.75,1.75)
        vibRate=rng.uniform(4.8,5.82)
        wander=1.84*np.sin(x*rng.uniform(2.91,5.29)+ph)+1.02*np.cos(x*7.75+i)
        onset=rng.uniform(.17,.37)
        vibrato=(3.8+3.45*np.sin(1.31*x+.6*ph)**2)*smooth((x-onset)/.36)*np.sin(2*np.pi*vibRate*x+.53*np.sin(2.177*x+ph)+ph)
        cents=basecents+wander+vibrato-9.4*np.exp(-x*7.6)
        angle=(rng.uniform(.001,5.91)+(2*np.pi*freq/sr)*np.cumsum(1+cents*(math.log(2)/1200),dtype=np.float64)).astype('f')
        s=np.zeros_like(x); color=rng.uniform(.935,1.06)
        # Violin/cello longitudinal resonances; the highest partials do not lead the mix.
        def body(f):
            f=f/color
            if voice==0:
                return .51+1.04*math.exp(-((f-172)/75)**2)+.75*math.exp(-((f-512)/130)**2)+.31*math.exp(-((f-1160)/370)**2)
            if voice==2:
                return .91+.54*math.exp(-((f-439)/106)**2)+.53*math.exp(-((f-806)/235)**2)+.49*math.exp(-((f-2250)/260)**2)
            return .595+.803*math.exp(-((f-291)/89)**2)+.769*math.exp(-((f-511)/173)**2)+.307*math.exp(-((f-1417)/360)**2)
        for h in range(1,min(29,int(6800/freq))):
            power=body(freq*h)*h**(-1.298 if voice!=0 else -1.22)*rng.uniform(.69,1.24)*math.exp(-freq*h/3250)
            s+=power*np.sin(angle*h+rng.uniform(0,6.28))*(.91+.086*np.sin(x*rng.uniform(3.7,8.5)+h*ph))
        env=smooth((x-rng.uniform(.005,.082))/entry)*smooth((x[-1]-x-rng.uniform(.004,.111))/exit)
        env*=(.56+.44*np.sin(np.pi*x/(x[-1]+.041))**1.3)*(.93+.07*np.sin(8.75*x+ph))
        s=fil(s,2900 if voice==2 else 2250,'lowpass',sr)
        s=s/np.sqrt(np.mean(s**2)+1e-10)
        air=fil(rng.normal(0,1,n).astype('f'),[1170,4820],'bandpass',sr)
        s+=air*(.019+.026*np.exp(-x*4))
        s*=env
        stereo=float(np.clip(pan+.54*(i-(parts-1)/2)/parts+rng.uniform(-.095,.095),-.9,.9))
        section[:,0]+=s*math.sqrt(1-stereo)
        section[:,1]+=s*math.sqrt(1+stereo)
    section=sp.resample_poly(section,2,1,axis=0).astype('f')
    put(strings,at-entry*.51,section,vol/math.sqrt(parts))
def ensemble():
    dynamics=([0,3,4.5,8,12,14.8,18,21,24,27,30,33,35,36,39,40.5,43.5,46,49.5,51,54,55.5,57,60],
              [.06,.17,.32,.45,.33,.43,.62,.76,.94,1.02,1.03,.96,.83,.23,.27,.47,.66,.88,.8,1,.97,.89,.63,.041])
    # Combining identical pitches across bar lines avoids a synthetic pump.
    for k in range(4):
        grouping=[]
        for ix,(st,ch,voicing) in enumerate(changes):
            dt=(changes[ix+1][0] if ix+1<len(changes) else 59.83)-st
            key=voicing[k]
            if grouping and grouping[-1][2]==key and grouping[-1][1]<5.75:grouping[-1][1]+=dt
            else:grouping.append([st,dt,key])
        for st,dt,note in grouping:
            if st==0 and k==0:continue
            energy=np.interp(st+.34,*dynamics)
            raised_swell(st,dt-.44,note,energy*[.0107,.00645,.00587,.00617][k],[.198,.073,-.255,-.13][k],0 if k==0 else 1,parts=3,entry=.61 if st<15 else .445,exit=.827)
    # Upper voice broadens as the axis clears. The repeated downward turn comes back at the end.
    high=[(4.39,2.67,68,.00155),(7.44,2.61,65,.00164),(10.34,2.47,66,.0019),(12.09,2.53,63,.0016),
          (15,2.42,68,.0023),(17.95,2.21,70,.0028),(20.99,2.54,73,.00335),(23.85,2.745,77,.0052),
          (26.75,2.31,75,.00445),(28.85,1.06,73,.00365),(30.03,2.56,70,.0044),(32.92,1.56,73,.0033),
          (34.42,1.19,72,.0026),(40.43,1.5,70,.0039),(41.97,1.22,68,.0037),(43.46,1.434,73,.0041),
          (44.88,2.78,70,.0054),(47.93,1.46,68,.0051),(49.43,1.11,72,.0046),(51,2.47,77,.006),
          (53.92,1.52,75,.0045),(55.48,1.27,72,.0043),(56.95,2.48,73,.00385)]
    for t,dt,note,energy in high:raised_swell(t,dt,note,energy,-.368,2,parts=3,entry=.47,exit=.65)
    # The piano's lower strings sympathetically resonate with the bowed bass.
    for j,(t,notes_,voicing) in enumerate(changes):
        end=changes[j+1][0] if j+1<len(changes) else 60.
        if t<13.5 or 36<=t<40.5:continue
        midi=notes_[0]
        if midi>39:midi-=12
        tt=seconds(end-t+.30)
        wave=np.sin(tt*2*math.pi*hz(midi))+.125*np.sin(tt*4*math.pi*hz(midi))
        env=smooth(tt/.298)*smooth((tt[-1]-tt)/.459)*np.exp(-tt*.28)
        put(strings,t-.1,wave*env,.0117*np.interp(t,*dynamics))
    note_print('ensemble',strings)
    wav.write(A/'strings.wav',N,strings)
def silk_fx():
    # Diffuse, softly band-limited air movement tied to only the largest moves.
    for t,pre,post,level,pan in [(4.53,.88,1.18,.00097,-.12),(14.97,1.58,1.03,.00122,.14),
                                  (20.16,1.30,1.04,.00101,-.37),(24.72,1.46,1.38,.00155,.17),
                                  (29.8,1.89,1.756,.00173,.21),(36.04,.85,.76,.00083,-.14),
                                  (40.52,1.10,1.23,.00107,-.18),(45.08,1.51,1.237,.00121,.11),
                                  (51.0,1.7,1.25,.00152,.084),(57.1,2.2,1.46,.00182,.041)]:
        tt=seconds(pre+post);m=smooth(tt/pre)**1.97*smooth((pre+post-tt)/post)**2
        noise=rng.normal(0,1,(len(tt),2)).astype('f')
        low=fil(noise,[140,642],'bandpass')
        high=fil(noise,[1270,4970],'bandpass')
        snd=low/np.std(low)+high*.36/np.std(high)
        snd*=m[:,None]
        put(room,t-pre,snd,level,pan)
    for t,midi,vol in [(14.97,37,.011),(24.52,30,.0171),(30.17,39,.0123),(44.96,39,.011),(50.95,41,.0145),(57.10,37,.010)]:
        f=hz(midi);x=seconds(1.96)
        phase=math.pi*2*f*(x-.033*np.exp(-x*18.))
        swell=(np.sin(phase)+.141*np.sin(phase*2))*smooth(x/.043)*np.exp(-x*3.1)
        put(room,t,swell,vol,0)
    # Small reverse piano resonances lead into each main reveal.
    for t,k,g in [(4.53,80,.27),(15.,73,.32),(24.13,77,.51),(30.1,82,.42),(40.55,77,.35),(51.09,80,.51),(57.12,73,.48)]:
        sample=note_audio(k,.45)[int(.075*N):int(1.7*N)][::-1].copy()
        x=seconds(1.7)[:len(sample)]
        sample*=smooth(x/x[-1])[:,None]**3*smooth((x[-1]-x)/.085)[:,None]
        put(room,t-len(x)/N,sample,g)
    note_print('air',room);wav.write(A/'air.wav',N,room)

if __name__=='__main__':
    if 'room' not in sys.argv:ensemble()
    silk_fx()
