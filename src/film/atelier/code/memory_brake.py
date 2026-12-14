"""Pause our own in-flight Blender subprocess if an unrelated system load exhausts shared storage.
CPU-only takes and high-res borders can run for several minutes. Checking just before/after each frame isn't sufficient.
Only the direct producer child is ever signalled. Completed negatives use atomic replacement.
"""
import sys,time,os,shutil,subprocess,datetime,fcntl,re
from pathlib import Path
lab=Path(__file__).resolve().parents[1]
PRESSURE=82
def headroom():return shutil.disk_usage(lab).free/(1024*1024)
def note(*msg):
    line=datetime.datetime.now(datetime.timezone.utc).strftime('%m-%d %H:%M:%S')+' '+' '.join(map(str,msg))
    with (lab/'logs'/'guard.log').open('a') as f:f.write(line+'\n')
def critical():
    if sys.platform!='darwin':return False
    try:
        level=subprocess.check_output(['/usr/sbin/sysctl','-n','kern.memorystatus_vm_pressure_level'],stderr=subprocess.DEVNULL,timeout=2)
        if int(level)>=4:return True
        if os.environ.get('LIANGCHEN_SHARED_STILL')=='1':
            # During a shared CPU shift yield this still exposure before a
            # sustained warning fills the system's virtual memory.
            if headroom()<6500:return True
            swap=subprocess.check_output(['/usr/sbin/sysctl','-n','vm.swapusage'],text=True,stderr=subprocess.DEVNULL,timeout=2)
            used=re.search(r'used\s*=\s*([0-9.]+)M',swap)
            limit=8192 if headroom()<12288 else 11264
            if used and float(used[1])>(limit if int(level)>=2 else 12288):return True
        return False
    except (OSError,ValueError,subprocess.SubprocessError):return False
def run_one(args,fp=None,cwd=None,minimum=2250):
    assert args[0]=='/Applications/Blender.app/Contents/MacOS/Blender'
    assert any(v in args for v in ['film/atelier/code/studio.py','film/atelier/code/album.py','film/atelier/code/bronze_model.py'])
    secondary='cpuonly' in args
    if headroom()<minimum or (secondary and critical()):return PRESSURE
    p=subprocess.Popen(args,stdout=fp,stderr=subprocess.STDOUT if fp else None,cwd=cwd)
    low=0
    count=0
    critical_reads=0
    try:
        while True:
            try:return p.wait(timeout=2.5)
            except subprocess.TimeoutExpired:pass
            free=headroom()
            low=low+1 if free<minimum else 0
            count+=1
            if secondary and count%3==0:
                critical_reads=critical_reads+1 if critical() else 0
            if low>=2 or free<minimum-450 or critical_reads>=2:
                if p.poll() is None:
                    note('yield',p.pid,'free MiB',int(free),'threshold',minimum,'crit',critical_reads)
                    p.terminate()
                try:p.wait(timeout=10)
                except subprocess.TimeoutExpired:p.kill();p.wait()
                return PRESSURE
    except BaseException:
        if p.poll() is None:
            p.terminate();p.wait()
        raise
def album(args):
    assert 'cpuonly' in args and 'film/atelier/code/album.py' in args
    opt={v.split('=',1)[0]:v.split('=',1)[-1] for v in args}
    until=float(opt.get('until',time.time()+7200))
    directory=lab/'test'/('light_'+opt['w']+'_'+opt['samples'])
    def ready():return len(list(directory.glob('*/[0-9][0-9][0-9][0-9].jpg')))==12
    lock=(lab/'logs'/'serial.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    backoff=0
    while time.time()<until and not (directory/'STOP').is_file():
        if ready():print('COMPLETE 12',flush=True);return 0
        if headroom()<max(3800,float(opt.get('floor',3100))+420) or time.time()<backoff:
            time.sleep(16);continue
        ret=run_one(args,minimum=2550)
        print('CHECKPOINT',ret,'disk MiB',int(headroom()),flush=True)
        if ret not in (0,PRESSURE):return ret
        backoff=time.time()+(65 if ret else 24)
    print('END OF WINDOW',flush=True)
    return 0
if __name__=='__main__':sys.exit(album(sys.argv[1:]))
