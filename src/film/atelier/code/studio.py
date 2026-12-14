"""Golden Hour. Blender 5.3 production runner. All paths are relative to the film directory."""
import bpy, sys, time, json, os, traceback, math, collections, shutil
from pathlib import Path
from mathutils import Vector, Quaternion
from math import cos, sin, pi, radians, sqrt
LAB=Path(__file__).resolve().parents[1]
FILM=LAB.parent
PROJECT=FILM.parent
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
opt={s.split('=',1)[0]:s.split('=',1)[-1] for s in args}
def exec_film(f):
    p=LAB/f
    if not p.is_file():p=FILM/f
    exec(compile(p.read_text(),str(p),'exec'),globals())

def omit_entrance(ps):
    return [p for p in ps if not (p[0]=='box' and abs((p[2]+p[5])/2+22.75)<0.93)]

def make_instances(inst):
    # Keep a cloud of editable points per species, size and rotation stored as attributes.
    groups=collections.defaultdict(list)
    for key,pos,norm,size,spin,group in inst:
        group=group or ('01 · 留影花艺' if pos.x>12 else '02 · 签到花艺' if pos.x>7.1 else '03 · 花门与席间' if pos.y<-13.8 else '04 · 舞台与花径')
        q=Vector((0,0,1)).rotation_difference(norm)@Quaternion((0,0,1),spin)
        groups[group,key].append((pos,tuple(q.to_euler('XYZ')),size))
    cols={}; modgroups={}
    for (tag,key),samples in groups.items():
        if tag not in cols:
            col=bpy.data.collections.new(tag); C_FLW.children.link(col); cols[tag]=col
        if key not in modgroups:
            nt=bpy.data.node_groups.new('花房 · '+key,'GeometryNodeTree')
            nt.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
            nt.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
            n=nt.nodes.new; link=nt.links.new
            inp=n('NodeGroupInput'); inp.location=(-580,300)
            out=n('NodeGroupOutput'); out.location=(260,250)
            obj=n('GeometryNodeObjectInfo'); obj.location=(-550,140)
            obj.inputs['Object'].default_value=bpy.data.objects['proto_'+key]
            obj.transform_space='ORIGINAL'; obj.inputs['As Instance'].default_value=False
            ins=n('GeometryNodeInstanceOnPoints'); ins.location=(-10,270)
            link(inp.outputs[0],ins.inputs['Points']); link(obj.outputs['Geometry'],ins.inputs['Instance'])
            for i,(attr,typ,dst) in enumerate([('inclination','FLOAT_VECTOR','Rotation'),('diameter','FLOAT','Scale')]):
                a=n('GeometryNodeInputNamedAttribute'); a.data_type=typ; a.inputs['Name'].default_value=attr
                a.location=(-270,-20-200*i); link(a.outputs['Attribute'],ins.inputs[dst])
            link(ins.outputs[0],out.inputs[0])
            modgroups[key]=nt
        me=bpy.data.meshes.new(key+' · 排布'); me.from_pydata([p for p,r,d in samples],[],[])
        rot=me.attributes.new('inclination','FLOAT_VECTOR','POINT')
        rot.data.foreach_set('vector',[x for p,r,d in samples for x in r])
        diam=me.attributes.new('diameter','FLOAT','POINT'); diam.data.foreach_set('value',[d for p,r,d in samples])
        me.update()
        ob=bpy.data.objects.new(key+' · '+tag,me); cols[tag].objects.link(ob)
        ob.modifiers.new('花材实例','NODES').node_group=modgroups[key]
    C_PROTO.hide_render=C_PROTO.hide_viewport=True

def gpu():
    if 'cpuonly' in opt:
        scene.cycles.device='CPU'
        print('RENDERER CPU only',flush=True)
        return
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='METAL'; p.get_devices()
    # Optional hybrid benchmark for a shared GPU. Production stays on the same device per shot.
    for dev in p.devices:dev.use=(dev.type=='METAL') or (dev.type=='CPU' and 'hybrid' in opt)
    print('RENDERER',[(d.type,d.use) for d in p.devices],flush=True)
    if not any(dev.use for dev in p.devices): raise RuntimeError('Metal device unavailable')
    scene.cycles.device='CPU' if 'cpuonly' in opt else 'GPU'

def configure():
    s=scene; r=s.render; c=s.cycles
    r.engine='CYCLES'; gpu()
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.denoising_prefilter='ACCURATE'; c.denoising_use_gpu=False
    c.max_bounces=4;c.glossy_bounces=3;c.diffuse_bounces=2;c.transmission_bounces=3
    c.transparent_max_bounces=8;c.volume_bounces=0;c.blur_glossy=0.9
    c.caustics_reflective=c.caustics_refractive=False
    c.use_light_tree=True;c.sample_clamp_indirect=3.0;c.sample_clamp_direct=24
    c.samples=32;c.use_adaptive_sampling=True;c.adaptive_threshold=0.035;c.adaptive_min_samples=8
    c.use_animated_seed=False;c.seed=22;c.use_auto_tile=False
    r.use_persistent_data=True; r.use_motion_blur=True;r.motion_blur_shutter=0.42
    r.fps=24;r.fps_base=1.0;r.resolution_percentage=100;r.resolution_x=1920;r.resolution_y=1080
    r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGB';r.image_settings.color_depth='8'
    r.image_settings.compression=18; r.filepath='//render/'
    s.frame_start=1;s.frame_end=1440;s.frame_set(1)
    s.world=bpy.data.worlds.new('蓝调时分')
    try:s.world.use_nodes=True
    except:pass
    bg=s.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.30,.38,.64,1);bg.inputs['Strength'].default_value=.34
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=-.05

