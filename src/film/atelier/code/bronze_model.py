import bpy,sys,hashlib,json
from pathlib import Path
code=Path(__file__).resolve().parent
exec(compile((code/'atmospheres.py').read_text(),'atmospheres.py','exec'),globals())
copy=lab/'proof'/'琢金_摄影版.blend'
digest=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert digest(published)==json.loads((lab/'proof'/'smart_lights.json').read_text())['sha256']
s=openfile(published)
assert not any(ob.get('cast_relief',False) for ob in bpy.data.objects)
exec(compile((code/'cast_bronze.py').read_text(),'cast_bronze.py','exec'),globals())
s.frame_set(1);bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(copy),compress=True,relative_remap=False)
test()
assert len([x for x in bpy.data.objects if x.get('cast_relief',False)])==4
print('FINAL CAST VERIFIED',digest(copy),flush=True)
