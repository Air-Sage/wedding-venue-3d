from pathlib import Path
import json, math
import numpy as np
root=Path(__file__).resolve().parents[1]
records=json.loads((root/'atelier'/'proof'/'camera.json').read_text())
FPS=24
def check():
    assert len(records)==1440 and all(r[0]==i+1 for i,r in enumerate(records))
    for shot in dict.fromkeys(r[1] for r in records):
        seq=[r for r in records if r[1]==shot]
        ps=np.array([r[2] for r in seq])
        qs=np.array([r[3] for r in seq])
        lenses=np.array([r[4] for r in seq])
        ds=np.array([r[5] for r in seq])
        dist=np.linalg.norm(np.diff(ps,axis=0),axis=1)
        rot=np.degrees(2*np.arccos(np.clip(np.abs(np.einsum('ij,ij->i',qs[:-1],qs[1:])),0,1)))
        dd=np.linalg.norm(np.diff(ps,n=2,axis=0),axis=1)*FPS**2
        print(f"{shot[:5]}   {seq[0][0]:4d} - {seq[-1][0]:4d}    {dist.sum():5.2f} m    top {dist.max()*FPS:.2f}m/s {max(dd):.2f}m/s²   pan {rot.max()*FPS:.1f}°/s @ {seq[rot.argmax()][0]}    {lenses.min():.1f}-{lenses.max():.1f}mm    focus {min(ds):.2f}...{max(ds):.2f}")
        if shot.startswith('04'):
            closer=ps[(ps[:,0]>6.11)&(ps[:,0]<7.5)]
            print('Door envelope',np.round(closer.min(axis=0),3),np.round(closer.max(axis=0),3))
            m=ps[(np.abs(ps[:,1]+23.25)<.61)&(ps[:,0]<1.7)]
            print('Arch envelope',np.round(m.min(axis=0),3),np.round(m.max(axis=0),3))
        if shot.startswith('06'):
            dm=np.linalg.norm(ps-[-3.3,-10,1.62],axis=1)
            print('Centre to lens',dm.min(),'at',seq[dm.argmin()][0])
    return True
if __name__=='__main__':check()
