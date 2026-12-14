"""Checks the encoded file, not the timeline or cached review JPEGs."""
from finalize import *
import re
cv2.setNumThreads(2)
def decode(path, sz, first, picked, out):
    cmd=[ffmpeg,'-v','error','-xerror','-nostdin','-threads','3','-i',str(path),'-map','0:v:0',
         '-filter_threads','2','-vf','scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=bgr24','-f','rawvideo','-pix_fmt','bgr24','-']
    proc=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    w,h=sz
    stats=[];prev=None;i=first
    try:
        while True:
            raw=proc.stdout.read(w*h*3)
            if not raw:break
            bgr=np.frombuffer(raw,dtype=np.uint8).reshape((h,w,3))
            if i in picked:
                cv2.imwrite(str(out/f'{i:04d}.jpg'),bgr,[cv2.IMWRITE_JPEG_QUALITY,97])
            a=cv2.resize(bgr,(320,180),interpolation=cv2.INTER_AREA)
            gray=lum(a);avg=gray.mean()
            if prev is None:d=0
            else:d=float(cv2.absdiff(prev,gray).mean())
            p99=float(np.percentile(gray,99))
            stats.append([i,round(float(avg),4),round(float(gray.std()),4),round(d,4),round(p99,3)])
            prev=gray
            i+=1
        if proc.wait()!=0:raise RuntimeError('Decoder error')
    except BaseException:
        if proc.poll() is None:
            proc.terminate();proc.wait()
        raise
    return stats
def verify_pts(path,first,n):
    args=[ffprobe,'-hide_banner','-loglevel','error','-select_streams','v:0','-show_frames','-show_entries','frame=pts_time,key_frame','-of','json',str(path)]
    sequence=json.loads(subprocess.check_output(args))['frames']
    prm=[first+i for i,s in enumerate(sequence) if s['key_frame']]
    assert len(sequence)==n
    assert all(abs(i/24-float(s['pts_time']))<0.00001 for i,s in enumerate(sequence))
    assert all(i in prm for i in cuts if first<=i<first+n)
    return prm
def verify_sound(path):
    cmd=[ffmpeg,'-hide_banner','-nostdin','-nostats','-v','info','-i',str(path),'-vn','-af','ebur128=peak=true:framelog=verbose','-f','null','-']
    eb=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True).stdout.decode().split('Summary:')[-1]
    def ebu(key):return float(re.search(key+r':\s+([\-0-9.]+)',eb).group(1))
    met={'LUFS':ebu('I'),'LRA':ebu('LRA'),'dBTP':ebu('Peak')}
    assert met['dBTP']<0,met
    print('AUDIO',met)
    return met
def audit(path,first,last,sz=(1920,1080),is_check=False,has_audio=True):
    n=last-first+1
    info=basiccheck(path,n,sz,has_audio)
    print('STREAMS',info['format'],'OK',flush=True)
    name=path.stem if path!=MASTER else 'master'
    out=root/'check'/name
    out.mkdir(exist_ok=True)
    if has_audio:info['sound']=verify_sound(path)
    info['keys']=verify_pts(path,first,n)
    print('PTS & CUTS OK',flush=True)
    picks=set(list(range(first,last+1,48))+[first,last,15,17,24,26,41,70,85,97,146,205,231,249,261,294,350,374,465,480,497,508,534,553,599,606,660,686,693,694,695,734,799,836,854,875,890,917,948,965,989,1014,1045,1102,1112,1147,1181,1201,1241,1289,1317,1340,1378,1387,1393,1404,1416,1433])
    for f in cuts:picks.update([f-1,f])
    stats=decode(path,sz,first,picks,out)
    assert len(stats)==n
    info['frame_data']=stats
    flags=[]
    for f,y,c,d,m in stats:
        if f>=17 and f<=1404:
            if d<.02 and f!=first and name!='animatic':flags.append([f,'duplicate',d])
            if m<42 or c<5 or y>228:flags.append([f,'exposure',y,c,m])
            if f not in cuts and d>(78 if name=='animatic' else 44):flags.append([f,'motion',d])
    info['issues']=flags
    if last==1440 and first==1:assert stats[0][1]<6 and stats[-1][1]<2
    print('GATES',[(f,d) for f,y,c,d,m in stats if f in cuts],flush=True)
    print('EXCEPTIONS',len(flags),flags[:12])
    (out/'checks.json').write_text(json.dumps(info,indent=1,ensure_ascii=False))
    if not is_check and flags:raise ValueError('Review flagged frames')
    return info

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--first',type=int,default=1);p.add_argument('--last',type=int,default=1440)
    p.add_argument('--test');p.add_argument('--file');p.add_argument('--no-audio',action='store_true')
    args=p.parse_args()
    path=root/'check'/(args.test+'.mp4') if args.test else ((root/args.file) if args.file else MASTER)
    sz=(480,270) if args.test=='animatic' else (1920,1080)
    audit(path,args.first,args.last,sz,bool(args.test),not args.no_audio)
