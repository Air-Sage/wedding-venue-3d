"""Simulate opening the finished local gallery under a new name, offline and outside the source directory."""
from pathlib import Path,PurePosixPath
import hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile
base=Path(__file__).resolve().parents[2]
proof=base/'atelier'/'proof'
release=json.loads((proof/'portable.json').read_text())
manifest=json.loads((proof/'release.json').read_text())
zip_path=base/release['archive']
def digest(path):
    with path.open('rb') as fp: return hashlib.file_digest(fp,'sha256').hexdigest()
assert digest(zip_path)==release['sha256']
assert len(release['files'])==18
folder=release['folder']
assert folder=='良辰_婚礼影集/'
node=Path(sys.argv[1]).resolve()
assert node.is_file()
results={'sha256':release['sha256'],'files':len(release['files']),'browsers':[]}
with tempfile.TemporaryDirectory(dir=base/'atelier'/'test',prefix='移动影集 & Film + ') as tmp:
    path=Path(tmp)
    with zipfile.ZipFile(zip_path,'r') as archive:
        assert [folder+n for n in release['files']]==archive.namelist()
        limit=shutil.disk_usage(tmp).free
        for entry in archive.infolist():
            rel=PurePosixPath(entry.filename)
            assert not rel.is_absolute() and '..' not in rel.parts and len(rel.parts)<=3 and entry.filename.startswith(folder)
            key=entry.filename[len(folder):]
            new=path/rel
            assert new.resolve().is_relative_to(path)
            if entry.file_size>100_000_000 and limit<4_050_000_000:
                # Use a CoW clone on APFS when the working disk is nearly full.
                with archive.open(entry) as inp:
                    assert hashlib.file_digest(inp,'sha256').hexdigest()==manifest['files'][key]['sha256']
                subprocess.run(['/bin/cp','-c',str(base/'output'/key),str(new)],check=True)
                results['movie_source']='verified member + CoW'
            else:
                assert Path(archive.extract(entry,tmp))==new
                if entry.file_size>100_000_000:results['movie_source']='extracted member'
            if key=='请先读我.txt':
                note=new.read_text(encoding='utf-8-sig')
                assert '三处布景' in note and '60 秒' in note
            else:
                assert digest(new)==manifest['files'][key]['sha256']
    moved=path/'场地预演 01 # 香槟色'
    (path/folder).rename(moved)
    print('OFFLINE CONTENT',results,flush=True)
    # No link to the source directory is available to the browser.
    tests=[base/'code'/'test_screening.mjs',base/'atelier'/'code'/'lightcheck.mjs']
    for script in tests:
        child=subprocess.run([node,script],cwd=path,env={**os.environ,'WEDDING_SCREENING_DIR':str(moved)},text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=115)
        print(child.stdout,flush=True)
        assert child.returncode==0 and 'BROWSER PROBLEMS []' in child.stdout,script
        results['browsers'].append(script.name)
assert not path.exists()
results['removed_test_directory']=True
(proof/'portable_smoke.json').write_text(json.dumps(results,ensure_ascii=False,indent=1))
print('RELOCATED ARCHIVE PASSED')
