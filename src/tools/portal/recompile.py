"""Recreate all 5 web pages in a checkout using its published, sanitized models."""
from pathlib import Path
import subprocess,shutil
from build import ROOT, HERE, fill_pages
def refresh():
    repo=ROOT.parent
    templates=HERE/'pages'
    if not templates.is_dir() or not (repo/'tour/model/venue.json').exists():
        raise SystemExit('Use this command in the public source tree, or run build.py with the private production assets.')
    subprocess.run(['node',str(HERE/'compile_tours.mjs'),str(repo)],cwd=ROOT,check=True)
    shutil.copyfile(HERE/'seal.svg',repo/'assets/seal.svg')
    fill_pages(repo,*[(templates/(p+'.html.in')).read_text() for p in ('cinema','take','lighting')])
    print('Ready',repo)
if __name__=='__main__':refresh()
