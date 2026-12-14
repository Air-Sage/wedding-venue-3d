"""Export editable source from a strict list of text formats with generic signage."""
import re,shutil
from pathlib import Path
PATTERNS = (
    'scripts/*.py','lighting.json','build.sh',
    'tools/*.mjs','tools/*.cjs','tools/make_sheets*.sh','tools/package*.json',
    'tools/portal/*.py','tools/portal/*.mjs','tools/portal/*.js','tools/portal/*.css',
    'tools/portal/*.cjs','tools/portal/*.svg','tools/portal/*.sh','tools/portal/*.md',
    'web/index.html','web/serve.mjs','webgl/src/*.js','webgl/src/*.html','webgl/serve.mjs',
    'film/requirements-post.txt','film/source/*.py','film/source/lights.json','film/atelier/source/*.py',
    'film/code/*.py','film/code/*.html','film/code/*.mjs','film/atelier/code/*.py',
    'film/atelier/code/*.json','film/atelier/code/*.html','film/atelier/code/*.mjs',
)
FORBIDDEN=re.compile(r'(/Users/[A-Za-z0-9_-]+/|\.feishu\.cn/|\.larksuite\.com/|\.claude\.ai/|draft_[a-f0-9]{6,}_folder|(?:ghp|gho|ghs)_[a-zA-Z0-9]{30,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY)')
def public_text(p,s):
    if p.name=='wedding_decor.py':
        s=re.sub(r"^text3d\('(?:留影区_字母|签到牌_(?:姓名|日期)).*$",'',s,flags=re.M)
    if FORBIDDEN.search(s):raise ValueError('Private content in '+str(p))
    return '\n'.join(x.rstrip() for x in s.split('\n')).rstrip()+'\n'
def publish_source(root,dest):
    public=dest/'src'
    written=set()
    for pattern in PATTERNS:
        for p in sorted(root.glob(pattern)):
            if p.name in ('fx_text.cjs',) or not p.is_file() or p.is_symlink() or p.name.startswith('.'):continue
            target=public/p.relative_to(root)
            target.parent.mkdir(exist_ok=True,parents=True)
            target.write_text(public_text(p,p.read_text()))
            written.add(target)
    for p in public.rglob('*'):
        if p.is_file() and p not in written and not p.name.endswith('.html.in') and not any(k in p.parts for k in ('__pycache__','node_modules')) and p.name!='.DS_Store':
            raise ValueError('Unexpected file in source tree: '+str(p))
    shutil.copyfile(root/'tools/portal/SITE.md',dest/'README.md')
    (dest/'.gitignore').write_text('.DS_Store\n__pycache__/\n*.py[cod]\nnode_modules/\n*.log\n*.blend*\n*.env\n*.env.*\n')
    print('Exported',len(written),'source files')
