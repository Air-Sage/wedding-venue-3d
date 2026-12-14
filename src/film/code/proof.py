"""Check the native camera positions against static meshes, GN points and effective entrance width."""
from mathutils.bvhtree import BVHTree
import numpy as np
def check_paths():
    track=np.array([r[2] for r in records],dtype='f')
    path_names=[r[1] for r in records]
    dist=np.zeros(len(track),'f')+.7
    obstacle=['-']*len(track)
    for o in list(scene.objects):
        if o.type!='MESH' or o.hide_render or not o.visible_camera or o.name.startswith('proto_') or len(o.data.vertices)==0:continue
        if o.data.attributes.get('diameter') is not None:continue
        A=np.array([tuple(o.matrix_world@Vector(t)) for t in o.bound_box])
        mi,ma=A.min(0),A.max(0)
        ix=np.flatnonzero(np.all((track>=mi-.66)&(track<=ma+.66),axis=1))
        if not len(ix):continue
        mesh=o.data
        bvh=BVHTree.FromPolygons([tuple(o.matrix_world@v.co) for v in mesh.vertices],[tuple(f.vertices) for f in mesh.polygons])
        for j in ix:
            z=bvh.find_nearest(track[j],float(dist[j]))
            if z and z[3] is not None and z[3]<dist[j]:
                dist[j]=z[3];obstacle[j]=o.name
    # Conservative spherical envelopes on all instanced components.
    records_inst=[(k,tuple(pos),sz) for k,pos,nrm,sz,a,c in INST]
    pts=np.array([r[1] for r in records_inst],dtype='f')
    sizes=np.array([(1.06 if r[0] in ['organza','lamp','pampas','leaf_olive','leaf_gold','leaf_sage'] else .76)*r[2] for r in records_inst],dtype='f')
    for i0 in range(0,len(track),24):
        block=track[i0:i0+24]
        subset=np.flatnonzero(np.all((pts>=block.min(0)-1.7)&(pts<=block.max(0)+1.7),axis=1))
        if not len(subset):continue
        mat=np.linalg.norm(pts[None,subset,:]-block[:,None,:],axis=2)-sizes[None,subset]
        for j in range(len(block)):
            j0=i0+j
            idx=mat[j].argmin()
            if mat[j,idx]<dist[j0]:
                dist[j0]=mat[j,idx]
                obstacle[j0]=records_inst[subset[idx]][0]+' proxy'
    report=[]
    for sn in dict.fromkeys(path_names):
        ix=np.flatnonzero(np.array(path_names)==sn)
        j=ix[dist[ix].argmin()]
        report.append(dict(shot=sn,minimum_m=round(float(dist[j]),4),frame=int(j)+1,nearest=obstacle[j]))
    print('CLEARANCES',report,flush=True)
    (FILM/'check'/'clearance.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
check_paths()
