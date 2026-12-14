from pathlib import Path
from shoot import app,root,run_one,PRESSURE,resources
import fcntl,sys,argparse,hashlib,time,json
p=argparse.ArgumentParser()
p.add_argument('--frames',default='');p.add_argument('--gpu',action='store_true')
p.add_argument('--until',type=float,required=True)
args=p.parse_args()
folder=root/'test'/'inlay'
folder.mkdir(exist_ok=True)
seq=list(map(int,args.frames.split(','))) if args.frames else list(range(540,865))
assert (root/'proof'/'bronze_ready.json').is_file()
stamp=json.loads((root/'proof'/'bronze_ready.json').read_text())
assert stamp['mesh']==hashlib.sha256((root/'code'/'cast_bronze.py').read_bytes()).hexdigest()
def pending():return [f for f in seq if not (folder/f'{f:04}.json').exists()]
th='4' if args.gpu else '2'
with (root/'logs'/'serial.lock').open('a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
    while pending():
        if time.time()>=args.until or (folder/'STOP').exists():break
        if resources()[0]<4100:time.sleep(18);continue
        task=pending()
        cli=[app,'-b','--factory-startup','--disable-autoexec','-t',th,'--python-exit-code','1','-P','film/atelier/code/studio.py','--',
             'load=atelier/source/光影母版.blend','set=4','trim','threads='+th,'metalrt=ON' if args.gpu else 'cpuonly',
             'until='+str(args.until),'insert='+','.join(map(str,task))]
        rc=run_one(cli,fp=sys.stdout,cwd=root.parent.parent,minimum=3100)
        print('RECAP',rc,'left',len(pending()),flush=True)
        if rc==PRESSURE:time.sleep(53);continue
        if rc!=0:sys.exit(rc)
        if len(pending())>=len(task):break
    print('METALWORK REMAINING',len(pending()),flush=True)
