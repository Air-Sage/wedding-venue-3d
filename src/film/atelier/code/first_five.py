"""Verified opening through the candle insert. This working cut uses the new relief and the original 60s score's cadence."""
from reels import files,inspect,check,store,digest,region,ffmpeg,basiccheck,SCORE,check_pixels
from audit import audit
import subprocess,json
name='良辰_摄影版_前五镜'
def publish():
    clips=[]
    for k in range(1,6):
        inspect(k,False)
        clips.append(files(k)[0])
    cutfile=check/'opening5.ffconcat'
    cutfile.write_text('ffconcat version 1.0\n'+''.join('file '+p.name+'\nduration '+str((region(i)[1]+1-region(i)[0])/24)+'\n' for i,p in enumerate(clips,1)))
    dest=check/(name+'.mp4')
    tmp=dest.with_suffix('.render.mp4')
    # Bring the final D flat arpeggio under the candle shot, in time on the half-bar.
    mix=('[1:a]asplit=2[a][b];'
         '[a]atrim=end_sample=1799424,asetpts=PTS-STARTPTS[first];'
         '[b]atrim=start_sample=2720448:end_sample=2880000,asetpts=PTS-STARTPTS[last];'
         '[first][last]acrossfade=ns=14976:c1=qsin:c2=qsin[score]')
    subprocess.run([ffmpeg,'-v','error','-hide_banner','-nostdin','-y','-copyts','-f','concat','-safe','1','-i',str(cutfile),'-i',str(SCORE),
                    '-filter_complex_threads','1','-filter_complex',mix,'-map','0:v:0','-map','[score]','-c:v','copy','-avoid_negative_ts','disabled',
                    '-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart','-video_track_timescale','24000',
                    '-map_metadata','-1','-metadata','title=良辰 · 前五镜','-metadata','comment=Blender | 摄影版 | 钢琴、弦乐与烛光',str(tmp)],check=True)
    basiccheck(tmp,972)
    check_pixels(tmp,clips)
    tmp.replace(dest)
    doc=audit(dest,1,972)
    assert not doc['issues']
    (store/'opening5.json').write_text(json.dumps(dict(sha256=digest(dest),audio=digest(SCORE),duration=40.5,rendered=[digest(p) for p in clips],keys=doc['keys'],sound=doc['sound'])))
    print('VERIFIED',dest,dest.stat().st_size,flush=True)
if __name__=='__main__':publish()
