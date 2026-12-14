"""Vignette-specific shaping and highlights: all constructed meshes/live lights."""
# A faceted reflection field for the macro solitaire. Scintillation follows the view, not a canned animated effect.
def sparkle():
    nt=M_diamond.node_tree;n=nt.nodes.new;link=nt.links.new
    tc=n('ShaderNodeTexCoord');dot=n('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=(.37,.88,.297)
    link(tc.outputs['Reflection'],dot.inputs[0])
    mul=n('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=7.7;link(dot.outputs['Value'],mul.inputs[0])
    cc=n('ShaderNodeMath');cc.operation='PINGPONG';cc.inputs[1].default_value=1.;link(mul.outputs[0],cc.inputs[0])
    ramp=n('ShaderNodeValToRGB');ramp.color_ramp.interpolation='EASE';cr=ramp.color_ramp
    cr.elements[0].color=(.009,.014,.03,1);cr.elements[1].color=(4.52,4.89,5.76,1)
    cr.elements.new(.26).color=(.05,.11,.226,1)
    cr.elements.new(.47).color=(.854,.663,.537,1)
    cr.elements.new(.82).color=(.179,.205,.297,1)
    link(cc.outputs[0],ramp.inputs[0])
    sf=nt.nodes['Principled BSDF']
    sf.inputs['Emission Strength'].default_value=1.02
    link(ramp.outputs[0],sf.inputs['Emission Color']);link(ramp.outputs[0],sf.inputs['Base Color'])
    X,Y,Z=RING_ORIGIN
    # Three black flags just outside frame for the curved metal reflections.
    mf=material('摄制 · 黑旗',(.008,.006,.009))
    for u,d,z,r,w,h in [(.078,.007,.113,.002,.139,.122),(-.088,.020,.102,.004,.148,.095),(.044,-.083,.083,.093,.003,.082)]:
        ob=geom('戒面 · 反射旗',[box(X+d-w/2,Y+u-r/2,Z+z-h/2,X+d+w/2,Y+u+r/2,Z+z+h/2)],mf,C_AMBI,False)
        ob.visible_camera=ob.visible_shadow=ob.visible_diffuse=ob.visible_transmission=False
        ob.hide_set(True)
    # Beaded gold hair vine, softly out of focus behind the rings, thin enough not to overlap them.
    tendrils=[];beads=[];pearls=[];spark=[]
    for i in range(43):
        a=pi*1.18*(i/42-.5)
        p=Vector((X-.0589*cos(a),Y+.0589*sin(a),Z+.022+.005*sin(3.12*a)))
        q=p+Vector((-.013*cos(a),.006*sin(a)+.003*cos(i*13),rng.uniform(.002,.019)))
        tendrils.append(pipe([p,p.lerp(q,.4)+Vector((0,.001,.002)),q],.00032,5))
        if i%4==0 or i%7==0:spark.append(sph(*q,.00131,8,6))
        elif i%3==0:pearls.append(sph(*q,.00156,10,6))
        else:beads.append(brilliant(q,rng.uniform(.00146,.00242),Euler((.49,.85,i)).to_matrix(),8))
    geom('珠冠 · 黄铜枝',tendrils,M_rings,C_LOBBY);geom('珠冠 · 珠光',pearls,M_PEARL,C_LOBBY)
    geom('珠冠 · 细钻',beads,M_diamond,C_LOBBY,False);geom('珠冠 · 透光',spark,M_FAIRY,C_LOBBY)
sparkle()

# Sculptural twigs with delicate leaves and hanging buds break the spherical outlines of the base clusters.
def spring_boughs():
    stems=[];subtle=[];buds=[];seed= random.Random(914)
    def branch(start,delta,depth=1,flowers=True,flowerScale=1,mode=0):
        P=Vector(start); V=Vector(delta);l=V.length
        up=V.normalized(); perp=up.orthogonal().normalized();side=perp.cross(up).normalized()
        rr=perp*seed.uniform(-.24,.24)+side*seed.uniform(-.21,.21)+Vector((0,0,seed.uniform(.065,.17)))
        def path(t):return P+V*t+l*(rr*4*t*(1-t)+perp*.023*sin(2*pi*t))
        stems.append(sweep(path,max(.00162,l*.004),10,5,perp))
        for i in range(5):
            t=.21+.151*i;v=path(t)
            angle=seed.uniform(-.4,.45)+i*2.40;d=perp*cos(angle)+side*sin(angle)
            m=(up*.54+d*.85).normalized()
            p=v+m*min(.16,l*.32)*seed.uniform(.53,1.06)
            stems.append(pipe([v,v.lerp(p,.5)+Vector((0,0,.008)),p],.00158,5))
            put(seed.choice(['leaf_gold','leaf_gold','leaf_sage','leaf_gold']),v.lerp(p,.19),m,.063*flowerScale*seed.uniform(.8,1.48))
            if mode==1 or i%2==1:buds.append(sph(*p,seed.uniform(.006,.012)*flowerScale,7,4))
            if flowers:
                put(seed.choice(['blossom_cream','blossom_white','blossom_white','blossom_white']),p,up*.2+d,.087*flowerScale*seed.uniform(.72,1.18))
                for j in range(2):
                    pp=p+d*.038*j+Vector((0,0,.016*j))
                    put('blossom_cream',pp,d*.4+Vector((0,.2,.5)),.043*flowerScale)
        if flowers:put(seed.choice(['blossom_white','blossom_cream','rose_blush','rose_ivory']),path(1),up+rr,.070*flowerScale)
    for sign in [-1,1]:
        for j in range(20):
            # Stage banks lean inwards; shorter twig tips around the type.
            d0=seed.uniform(.62,1.07);x0=sign*(3.33 if sign==1 else 3.22)+seed.uniform(-.16,.18)
            z0=seed.uniform(.85,2.72)
            branch((x0,-d0,z0),(-sign*seed.uniform(.44,1.18),seed.uniform(-.18,.18),seed.uniform(.06,.64)),flowerScale=seed.uniform(.86,1.26))
        for j in range(7):
            branch((sign*3.72,-.915,2.26+seed.uniform(-.24,.4)),(sign*seed.uniform(.31,1.06),-.14,seed.uniform(.49,1.05)),flowerScale=1.1)
        for j in range(20):
            d=seed.uniform(2.76,11.65)
            branch((sign*1.34,-d,tstage_h(d)*.62),(sign*seed.uniform(-.27,.39),seed.uniform(-.3,.3),seed.uniform(.18,.498)),flowerScale=seed.uniform(.55,.91))
        for j in range(7):
            branch((sign*1.61,-12.82,.59),(sign*seed.uniform(-.46,.59),seed.uniform(-.62,.42),seed.uniform(.31,.87)),flowerScale=.93)
        for j in range(8):
            branch((sign*1.86,-7.4,1.34),(sign*seed.uniform(-.47,.34),seed.uniform(-.43,.43),seed.uniform(-.35,.39)),flowerScale=.87)
        for j in range(6):
            branch((sign*1.49,-23.24,.56),(sign*seed.uniform(-.48,.51),seed.uniform(-.64,.54),seed.uniform(.44,1.02)),flowerScale=.91)
    for (tx,ty) in TABLES:
        for j in range(5):
            ang=pi*2*(j+seed.uniform(-.2,.2))/5
            branch((tx+.117*cos(ang),ty+.117*sin(ang),1.63),(.335*cos(ang),.335*sin(ang),seed.uniform(.1,.27) if j%2==0 else -.237),flowerScale=.71)
        # A few slim fixed warm lights inside each centrepiece.
        for j in range(6):
            a=2*pi*(j+seed.uniform(-.2,.2))/6
            put('bulb',(tx+.272*cos(a),ty+.272*sin(a),1.65+seed.uniform(-.11,.113)),(0,0,1),.015)
        for j in range(4):
            a=(j+.15)*pi*.5;hh=seed.uniform(.13,.36)
            x=tx+.205*cos(a); y=ty+.205*sin(a)
            stems.append(pipe([(x,y,1.566),(x,y,1.47-hh)],.001,4))
            for i in range(3):put('crystal',(x,y,1.47-hh+i*.021),(0,0,1),.0175)
    for j in range(13):
        branch((14.43,seed.choice([-11.46,-14.60]),.66),(-seed.uniform(.19,.31),seed.uniform(-.38,.35),seed.uniform(.22,.61)),flowerScale=.9)
    geom('疏枝 · 金色枝干',stems,M_thread,C_BOT);geom('疏枝 · 花苞',buds,M_GOLD,C_BOT)
spring_boughs()

# The star curtain and hotel windows have a second layer of sheer underdrape masking the hard edges of the old sash.
def window_veil():
    fw=Frame(-7,0,0,1,1,0)
    curtain_fabric=velvet('窗纱 · 烟紫',(.253,.182,.195))
    lt=[];bars=[];tulle=[]
    for y in (-3.25,-9.75,-16.25,-22.75):
        tulle.append(sheet(fw,y-2.874,y+2.874,.012,3.102,d=.221,amp=.046,pitch=.243,flare=.4))
        for x in (-1,1):
            bars.append(fw.box(y+x*2.797-.008,.313,0,y+x*2.797+.008,.352,3.132))
            spot('窗纱 · 金色落光',fw.p(y+x*1.99,.806,2.989),fw.p(y+x*1.53,.245,.328),33,53,rgb=(1,.553,.382),radius=.104)
        for j in range(11):
            u=y+(j-5)*.497
            bulbs(fw,[(u,.33,3.0),(u,.314,seed2.uniform(.9,2.38))],step=.147,size=(.009,.016))
        lt.append(fw.box(y-2.81,.311,3.073,y+2.81,.337,3.091))
    geom('西墙 · 轻纱',tulle,curtain_fabric,C_STARS)
    geom('西墙 · 外弦',lt,M_fine,C_STARS,False);geom('西墙 · 细框',bars,M_roseGold,C_STARS,False)
seed2=random.Random(717)
window_veil()
# Add scalloped gold veining to the screen and a few sparks following the contour of each rising edge.
def strokes():
    strokes=[];glowline=[];spark=[];stardust=[]
    for sg in (-1,1):
        def orbit(t,j):
            k=j/20
            return (sg*(1.18+2.93*t),-.189-.017*k,.55+(.522+.269*k)*t+(1.80+.59*k)*t*t+.071*sin(pi*t*2+sg*.65)*t+.094*sin(pi*t)*(1+k))
        for j in range(21):
            if j%6==2:glowline.append(sweep(lambda t:orbit(t,j),.0037,72,6,(0,1,0)))
            else:strokes.append(sweep(lambda t:orbit(t,j),.00268,72,6,(0,1,0)))
        for i in range(196):
            t=seed2.uniform(.042,.89);x,y,z=orbit(t,20);z+=abs(seed2.gauss(0,.243))+.081
            if z>3.354:continue
            r=seed2.uniform(.0033,.014)
            (spark if i%9==0 else stardust).append(sph(x,y-.03,z,r,6,4))
        # backlit halo on the two outer rose towers
        x0=sg*3.55
        for j in range(3):
            def outline(t):
                a=pi*(t-.13)
                return (x0+sg*(.93+.08*j)*cos(a),-.486-.021*j,1.33+(1.906+.084*j)*sin(a))
            strokes.append(sweep(outline,.011,96,7,(0,1,0)))
            if j==1:glowline.append(sweep(outline,.014,96,7,(0,1,0)))
    geom('蝶翼 · 流线',strokes,M_roseGold,C_SET)
    geom('蝶翼 · 发光嵌线',glowline,M_filament,C_SET)
    geom('蝶翼 · 点金',stardust,M_GOLD,C_SET)
    geom('蝶翼 · 星点',spark,M_FAIRY,C_SET)
strokes()
# Suspended petal lanterns with concentric gold stamens and wire edges.
filigree=[];points=[];stam=[]
for key,pt,normal,size,spin,grp in INST:
    if key!='lamp':continue
    q=Vector((0,0,1)).rotation_difference(normal)@Quaternion((0,0,1),spin)
    cv=lambda r,a,z:tuple(pt+q@Vector((r*cos(a)*size,r*sin(a)*size,z*size)))
    for j in range(31):
        a=2*pi*j/31;r=seed2.uniform(.157,.272)
        end=cv(r,a,seed2.uniform(.424,.601))
        stam.append(pipe([cv(.06,a,.1),end],.00193,6));points.append(sph(*end,.00536,7,5))
    for i in [0,1]:
        filigree.append(sweep(lambda t:cv((.85 if i==0 else .58)+.068*cos((7 if i==0 else 6)*t*2*pi),t*pi*2,.226 if i==0 else .408),.00245,156,6,normal))
geom('花灯 · 纤缘',filigree+stam,M_GOLD,C_STARS);geom('花灯 · 金蕊',points,M_filament,C_STARS)
