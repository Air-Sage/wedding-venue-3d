"""Timings from the actual rail and materials. Pause between completed takes exclusively."""
from pathlib import Path
import sys,subprocess as sp,shutil,os,time,datetime,statistics,json
import shoot
root=shoot.root
fl=shoot.fl
def msg(*s):
    print(datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S'),*s,flush=True)
def survey(sets,devices,w,spp,threads,thresh):
    # Use hold already set on the serial worker before this test.
    assert (fl/'HOLD').exists()
    limit=time.monotonic()+2100
    while time.monotonic()<limit:
        if (fl/'STOP').exists():raise InterruptedError
        logs=(root/'logs'/'shoot.log').read_text().splitlines()
        if 'WAIT ' in logs[-1] and shoot.valid(108):break
        time.sleep(5)
    else:raise TimeoutError('take still active')
    msg('Exclusive test',sets,devices,w,spp,threads,thresh)
    for shot in sets:
        samples={2:'217,218',4:'695,696'}[shot]
        for i,device in enumerate(devices):
            free,vm=shoot.resources()
            if (fl/'STOP').exists() or not (fl/'HOLD').exists() or free<2500:raise InterruptedError('test ending')
            tag='b%02d_%d_'%(shot,i)+device
            dest=root/'test'/tag
            args=[shoot.app,'-b','--factory-startup','-t',str(threads),'--python-exit-code','1','-P','film/atelier/code/studio.py','--',
                 'load=atelier/source/光影母版.blend','frames='+samples,'w='+str(w),'dest=atelier/test/'+tag,'quality=97','floor=1400','master',
                 'grid='+','.join([str(spp)]*8),'threshold='+str(thresh),'min=9','set='+str(shot),'trim','metalrt=ON','threads='+str(threads),'fast',device]
            log=root/'logs'/(tag+'.log')
            msg('START',tag,free)
            start=time.monotonic()
            with log.open('w') as fp:
                code=sp.run(args,cwd=root.parent.parent,stdout=fp,stderr=sp.STDOUT,timeout=420).returncode
            rows=log.read_text().splitlines()
            times=[float(r.split()[-4]) for r in rows if r.startswith('FRAME ')]
            msg('END',tag,round(time.monotonic()-start,2),code,times)
            if code or len(times)!=2:msg('INSPECT',str(log));continue
if __name__=='__main__':
    try:
        survey([2],['metal','hybrid','cpuonly','hybrid','metal'],1152,24,7,.055)
    except BaseException as e:
        msg('Test ended',e)
        if (fl/'HOLD').exists():(fl/'HOLD').unlink()
        raise
    msg('COMPLETE')
