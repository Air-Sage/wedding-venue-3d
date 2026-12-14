"""Publish a checked casting test. Preserve the exact earlier source, tile and receipt."""
from pathlib import Path
import json,hashlib,fcntl,os
lab=Path(__file__).resolve().parents[1]
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    proof=lab/'proof';test=lab/'test'
    target=lab.parent/'output'/'良辰_摄影版_可调光.blend'
    candidate=proof/'琢金_摄影版.blend'
    old=lab/'source'/'摄影版_组合笔画.blend'
    oldstamp=proof/'smart_lights_precast.json'
    receipt=proof/'smart_lights.json'
    stamp=proof/'bronze_ready.json'
    assert not stamp.exists() and (lab/'frames'/'STOP').is_file() and (test/'exposures'/'STOP').is_file()
    oldsha='e025f79d028294eb753b13bffd3af288affa6e501d1a608da98e5e67b294380a'
    doc=json.loads(receipt.read_text())
    assert oldsha==doc['sha256']==digest(target)
    assert candidate.stat().st_size>95_000_000
    newsha=digest(candidate)
    log=(lab/'logs'/'cast_model.log').read_text()
    for phrase in ['FINAL CAST VERIFIED '+newsha,'DIMMERS 374 working','PACKED','READY 3136 values verified with scripts disabled']:
        assert phrase in log,phrase
    assert log.count('FINISHED BEVEL')==4 and 'Traceback' not in log
    tile=(test/'exposures'/'1309_3840_96_3_88'/'1309_05.png')
    prev=proof/'plaque_original05.png'
    update=test/'casting'/'1309_05.png'
    info=json.loads((proof/'plaque_qc.json').read_text())
    assert info['before']==digest(tile) and info['after']==digest(update) and info['validated']
    assert 'SUBFRAME 1309_05.png' in (lab/'logs'/'cast_proof.log').read_text()
    for f,backup in [(target,old),(receipt,oldstamp),(tile,prev)]:
        if not backup.exists():os.link(f,backup)
        assert digest(f)==digest(backup)
    doc['precast_sha256']=oldsha
    doc['sha256']=newsha
    doc['cast_passes']=4
    tmp=receipt.with_suffix('.fresh.json')
    tmp.write_text(json.dumps(doc,ensure_ascii=False,indent=1))
    tmp2=tile.with_suffix('.fresh.png');os.link(update,tmp2)
    assert digest(target)==oldsha and digest(receipt)==digest(oldstamp)
    candidate.replace(target)
    tmp.replace(receipt)
    tmp2.replace(tile)
    assert digest(target)==newsha and digest(tile)==info['after']
    stamp.write_text(json.dumps({'mesh':digest(lab/'code'/'cast_bronze.py'),'base':digest(lab/'source'/'光影母版.blend'),'package':newsha,'center':info},indent=1))
    print('COMMITTED',newsha,info['after'])
if __name__=='__main__':
    with (lab/'logs'/'serial.lock').open('a') as locker:
        fcntl.flock(locker,fcntl.LOCK_EX|fcntl.LOCK_NB);main()
