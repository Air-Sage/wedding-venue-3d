"""Recover only re-creatable, low-level encoder working buffers after locking a validated take.
Preserve selected frames, every delivered item, the pack with camera, every full-rate
master shot, its complete hash manifest and measured timing, and the original score.
"""
from checked_roll import LAB,digest,checked_frames
import json,sys,fcntl,argparse
from reels import inspect,files,region
from stills import choices
from audit import verify_pts
HOLD={1,15,26,37,41,64,70,71,85,97,108,109,125,146,157,181,194,217,231,249,252,253,258,270,300,321,337,345,350,360,361,373,413,426,450,457,465,485,504,505,522,577,601,605,631,643,654,695,697,751,755,805,854,864,865,890,919,948,972,973,1001,1003,1045,1080,1081,1165,1224,1225,1309,1387,1404,1440}|set(choices)
def pack(k,write):
    a,b=region(k)
    movie,meta,checks=files(k)
    mark=LAB/'proof'/('checked_%02d.json'%k)
    manifest=inspect(k)
    assert manifest['crf']==14.5 and not movie.is_symlink()
    verify_pts(movie,a,b-a+1)
    disposable=[]
    for i in range(a,b+1):
        p=LAB/'frames'/f'{i:04d}.jpg'
        if not p.exists():
            assert i in checked_frames() and i not in HOLD
            continue
        assert not p.is_symlink() and digest(p)==manifest['files'][str(i)]
        if i not in HOLD:disposable.append(p)
    if not disposable:return
    total=sum(p.stat().st_size for p in disposable)
    print('REEL CONFIRMED',k,len(disposable),'recoverable JPEG caches',total,'bytes',flush=True)
    if write:
        record={'k':k,'manifest':digest(meta),'reused':manifest['rendered'],'retained':sorted(i for i in HOLD if a<=i<=b)}
        t=mark.with_suffix('.work')
        t.write_text(json.dumps(record));t.replace(mark);checked_frames.cache_clear()
        verified=checked_frames()
        assert set(range(a,b+1))<=verified
        for p in disposable:
            assert p.parent==LAB/'frames' and int(p.stem) in verified and int(p.stem) not in HOLD
            p.unlink()
        print('PROCESSED SHOT IS MASTER',movie,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('shots',nargs='+',type=int);p.add_argument('--apply',action='store_true')
    args=p.parse_args()
    with (LAB/'logs'/'serial.lock').open('a') as fi:
        fcntl.flock(fi,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for k in args.shots:pack(k,args.apply)
