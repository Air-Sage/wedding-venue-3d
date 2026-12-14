"""Re-expose the visible stage metalwork on the finished long take. The same physical
camera, full-size film coordinates, shutter, focus animation, key light and scene.
Every exposure includes a wide border of unchanged material for an alignment test.
"""
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import sys,os,math,time,json,hashlib
sys.path.insert(0,str(LAB/'code'))
from subframe import select,sizepng
def expose_cast(s):
    bm=[o for o in s.objects if o.get('cast_relief') and o.dimensions.z>.5]
    assert len(bm)==1
    logo=bm[0]
    folder=LAB/'test'/'inlay'
    folder.mkdir(parents=True,exist_ok=True)
    r=s.render
    w,h=1920,1080
    r.resolution_x=w;r.resolution_y=h;r.resolution_percentage=100
    r.image_settings.file_format='PNG'
    r.image_settings.color_depth='16';r.image_settings.compression=8
    r.use_motion_blur=True;r.motion_blur_shutter=.42
    s.cycles.samples=48;s.cycles.adaptive_min_samples=12;s.cycles.adaptive_threshold=.039
    s.cycles.denoising_prefilter='ACCURATE'
    assert r.use_persistent_data
    key=hashlib.sha256((LAB/'code'/'cast_bronze.py').read_bytes()).hexdigest()
    def frame_box(f):
        r.use_border=False;r.use_crop_to_border=False
        vs=[]
        for j,t in ((f-1,.75),(f,.25),(f,0.)):
            s.frame_set(j,subframe=t)
            assert s.camera.name.startswith('04')
            for p in logo.bound_box:
                u,v,d=world_to_camera_view(s,s.camera,logo.matrix_world@Vector(p))
                if d>0:vs.append((u*w,(1.-v)*h))
        if not vs:return None
        xa,ya=[min(k) for k in zip(*vs)];xb,yb=[max(k) for k in zip(*vs)]
        # Keep all of the bevel and defocused edge including the travel during shutter.
        a,b=max(0,math.floor(xa-5)),max(0,math.floor(ya-5))
        c,d=min(w,math.ceil(xb+5)),min(h,math.ceil(yb+5))
        if a>=c or b>=d:return None
        return [a,b,c,d],[max(0,a-55),max(0,b-55),min(w,c+55),min(h,d+55)]
    def stamp(file,record):
        work=file.with_suffix('.work')
        work.write_text(json.dumps(record));work.replace(file)
    todo=[int(v) for v in opt['insert'].split(',')]
    assert min(todo)>=540 and max(todo)<=864 and len(set(todo))==len(todo)
    for f in todo:
        if (folder/'STOP').exists() or time.time()>=float(opt.get('until',3e10)) or shutil.disk_usage(folder).free<3_610_000_000:
            print('PAUSED',f,flush=True);break
        receipt=folder/f'{f:04}.json'
        file=folder/f'{f:04}.png'
        if receipt.exists():
            a=json.loads(receipt.read_text())
            if a['hash']==key and (a['bounds'] is None or a['rgb']==hashlib.sha256(file.read_bytes()).hexdigest()):continue
        tick=time.monotonic()
        bounds=frame_box(f)
        if not bounds:
            stamp(receipt,dict(frame=f,bounds=None,hash=key))
            print('OUTSIDE',f,flush=True)
            continue
        inner,extent=bounds
        select(s,extent)
        path=folder/'exposure.png';r.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        assert sizepng(path)==(extent[2]-extent[0],extent[3]-extent[1])
        path.replace(file)
        stamp(receipt,dict(frame=f,bounds=inner,region=extent,hash=key,rgb=hashlib.sha256(file.read_bytes()).hexdigest()))
        print('RELIEF',f,inner,extent,round(time.monotonic()-tick,2),flush=True)
expose_cast(scene)
