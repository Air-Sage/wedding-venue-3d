"""Cut glass sconces and the dapple of a branch breakup in the moving camera."""
def sconces():
    suppress('婚礼_水晶壁灯')
    crystal=[];gold=[];small=[];thread=[];cradles=[]
    rr=random.Random(478)
    def faceted(x,y,r,z0,z1,a):
        m=(z1-z0)
        prof=[(.044*r,z0),(.865*r,z0+.141*m),(r,z0+.373*m),(.69*r,z1-.152*m),(.452*r,z1-.064*m),(.107*r,z1)]
        pts=[];fs=[]
        for k,(rx,z) in enumerate(prof):
            for i in range(8):
                p=2*pi*i/8.+a+(pi/8 if k==2 else 0)
                pts.append((x+rx*cos(p),y+rx*sin(p),z))
        for i in range(8):
            for j in range(5):
                aa=8*j+i;bb=8*j+(i+1)%8
                fs.extend([(aa,bb,bb+8),(aa,bb+8,aa+8)])
        return ('mesh',pts,fs)
    for u in [.773,5.-.773]:
        x,y,z=FP.p(u,.72,PZ+2.22)
        gold.append(pipe([(x+.28,y,z+.187),(x+.098,y,z+.118),(x+.019,y,z-.021)],.0128,12))
        # Backplate and twisted candle arms.
        gold.append(pipe([(x+.214,y,z+.196),(x+.275,y,z+.196)],.069,32))
        for i in range(5):
            a=2*pi*i/5+.3
            gold.append(sweep(lambda t:(x+(.021+.209*t)*cos(a),y+(.021+.209*t)*sin(a),z+.04+.054*sin(4.5*t)),.00498,15,7,(0,0,1)))
            gold.append(lathe([(.009,z-.014),(.013,z+.011),(.027,z+.029),(.025,z+.035),(.009,z+.037)],x=x+.23*cos(a),y=y+.23*sin(a),n=20))
        gold.append(hoop(x,y,z+.323,.069,.0047,42,7))
        # Pearl rails, independent cut drops and a sculpted terminal bead.
        for idx,(r,zmin,zmax,n) in enumerate([(.213,-.143,.038,32),(.147,-.254,-.076,26),(.091,-.337,-.207,18),(.066,.18,.32,13)]):
            gold.append(hoop(x,y,z+zmax,r,.0049,64,7))
            for k in range(n):
                a=2*pi*k/n
                cx=x+r*cos(a);cy=y+r*sin(a);zt=z+zmax
                low=z+zmin+rr.uniform(-.013,.006)
                wide=rr.uniform(.01055,.01451)
                crystal.append(faceted(cx,cy,wide,low,zt-.0241,a))
                small.append(sph(cx,cy,zt-.0171,.009,8,6))
                thread.append(cyl(cx,cy,zt-.031,zt+.0018,.00063,5))
                if idx==0:
                    t1=rr.uniform(.398,.68)
                    thread.append(pipe([(x+.044*cos(a),y+.044*sin(a),z+.299),(x+.111*cos(a),y+.111*sin(a),z+.119),(cx,cy,zt)],.00093,5))
        crystal.append(faceted(x,y,.039,z-.428,z-.317,.147))
    hard('留影 · 水滴切割',crystal,M_prism,C_INSET,0)
    geom('留影 · 金工灯托',gold,M_lampbrass,C_INSET)
    geom('留影 · 石英扣',small,M_bead,C_INSET)
    geom('留影 · 吊线',thread,M_uplight,C_INSET)
    # A second layer swings forward of the main tie. Each falling selvedge has a separate roll.
    secondary=[];gilt=[]
    for side in (0,1):
        sign=-1 if side else 1
        def scarf(t,v):
            u=.065+t*1.19+.083*(1.-t)*(1.-v)
            # Not a straight interpolation: the scarf twists on its way towards the knot.
            z0=2.538-.869*t-.451*sin(t*pi)
            z=z0+(.416*(1-t**.83)+.048)*v-.087*sin(v*pi)*sin(t*pi)+.032*sin(t*pi*2+v*2)
            dd=.296+.215*min(t*3.,1.)+.032*sin(v*27+t**1.61*1.871)+.062*sin(t*pi)+.013*sin(v*61-t*4.)
            return FP.p(u if side==0 else 5.-u,dd,z)
        secondary.append(surface(68,87,scarf))
        gilt.append(sweep(lambda t:scarf(t,.0),.0025,69,5))
    geom('留影 · 瀑边纱',secondary,M_paleSilk,C_INSET)
    geom('留影 · 拷边',gilt,M_DRAPE,C_INSET)
    tune(M_STEM,Base_Color=(.186,.205,.076,1),Roughness=.69)
    tune(M_BODY,Base_Color=(.044,.058,.024,1))
    # Foot pools inspired by the spots in the planner's photo.
    for i,u in enumerate([.053,1.376,3.615,4.94]):
        ob=spot('留影 · 檐口暖光',FP.p(u,.672,3.74),FP.p(u+.036,-.043,2.587),18.53,27.6,.973,(1.,.762,.463),.034)
    for u in (1.71,3.34):
        spot('留影 · 脚边光',FP.p(u,2.54,3.352),FP.p(u,1.676,.01),69.17,24.9,.896,(1.,.866,.682),.097)
