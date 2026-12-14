"""Fabrication for the macro lens. Real gem settings, glasses, cane chairs, lacquer and bookbinding."""
from mathutils import Euler
def transform_primitive(mesh,v,angle=0):
    x,y,z=v;cs=cos(angle);sn=sin(angle)
    return ('mesh',[(x+cs*i-sn*j,y+sn*i+cs*j,z+k) for i,j,k in mesh[1]],mesh[2])
def place(ob,v,angle):
    ob.location=v;ob.rotation_euler[2]=angle
def duplicate(base,seq):
    for i,(v,angle) in enumerate(seq):
        if i==0:ob=base
        else:
            ob=base.copy();base.users_collection[0].objects.link(ob)
        place(ob,v,angle)
def lathe(pr,z=0,x=0,y=0,n=48):
    return spinaxis(x,y,[(r,h+z) for r,h in pr],n)
def hoop(x,y,z,R,r=.0015,n=56,sides=6):
    return sweep(lambda t:(x+R*cos(t*2*pi),y+R*sin(t*2*pi),z),r,n,sides,(0,0,1))
def polished_glass(label):
    # Thin architectural stemware. Edge-dependent reflection and a faint champagne tint without a costly solid glass path.
    mm=material(label,(.71,.61,.448),rough=.07)
    nt=mm.node_tree;n=nt.nodes.new;link=nt.links.new
    f=n('ShaderNodeFresnel');f.inputs[0].default_value=1.54
    tr=n('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.961,.941,.918,1)
    rf=n('ShaderNodeBsdfGlossy');rf.inputs['Roughness'].default_value=.053
    fac=n('ShaderNodeMath');fac.operation='MULTIPLY_ADD';fac.inputs[1].default_value=.81;fac.inputs[2].default_value=.087;link(f.outputs[0],fac.inputs[0])
    mix=n('ShaderNodeMixShader');link(fac.outputs[0],mix.inputs[0]);link(tr.outputs[0],mix.inputs[1]);link(rf.outputs[0],mix.inputs[2])
    link(mix.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
    return mm
M_glasswork=polished_glass('杯盏 · 烟晶切面')
M_Warmwax=tune(material('烛芯 · 蜂蜡',(.784,.524,.288),rough=.47),Subsurface_Weight=.085)
M_paper=material('信笺 · 竹纹和纸',(.862,.71,.513),rough=.74)
M_nib=material('笔杆 · 胡桃漆',(.059,.027,.023),rough=.149,metallic=.36)
M_velour=velvet('戒台 · 釉粉绒',(.327,.143,.126))
M_rings=tune(material('指环 · 玫瑰金',(.97,.615,.348),rough=.129,metallic=.974),Coat_Weight=.18,Coat_Roughness=.065)
M_diamond=material('切割 · 冰晶',(.809,.836,.93),rough=.024,metallic=.925)
# Reflection and refraction on the solitaire.
def stone_surface():
    nt=M_diamond.node_tree;n=nt.nodes.new;link=nt.links.new
    gl=n('ShaderNodeBsdfGlass');gl.inputs['Color'].default_value=(.946,.963,.988,1)
    gl.inputs['Roughness'].default_value=.009;gl.inputs['IOR'].default_value=2.32
    sf=nt.nodes['Principled BSDF'];sf.inputs['Emission Color'].default_value=(.87,.845,.793,1)
    sf.inputs['Emission Strength'].default_value=.09
    mix=n('ShaderNodeMixShader');mix.inputs[0].default_value=.51
    link(sf.outputs[0],mix.inputs[1]);link(gl.outputs[0],mix.inputs[2]);link(mix.outputs[0],nt.nodes['Material Output'].inputs[0])
    noemit(M_diamond)
stone_surface()
def brilliant(v,r,orientation=None,n=16):
    # Offset rows cut the crown and pavilion into triangular and kite facets.
    vv=[];ff=[];R=orientation or Matrix.Identity(3)
    for i,(z,rad,phase) in enumerate([(-.81,.024,.5),(-.25,.762,0),(-.025,1,.5),(.025,1,.5),(.243,.755,0),(.369,.532,.5)]):
        for j in range(n):
            a=2*pi*(j+phase)/n
            vv.append(tuple(Vector(v)+R@Vector((rad*r*cos(a),rad*r*sin(a),z*r))))
        if i:
            for j in range(n):
                a=(i-1)*n+j;b=(i-1)*n+(j+1)%n
                if i==3:ff.append((a,b,b+n,a+n))
                elif (j+i)%2:ff.extend([(a,b,b+n),(a,b+n,a+n)])
                else:ff.extend([(a,b,a+n),(a+n,b,b+n)])
    ff.append(tuple(range(5*n,6*n)))
    return ('mesh',vv,ff)

# Sculpted cane-back chairs in satin gold. Use shared meshes to preserve the small curves at 140 seats.
def furniture():
    for key in ['chair','cushion','charger','china','napkin','goldknot']:PARTS.pop(key,None)
    chairbase=[];seats=[];goblets=[];gifts=[]
    for (x,y),ang in seat_angles.items():
        for i in range(10):
            a=ang+i*pi/5
            def here(r,da=0,z=0):return ((x+r*cos(a+da),y+r*sin(a+da),z),a+pi/2+da)
            random_seat=random.Random(7411+len(chairbase)*4125)
            pos,angle=here(1.088+random_seat.uniform(-.024,.033),random_seat.uniform(-.012,.017))
            chairbase.append((pos,angle+random_seat.uniform(-.061,.058)))
            seats.append(here(.697,0,.76))
            goblets.append(here(.528,.269,.7602))
            gifts.append(here(.50,-.21,.813))
    ch=[hoop(0,0,.439,.207,.012,48,8),hoop(0,0,.422,.195,.0045,48,7)]
    for ss in [-1,1]:
        for d in [-1,1]:
            ch.append(pipe([(ss*.154,d*.15,.006),(ss*.141,d*.139,.213),(ss*.134,d*.134,.442)],.0104,9))
            ch.append(lathe([(.012,.002),(.012,.027),(.0108,.032)],x=ss*.154,y=d*.15,n=10))
        ch.append(pipe([(ss*.137,-.139,.433),(ss*.162,-.181,.57),(ss*.174,-.191,.689)],.0102,10))
    for rx,rz,y0,wire in [(.198,.209,-.196,.0105),(.176,.184,-.195,.0039)]:
        ch.append(sweep(lambda t:(rx*sin(2*pi*t),y0-.014*cos(2*pi*t),.699+rz*cos(2*pi*t)),wire,52,9,(0,1,0)))
    for s in [-1,0,1]:
        ch.append(sweep(lambda t:(s*.079*(.34+.66*t),-.178-.029*t,.527+.336*t+.011*sin(pi*t)),.0044,14,7,(0,1,0)))
    ch.append(sweep(lambda t:(.141*cos(2*pi*t),.141*sin(2*pi*t),.17),.0055,32,7,(0,0,1)))
    duplicate(geom('金椅 · 环背',ch,M_GOLD,C_FINE),chairbase)
    seat=lathe([(.0005,.442),(.191,.442),(.204,.45),(.211,.463),(.208,.478),(.199,.489),(.176,.495),(.104,.499),(0,.499)],n=44)
    duplicate(geom('金椅 · 圆坐垫',[seat],M_CUSHION,C_FINE),chairbase)
    duplicate(geom('金椅 · 绳边',[hoop(0,0,.466,.210,.0019,48,6)],M_NAPKIN,C_FINE),chairbase)
    # Turned porcelain, gilt charger, tapered chopsticks with holders and silk wrap.
    plate=lathe([(.0,.006),(.080,.006),(.085,.008),(.113,.017),(.118,.022),(.117,.024),(.113,.024),(.088,.014),(.081,.013),(0,.013)],n=72)
    duplicate(geom('餐瓷 · 弧底釉碟',[plate],M_CHINA,C_FINE),seats)
    cset=[lathe([(0,.0005),(.127,.0005),(.146,.003),(.155,.010),(.154,.013),(.151,.013),(.128,.006),(.0,.005)],n=64),
        hoop(0,0,.02425,.114,.00096,72),hoop(0,0,.01095,.152,.0022,72),hoop(0,0,.0165,.096,.00045,72)]
    cset.append(pipe([(.142,.052,.004),(.166,.052,.009),(.184,.052,.004)],.005,9))
    sticks=[]
    for x in [.157,.166]:
        sticks.append(pipe([(x,-.134,.0036),(x,.11,.0162)],.00296,9))
        cset.append(pipe([(x,-.135,.0036),(x,-.104,.0052)],.0032,9))
    duplicate(geom('金工 · 金边垫盘与筷枕',cset,M_GOLD,C_FINE),seats)
    duplicate(geom('筷箸 · 漆器',sticks,M_nib,C_FINE),seats)
    def folded(t,v):
        y=(t-.51)*.218
        z=.030+.0048*cos(3*pi*v)+.007*(t-.55)**2+.0022*sin(8*t+3*v)
        return ((v-.5)*(.063+.014*sin((t+.5)*pi)**2),y,z)
    cloth=geom('餐布 · 叠帕',[surface(24,20,folded)],M_NAPKIN,C_FINE)
    mod=cloth.modifiers.new('三折','SOLIDIFY');mod.thickness=.006
    duplicate(cloth,seats)
    cinch=surface(5,48,lambda t,v:(.041*cos(2*pi*v),.014*t-.007,.027+.0146*sin(2*pi*v)))
    duplicate(geom('餐布 · 缎扣',[cinch],M_roseGold,C_FINE),seats)
    flute=[lathe([(0,.0001),(.028,.0005),(.0325,.00165),(.032,.003),(.009,.004),(.0042,.008),(.0038,.083),(.0056,.09),(.018,.096),(.028,.105),(.035,.118),(.036,.13),(.035,.148),(.032,.173),(.0287,.19)],n=42)]
    duplicate(geom('水晶 · 郁金香杯',flute,M_glasswork,C_FINE),goblets)
    duplicate(geom('水晶 · 金边',[hoop(0,0,.19,.0288,.00063,42,6),hoop(0,0,.0028,.0322,.00065,42,5),hoop(0,0,.089,.005,.001,24,5)],M_GOLD,C_FINE),goblets)
    ribbon=[]
    for s in (-1,1):
        ribbon.append(surface(24,3,lambda t,v:(s*.022*sin(pi*t)**.9,.0037*(2*v-1)+s*.008*sin(pi*t),.003+.013*sin(2*pi*t)*sin(pi*t)+.008*sin(pi*t))))
    duplicate(geom('喜糖 · 绸结',ribbon,M_roseGold,C_FINE),gifts)
    lid=box(-.03282,-.03283,-.01193,.03282,.03283,-.00061)
    duplicate(geom('喜糖 · 手工盒盖',[lid],M_FAVOR,C_FINE,False,.00131),gifts)
    tie=[]
    for side in [-1,1]:
        def tail(t,u):
            x=side*(.00284+.025*t)
            y=side*.0168*t+.0073*sin(3.*t)+.007*(u-.5)
            z=.00616*(1.-t)+.0018+.00284*sin(2*pi*t)*sin(u*pi)+.00048*sin(2*pi*u)
            return x,y,z
        tie.append(surface(20,6,tail))
    tie.append(lathe([(.001,.004),(.004,.005),(.0041,.008),(.0036,.0094),(0.,.0098)],n=20))
    duplicate(geom('喜糖 · 锻带双尾',tie,M_bisque,C_FINE),gifts)
    rim=[]
    for z0 in [-.01206,-.01052]:
        rim+= [box(-.03274,-.03274,z0,.03274,-.03252,z0+.000413),box(-.03274,.03252,z0,.03274,.03274,z0+.000413),
               box(-.03274,-.0325,z0,-.03252,.03252,z0+.000413),box(.03252,-.0325,z0,.03274,.03252,z0+.000413)]
    duplicate(geom('喜糖 · 压边',rim,M_roseGold,C_FINE,False),gifts)
    # A pressed paper seal with a pair of gilded rings on the gift tab.
    tab=geom('喜糖 · 棉纸卡',[rbox(.013,.013,.00022,.00111,.0242,.01274,.271)],M_paper,C_FINE,False,.00032)
    duplicate(tab,gifts)
    seal=[hoop(.013-.00173*s,.013-.000442*s,.00149,.00403,.00031,20,4) for s in (-1,1)]
    duplicate(geom('喜糖 · 烫双环',seal,M_burnished,C_FINE),gifts)
    # Triangular lobes separate each folded napkin. Loose double hem follows both edges of the linen.
    hems=[]
    for v in (.043,.954):
        hems.append(sweep(lambda t:Vector(folded(t,v))+Vector((0,0,.000515)),.00044,24,5,(0,0,1)))
    duplicate(geom('餐布 · 手缝卷边',hems,M_paleSilk,C_FINE),seats)
furniture()

# A real sign-in book, laid open on the table, lightly ruled with individual page edges.
def guestbook():
    x=8.546;y=-19.11;z=.762
    def bp(a,b,c):return (x+b,y+a,z+c)
    def paper(a,b):return .017+.015*(sin(abs(a)*pi/.218)**.77)+.0024*b
    def page(t,v,s):
        a=s*(.001+t*.209);b=.142*(2*v-1)
        return bp(a,b,paper(a,b))
    blocks=[box(x-.152,y-.22,z,x+.152,y+.22,z+.007)]
    geom('誓约 · 丝绒封皮',blocks,M_velour,C_LOBBY,False,.003)
    leaves=[];lines=[];gilt=[]
    for s in (-1,1):
        leaves.append(surface(50,6,lambda t,v:page(t,v,s)))
        leaves.append(surface(50,2,lambda t,v:(lambda a:bp(a,.142,.008+(paper(a,.142)-.008)*v))(s*(.001+t*.209))))
        leaves.append(surface(4,4,lambda t,v:bp(s*.210,.142*(2*v-1),.008+(paper(.210,.142*(2*v-1))-.008)*t)))
        for i in range(4):
            gilt.append(sweep(lambda t:(lambda a:bp(a,.1423,.008+(paper(a,.142)-.008)*(.12+.17*i)))(s*(.001+t*.209)),.00024,32,4))
        for j in range(9):
            b=-.076+.024*j
            lines.append(sweep(lambda t:(lambda a:bp(a,b,paper(a,b)+.00015))(s*(.022+t*.166)),.000245,32,4))
        for b in [-.123,.127]:
            gilt.append(sweep(lambda t:(lambda a:bp(a,b,paper(a,b)+.00011))(s*(.014+t*.178)),.00052,36,5))
    geom('誓约 · 书页',leaves,M_paper,C_LOBBY);geom('誓约 · 纤线',lines,M_burnished,C_LOBBY)
    gilt+=[pipe([bp(0,-.132,.018),bp(0,.161,.018),bp(0,.186,.008)],.0016,6)]
    geom('誓约 · 金箔',gilt,M_GOLD,C_LOBBY)
    penstart=Vector((x+.009,y-.266,z+.0043));pdir=Vector((.965,-.235,0)).normalized()
    penat=lambda d:tuple(penstart+pdir*d)
    geom('誓约 · 签字笔',[pipe([penat(-.048),penat(.055)],.0058,16)],M_nib,C_LOBBY)
    geom('誓约 · 笔尖',[pipe([penat(-.068),penat(-.05),penat(-.047)],.0047,16),pipe([penat(.052),penat(.057)],.0061,16),pipe([penat(.057),penat(.065)],.0025,14),pipe([penat(.065),penat(.068)],.001,14)],M_GOLD,C_LOBBY)
guestbook()
# Macro prologue on the guest table; coordinate u points along +Y. Keep the band's lower edge in the velvet slit.
RING_ORIGIN=(8.617,-19.53,.76)
def jewelry():
    X,Y,Z=RING_ORIGIN
    def to_world(u,d,z):return X+d,Y+u,Z+z
    cushion=[lathe([(0,.001),(.059,.001),(.061,.003),(.061,.023),(.060,.026),(.053,.029),(.049,.017),(0,.015)],Z,X,Y,96)]
    lip=[hoop(X,Y,Z+.025,.0598,.0009,110,8),hoop(X,Y,Z+.004,.0608,.00067,110,8)]
    geom('戒枕 · 蔷薇绒',cushion,M_velour,C_LOBBY);geom('戒枕 · 金箔滚边',lip,M_rings,C_LOBBY)
    def bolster(t,v):
        u=.0503*cos(2*pi*t)*v;d=.0503*sin(2*pi*t)*v
        z=.0283+.00429*(1-v**2)-.0012*exp(-((d-.002)/.0025)**2)
        return to_world(u,d,z)
    geom('戒枕 · 缎面内托',[surface(118,46,bolster)],M_bisque,C_LOBBY)
    mwork=[];gems=[]
    for man in [True,False]:
        R=.0112 if man else .0100
        ctr=Vector(to_world(-.00958,-.0032,.04025)) if man else Vector(to_world(.01095,.00456,.03958))
        rot=Euler((radians(-11 if man else 10),radians(9 if man else 16),radians(18 if man else -18)),'XYZ').to_matrix()
        w=.00292 if man else .00145
        def ringpt(t,beta,offset=0):
            a=t*2*pi
            r=R+.000888*cos(beta*2*pi)+offset
            return tuple(ctr+rot@Vector((w*sin(beta*2*pi),r*sin(a),r*cos(a))))
        mwork.append(surface(144,28,ringpt))
        if man:
            for beta in [.129,-.129]:
                mwork.append(sweep(lambda t:ringpt(t,beta,.00009),.000134,126,7,rot@Vector((1,0,0))))
        else:
            for s in (-1,1):
                for j in range(8):
                    t=s*(.049+.0197*j)
                    mat=rot@Matrix.Rotation(-2*pi*t,3,'X')
                    gems.append(brilliant(ringpt(t,.0,.000055),.000642,mat,8))
            crown=Vector(ringpt(0,.0,.00156))
            for j in range(6):
                a=2*pi*j/6;v=Vector((cos(a),sin(a),0))
                p0=crown+rot@(v*.001+Vector((0,0,-.00244)))
                p1=crown+rot@(v*.00332+Vector((0,0,.00064)))
                mwork.append(pipe([p0,p1],.000226,8));mwork.append(sph(*p1,.000327,10,6))
            gems.append(brilliant(crown,.00372,rot,16))
    geom('定情 · 双环',mwork,M_rings,C_LOBBY)
    geom('定情 · 切面主石',gems,M_diamond,C_LOBBY,False)
    for center,sz,pow_,color in [((.120,-.073,.195),.064,.084,(1,.859,.728)),((-.045,.10,.14),.043,.044,(.93,.886,1)),((-.127,-.04,.087),.023,.022,(1,.74,.48))]:
        lobj=lamp_area('定情 · 首饰柔光',to_world(*center),to_world(0,0,.039),pow_,sz,.035,color)
        lobj.visible_glossy=True
jewelry()

# Glass votives. A flame is a curved drop with wick and a hot core, not an emissive polyhedron.
wax=PARTS.get('wax',[])
PARTS['flame']=[];PARTS['wax']=[]
wax_turn=[];flame_turn=[];wick=[];rim=[]
for pr in wax:
    _,x,y,z0,z1,r,n=pr
    rad=r*1.125 if z1-z0<.18 else r*1.26
    wax_turn.append(lathe([(0,z0),(rad*.95,z0),(rad,z0+.002),(rad,z1-.002),(rad*.95,z1),(rad*.73,z1-.0008),(rad*.20,z1-.003),(0,z1-.0028)],x=x,y=y,n=28))
    wick.append(cyl(x,y,z1-.003,z1+.008,.00107,7))
    h=.029+rng.random()*.013
    def flame(t,v):
        a=2*pi*v;rr=.0068*sin(pi*t**.666)**1.18
        return (x+rr*cos(a)+.003*t*t,y+rr*sin(a),z1+.005+h*t)
    flame_turn.append(surface(10,11,flame))
    if z0>.75 and z0<.79 and abs(x)<7 and r>.018:
        glow('烛杯 · 蜜色',(x,y,z1+.024),.35,(1,.536,.18),radius=.031)
for x,y,h in [(8.277,-19.61,.102),(8.387,-19.784,.148),(8.254,-19.861,.184),(8.356,-19.361,.081)]:
    z0=.76;z1=z0+h*.75;rad=.027
    wax_turn.append(lathe([(0,z0),(rad,z0),(rad,z1),(rad*.83,z1),(0,z1-.003)],x=x,y=y,n=36))
    wick.append(cyl(x,y,z1-.003,z1+.008,.001,8))
    flame_turn.append(surface(11,13,lambda t,v:(x+.0067*sin(pi*t**.62)*cos(2*pi*v),y+.0067*sin(pi*t**.62)*sin(2*pi*v)+.004*t*t,z1+.005+.031*t)))
    PARTS['glass'].append(tube(x,y,z0,z0+h,.038,32))
    glow('签到台 · 蜜色',(x,y,z1+.024),.25,(1,.556,.22),radius=.034)
for item in PARTS.get('glass',[]):
    verts=item[1];center=sum((Vector(v) for v in verts),Vector((0,0,0)))/len(verts)
    r=math.hypot(verts[0][0]-center.x,verts[0][1]-center.y)
    rim.extend([hoop(center.x,center.y,verts[-1][2],r,.00074,30,5),hoop(center.x,center.y,verts[0][2]+.0018,r,.00158,30,5)])
geom('烛杯 · 厚底磨边',rim,M_roseGold,C_FINE)
geom('烛杯 · 蜂蜡',wax_turn,M_Warmwax,C_FINE);geom('烛杯 · 灯芯',wick,M_nib,C_FINE)
geom('烛杯 · 火焰',flame_turn,M_FLAME,C_FINE)
M_GLASSF=M_glasswork
