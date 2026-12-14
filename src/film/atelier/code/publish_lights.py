from pathlib import Path
import json,hashlib,os,time,sys
lab=Path(__file__).resolve().parents[1]
prof=lab/'code'/'atmospheres.json'
look=lab/'proof'/'光线样本.blend'
pub=lab.parent/'output'/'良辰_摄影版_可调光.blend'
backup=lab/'source'/'摄影版_仅手动分区.blend'
expected='c45817024442c0c74d1559502c4e616a8afe210466444f4a14c90b57a2b7495d'
record=lab/'proof'/'smart_lights.json'
log=lab/'logs'/('moodpack.log' if len(sys.argv)==1 else sys.argv[1]+'.log')
def digest(p):
    with p.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def main():
    assert look.is_file() and look.stat().st_size>95_000_000
    text=log.read_text()
    assert 'VERIFIED' in text and 'READY 3136 values verified with scripts disabled' in text
    assert 'DIMMERS 374 working' in text and 'Traceback' not in text
    assert log.stat().st_mtime>=look.stat().st_mtime
    assert prof.stat().st_mtime<=look.stat().st_mtime
    assert digest(pub)==expected,'Current file changed in the meantime. Keep both.'
    sha=digest(look)
    data={'sha256':sha,'retained_original':expected,'dimmers':374,'other_emitters':18,'checks':3136,'notes':json.loads(prof.read_text())}
    if not backup.exists():os.link(pub,backup)
    assert digest(backup)==expected
    look.replace(pub)
    assert digest(pub)==sha
    record.write_text(json.dumps(data,ensure_ascii=False,indent=1))
    print('LIGHTS READY',pub,pub.stat().st_size,sha)
if __name__=='__main__':main()
