"""Load only the sets visible on the selected rail during a batch. The camera master and the editable .blend retain the entire space."""
def partition(shot):
    def extents(ob):
        b=ob.bound_box;m=ob.matrix_world
        verts=[m@Vector(v) for v in b]
        return tuple(min(t[k] for t in verts) for k in range(3)),tuple(max(t[k] for t in verts) for k in range(3))
    scene.frame_set({1:37,2:217,3:253,4:485,5:919,6:1001,7:1165,8:1360}.get(shot,1))
    scene.world.cycles.sampling_method='NONE'
    count=0
    keep=[]
    def outside(obj):
        name=obj.name
        if obj.type not in ('MESH','LIGHT','CURVE','FONT'):return False
        if name.startswith('proto_'):return False
        if obj.type=='LIGHT':
            x,y,z=obj.location
            if shot in (1,2) and x<4.49:return True
            if shot==3 and x<1.91:return True
            if shot in (5,6,7,8) and x>10.53:return True
            if shot==5 and y< -19.25:return True
            return False
        if name.startswith(('戒台 · ','戒枕 · ','定情 · ','珠冠 · ')) and shot not in (1,3,4):return True
        if obj.hide_render:return False
        if obj.type=='MESH' and obj.data.attributes.get('diameter'):
            mins=tuple(min(v.co[i] for v in obj.data.vertices) for i in range(3))
            maxs=tuple(max(v.co[i] for v in obj.data.vertices) for i in range(3))
        else:mins,maxs=extents(obj)
        # Keep enclosing walls and all objects intersecting the lit set.
        if shot in (1,2,3):
            if name.startswith(('庭院 · ','酒店吊灯 · ')):return True
            if maxs[0]<5.72 and mins[0]>-6.93:return True
            if maxs[0]<0 and mins[0]<-7.53:return True
        if shot in (5,6,7,8):
            if mins[0]>10.68 or mins[0]>7.338 and (mins[1]>-21.464 or maxs[1]<-26.23):return True
            if shot==5 and maxs[1]<-20 and mins[1]>-25.6:return True
        return False
    discard=[ob for ob in list(scene.objects) if outside(ob)]
    if 'load' in opt and 'trim' in opt:
        # Render-session copy only. No load-time edits are written back to the camera file.
        bpy.data.batch_remove(ids=discard)
        bpy.data.orphans_purge(do_recursive=True)
    else:
        for ob in discard:ob.hide_render=True
    print('Partition for',shot,'omitting',len(discard),'distant objects.',flush=True)
    if shot in (1,2,3):
        # No transmission through layers of stemware. The diamond still gets the full optical path.
        scene.cycles.transmission_bounces=8 if shot==1 else 4
        scene.cycles.max_bounces=9 if shot==1 else 5
    elif shot!=5:
        scene.cycles.max_bounces=6
        scene.cycles.transmission_bounces=5
    # The lights and doors on the continuous fourth shot are never culled across a batch boundary.
partition(int(opt['set']))
if 'fast' in opt:
    scene.cycles.denoising_prefilter='FAST'
if 'gpud' in opt:scene.cycles.denoising_use_gpu=True
if 'block' in opt:
    scene.cycles.use_auto_tile=True
    if hasattr(scene.cycles,'tile_size'):scene.cycles.tile_size=int(opt['block'])
    print('BOUNDED TILES',getattr(scene.cycles,'tile_size',None),flush=True)
if 'metalrt' in opt:bpy.context.preferences.addons['cycles'].preferences.metalrt=opt['metalrt']
if 'simple' in opt:
    scene.render.use_simplify=True
    scene.cycles.texture_limit_render='1024'
if 'threads' in opt:
    scene.render.threads_mode='FIXED';scene.render.threads=int(opt['threads'])
def print_report():
    import resource
    def rss():return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20)
    meshes=sorted([(len(m.vertices),len(m.polygons),m.name) for m in bpy.data.meshes],reverse=True)
    print('High memory MiB',rss(),' Mesh vertices',sum(n for n,_,_ in meshes),'polys',sum(p for _,p,_ in meshes),flush=True)
    print('MESHDATA',meshes[:12],flush=True)
    print('NIMAGES',len(bpy.data.images),flush=True)
print_report()
print('KERNEL',bpy.context.preferences.addons['cycles'].preferences.metalrt,scene.cycles.denoising_prefilter,scene.cycles.denoising_use_gpu,'MESHES',len(bpy.data.meshes),flush=True)
