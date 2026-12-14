"""Progress report for the serial photography run."""
from pathlib import Path
from datetime import datetime,timedelta,timezone
from statistics import mean,median
import shutil,sys
p=Path(__file__).resolve().parents[1]
stamp=datetime.now(timezone.utc)
# The planned release to the next local graphics job is 07:00 Sydney.
deadline=datetime(2026,12,13,20,0,0,tzinfo=timezone.utc)
timeline=[(1,108),(109,252),(253,360),(361,504),(505,630),(631,756),(757,864),(865,972),(973,1080),(1081,1224),(1225,1332),(1333,1440)]
remain=deadline-stamp
print(stamp.strftime('%d %H:%M:%S UTC'),'headroom',round(shutil.disk_usage(p).free/1073741824,2),'GiB | to handoff',str(remain).split('.')[0])
profiles=[]
allrows={}
for i,(a,b) in enumerate(timeline,1):
    target=p/'logs'/f'take-{i:02d}.log'
    if not target.exists():continue
    latest_target=target
    rows={int(row.split()[1]):float(row.split()[-4]) for row in target.read_text().splitlines() if row.startswith('FRAME ')}
    if rows:
        allrows.update(rows)
        times=list(rows.values())
        profiles.append((i,len(rows),b-a+1,mean(times),median(times)))
last=max(allrows) if allrows else 0
if last:
    print('render',last,'/',1440,round(last/14.4,1),'% ·',round(last/24,2),'s of film | log age',round(stamp.timestamp()-latest_target.stat().st_mtime),'s')
    recent=list(allrows.values())
    prints=max(0,10-len(list((p/'proof').glob('plate_[0-9]*.json'))))
    print('mean last 10/30/90/all',*[round(mean(recent[-n:]),2) for n in (10,30,90,1440)],'· per frame budget after reserving', prints,'photos',round((remain.total_seconds()-420*prints-300)/max(1,1440-last),2),'s')
    print('projections at last 90 and 30 mean',*[ (stamp+timedelta(seconds=(1440-last)*mean(recent[-n:]))).strftime('%d %H:%M') for n in (90,30)])
    for i,n,c,mu,med in profiles if '--all' in sys.argv else profiles[-2:]:print('batch %02d %d/%d, mean %.1f median %.1f'%(i,n,c,mu,med))
print((p/'logs'/'shoot.log').read_text().splitlines()[-1])
