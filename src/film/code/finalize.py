"""Master a camera cut of 良辰. Direct pipe, one Blender render for each frame. No CG motion interpolation."""
from grade import *
from flow import cuts, ordered_frames
import subprocess, argparse, shutil, itertools, wave
ffmpeg=str(next((root/'deps'/'imageio_ffmpeg'/'binaries').glob('ffmpeg-macos-*'),None) or shutil.which('ffmpeg') or 'ffmpeg')
ffprobe=shutil.which('ffprobe') or '/Applications/VideoFusion-macOS.app/Contents/Resources/ffprobe'
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
cv2.setNumThreads(2)
OUT=root/'output'
SCORE=OUT/'良辰_原创配乐.wav'
MASTER=OUT/'良辰_婚礼穿越_1080p.mp4'
def probe(path,count=False):
    args=[ffprobe,'-hide_banner','-loglevel','error']
    if count:args+=['-count_frames']
    args+=['-show_entries','format=duration,size,bit_rate:stream=codec_name,profile,width,height,pix_fmt,r_frame_rate,avg_frame_rate,sample_rate,channels,bit_rate,nb_frames,nb_read_frames,color_space,color_transfer,color_primaries,duration,start_time','-of','json',str(path)]
    return json.loads(subprocess.check_output(args))
def basiccheck(path,frames=1440,size=(1920,1080),audio=True):
    result=probe(path,True);v=result['streams'][0]
    assert int(v['nb_read_frames'])==frames and v['avg_frame_rate']=='24/1',v
    assert v['width']==size[0] and v['height']==size[1],v
    assert v['pix_fmt']=='yuv420p' and v['codec_name']=='h264' and v['color_space']=='bt709',v
    assert v['color_primaries']==v['color_transfer']=='bt709',v
    assert abs(float(v['duration'])-frames/24)<.001 and abs(float(v['start_time']))<.001,v
    if audio:
        a=result['streams'][1]
        assert a['channels']==2 and a['sample_rate']=='48000' and a['codec_name']=='aac',a
        assert abs(float(a['duration'])-frames/24)<.003 and abs(float(a['start_time']))<.001,a
    else:assert len(result['streams'])==1,result
    with path.open('rb') as fp:
        head=fp.read(1048576)
    assert head.find(b'moov')>0 and head.find(b'mdat')>head.find(b'moov'), 'faststart missing'
    return result

def encode(path,first=1,last=1440,mode=4,guide=False,denoise=True,source=None,crf=15,preset='slow',threads=4):
    folder=root/(source or ('tests/route' if guide else 'atelier/frames'))
    interval=6 if guide else 1
    n=last-first+1
    assert 1<=first<=last<=1440 and n%interval==0
    seq=range(first,last+1,interval)
    for i in seq:
        src=folder/f'{i:04d}.jpg'
        if not src.is_file():raise FileNotFoundError(src)
        with src.open('rb') as fi:
            fi.seek(-2,2)
            if fi.read(2)!=b'\xff\xd9':raise ValueError(src)
    tmp=path.with_suffix('.work.mp4')
    w,h=(480,270) if guide else (1920,1080)
    fps=24//interval
    force=','.join([str(round((i-first)/24,6)) for i in cuts if first<=i<=last]) or '0'
    vf=('fps=24,' if guide else '')+'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int+bicubic,format=yuv420p,setsar=1,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709'
    # trim by samples, keeping each picture paired with exactly 2,000 stereo samples.
    cmd=[ffmpeg,'-hide_banner','-nostdin','-nostats','-loglevel','warning','-y',
         '-f','rawvideo','-pixel_format','bgr24','-video_size',f'{w}x{h}','-framerate',str(fps),'-i','pipe:0','-i',str(SCORE),
         '-map','0:v:0','-map','1:a:0','-vf',vf,'-af',f'atrim=start_sample={(first-1)*2000}:end_sample={last*2000},asetpts=PTS-STARTPTS',
         '-c:v','libx264','-pix_fmt','yuv420p','-preset',preset,'-crf',str(crf),'-threads:v',str(threads),'-filter_threads','2',
         '-profile:v','high','-level:v','4.1','-g','48','-force_key_frames',force,
         '-x264-params','aq-mode=3:aq-strength=0.89:deblock=-1,-1:ref=4:bframes=3:vbv-maxrate=48000:vbv-bufsize=60000',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
         '-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart','-video_track_timescale','24000',
         '-metadata','title=良辰 · 暮色花园婚礼','-metadata','comment=Blender · 24 fps · 原创配乐《良辰》',str(tmp)]
    t=time.monotonic();print('BEGIN',first,last,w,h,'guide',guide,'guard',denoise,'look',mode,flush=True)
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for num,(i,raw) in enumerate(ordered_frames(folder,seq,denoise and not guide),1):
            assert raw.shape==(h,w,3),(i,raw.shape)
            if num%24==1:
                for retry in range(90):
                    if shutil.disk_usage(root).free > 560*1024*1024:break
                    if retry%10==0:print('DISK HEADROOM PAUSE',i,retry,flush=True)
                    time.sleep(12)
                else:raise RuntimeError('Low disk after pause')
            rgb=shade(raw,last if guide and num==len(seq) else i,mode,grain=not guide,fade=True)
            proc.stdin.write(memoryview(np.ascontiguousarray(rgb)).cast('B'))
            if num%48==0 or num in (1,len(seq)):
                print(i,f'{num}/{len(seq)}',round(time.monotonic()-t,2),'s',flush=True)
        proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError('encode')
    except BaseException as err:
        if proc.poll() is None:
            proc.terminate();proc.wait()
        raise
    result=basiccheck(tmp,n,(w,h))
    tmp.replace(path)
    print('WROTE',path,json.dumps(result['format'],ensure_ascii=False),round(time.monotonic()-t,2),'s',flush=True)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--first',type=int,default=1);p.add_argument('--last',type=int,default=1440)
    p.add_argument('--guide',action='store_true');p.add_argument('--skip-guard',action='store_true')
    p.add_argument('--source');p.add_argument('--test')
    p.add_argument('--grade',type=int,default=4);p.add_argument('--crf',type=float,default=14.5);p.add_argument('--threads',type=int,default=4)
    args=p.parse_args()
    if args.guide:args.test='animatic'
    if not args.test:assert args.first==1 and args.last==1440 and not args.guide and args.source is None
    path=root/'check'/(args.test+'.mp4') if args.test else MASTER
    encode(path,args.first,args.last,args.grade,args.guide,not args.skip_guard,args.source,args.crf,'fast' if args.guide else 'slow',args.threads)
