"""Cut flowers. Compound hydrangeas, garden roses, frilled ranunculi, ruscus, eucalyptus, flower buds.
All petals are meshes, including those skimming the aisle. No image planes face the camera.
"""
def botany():
    R=random.Random(10682)
    def meshadd(vs,fs,mesh,origin=(0,0,0),orient=None,scale=1.):
        i=len(vs)
        if orient is None and origin==(0,0,0) and scale==1:
            vs.extend(mesh[1])
        else:
            if orient is None:orient=Matrix.Identity(3)
            o=Vector(origin)
            vs.extend(o+orient@(Vector(v)*scale) for v in mesh[1])
        fs.extend([tuple(p+i for p in f) for f in mesh[2]])
    def point(normal,spin=0):
        return Vector((0,0,1)).rotation_difference(Vector(normal).normalized())@Quaternion((0,0,1),spin)
    def paint(key,strength=.34):
        me=PROTO[key];col=me.color_attributes['Col'].data
        for vert in me.vertices:
            x,y,z=vert.co
            t=min(1,max(.015,.025+math.hypot(x,y)*1.9+.20*z))
            f=1-strength*(1-t)**1.17
            f*=.967+.030*sin(47*z+16*x+2.44*sin(13*y))+.012*sin(75*x+26*y+.7)
            col[vert.index].color=(f,f*(.67+.33*t**.63),f*(.59+.41*t**.66),1)
    def rose(key,col,petal_count=31,flat=.94,rough=.016):
        vs=[];fs=[]
        for i in range(petal_count):
            t=(i+.67)/(petal_count+.2)
            lift=R.uniform(.87,1.065);tilt=R.uniform(-.14,.14);extent=R.uniform(.92,1.09)
            alpha=i*2.39996+.13*sin(13.4*i)+R.uniform(-.097,.097)
            hw=(1.15-.556*sqrt(t))*R.uniform(.86,1.1)
            def fn(x,v):
                u=2*x-1
                a=alpha+u*hw+.55*(1-v)*(.6+1-t)+.21*u*u*v
                # Broad shoulders and reflexed tips, folding over the previous layer.
                r=.027+.492*t**1.4
                reach=v**(.63+.3*t)
                depth=(.7-.245*t)*reach+.28*v**4
                rr=r*(depth+.205*(1-v))*(.982+.17*u*u*(1-v)-.169*u*u*v*v)*extent
                rr+=.009*v*sin(6.1*u+i)+.016*(1-t)*v
                rr+=.033*t*(1-u*u)*sin(pi*v)
                turn=v-.123*(u*u*v**2)
                z=.005+(.482-.201*t**2)*sin(min(1.,turn*(1.01+.26*t))*pi/2)*flat*lift
                z+=.09*t*u*u*(1-v)**2
                z-=(.024+.119*t*t)*v**5+v**4*(.035*abs(u)+.035*max(0.,sin(pi*(u+.59)))**6)
                z+=v**2*(rough*sin(8*u+1.14*i+v)+.010*sin(15*u+3*i)+.0046*sin(22*u+1.07*i))
                z+=rr*tilt*u
                return (rr*cos(a),rr*sin(a),z)
            meshadd(vs,fs,surface(10 if t>.52 else 7,8 if t>.31 else 6,fn))
        make_proto(key,vs,fs,[M_PETAL[col]])
        paint(key,.432)
    rose('garden_cream','ivory',30,1.01,.017)
    rose('garden_peach','nude',28,.965,.017)
    rose('garden_amber','cream',24,1.05,.013)
    rose('ranunculus','blush',42,.82,.026)
    rose('ranunculus_tea','champ',39,.885,.031)
    # Each head has its own flowers. The four petals per floret have unequal sizes and an indented midrib.
    def corymb(key,material,n=22):
        vs=[];fs=[];hearts=[]
        for i in range(n):
            z=1.0-(i+.4)/n*1.262
            h=sqrt(1-z*z)
            a=i*2.4+R.uniform(-.188,.188)
            norm=Vector((h*cos(a),h*sin(a),z));loc=Vector((0,0,.062))+norm*R.uniform(.303,.376)
            rot=point(norm+Vector((0,0,.342)),R.uniform(0,6.28))
            size=R.uniform(.86,1.15)
            for j in range(4):
                alpha=j*pi/2+R.uniform(-.25,.25);w=R.uniform(.133,.196)
                def leaf(x,v):
                    u=x*2-1
                    l=w*(.006+v**.825*(1-.24*u*u))+.006
                    b=.095*u*sin(pi*(.001+.815*v))**.73
                    z0=.029*v+.047*sin(pi*v)+.031*abs(u)**1.6*v+.009*sin(9*u+alpha)*v
                    return l*cos(alpha)-b*sin(alpha),l*sin(alpha)+b*cos(alpha),z0
                meshadd(vs,fs,surface(4,4,leaf),loc,rot,size)
            hearts.append((loc+rot@Vector((0,0,.046)),size))
        off=len(fs)
        for o,k in hearts:meshadd(vs,fs,sph(*o,.026*k,6,4))
        make_proto(key,vs,fs,[M_PETAL[material],M_CENTRE],off);paint(key,.135)
    corymb('hydrangea','cream',19)
    corymb('hydrangea_rose','caramel',16)
    corymb('hydrangea_shell','white',23)
    # Double rows of gently twisted real leaf blades, elliptical silver dollar and narrow Italian ruscus.
    M_silver=petal_material('叶 · 霜绿',(.123,.184,.104),trans=.17,rough=.61,jitter=.14)
    M_sage=petal_material('叶 · 茶青',(.055,.093,.048),trans=.16,rough=.55,jitter=.24)
    M_olive=petal_material('叶 · 茶金',(.242,.246,.106),trans=.18,rough=.59,jitter=.16)
    M_silkred=petal_material('叶 · 桑红',(.208,.059,.045),trans=.16,rough=.49,jitter=.15)
    for key,k,bcount in [('ruscus',M_sage,14),('silver_dollar',M_silver,9),('copperleaf',M_silkred,10),('olive',M_olive,10)]:
        vs=[];fs=[];st=[]
        def branch(t):return Vector((.066*sin(t*3.01),t*t*.315,t-.19*t**3))
        st.append(sweep(branch,.0048,26,5))
        for i in range(bcount):
            t=.18+.799*(i+.3)/bcount
            origin=branch(t);az=pi*i+.13*i+.195*sin(3.5*i)
            r=R.uniform(.19,.32)*(1.03-.4*t**2)
            w=r*(.444 if key=='silver_dollar' else .198)
            tilt=R.uniform(.1,1)
            def blade(x,v):
                u=x*2.-1.
                p=sin(pi*(.002+.996*v))**(.565 if key=='silver_dollar' else .92)
                length=r*v
                trans=u*w*p
                normal=(.185*sin(pi*v)+.083*abs(u)+.093*u*sin(4*v+i))*w
                along=Vector((cos(az),sin(az),tilt)).normalized()
                across=Vector((-sin(az),cos(az),.31*sin(4*v+i))).normalized()
                return origin+length*along+trans*across+normal*Vector((.1,-.05,1))+Vector((0,.035*v*v,-.049*v*v))
            meshadd(vs,fs,surface(4,9,blade))
            st.append(sweep(lambda t:blade(.5,t)+Vector((0,0,.0008)),.00125,9,3))
        off=len(fs)
        for prim in st:meshadd(vs,fs,prim)
        make_proto(key,vs,fs,[k,M_STEM],off)
    # Tapering sprays of baby's breath, each with five curled lobes and a small central point.
    def spirea(label,petal):
        vs=[];fs=[];buds=[]
        def b(t):return (.061*sin(3.822*t),-.16*t**2,t-.10*t**3)
        meshadd(vs,fs,sweep(b,.0046,15,4))
        for j in range(7):
            t=.21+.115*j;p=Vector(b(t));a=2.4*j
            s=Vector((cos(a)*.262,sin(a)*.248,.246))*(1-.58*t)
            mid=p+s*.72+Vector((.02,.03,-.051))
            meshadd(vs,fs,pipe([p,p+s*.26,mid,p+s],.0031,4))
            for k in range(4):
                v=a+k*2.34;o=p+s+Vector((.074*cos(v),.078*sin(v),R.uniform(.016,.11)))
                meshadd(vs,fs,pipe([mid,p+s*.92,o],.00175,3))
                buds.append((o,v,R.uniform(.020,.046)))
        off=len(fs)
        for o,v,r in buds:
            rot=point((cos(v),sin(v),.78),v*.39)
            for k in range(5):
                a=2*pi*k/5
                def seg(x,t):
                    u=x*2-1;l=.79*t*(1-.25*u*u)
                    w=.556*sin(.819*pi*t)*u
                    return l*cos(a)-w*sin(a),l*sin(a)+w*cos(a),.57*sin(pi*t*.857)+.114*abs(u)
                meshadd(vs,fs,surface(2,2,seg),o,rot,r)
        make_proto(label,vs,fs,[M_STEM,M_PETAL[petal]],off)
    spirea('lace','white');spirea('waxflower','nude')
    # Vary the broad mass as well as individual heads. Keep low and high accents together, like a hand-wired spray.
    additions=[];changes=0
    def add(key,where,direction,len_,tag='',spin=None):
        additions.append((key,Vector(where),Vector(direction).normalized(),len_,R.uniform(0,6.28) if spin is None else spin,tag))
    for idx,(key,o,d,s,spin,group) in enumerate(INST):
        p=R.random();r=R.random()
        if key.startswith(('rose_','peony_','blossom_')):
            x,y,z=o
            v=sin(5*x-3.7*y)+.58*sin(9.4*y+5.9*z)+.235*cos(8*x+9*y)
            outward=.019*sin(5*y+.93*x-5*z)+R.uniform(-.014,.036)+.015*v
            if z>.145:
                o=o+d*outward
            d=(d+Vector((R.uniform(-.225,.225),R.uniform(-.22,.22),R.uniform(-.096,.22)))).normalized()
            if key.startswith('rose_'):
                if p<.22:
                    key='hydrangea_shell' if v<.13 else ('hydrangea' if v<1.06 else 'hydrangea_rose')
                    s*=R.uniform(.931,1.24)
                elif p<.39:
                    key='ranunculus' if v>.34 else 'ranunculus_tea';s*=R.uniform(.74,.99)
                elif p<.91:
                    key=('garden_peach' if v>.693 else ('garden_cream' if v>-.6 else 'garden_amber'))
                    if R.random()<.063:key='rose_caramel'
                    s*=R.uniform(.86,1.146)
            if key.startswith('peony_') and p<.376:
                key=R.choice(['garden_cream','hydrangea','hydrangea_shell','garden_peach'])
            if key=='blossom_cream' and p<.35:key='garden_amber';s*=.88
            if r<.055 and z>.08:
                normal=d+Vector((R.random()-.5,R.random()-.5,R.random()*.58))
                add(R.choice(['lace','lace','waxflower']),o-d*.03,normal,R.uniform(.094,.205),group)
            if z>.1 and r>.948:
                a=R.choice(['silver_dollar','ruscus','ruscus','olive','copperleaf','silver_dollar'])
                add(a,o-d*.084,d+Vector((R.uniform(-.6,.6),R.uniform(-.52,.52),.32)),R.uniform(.121,.253),group)
            INST[idx]=(key,o,d,s,spin,group);changes+=1
        elif key=='leaf_gold' and p<.79:
            INST[idx]=(R.choice(['ruscus','silver_dollar','olive','olive']),o,d,s*1.2,spin,group)
        elif key=='gyp' and p<.826:
            INST[idx]=('lace' if r>.25 else 'waxflower',o,d,s*1.22,spin,group)
        elif key=='crystal':
            INST[idx]=(key,o,d,s*R.uniform(.91,1.09),R.uniform(0,pi),group)
        elif key=='bulb':
            INST[idx]=(key,o+Vector((.0012*cos(idx),.0021*sin(.28*idx),.0013*sin(idx))),d,s*R.uniform(.58,1.091),spin,group)
    # Pick points for airy green tips and blush blossoms that fall below the arrangement.
    for tx,ty in TABLES:
        phi=R.uniform(0,6.28)
        for j in range(R.randint(8,14)):
            a=phi+j*2.399962
            u=Vector((cos(a),sin(a),R.uniform(-.78,.66)))
            o=Vector((tx,ty,1.59))+u*.204
            add(R.choice(['silver_dollar','ruscus','waxflower','lace','lace','copperleaf']),o,u+Vector((0,0,-.15)),R.uniform(.20,.386))
        # Slightly offset wire floral stems with exposed lower section.
        for j in range(4):
            a=phi+j*.96;o=Vector((tx+.23*cos(a),ty+.23*sin(a),1.544))
            add(R.choice(['ruscus','olive','lace']),o,(.3*cos(a),.3*sin(a),-1),R.uniform(.17,.295))
    for sign in (-1,1):
        for zone in range(18):
            t=R.uniform(2.56,11.74);z=tstage_h(t)*R.uniform(.82,1.04)
            for j in range(3):
                d=Vector((sign*R.uniform(-.5,.6),R.uniform(-.48,.56),1.))
                add(R.choice(['ruscus','lace','waxflower','silver_dollar']),Vector((sign*1.31,-t,z-.047))+Vector((0,R.uniform(-.131,.143),0)),d,R.uniform(.104,.355))
    # Small groups of loose petals, near the aisle margins and on the guestbook table.
    for k,color in [('fall','nude'),('fall_honey','ivory'),('fall_pink','blush')]:
        def individual(x,v):
            a=x*2.-1;w=.46*(sin(pi*(.12+.797*v))**.72)
            return (a*w,(v-.5)*(1-.22*a*a),.028+.136*a*a+.144*v**4+.026*sin(8*a+2*v))
        prim=surface(9,8,individual);make_proto(k,prim[1],prim[2],[M_PETAL[color]])
    for j in range(102):
        t=R.uniform(2.58,11.84);x=R.choice((-1,1))*R.uniform(.678,.99)
        if j%13==3:x*=.74
        add(R.choice(('fall','fall_honey','fall_pink')),(x,-t,.1504),(0,0,1),R.uniform(.027,.048),'花径 · 散瓣')
    for j in range(14):
        add(R.choice(('fall','fall_honey','fall_pink')),(8.774+R.uniform(-.057,.018),-18.716+R.uniform(-.265,.12),.7604),(0,0,1),R.uniform(.021,.039),'签到 · 散瓣')
    INST.extend(additions)
    print('GARDEN',changes,'recut;',len(additions),'extra groups',flush=True)
botany()
