"""Read-only access to a processed take that the film encoder has already checked.
A receipt is valid only with the matching movie, exposure hashes and successful QA.
"""
from pathlib import Path
import json,hashlib,functools
LAB=Path(__file__).resolve().parents[1]
def digest(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
@functools.cache
def checked_frames():
    numbers=set()
    for flag in sorted((LAB/'proof').glob('checked_*.json')):
        record=json.loads(flag.read_text())
        name='photography_%02d'%record['k']
        clip=LAB.parent/'check'/(name+'.mp4')
        checks=LAB.parent/'check'/name/'checks.json'
        meta=LAB/'proof'/(name+'.json')
        assert digest(meta)==record['manifest']
        info=json.loads(meta.read_text());qa=json.loads(checks.read_text())
        assert not qa['issues'] and len(qa['frame_data'])==info['last']-info['first']+1
        assert digest(clip)==info['rendered'] and digest(checks)==info['test']
        assert set(int(s) for s in info['files'])==set(range(info['first'],info['last']+1))
        numbers.update(int(s) for s in info['files'])
    return numbers
