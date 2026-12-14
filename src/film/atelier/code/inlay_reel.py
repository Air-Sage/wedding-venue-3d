"""Colour finish the stage insert and produce a verified replacement of reel 4 only."""
import sys,os,json,hashlib,shutil
from reels import inspect,files,digest,encode,check,store,audit,basiccheck,frames,base
from procession import dest as short,export as procession
from inlay import patch
from pathlib import Path
lab=base/'atelier'
review=store/'inlay_inspected.json'
ready=store/'inlay_ready.json'
archive=store/'first_cast'
nextroll=check/'stage_bronze.mp4'
nextqa=check/'stage_bronze'/'checks.json'
receipt=store/'replacement04.json'
def check_sources():
    old=inspect(4,False)
    assert not ready.exists()
    assert all(digest(frames/f'{i:04d}.jpg')==old['files'][str(i)] for i in range(361,865))
    verified=json.loads(review.read_text())
    assert len(verified)==325 and set(verified)=={str(i) for i in range(540,865)}
    for i,v in verified.items():
        raw=patch/f'{int(i):04d}.json'
        assert all(v[k]==v1 for k,v1 in json.loads(raw.read_text()).items())
        if v['bounds'] is not None:assert v['rgb']==digest(raw.with_suffix('.png'))
    return old
def finish():
    old=check_sources()
    os.environ['LIANGCHEN_PROOF_CAST']='yes'
    encode(nextroll,361,864,4,False,True,'atelier/frames',14.5,'slow',2)
    info=audit(nextroll,361,864)
    assert not info['issues'] and len(info['frame_data'])==504
    previous=json.loads(files(4)[2].read_text())['frame_data']
    diff=max(abs(u[1]-v[1]) for u,v in zip(info['frame_data'],previous))
    assert diff<.32,diff
    print('EXPOSURE CHANGE MAX',round(diff,4),flush=True)
    old.update(test=digest(nextqa),rendered=digest(nextroll),insert_sha256=digest(review))
    receipt.write_text(json.dumps(old,indent=1))
def commit():
    doc=check_sources()
    replacement=json.loads(receipt.read_text())
    assert doc['files']==replacement['files']
    assert digest(review)==replacement['insert_sha256']
    assert digest(nextqa)==replacement['test'] and digest(nextroll)==replacement['rendered']
    assert not json.loads(nextqa.read_text())['issues']
    assert not any((check/f'photography_{k:02}.work.mp4').exists() for k in range(1,9))
    basiccheck(nextroll,504)
    current,manifest,qa=files(4)
    archive.mkdir(exist_ok=True)
    for old in [current,manifest,short,store/'procession.json']:
        copy=archive/old.name
        if not copy.exists():os.link(old,copy)
        assert digest(copy)==digest(old)
    if not (archive/qa.parent.name).exists():shutil.copytree(qa.parent,archive/qa.parent.name)
    assert digest(archive/qa.parent.name/qa.name)==doc['test']
    # All backups stay readable while the deliverables are replaced.
    for f in nextqa.parent.iterdir():
        if f.is_file():
            tmp=qa.parent/('work-'+f.name)
            shutil.copy2(f,tmp);tmp.replace(qa.parent/f.name)
    nextroll.replace(current);receipt.replace(manifest)
    inspect(4)
    # Preserve the prior verification receipt even when the short take is remuxed.
    prior=archive/'procession.json'
    if os.path.samefile(store/'procession.json',prior):
        detached=archive/'receipt_copy.json'
        shutil.copyfile(prior,detached);detached.replace(prior)
    procession()
    from one_take import make as screening_short
    screening_short()
    ready.write_text(json.dumps(dict(first=540,last=864,sha256=digest(review),manifest=digest(manifest),video=digest(current))))
    print('CAST REEL READY',digest(short))
if __name__=='__main__':
    if sys.argv[1]=='finish':finish()
    elif sys.argv[1]=='commit':commit()
    else:raise ValueError('expected finish or commit')
