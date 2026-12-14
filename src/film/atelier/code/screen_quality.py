"""Measure the delivered 720p edit against the mastered motion, and check all audio packet timing."""
from pathlib import Path
import sys,re,json,math,hashlib,os,subprocess
lab=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(lab.parent/'code'))
from finalize import ffmpeg,MASTER,SCORE,probe,basiccheck,OUT
from audit import verify_pts
from flow import cuts
import numpy as np
proof=lab/'proof'
phone=OUT/'良辰_手机分享_720p.mp4'
mute=OUT/'剪辑素材'/'良辰_无配乐_1080p.mp4'
def run(args):
    return subprocess.check_output([ffmpeg,'-hide_banner','-nostdin','-nostats','-xerror','-loglevel','error']+args,cwd=proof)
def media_hash(p,stream):return run(['-i',str(p),'-map',stream,'-c','copy','-f','hash','-hash','sha256','-']).decode().strip()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def waveform(src):
    return np.frombuffer(run(['-i',str(src),'-map','0:a:0','-t','60','-ac','2','-ar','48000','-f','s16le','-']),dtype='<i2').reshape((-1,2))
def sound(passfile,mute=None):
    arr=waveform(passfile)
    ref=waveform(SCORE)
    assert arr.shape==ref.shape==(60*48000,2)
    corr=[]
    for sec in range(0,60):
        a=arr[sec*48000:(sec+1)*48000].astype('float32')
        b=ref[sec*48000:(sec+1)*48000].astype('float32')
        corr.append(float(np.mean(a*b)/np.sqrt(np.mean(a*a)*np.mean(b*b))))
    print('AUDIO CORRELATION',min(corr),float(np.average(corr)),flush=True)
    assert min(corr)>.98
    return dict(mean=float(np.average(corr)),low=min(corr),interval_sec=1,channels=2,sampleframes=len(arr))
def fidelity(master=MASTER,derivative=phone):
    out=proof/'mobile.ssim'
    filt='[0:v]scale=1280:720:flags=lanczos:out_color_matrix=bt709,format=yuv420p,setsar=1,setpts=PTS-STARTPTS[ref];[1:v]format=yuv420p,setpts=PTS-STARTPTS[small];[small][ref]ssim=stats_file=mobile.ssim[score]'
    run(['-threads','2','-i',str(master),'-threads','2','-i',str(derivative),
        '-filter_complex_threads','2','-filter_complex',filt,'-map','[score]','-an','-f','null','-'])
    metrics=[float(re.search(r'All:([0-9.]+)',s)[1]) for s in out.read_text().strip().splitlines()]
    assert len(metrics)==1440,len(metrics)
    seq={}
    for i,(a,b) in enumerate(zip(cuts,cuts[1:]),1):
        m=metrics[a-1:b-1];seq[i]=[len(m),round(float(np.mean(m)),6),min(m)]
    print('MEAN SSIM',round(float(np.mean(metrics)),6),'LOWEST',min(metrics),'FRAME',np.argmin(metrics)+1,seq,flush=True)
    return dict(n=len(metrics),mean=float(np.mean(metrics)),minimum=min(metrics),minimum_frame=int(np.argmin(metrics))+1,by_shot=seq)
def main():
    for p,wh,audio in [(MASTER,(1920,1080),True),(phone,(1280,720),True),(mute,(1920,1080),False)]:
        info=basiccheck(p,1440,wh,audio)
        print('VERIFIED FRAMES',p.name,info['format'],flush=True)
    pts=verify_pts(phone,1,1440)
    video=media_hash(MASTER,'0:v:0')
    assert video==media_hash(mute,'0:v:0')
    soundtrack=media_hash(MASTER,'0:a:0')
    assert soundtrack==media_hash(phone,'0:a:0')
    print('ALL AUDIO AND MUTE-EDITION VIDEO PACKETS MATCH',flush=True)
    result=dict(hashes={p.name:digest(p) for p in [MASTER,phone,mute,SCORE]},phone_keys=pts,
                sound_track=soundtrack,video_track=video,stereo=sound(MASTER),scaled_ssim=fidelity())
    (proof/'mobile_quality.json').write_text(json.dumps(result,ensure_ascii=False,indent=1))
if __name__=='__main__':main()
