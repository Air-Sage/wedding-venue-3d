"""A modest-size copy for handsets and a mute edit for replacing music. Derive from the verified master."""
from finalize import *
def make():
    inf=basiccheck(MASTER)
    master_audit=root/'check'/'master'/'checks.json'
    assert master_audit.exists() and not json.loads(master_audit.read_text())['issues']
    light=OUT/'良辰_手机分享_720p.mp4'
    mute=OUT/'剪辑素材'/'良辰_无配乐_1080p.mp4'
    mute.parent.mkdir(exist_ok=True)
    def launch(path,mode,cmd,size):
        dest=path.with_suffix('.work.mp4')
        args=[ffmpeg,'-hide_banner','-nostdin','-loglevel','warning','-y','-threads','3','-i',str(MASTER),'-map','0:v:0']+cmd+[
                '-metadata','title='+path.stem,'-metadata','comment=','-movflags','+faststart','-video_track_timescale','24000',str(dest)]
        subprocess.run(args,check=True)
        result=basiccheck(dest,1440,size,mode=='share')
        dest.replace(path)
        print('OUTPUT',path.name,result['format'],flush=True)
    launch(light,'share',['-map','0:a:0','-filter_threads','3',
         '-vf','scale=1280:720:flags=lanczos:out_color_matrix=bt709,format=yuv420p,setsar=1,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709',
         '-c:v','libx264','-threads:v','4','-preset','slow','-crf','19','-profile:v','high','-level:v','3.1','-maxrate','4900k','-bufsize','8000k','-g','48',
         '-force_key_frames','0,4.5,10.5,15,36,40.5,45,51','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
         '-c:a','copy'],(1280,720))
    launch(mute,'silent',['-an','-c:v','copy'],(1920,1080))
    def checksum(p):
        return subprocess.check_output([ffmpeg,'-loglevel','error','-i',str(p),'-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-']).decode().strip()
    key=checksum(MASTER)
    assert key==checksum(mute)
    print('IDENTICAL VIDEO',key)
if __name__=='__main__':make()
