"""Supervise a single Cycles process at a time, keeping completed frames even on an interrupted job."""
from pathlib import Path
import subprocess as sp
import sys, os, shutil, time, json, datetime
root=Path(__file__).resolve().parents[1]
fl=root/'frames'
app='/Applications/Blender.app/Contents/MacOS/Blender'
motion=root/'source'/'拍摄母版.blend'
if not motion.is_file():motion=root/'output'/'良辰_婚礼空间.blend'
BATCH=[(1,108),(109,252),(253,360),(361,504),(505,630),(631,756),(757,864),(865,972),(973,1080),(1081,1224),(1225,1332),(1333,1440)]
def valid(f):
    p=fl/('%04d.jpg'%f)
    if not p.is_file() or p.stat().st_size<8000:return False
    with p.open('rb') as fi:
        if fi.read(2)!=b'\xff\xd8':return False
        fi.seek(-2,2)
        return fi.read(2)==b'\xff\xd9'
def stamp():return datetime.datetime.now(datetime.timezone.utc).strftime('%m-%d %H:%M:%S')
def report(*s):
    print(stamp(),*s,flush=True)
def main():
    assert motion.is_file()
    t=time.monotonic()
    grid='32,40,36,36,42,40,36,44'
    for k,(start,end) in enumerate(BATCH,1):
        tries=0
        while True:
            missing=[f for f in range(start,end+1) if not valid(f)]
            if not missing:break
            if (fl/'STOP').exists():report('STOP REQUESTED');return 2
            if shutil.disk_usage(root).free<1.50*2**30:
                report('LOW DISK, PAUSE',start,end)
                for _ in range(180):
                    if (fl/'STOP').exists():return 2
                    time.sleep(30)
                    if shutil.disk_usage(root).free>2.10*2**30:break
                else:return 3
                report('SPACE RECOVERED',start,end)
                tries=0
            if (fl/'sampling.json').is_file():
                grid=json.loads((fl/'sampling.json').read_text()).get(str(k),grid)
            params=['load='+str(motion.relative_to(root)),'frames='+','.join(map(str,missing)),'w=1920','h=1080','dest=frames','quality=97','floor=1320','master','grid='+grid,'threshold=.055','min=8']
            log=root/'logs'/('take-%02d.log'%k)
            cmd=[app,'-b','--factory-startup','--python-exit-code','1','-P','film/code/studio.py','--']+params
            report('START',k,'frames',missing[0],missing[-1],'n',len(missing),'sampling',grid)
            t0=time.monotonic()
            with log.open('a') as fp:
                fp.write('\n'+stamp()+' '+str(missing[0])+' - '+str(missing[-1])+'\n');fp.flush()
                rc=sp.run(cmd,stdout=fp,stderr=sp.STDOUT,cwd=root.parent).returncode
            n=sum(valid(f) for f in missing)
            report('CHECKPOINT',k,'exit',rc,'wrote',n,'avg',round((time.monotonic()-t0)/max(1,n),2),'s','elapsed',round(time.monotonic()-t),'s')
            if n==len(missing):break
            if (fl/'STOP').exists():return 2
            if rc==0 and 'LOW_DISK_STOP' in log.read_text()[-210:]:
                tries=0
                time.sleep(45)
                continue
            tries+=1
            if tries>=3:report('Inspect',log);return 4
    tally=sum(valid(f) for f in range(1,1441))
    report('FINISHED',tally,'frames')
    return int(tally!=1440)
if __name__=='__main__':sys.exit(main())
