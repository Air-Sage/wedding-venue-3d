"""First screening cut from the existing Cycles rushes and camera tests, with actual shot duration. Never overwrite the photography master."""
import sys,os,json,math,time
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'code'))
from finalize import *
cv2.setNumThreads(1)
p=root/'output'/'先行版'
dst=p/'良辰_60秒布景先行版.mp4'
tmp=root/'atelier'/'proof'/'firstlight_pending.mp4'
def movie(path,first,last):
    cmd=[ffmpeg,'-v','error','-nostdin','-threads','1','-ss',str((first-1)/24),'-i',str(path),'-an','-frames:v',str(last-first+1),'-filter_threads','1','-vf','scale=1280:720:flags=bicubic:in_range=tv:out_range=pc:in_color_matrix=bt709,format=bgr24','-f','rawvideo','-']
    d=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    for i in range(first,last+1):
        raw=d.stdout.read(1280*720*3)
        if len(raw)!=1280*720*3:raise RuntimeError((i,path,len(raw)))
        yield np.frombuffer(raw,np.uint8).reshape(720,1280,3)
    assert d.wait()==0
def still(tag,name):
    raw=read(root/tag/f'{name:04d}.jpg')
    return cv2.resize(shade(raw,name,4),(1280,720),interpolation=cv2.INTER_LANCZOS4)
def go():
    enc=subprocess.Popen([ffmpeg,'-v','error','-nostdin','-y','-f','rawvideo','-video_size','1280x720','-pixel_format','bgr24','-framerate','24','-i','-','-i',str(SCORE),'-map','0:v:0','-map','1:a','-filter_threads','1','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709','-c:v','libx264','-threads','2','-preset','veryfast','-crf','15','-g','48','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','226k','-ar','48000','-movflags','+faststart','-metadata','title=良辰 · 布景先行版',str(tmp)],stdin=subprocess.PIPE)
    count=0
    def write(a):
        nonlocal count
        count+=1
        enc.stdin.write(memoryview(np.ascontiguousarray(a)).cast('B'))
        if count%120==0:print(count,flush=True)
    for a in movie(root/'check'/'photography_01.mp4',1,108):write(a)
    for a in movie(root/'check'/'foyer.mp4',109,360):write(a)
    src=root/'atelier'/'proof'/'reference_first780.mp4'
    def tone(a):
        return cv2.transform(a,np.float32([[1.128,0,0,4],[0,1.055,0,2],[0,0,1.015,0]]))
    for a in movie(src,361,780):write(tone(a))
    v6='atelier/test/v6';v7='atelier/test/v7'
    # Motion / still interlude. No panning or morphing on stills.
    for last,tag,f in [(828,v6,819),(864,v6,865),(972,v7,919),(1044,v6,1001),(1116,v7,217),(1188,v7,373),(1224,v6,1131)]:
        a=still(tag,f)
        for j in range(last-count):write(a)
    for a in movie(src,601,744):write(tone(a))
    a=still(v6,1387)
    for j in range(72):write(a if j<43 else cv2.convertScaleAbs(a,alpha=0.5+0.5*math.cos(math.pi*(j-43)/28)))
    enc.stdin.close()
    assert enc.wait()==0 and count==1440
    print(basiccheck(tmp,1440,(1280,720))['format'])
    tmp.replace(dst)
    print('DELIVERED',dst)
if __name__=='__main__':go()