def render_frames():
    s=scene; r=s.render; c=s.cycles
    dest=FILM/opt.get('dest','tests/bench')
    dest.mkdir(parents=True,exist_ok=True)
    w=int(opt.get('w','768'));h=int(opt.get('h',round(w*9/16)))
    r.resolution_x=w;r.resolution_y=h;c.samples=int(opt.get('samples','8'))
    c.adaptive_min_samples=min(10,c.samples)
    c.adaptive_threshold=float(opt.get('threshold','.045'))
    r.use_motion_blur=opt.get('mb','1')!='0'
    r.motion_blur_shutter=float(opt.get('shutter','0.42'))
    ext=opt.get('ext','jpg')
    if ext=='jpg':
        r.image_settings.file_format='JPEG';r.image_settings.quality=int(opt.get('quality','98'))
    if ext=='png':
        r.image_settings.file_format='PNG';r.image_settings.compression=12
    fl=[]
    for st in opt['frames'].split(','):
        if '-' in st:
            limits=[int(num) for num in st.split('-')]
            fl.extend(range(limits[0],limits[1]+1,limits[2] if len(limits)>2 else 1))
        else:fl.append(int(st))
    started=time.monotonic()
    for seq,f in enumerate(fl):
        if (dest/'STOP').exists():print('CHECKPOINT',flush=True);break
        fp=dest/('%04d.%s'%(f,ext))
        if fp.is_file() and 'skip' in opt: continue
        if shutil.disk_usage(dest).free < int(opt.get('floor','1150'))*1048576:
            print('LOW_DISK_STOP',flush=True);break
        t=time.monotonic();s.frame_set(f)
        if 'quilt' in opt:
            exec_film('code/subframe.py')
            expose(s,f,dest,int(opt['quilt']),int(opt.get('guard',96)),int(opt.get('floor',1150)))
            continue
        tmp=dest/('work-%04d.%s'%(f,ext))
        r.filepath=str(tmp)
        if 'master' in opt:
            which=next(m for m in sorted(s.timeline_markers,key=lambda m:m.frame,reverse=True) if m.frame<=f)
            if s.camera.name!=which.camera.name:raise RuntimeError(f'Camera selection error on frame {f}')
            req=min(1440,max(1,f))
            keys=opt.get('grid','28,26,26,24,30,24,24,28').split(',')
            c.samples=int(keys[int(s.camera.name[:2])-1])
            c.adaptive_min_samples=int(opt.get('min','8'))
            c.adaptive_threshold=float(opt.get('threshold','.054'))
        if 'strips' in opt:
            if 'shutter_strip' not in globals():
                sys.path.insert(0,str(LAB/'code'))
                exec_film('code/shutter_strip.py')
            shutter_strip(s,tmp,int(opt['strips']),int(opt.get('margin',56)))
        else:
            bpy.ops.render.render(write_still=True)
        if not tmp.is_file() or tmp.stat().st_size<1024:raise RuntimeError(str(tmp)+' not saved')
        tmp.replace(fp)
        print('FRAME',f,s.camera.name,seq+1,'/',len(fl),round(time.monotonic()-t,2),'s',round(time.monotonic()-started,1),'elapsed',flush=True)
if 'load' in opt:
    bpy.ops.wm.open_mainfile(filepath=str(FILM/opt['load']))
    scene=bpy.context.scene;gpu()
else:
    exec_film('source/venue.py');exec_film('source/decor.py')
    exec_film('code/art.py');configure()
    for layer in ['interior','dusk','surfaces','touch','photo_light','practicals','finishing']:
        if (LAB/'code'/(layer+'.py')).exists():
            exec_film('code/'+layer+'.py')
            print('APPLIED',layer,flush=True)

    exec_film('code/camera.py')
    print('BUILT',len(bpy.data.objects),'objects',flush=True)
    scene.name='良辰 · 暮光花园'
    scene.render.use_sequencer=False
    scene['制片']= '60 秒 · 24 fps · 8 段虚拟运镜 · 四号门入场'
    scene['推定尺寸']='宴会厅约 14 × 26 m，前厅宽约 8 m。入口与桌位按方案推定。'
    scene['策划尺寸']='留影区 5 × 3 m，T 台 2 × 10 m'
    scene['影片布置']='14 桌 · 双环与金线 · 烟粉香槟 · 飘带星幕'
    note=bpy.data.texts.new('00_影片说明')
    note.write('良辰  /  THE WEDDING\n\n镜头按标记自动切换。1 至 1440 帧，24 fps，1920 × 1080。\n四号门长镜头为第 361 至 864 帧，601 帧穿过花门，697 帧接近 T 台。\n舞台中轴构图可跳至 1387 帧。\n\n布景为设计提案，尺寸按照片推算。保留 2 × 10 m T 台和 3 × 5 m 留影区。\n每种花材按区域分组，点云属性 diameter 和 inclination 控制尺寸与角度。\n仪式照明在最后一个镜头逐段淡入。可用时间轴预览。\n\n工程为原始 Cycles 渲染，影片成片另加剪辑调色、微光、音乐及淡入淡出。\n')
    if 'proof' in opt:exec_film('code/proof.py')
    if 'save' in opt:
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(FILM/opt['save']),compress=True)
if 'hallonly' in opt:
    # The aperture to the foyer is well behind camera in the second half of this take.
    assert int(opt['set'])==4 and int(opt['frames'].split(',')[0])>=630
    opt['set']='8'
if 'recast' in opt or ('load' in opt and (LAB/'proof'/'bronze_ready.json').is_file()):
    exec_film('code/cast_bronze.py')
if 'set' in opt:exec_film('code/partition.py')
if 'insert' in opt:exec_film('code/relief_exposure.py')
elif 'frames' in opt:render_frames()
