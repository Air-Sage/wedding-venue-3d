"""Cut the full 504-frame reveal out for separate viewing. No video generational loss.
The 60s motif resolves late. Retime the musical cadence through a matching beat,
leaving each piano transient, string attack and reverb tail at the performed speed.
"""
import sys, json, hashlib, subprocess
from pathlib import Path
from reels import inspect, files, store, base, region
from finalize import ffmpeg, basiccheck, OUT, SCORE
from audit import verify_pts, verify_sound
name='良辰_入席长镜头_21秒.mp4'
dest=OUT/'剪辑素材'/name
def key(path):
    return subprocess.check_output([ffmpeg,'-hide_banner','-v','error','-i',str(path),'-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-'],text=True).strip()
def digest(path):
    with path.open('rb') as fd: return hashlib.file_digest(fd,'sha256').hexdigest()
def mix():
    # In a 48k session the second edit sits 15552 samples ahead of the 15s downbeat.
    # End the crossfade 12ms before the rolled chord, with both motifs aligned.
    return ('[1:a]asplit=2[x][y];'
            '[x]atrim=start_sample=720000:end_sample=1439424,asetpts=PTS-STARTPTS,afade=t=in:ss=0:ns=843[section];'
            '[y]atrim=start_sample=2576448:end_sample=2880000,asetpts=PTS-STARTPTS[cadence];'
            '[section][cadence]acrossfade=ns=14976:c1=qsin:c2=qsin[score]')
def export():
    a,b=region(4); assert (a,b)==(361,864)
    inspect(4)
    clip=files(4)[0]
    dest.parent.mkdir(exist_ok=True)
    tmp=dest.with_suffix('.work.mp4')
    args=[ffmpeg,'-hide_banner','-nostdin','-loglevel','warning','-y','-i',str(clip),'-i',str(SCORE),
          '-filter_complex',mix(),'-map','0:v:0','-map','[score]','-c:v','copy','-c:a','aac','-b:a','256k','-ar','48000',
          '-metadata','title=良辰 · 入席','-metadata','comment=Blender · 单镜头 · 原创配乐《良辰》',
          '-movflags','+faststart','-video_track_timescale','24000',str(tmp)]
    subprocess.run(args,check=True)
    meta=basiccheck(tmp,504)
    assert key(tmp)==key(clip)
    checks=dict(size=tmp.stat().st_size,sha256=digest(tmp),video=key(clip),music=digest(SCORE),
                stream=meta,first=a,last=b,keys=verify_pts(tmp,a,504),sound=verify_sound(tmp))
    tmp.replace(dest)
    (store/'procession.json').write_text(json.dumps(checks,ensure_ascii=False,indent=1))
    print(dest,checks['size'],checks['video'])
if __name__=='__main__':export()
