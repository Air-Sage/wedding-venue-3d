import bpy
s=bpy.context.scene
c=s.cycles
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='METAL'
for q in [p,c]:
    for r in q.bl_rna.properties:
        if any(t in r.identifier for t in ('metal','denoisi','use_camera','use_gpu','texture_limit','scrambl','preview_pixel')):
            if r.identifier.startswith('preview'):continue
            print(r.identifier, getattr(q,r.identifier), end=' ')
            if r.type=='ENUM':print([a.identifier for a in r.enum_items])
            else:print()
print('MESH VERTS FACES',sum(len(o.vertices) for o in bpy.data.meshes),sum(len(o.polygons) for o in bpy.data.meshes))
print('HEAVY',[(m.name,len(m.polygons)) for m in sorted(bpy.data.meshes,key=lambda m:len(m.polygons),reverse=True)[:11]])
print('LARGE',[(m.name,m.size[0],m.size[1],m.users) for m in bpy.data.images if m.size[0]>1100])
print('MEM IMAGES',sum(m.size[0]*m.size[1] for m in bpy.data.images)*4//1024//1024)
print('LIGHT COUNT',len(bpy.data.lights))
