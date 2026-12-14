import sys,time,os,fcntl,subprocess
from pathlib import Path
from shoot import app,root,run_one,PRESSURE
choice=sys.argv[1]
job=['film/atelier/code/studio.py','--','load=atelier/source/光影母版.blend','recast','cpuonly','set=8','trim','threads=2']
if choice=='proof':
    job+=['frames=1309','w=3840','mb=0','ext=png','samples=96','threshold=.026','dest=atelier/test/casting','floor=3400','skip','quilt=3','guard=88','tile=05']
elif choice=='model':
    job=['film/atelier/code/bronze_model.py','--','cpuonly']
else:assert choice=='trial'
with (root/'logs'/'serial.lock').open('a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
    args=[app,'-b','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','1','-P']+job
    for n in range(5):
        rc=run_one(args,fp=sys.stdout,cwd=root.parent.parent,minimum=3150)
        if rc!=PRESSURE:break
        print('THERMAL OR DISK YIELD',flush=True);time.sleep(52)
    sys.exit(rc)
