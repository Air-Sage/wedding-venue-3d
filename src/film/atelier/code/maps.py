"""Get CC0 measured surface scans used in this set. Check each package's digest."""
import sys,json,subprocess,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[1]
def get(url,path,md5=None):
    if path.exists() and (md5 is None or hashlib.md5(path.read_bytes()).hexdigest()==md5):return
    cmd=['curl','--max-time','55','--retry','2','--retry-delay','1','-fLsS','-A','WeddingVenueBlender/1.0',url,'-o',str(path)]
    subprocess.check_call(cmd)
    if md5:assert hashlib.md5(path.read_bytes()).hexdigest()==md5
def batch(a):
    k,what=a
    f=root/'refs'/(k+'.json')
    get('https://api.polyhaven.com/files/'+k,f)
    data=json.loads(f.read_text())
    for code in what.split():
        field,n,suf=code.split('_') if code.startswith('hdri') else (code,'1k','jpg')
        if field not in data or '1k' not in data[field] or suf not in data[field][n]:print('skip',k,field);continue
        a=data[field][n][suf]
        path=root/'tex'/(k+'_'+field+'.'+suf)
        get(a['url'],path,a['md5'])
        print(path.name,path.stat().st_size,flush=True)
items={'velour_velvet':'Diffuse Rough nor_gl','crepe_satin':'Diffuse Rough nor_gl','quatrefoil_jacquard_fabric':'Diffuse Rough nor_gl','rough_linen':'Diffuse nor_gl','smoked_walnut_veneer':'Diffuse Rough nor_gl','rosewood_veneer_02':'Diffuse Rough nor_gl','white_plaster_02':'Diffuse Rough nor_gl','marble_01':'Diffuse Rough nor_gl','bryanston_park_sunrise':'hdri_2k_hdr'}
with ThreadPoolExecutor(max_workers=3) as t:list(t.map(batch,items.items()))