sconces()

def breakups():
    # Thin physical flags in front of each spot. Low contrast dapple on the runner.
    R=random.Random(2219)
    art=[];pits=[]
    def one(name,origin,aim,w,gap,rot,temperature,angle,power=.3):
        origin=Vector(origin);aim=Vector(aim)
        Z=(aim-origin).normalized();X=Z.orthogonal().normalized();Y=Z.cross(X)
        # Restrict a flag to the immediate cone of its fixture.
        X=X*cos(rot)+Y*sin(rot);Y=Z.cross(X)
        W=gap*math.tan(radians(angle*.5))
        def local(u,v):
            return origin+gap*Z+X*(u*W)+Y*(v*W)
        def branch(p,delta,ct):
            def along(t):
                return (p[0]+delta[0]*t+.066*sin(pi*t),p[1]+delta[1]*t)
            art.append(sweep(lambda t:local(*along(t)),W*.00917,9,4))
            for i in range(ct):
                t=.09+.91*i/ct
                a=math.atan2(delta[1],delta[0])+(-1 if i%2 else 1)*R.uniform(.395,1.538)
                h=R.uniform(.253,.435);ww=R.uniform(.076,.125)
                def leaf(x,v):
                    r=(2*v-1)*ww*(sin(x*pi)**.749)+.03*x*x
                    u0,v0=along(t)
                    return local(u0+x*h*cos(a)-r*sin(a),v0+x*h*sin(a)+r*cos(a))
                art.append(surface(6,2,leaf))
        for k in range(5):
            phi=R.uniform(-.52,.52)+2*pi*k/5
            p=(.952*cos(phi),.952*sin(phi))
            delta=(-p[0]+R.uniform(-.414,.429),-p[1]+R.uniform(-.398,.402))
            branch(p,delta,R.randint(5,8))
        ob=spot(name,origin,aim,w,angle,.672,temperature,W*power*.066)
        ob.visible_glossy=False
    for i,d in enumerate((4.232,7.28,10.375)):
        side=(1 if i%2 else -1)
        one('T台 · 投影叶纹',(side*.814,-d-.952,2.89),(-.111*side,-d,.145),439.1,.342,1.19*i,(1.,.924,.832),35.91,.761)
    for i,d in enumerate([14.7,17.97,21.334]):
        one('通道 · 轻叶纹',(-1.228,-d+.921,2.945),(.159,-d,.04),235.71,.319,1.94*i,(1.,.859,.621),41.44,.706)
    for k in (0,1):
        u=1.12+k*2.64
        one('留影 · 碎光',FP.p(u,2.81,3.4),FP.p(u+.484*(1-2*k),2.11,.088),184.,.337,2.314*k,(1.,.83,.637),32.2,.769)
    one('签到 · 碎光',FS.p(2.48,2.42,3.36),FS.p(1.758,1.768,.024),291.,.351,1.184,(1.,.843,.677),41.56,.68)
    g=hard('筒灯 · 枝叶切光片',art,M_bakelite,C_AMBI,0)
    g.visible_camera=g.visible_diffuse=g.visible_glossy=g.visible_transmission=False;g.hide_set(True)
    g.display_type='WIRE'
breakups()
