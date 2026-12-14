"""Upgrade the fast pan over the guest table. Only the chosen 108 frames are encoded.
Use the native cuts to stream-copy the rest. Scene and grade match the new candle design.
"""
import motionproof as mp
from motionproof import *
from flow import FlickerGuard
from audit import verify_pts
from collections import deque
import os
lab=base/'atelier'
p=lab/'proof'/'candle'
p.mkdir(exist_ok=True)
rush=lab/'test'/'candleCP'
def source_range():
    keys=[n for n in range(865,973) if (rush/f'{n:04}.jpg').exists()]
    assert keys[0]==865 and keys[-1]==972 and len(keys)>=55
    assert max(np.diff(keys))<=2
    print('NATIVE SHOTS',len(keys),'of 108',flush=True)
    b=read(rush/'0865.jpg')
    yy,xx=np.indices(b.shape[:2],dtype='f');mp.uv=np.stack((xx,yy),axis=2)
    for n,m in zip(keys,keys[1:]):
        a,b=b,read(rush/f'{m:04}.jpg')
        for j,im in enumerate(mp.pair(a,b,m-n)):
            yield n+j,im
    yield 972,b
def refine():
    images=[a for n,a in source_range()]
    assert len(images)==108
    helper=FlickerGuard(*images[0].shape[:2])
    for i,im in enumerate(images):
        clean=np.zeros(im.shape,np.float32)
        u=helper.mono(im)
        for j in (i-1,i+1):
            if j<0 or j>=len(images):continue
            v=helper.mono(images[j]);fw=helper.dis.calc(u,v,None);bw=helper.dis.calc(v,u,None)
            clean+=helper.reproject(im,images[j],fw,bw)
        raw=helper.merge(im,clean)
        f=i+865
        rgb=cv2.resize(raw,(1280,720),interpolation=cv2.INTER_LANCZOS4)
        rgb=cv2.addWeighted(rgb,1.21,cv2.GaussianBlur(rgb,(0,0),1.1),-.21,0)
        rgb=shade(rgb,f,4,grain=True)
        if f in (865,875,880,881,882,892,900,907,919,935,950,968):cv2.imwrite(str(p/(str(f)+'.jpg')),rgb)
        yield rgb
def segments():
    if not (p/'part02.mp4').exists():
        subprocess.run([ffmpeg,'-v','error','-nostdin','-y','-threads','1','-i',str(out),'-map','0:v:0','-an','-c','copy','-f','segment','-segment_times','36,40.5','-segment_time_delta','0.012','-reset_timestamps','1','-segment_format_options','video_track_timescale=24000',str(p/'part%02d.mp4')],check=True)
    for i,num in enumerate([864,108,468]):
        data=probe(p/f'part{i:02d}.mp4')
        s=data['streams'][0];print('SEGMENT',i,s['nb_frames'],s['start_time'],s['duration'])
        assert int(s['nb_frames'])==num
def encode_table():
    seg=p/'new.mp4'
    cmd=[ffmpeg,'-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','bgr24','-video_size','1280x720','-framerate','24','-i','pipe:0','-map','0:v:0','-filter_threads','1','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int+bicubic,format=yuv420p,setsar=1,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709','-c:v','libx264','-pix_fmt','yuv420p','-preset','fast','-threads:v','1','-crf','15','-profile:v','high','-g','48','-x264-params','aq-mode=3:aq-strength=.88:deblock=-1,-1:ref=4:bframes=3:colorprim=bt709:transfer=bt709:colormatrix=bt709','-an','-movflags','+faststart','-video_track_timescale','24000',str(seg)]
    cp=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for im in refine():
            cp.stdin.write(memoryview(im).cast('B'))
    finally:cp.stdin.close()
    assert cp.wait()==0
    basiccheck(seg,108,(1280,720),False)
def package():
    cat=p/'reel.ffconcat'
    cat.write_text('ffconcat version 1.0\nfile part00.mp4\nduration 36\nfile new.mp4\nduration 4.5\nfile part02.mp4\nduration 19.5\n')
    dst=p/'review.mp4'
    cmd=[ffmpeg,'-loglevel','error','-y','-nostdin','-f','concat','-safe','1','-i',str(cat),'-i',str(out),'-map','0:v:0','-map','1:a:0','-c','copy','-movflags','+faststart','-video_track_timescale','24000','-metadata','title=良辰 · 完整运镜预览','-metadata','comment=Blender / 先行版 / 部分镜头使用低分辨率预演与光流补帧',str(dst)]
    subprocess.run(cmd,check=True)
    basiccheck(dst,1440,(1280,720))
    verify_pts(dst,1,1440)
    c=mp.source(dst)
    for i in range(1,1441):
        ok,a=c.read()
        assert ok
        if i in (70,450,773,864,865,871,888,900,919,963,972,973,990,1387):
            cv2.imwrite(str(p/f'qa_{i:04d}.jpg'),a,[cv2.IMWRITE_JPEG_QUALITY,94])
    c.release()
    print('VERIFIED',dst,flush=True)
if __name__=='__main__':
    segments()
    if '--split' not in sys.argv:
        if '--mux' not in sys.argv:encode_table()
        package()
