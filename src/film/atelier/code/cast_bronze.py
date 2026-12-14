"""Build a true extrusion of the existing double-xi silhouettes. No hidden coplanar strokes."""
import bpy,bmesh,math
def cast_xi(obj):
    me=obj.data
    if obj.get('cast_relief',False):return
    n=len(me.vertices)
    assert me.users==1 and n==27*8 and len(me.materials)==1,(obj.name,n)
    pts=[tuple(p.co) for p in me.vertices]
    lo=[min(v[k] for v in pts) for k in range(3)]
    hi=[max(v[k] for v in pts) for k in range(3)]
    dep=min([0,1],key=lambda i:hi[i]-lo[i]);ua=1-dep
    xs=sorted(set(p[ua] for p in pts));zs=sorted(set(p[2] for p in pts))
    assert hi[dep]-lo[dep]<.016 and len(set(v[dep] for v in pts))==2
    rect=[]
    for ix in range(0,n,8):
        points=pts[ix:ix+8]
        (x1,x2),(y1,y2)=(sorted(set(p[k] for p in points)) for k in [ua,2])
        rect.append((x1,x2,y1,y2))
    used=set()
    for i,(a,b) in enumerate(zip(xs,xs[1:])):
        for j,(c,d) in enumerate(zip(zs,zs[1:])):
            if any(xl<.5*(a+b)<xr and yb<.5*(c+d)<yt for xl,xr,yb,yt in rect):
                used.add((i,j))
    bm=bmesh.new();verts={}
    def v(i,j,side):
        idx=i,j,side
        if idx not in verts:
            p=[0,0,zs[j]];p[ua]=xs[i];p[dep]=(lo,hi)[side][dep]
            verts[idx]=bm.verts.new(p)
        return verts[idx]
    # Trace only true exterior contours including holes. Strip all collinear points
    # before triangulation to avoid small segments along straight verticals.
    edge={}
    volume=0.
    for i,j in sorted(used):
        ends=[[(i,j),(i+1,j)],[(i+1,j),(i+1,j+1)],[(i+1,j+1),(i,j+1)],[(i,j+1),(i,j)]]
        for (a,b),neighbor in zip(ends,[(i,j-1),(i+1,j),(i,j+1),(i-1,j)]):
            if neighbor not in used:
                assert a not in edge
                edge[a]=b
        volume+=(xs[i+1]-xs[i])*(zs[j+1]-zs[j])*(hi[dep]-lo[dep])
    loops=[]
    while edge:
        p=p0=min(edge)
        seq=[]
        while True:
            seq.append(p);p=edge.pop(p)
            if p==p0:break
        seq=[q for prev,q,nex in zip(seq[-1:]+seq[:-1],seq,seq[1:]+seq[:1]) if prev[0]!=nex[0] and prev[1]!=nex[1]]
        loops.append(seq)
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    coords=[];segments=[];samples=[]
    for lp in loops:
        offset=len(coords)
        for i,(x,y) in enumerate(lp):
            coords.append(Vector((xs[x]-lo[ua],zs[y]-lo[2])))
            samples.append((x,y))
            segments.append((offset+i,offset+(i+1)%len(lp)))
            a=lp[i];b=lp[(i+1)%len(lp)]
            bm.faces.new([v(*a,0),v(*b,0),v(*b,1),v(*a,1)])
    pp,eg,ff,ids,_,_=delaunay_2d_cdt(coords,segments,[],0,1.e-7)
    assert len(pp)==len(coords) and all(len(k)==1 for k in ids)
    for tri in ff:
        assert len(tri)==3
        corners=[samples[ids[q][0]] for q in tri]
        x=sum(xs[q] for q,w in corners)/3
        y=sum(zs[w] for q,w in corners)/3
        if any(a-1.e-8<=x<=b+1.e-8 and c-1.e-8<=y<=d+1.e-8 for a,b,c,d in rect):
            for side in (0,1):bm.faces.new([v(*a,side) for a in corners])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.normal_update()
    assert all(w.is_manifold and w.is_contiguous for w in bm.edges)
    assert all(w.is_manifold for w in bm.verts)
    actual=bm.calc_volume(signed=True)
    assert abs(actual/volume-1)<.00025,(obj.name,volume,actual)
    assert all(f.calc_area()>0 for f in bm.faces)
    bm.to_mesh(me);bm.free();me.update()
    assert len(me.materials)==1
    assert not me.validate(verbose=False)
    uv=me.uv_layers.active or me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        ax=max(range(3),key=lambda k:abs(poly.normal[k]))
        for ix in poly.loop_indices:
            co=me.vertices[me.loops[ix].vertex_index].co
            uv.data[ix].uv=tuple(co[k] for k in range(3) if k!=ax)
        poly.use_smooth=False
    for k in range(3):
        values=[v.co[k] for v in me.vertices]
        assert abs(min(values)-lo[k])<1.e-6 and abs(max(values)-hi[k])<1.e-6
    for mod in obj.modifiers:
        if mod.type=='BEVEL':
            mod.width=(hi[dep]-lo[dep])*.20
            mod.segments=4
            mod.harden_normals=True
            mod.limit_method='ANGLE'
            mod.angle_limit=math.radians(29)
    obj['cast_relief']=True
    print('CAST',obj.name,round(hi[2]-lo[2],4),len(me.vertices),len(me.polygons),'delta',round(1.-actual/volume,8),flush=True)
def cast_all():
    os=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('良辰 · 双喜纹章')]
    assert len(os)==4,[o.name for o in os]
    for o in os:cast_xi(o)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    for o in os:
        evaluated=o.evaluated_get(dg)
        bm=bmesh.new();bm.from_mesh(evaluated.data)
        assert all(x.is_manifold for x in bm.edges) and all(v.is_manifold for v in bm.verts)
        assert all(f.calc_area()>1.e-13 for f in bm.faces)
        print('FINISHED BEVEL',o.name,len(bm.verts),len(bm.faces),round(bm.calc_volume(),8),flush=True)
        bm.free()
cast_all()
