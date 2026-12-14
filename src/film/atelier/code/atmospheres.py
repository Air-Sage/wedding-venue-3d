"""An additive grouped lighting trim. All arithmetic is native Blender simple expressions."""
from pathlib import Path
import json,hashlib,shutil
exec(compile((Path(__file__).with_name('native.py')).read_text(),'native.py','exec'),globals())
from math import isclose
profile=json.loads((lab/'code'/'atmospheres.json').read_text())
assert [key[3:] for key in groups]==profile['areas']
master=profile['key']
assert len(master.encode())<=63
def exposure(i,amount):
    return max(-amount,0.)*profile['scenes'][0]['gain'][i]+max(amount,0.)*profile['scenes'][2]['gain'][i]
def curves(s):
    for item in bpy.data.lights:
        yield item, item.animation_data.drivers[0],item,'exposure'
    for item in [s.world]+list(bpy.data.materials):
        ng=item.node_tree
        if not ng or not ng.animation_data:continue
        for f in ng.animation_data.drivers:
            if 'EV · ' in f.data_path:yield ng,f,ng,f.data_path
def find_zone(dr):
    src=dr.variables[0].targets[0]
    assert src.id.name==ctrl and src.data_path.startswith('["')
    return groups.index(src.data_path[2:-2])
def upgrade():
    assert hashlib.sha256(published.read_bytes()).hexdigest()=='c45817024442c0c74d1559502c4e616a8afe210466444f4a14c90b57a2b7495d'
    s=openfile(published)
    panel=bpy.data.objects[ctrl]
    assert master not in panel
    panel[master]=0.0
    panel.id_properties_ui(master).update(default=0.,min=-1.,max=1.,soft_min=-1.,soft_max=1.,precision=2,
      description='-1 明窗迎宾，0 香槟仪式，+1 暖烛晚宴。拖到中间任意位置可混合两种光线，再用 01 至 10 分区微调。')
    stats=collections.Counter()
    for owner,f,item,p in curves(s):
        d=f.driver
        assert d.type=='SUM' and len(d.variables)==1
        i=find_zone(d)
        d.variables[0].name='trim'
        v=d.variables.new();v.name='mood';v.type='SINGLE_PROP'
        t=v.targets[0];t.id_type='OBJECT';t.id=panel;t.data_path='["'+master+'"]'
        d.type='SCRIPTED'
        d.expression=f'trim + max(-mood,0.0)*({exposure(i,-1)}) + max(mood,0.0)*({exposure(i,1)})'
        assert d.is_simple_expression,(p,d.expression)
        stats[i]+=1
    print('CONNECTED',stats,sum(stats.values()),flush=True)
    assert len(stats)==10 and sum(stats.values())==392
    desc=bpy.data.texts['00_影片说明'];original=desc.as_string()
    desc.clear()
    desc.write(original.replace('十个分区的默认值均为 0。','「00 氛围」是总控，拖到 -1 为明窗迎宾，0 为成片的香槟仪式，+1 为暖烛晚宴。中间值可连续调节。\\n01 至 10 在当前氛围上微调，十个分区的默认值均为 0。'.replace('\\n','\n')))
    s.frame_set(1);bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(copy),compress=True,relative_remap=False)
    print('CREATED',copy,flush=True)
def test():
    verify(copy)
    s=openfile(copy)
    panel=bpy.data.objects[ctrl]
    assert panel[master]==0. and all(panel[k]==0. for k in groups)
    checks=0
    for f,amt in [(109,-1.),(217,-.25),(373,.5),(1001,1.),(1309,-1.),(1309,0.),(1309,1.),(1440,0.)]:
        panel[master]=amt
        for i,k in enumerate(groups):panel[k]=i*.125 if f in (373,1001) else 0.
        panel.update_tag()
        s.frame_set(f);bpy.context.view_layer.update()
        n=0
        for owner,fc,item,p in curves(s):
            d=fc.driver
            assert d.is_simple_expression and d.is_valid and fc.is_valid,(owner.name,p,d.expression)
            i=find_zone(d)
            target=panel[groups[i]]+exposure(i,amt)
            actual=item.path_resolve(p)
            assert abs(target-actual)<.0001,(owner.name,p,target,actual)
            n+=1
        assert n==392,n
        checks+=n
        print('TEST',f,amt,n,'values exact',flush=True)
    print('READY',checks,'values verified with scripts disabled',flush=True)
copy=lab/'proof'/'光线样本.blend'
if 'pack' in opt:upgrade()
if 'audit' in opt:test()
