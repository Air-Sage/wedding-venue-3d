"""Single serial Cycles camera supervisor. A finished negative is never overwritten on a resume."""
from pathlib import Path
import subprocess as sp
import sys
if str(Path(__file__).parent) not in sys.path:sys.path.append(str(Path(__file__).parent))
from memory_brake import run_one, PRESSURE
from checked_roll import checked_frames
import os,shutil,time,json,datetime,re,fcntl
root=Path(__file__).resolve().parents[1]
fl=root/'frames'
app='/Applications/Blender.app/Contents/MacOS/Blender'
motion=root/'source'/'光影母版.blend'
cfgfile=fl/'sampling.json'
BATCH=[(1,108,1),(109,252,2),(253,360,3),(361,504,4),(505,630,4),(631,756,4),(757,864,4),
       (865,972,5),(973,1080,6),(1081,1224,7),(1225,1332,8),(1333,1440,8)]
def valid(f):
    p=fl/('%04d.jpg'%f)
    if not p.is_file():return f in checked_frames()
    if p.stat().st_size<8000:return False
    with p.open('rb') as fi:
        if fi.read(2)!=b'\xff\xd8':return False
        fi.seek(-2,2)
        return fi.read(2)==b'\xff\xd9'
def stamp():return datetime.datetime.now(datetime.timezone.utc).strftime('%m-%d %H:%M:%S')
def report(*s):
    line=stamp()+' '+' '.join(map(str,s))
    print(line,flush=True)
    with (root/'logs'/'shoot.log').open('a') as fh:fh.write(line+'\n')
def resources():
    free=shutil.disk_usage(root).free/2**20
    try:
        swap=sp.check_output(['/usr/sbin/sysctl','-n','vm.swapusage'],text=True)
        reserve=float(re.search('free = ([0-9.]+)M',swap).group(1))
    except Exception:reserve=0.
    return free,reserve
def tally():return sum(valid(f) for f in range(1,1441))
def prefs(k):
    try:data=json.loads(cfgfile.read_text()) if cfgfile.is_file() else {}
    except (OSError,ValueError):data={}
    baseline=dict(grid='36,42,38,36,44,40,38,44',floor=716,denoise='fast',min=9,tol=.055,headroom=1370,
                  combined=2360,threads=7,quality=97,metalrt='ON',extra='')
    for i in ['default']+[str(a) for a in range(1,k+1)]:
        opts=data.get(i,{})
        if isinstance(opts,str):opts={'grid':opts}
        baseline.update(opts)
    return baseline
def main():
    assert motion.is_file()
    fl.mkdir(parents=True,exist_ok=True)
    lock=(root/'logs'/'serial.lock').open('a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:report('Serial render already active.');return 5
    t0=time.monotonic()
    scope=[int(v) for v in sys.argv[1:]]
    report('OPEN',motion.name,'ready',tally(),'of 1440')
    for k,(start,end,shot) in enumerate(BATCH,1):
        if scope and k not in scope:continue
        tries=0;idle=None;was_low=False;gpu_errors=0
        while True:
            missing=[f for f in range(start,end+1) if not valid(f)]
            if not missing:break
            if (fl/'STOP').exists():report('STOP REQUESTED');return 2
            free,vm=resources()
            conf=prefs(k)
            if free<conf['headroom'] or free+vm<conf['combined'] or (fl/'HOLD').exists():
                if idle is None:idle=time.monotonic()
                if not was_low:
                    report('WAIT',k,'next',missing[0],'freeMiB',round(free),'swap reserve',round(vm));was_low=True
                if time.monotonic()-idle>1800:
                    report('WAIT',k,'next',missing[0],'freeMiB',round(free),'swap reserve',round(vm));idle=time.monotonic()
                time.sleep(18)
                continue
            if idle is not None:report('RESUME',k,missing[0],'freeMiB',round(free),'swap reserve',round(vm))
            idle=None;was_low=False
            params=['load='+str(motion.relative_to(root.parent)),'frames='+','.join(map(str,missing)),'w=1920','h=1080',
               'dest=atelier/frames','quality='+str(conf['quality']),'floor='+str(conf['floor']),'master','skip',
               'grid='+conf['grid'],'threshold='+str(conf['tol']),'min='+str(conf['min']),'set='+str(shot),'trim',
               'metalrt='+conf['metalrt'],'threads='+str(conf['threads'])]
            if conf['denoise']=='fast':params.append('fast')
            if gpu_errors>=2 and 'strips=' not in conf['extra']:
                # Render the same native film borders, reducing the size of concurrent paths.
                params.append('block='+str(1152 if gpu_errors<4 else 768))
                report('LIMIT DEVICE RESIDENCY',params[-1])
            if conf['extra']:params+=conf['extra'].split(',')
            log=root/'logs'/('take-%02d.log'%k)
            cmd=[app,'-b','--factory-startup','-t',str(conf['threads']),'--python-exit-code','1','-P','film/atelier/code/studio.py','--']+params
            report('START',k,'frames',missing[0],missing[-1],'n',len(missing),'sampling',conf['grid'].split(',')[shot-1],conf['tol'],conf['denoise'],'free',round(free))
            t1=time.monotonic()
            with log.open('a') as fp:
                fp.write('\n'+stamp()+' '+str(missing[0])+' - '+str(missing[-1])+' '+json.dumps(conf)+'\n');fp.flush()
                rc=run_one(cmd,fp=fp,cwd=root.parent.parent,minimum=1480 if 'strips=' in conf['extra'] else 2100)
            n=sum(valid(f) for f in missing)
            report('CHECKPOINT',k,'exit',rc,'wrote',n,'avg',round((time.monotonic()-t1)/max(1,n),2),'s','elapsed',round(time.monotonic()-t0),'s')
            if n==len(missing):break
            if (fl/'STOP').exists():return 2
            if rc==PRESSURE or rc==0 and 'LOW_DISK_STOP' in log.read_text()[-420:]:
                tries=0
                time.sleep(32)
                continue
            tail=log.read_text()[-4800:]
            tries=1 if n else tries+1
            if rc and any(word in tail for word in ('Insufficient Memory','ErrorOutOfMemory','out of memory')):
                gpu_errors=(1 if n>=18 else gpu_errors+1)
                report('MEMORY RESTART',k,'recent attempts',gpu_errors)
                if tries>=7:report('INSPECT',log);return 4
                time.sleep(32 if tries<=2 else 65)
                continue
            if tries>=4:report('INSPECT',log);return 4
            time.sleep(28)
    count=tally()
    report('FINISHED',count,'frames')
    return int(count!=1440 and not scope)
if __name__=='__main__':sys.exit(main())
