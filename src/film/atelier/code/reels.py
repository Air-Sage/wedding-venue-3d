"""Store a fully checked set of rendered shots when the RAW drive is constrained.
One native frame per sample, one grade pass, one H.264 pass. Audio is recut separately
from the uncompressed stereo score at the final join. No concatenated compressed music.
"""
from pathlib import Path
import sys,json,hashlib,time,shutil,argparse,subprocess
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'code'))
from finalize import basiccheck, ffmpeg, ffprobe, encode, MASTER, SCORE
from audit import audit
from flow import cuts
store=base/'atelier'/'proof'
check=base/'check'
frames=base/'atelier'/'frames'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def region(k):
    assert 1<=k<=8
    return cuts[k-1],cuts[k]-1
def files(k):
    name='photography_%02d'%k
    return check/(name+'.mp4'),store/(name+'.json'),check/name/'checks.json'
def inspect(k,detail=True):
    a,b=region(k)
    path,manifest,qa=files(k)
    assert manifest.exists() and path.exists() and qa.exists(),k
    doc=json.loads(manifest.read_text())
    assert (a,b)==(doc['first'],doc['last'])
    assert len(doc['files'])==b-a+1
    assert digest(path)==doc['rendered'] and digest(qa)==doc['test'],path
    assert not json.loads(qa.read_text())['issues']
    if detail:basiccheck(path,b-a+1)
    return doc
def process(k,numthreads,crf):
    a,b=region(k)
    path,manifest,qa=files(k)
    if manifest.exists():
        inspect(k);print('EXISTING SHOT',k,flush=True);return
    originals={str(f):digest(frames/('%04d.jpg'%f)) for f in range(a,b+1)}
    encode(path,a,b,4,False,True,'atelier/frames',crf,'slow',numthreads)
    data=audit(path,a,b)
    assert not data['issues']
    doc=dict(first=a,last=b,files=originals,rendered=digest(path),test=digest(qa),crf=crf)
    tmp=manifest.with_suffix('.work')
    tmp.write_text(json.dumps(doc,indent=1))
    tmp.replace(manifest)
    inspect(k,False)
    print('CHECKED SHOT',k,a,b,path,flush=True)
def check_pixels(file,items):
    # Compare exact decoded frame hashes with independently verified segments.
    def imagehashes(file):
        cmd=[ffmpeg,'-nostdin','-v','error','-xerror','-threads','2','-i',str(file),
             '-map','0:v:0','-an','-f','framemd5','-']
        hashes=[line.rsplit(',',1)[1].strip() for line in subprocess.check_output(cmd,text=True).splitlines() if not line.startswith('#')]
        return hashes
    hashes=imagehashes(file)
    ref=[]
    for part in items:
        ref.extend(imagehashes(part))
    assert ref==hashes,(len(hashes),len(ref))
    print('PIXELS MATCH ALL',len(ref),flush=True)
def join(first=1,last=8,demo=False):
    a,_=region(first);_,b=region(last)
    clips=[]
    for k in range(first,last+1):
        inspect(k)
        clips.append(files(k)[0])
    if not demo:assert first==1 and last==8
    dec=check/'cuts.ffconcat'
    def dur(k):return (cuts[k]-cuts[k-1])/24
    dec.write_text('ffconcat version 1.0\n'+''.join('file '+part.name+'\nduration '+str(dur(k))+'\n' for k,part in enumerate(clips,first)))
    path=check/'reel_preview.mp4' if demo else MASTER
    temp=path.with_suffix('.join.mp4')
    # Keep the video PTS at zero. The concat demuxer sees a negative AAC encoder pre-roll
    # even though all of its compressed audio is discarded in favour of the 48 kHz WAV.
    cmd=[ffmpeg,'-hide_banner','-nostdin','-nostats','-loglevel','warning','-y','-copyts',
         '-f','concat','-safe','1','-i',str(dec),'-i',str(SCORE),
         '-map','0:v:0','-map','1:a:0','-map_metadata','-1','-c:v','copy','-avoid_negative_ts','disabled',
         '-af',f'atrim=start_sample={(a-1)*2000}:end_sample={b*2000},asetpts=PTS-STARTPTS',
         '-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart','-video_track_timescale','24000',
         '-metadata','title=良辰 · 暮色花园婚礼','-metadata','comment=Blender · 24 fps · 原创配乐《良辰》',str(temp)]
    subprocess.run(cmd,check=True)
    basiccheck(temp,b-a+1)
    check_pixels(temp,clips)
    temp.replace(path)
    result=audit(path,a,b)
    assert not result['issues']
    print('DELIVERED',path,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--shots',default='');p.add_argument('--check',default='')
    p.add_argument('--threads',type=int,default=3);p.add_argument('--crf',type=float,default=14.5)
    p.add_argument('--join',action='store_true');p.add_argument('--demo')
    args=p.parse_args()
    for k in filter(None,args.shots.split(',')):process(int(k),args.threads,args.crf)
    for k in filter(None,args.check.split(',')):inspect(int(k));print('OK',k)
    if args.demo:
        a,b=map(int,args.demo.split(','))
        join(a,b,True)
    if args.join:join()
