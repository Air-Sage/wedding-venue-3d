"""Build the unseen-in-real-life parts of a bouquet: foliage and stems beneath the show faces, interstitial blooms."""
def petals_and_stems():
    from mathutils.kdtree import KDTree
    import bmesh
    R=random.Random(44568)
    def attach(verts,faces,p):
        k=len(verts);verts.extend(p[1]);faces.extend(tuple(k+i for i in f) for f in p[2])
    # Small carven branch fans support heads rather than a smooth undersurface.
    for layer in range(2):
        vs=[];fs=[];st=[]
        for i in range(10 if layer==0 else 13):
            az=i*2.39996+R.random()*.428;tilt=R.uniform(-.55,.36)
            direction=Vector((cos(az),sin(az),tilt)).normalized()
            across=Vector((-sin(az),cos(az),R.uniform(-.71,.76))).normalized()
            rr=R.uniform(.41,.74);ww=R.uniform(.127,.244);z=(i%3)*.074
            def blade(x,y):
                u=2*x-1;w=ww*sin(pi*(.007+.988*y))**.741
                return direction*rr*(.053+y)+across*w*u+Vector((0,0,z-.341+.263*sin(2.14*y)+.042*abs(u)*sin(pi*y)+.025*sin(11*y+az)*u))
            attach(vs,fs,surface(2,5,blade));st.append(pipe([(0,0,-.409),blade(.5,.267),blade(.5,.69)],.009,3))
        k=len(fs)
        for p in st:attach(vs,fs,p)
        make_proto('salal'+str(layer),vs,fs,[M_LEAF_O if layer==0 else M_LEAF_S,M_STEM],k)
    # A stem with two swept sepals on the library meshes; no extra per-flower objects.
    for key,me in list(PROTO.items()):
        if not key.startswith(('garden_','hydrangea','ranunculus','rose_','peony_','blossom_')):continue
        idx=len(me.materials);me.materials.append(M_STEM);me.materials.append(M_LEAF_O)
        bm=bmesh.new();bm.from_mesh(me)
        col=bm.verts.layers.float_color.get('Col')
        def badd(prim,j):
            points=[]
            for v in prim[1]:
                b=bm.verts.new(v)
                if col:b[col]=(1.,1.,1.,1.)
                points.append(b)
            for f in prim[2]:
                face=bm.faces.new(tuple(points[q] for q in f));face.smooth=True;face.material_index=j
        badd(pipe([(-.013,.04,-.681),(.0,.0,.112)],.0134,4),idx)
        for j in range(4):
            a=j*1.576+.315;length=R.uniform(.32,.627)
            def sepal(t,v):
                along=length*t;across=.142*(v*2-1)*sin(pi*(.01+.98*t))
                return (cos(a)*along-sin(a)*across,cos(a)*across+sin(a)*along,-.142+.176*sin(pi*t*.712)+.024*(2*v-1)**2)
            badd(surface(4,2,sepal),idx+1)
        bm.to_mesh(me);bm.free();me.update()
    # A surface sample is a candidate only where a large enough hole remains between existing heads.
    known=[(o,sz) for key,o,d,sz,spin,g in INST if key.startswith(('garden_','hydrangea','ranunculus','rose_','peony_','blossom_','organza'))]
    kd=KDTree(len(known))
    for i,(o,s) in enumerate(known):kd.insert(o,i)
    kd.balance()
    distribution=collections.Counter()
    def add(key,pos,nrm,size,grp):
        distribution[key]+=1
        INST.append((key,pos,nrm.normalized(),size,R.random()*6.283,grp))
    for F,c,r,zmin,front,mix,g in BOUQUETS:
        ru,rd,rz=r
        center=Vector(F.p(*c))
        phase=R.uniform(0,6.28)
        area=4*pi*((ru*rd+ru*rz+rd*rz)/3)
        num=max(9,int(area*51.))
        for i in range(num):
            z=1-2*(i+.5)/num
            if z<zmin-.004:continue
            dxy=sqrt(1-z*z);a=phase+2.39996*i
            u,v=cos(a)*dxy,sin(a)*dxy
            if front is not None and v<front-.08:continue
            norm=F.n(u/ru,v/rd,z/rz).normalized()
            offset=F.n(u*ru,v*rd,z*rz)
            pos=center+offset
            if pos.z<.036:continue
            dist=min((d-.398*known[j][1] for co,j,d in kd.find_n(pos,4)),default=.02)
            if dist>.018 and R.random()<.951:
                key=R.choice(('hydrangea_shell','hydrangea','garden_cream','garden_cream','garden_peach','ranunculus','rose_ivory','garden_amber'))
                add(key,pos-norm*.018,norm+Vector((R.uniform(-.29,.29),R.uniform(-.31,.31),R.uniform(-.12,.26))),R.uniform(.081,.146),g)
            if dist>-.018 or R.random()<.21:
                size=min(.253,(min(.238,min(r))+.035)*R.uniform(.69,1.085))
                p=center+offset*.869
                if p.z>.072 and (F!=FH or abs(p.x)>1.121 or p.y> -1.97 or p.z>2.88 or p.y<-12.9):
                    add('salal'+str(R.randrange(2)),p,norm,size,g)
        if rz>.327 and r[0]>.28:
            for k in range(R.randint(1,4)):
                q=R.uniform(-1,1);a=phase+(1.5+k)*.69
                normal=Vector((cos(a),sin(a),q)).normalized()
                pos=center+Vector((ru*normal.x,rd*normal.y,rz*normal.z))*.93
                if pos.z<.135 or pos.z+q*.24<.07:continue
                if F==FH and abs(pos.x)<1.243 and pos.y<-1.97 and pos.z<2.8:continue
                add(R.choice(('ruscus','waxflower','olive','silver_dollar','lace')),pos,normal+Vector((0,0,.42)),R.uniform(.173,.369),g)
    print('UNDERPLANTING',len(BOUQUETS),'sites,',sum(distribution.values()),'additions',dict(distribution),flush=True)
petals_and_stems()
def leaf_scale():
    R=random.Random(23596)
    for i,(key,o,d,s,spin,group) in enumerate(INST):
        x,y,z=o
        if not key.startswith(('salal','leaf_')):continue
        if 7.38<x<9.452 and -20.635<y< -17.788 and .50<z<1.131:
            if key.startswith('salal'):
                key=R.choice(['garden_cream','hydrangea_shell','ranunculus','lace','waxflower','salal0'])
                s*=.44 if key in ('salal0','lace','waxflower') else .563
            else:s*=.683
            INST[i]=(key,o,d,s,spin,group)
        elif key.startswith('salal'):
            INST[i]=(key,o,d,s*.835,spin,group)
leaf_scale()
