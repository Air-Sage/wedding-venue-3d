"""Eight true openings in the west wall. Smoked glazing, gauze, tree parallax and a blue-hour sky."""
def opening_glass():
    m=material('玻璃 · 外窗双影',(.81,.87,.92),rough=.039)
    nt=m.node_tree;n=nt.nodes.new;link=nt.links.new
    fs=n('ShaderNodeFresnel');fs.inputs['IOR'].default_value=1.52
    sc=n('ShaderNodeMath');sc.operation='MULTIPLY_ADD';sc.inputs[1].default_value=.41;sc.inputs[2].default_value=.045
    link(fs.outputs[0],sc.inputs[0])
    tr=n('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.907,.949,.979,1)
    rf=n('ShaderNodeBsdfGlossy');rf.inputs['Roughness'].default_value=.032
    mix=n('ShaderNodeMixShader');link(sc.outputs[0],mix.inputs[0]);link(tr.outputs[0],mix.inputs[1]);link(rf.outputs[0],mix.inputs[2])
    link(mix.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
    return m
M_veld=velvet('外窗 · 孔雀灰绒',(.055,.091,.106))
M_sheer=material('外窗 · 亚麻纱',(.742,.68,.517),rough=.776)
M_bark=material('庭院 · 香樟树皮',(.066,.041,.033),rough=.93)
M_gardenstone=material('窗台 · 深灰石',(.168,.151,.137),rough=.582)
M_gardenlights=noemit(material('庭院 · 琥珀小灯',(.749,.418,.152),emit=5.7,emit_rgb=(1,.514,.215)))
def daylight():
    suppress('西墙 · 轻纱');suppress('宴会厅_窗帘')
    bpy.data.objects['宴会厅_窗玻璃'].data.materials[0]=opening_glass()
    soften('宴会厅_窗框',.003)
    nt=M_sheer.node_tree;link=nt.links.new;n=nt.nodes.new
    surf=nt.nodes['Principled BSDF'];surf.inputs['Sheen Weight'].default_value=.37
    tr=n('ShaderNodeBsdfTransparent');tr.inputs['Color'].default_value=(.971,.968,.963,1)
    tsh=n('ShaderNodeBsdfTranslucent');tsh.inputs[0].default_value=(.843,.778,.713,1)
    f=n('ShaderNodeMixShader');f.inputs[0].default_value=.43;link(surf.outputs[0],f.inputs[1]);link(tsh.outputs[0],f.inputs[2])
    comb=n('ShaderNodeMixShader');comb.inputs[0].default_value=.414;link(tr.outputs[0],comb.inputs[1]);link(f.outputs[0],comb.inputs[2])
    link(comb.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
    fw=Frame(-7,0,0,1,1,0);glazing=[];brass=[];silk=[];drape=[];veil=[];slab=[];shadowgap=[]
    hue=(.491,.716,1.)
    R=random.Random(44239)
    for idx,y in enumerate(HALL_DOORS):
        drape.append(sheet(fw,y-.942,y+.944,.008,3.101,d=.145,amp=.043,pitch=.182,flare=.35))
        for s in (-1,1):
            u=y+s*1.675
            x0=min(u-.8,u+.8);x1=x0+1.60
            slab+=[fw.box(x0-.05,-.204,.667,x1+.05,.121,.711)]
            brass.append(fw.box(x0,-.089,.718,x1,-.071,.729))
            # Velvet wings frame the view. In front, a narrow asymmetric gauze layer peels off the glass.
            cloth=R.uniform(.313,.497)
            drape.append(sheet(fw,y+s*(2.475-cloth),y+s*2.855,.007,3.111,d=.186,amp=.062,pitch=.133,flare=.32))
            veil.append(sheet(fw,y+s*.836,y+s*R.uniform(1.402,1.613),.011,3.082,d=.071,amp=.028,pitch=.101,flare=.29))
            veil.append(sheet(fw,y+s*R.uniform(1.945,2.067),y+s*2.535,.011,3.085,d=.083,amp=.024,pitch=.117,flare=.28))
            brass.append(fw.box(y+s*2.49-.013,.159,.02,y+s*2.49+.013,.185,3.102))
            shadowgap.append(fw.box(x0,-.035,3.033,x1,.101,3.074))
            # A slight blue edge from real apertures, without a blanket ambient fill across the room.
            light=lamp_area('窗光 · 蓝调柔光',( -6.598,u,1.961),(-2.85,u+1.14,.842),23.8,.878,2.17,hue)
            light.data.spread=radians(112)
            light.visible_glossy=False
    geom('西窗 · 侧幔',drape,M_veld,C_NAT)
    gauze=geom('西窗 · 垂纱',veil,M_sheer,C_NAT)
    gauze.visible_shadow=False
    hard('西窗 · 黄铜轨道',brass,M_uplight,C_NAT,.0018)
    hard('西窗 · 退台石槛',slab,M_gardenstone,C_NAT,.005)
    hard('西窗 · 顶槽',shadowgap,M_bakelite,C_NAT,.003)
    # The sky and far landscape are an environment projected at infinity. Foreground branches are geometry.
    nt=scene.world.node_tree;n=nt.nodes.new;link=nt.links.new
    env=n('ShaderNodeTexEnvironment')
    env.image=bpy.data.images.load(str(LAB/'tex'/'bryanston_park_sunrise_hdri.hdr'),check_existing=True)
    cn=n('ShaderNodeTexCoord');mapping=n('ShaderNodeMapping')
    mapping.inputs['Rotation'].default_value=(0.,-.058,1.48)
    link(cn.outputs['Generated'],mapping.inputs[0]);link(mapping.outputs[0],env.inputs[0])
    tint=n('ShaderNodeVectorMath');tint.operation='MULTIPLY';tint.inputs[1].default_value=(.365,.56,1.04)
    link(env.outputs['Color'],tint.inputs[0]);bg=nt.nodes.get('Background')
    link(tint.outputs[0],bg.inputs['Color']);bg.inputs['Strength'].default_value=1.285
    scene.world.cycles.sampling_method='MANUAL';scene.world.cycles.sample_map_resolution=512
daylight()
def garden():
    R=random.Random(4991)
    bark=[];sills=[];led=[];placeholders=[]
    for k in range(11):
        lamp=(-10.23+R.uniform(-.7,.8),-31.1+3.3*k, R.uniform(-.39,1.42))
        x,y,z=lamp
        bark.append(cyl(x,y,-2.91,z,.028,8))
        led.append(cyl(x,y,z,z+.23,.047,12))
        bark.append(cyl(x,y,z+.23,z+.263,.071,12))
    for k in range(3):
        leaves=[];twigs=[]
        for j in range(12):
            az=j*2.3999+R.uniform(-.261,.265)
            t=R.uniform(.16,.54)
            root=Vector((.035*cos(az),.031*sin(az),R.uniform(.0,.099)))
            delta=Vector((t*cos(az),t*sin(az),R.uniform(-.16,.33)))
            twigs.append(pipe([root,root+.57*delta+Vector((0,0,.038)),root+delta],.0053,4))
            for i in range(11):
                o=root+(.26+.073*i)*delta
                a=az+(-1 if i%2 else 1)*R.uniform(.42,1.91)
                b=Vector((cos(a),sin(a),0))
                side=Vector((-sin(a),cos(a),R.uniform(-1.,1.)))
                length=R.uniform(.102,.204);width=R.uniform(.023,.046)
                dz=R.uniform(-.08,.125)
                def leaf(t,v):
                    s=v*2-1
                    return o+b*t*length+side*s*width*sin(pi*(.01+.98*t))**.8+Vector((0,0,dz*t+.026*sin(t*pi)+.01*abs(s)))
                leaves.append(surface(4,2,leaf))
        leafmat=material('庭院 · 樟树叶',[(.077,.151,.046),(.086,.164,.087),(.133,.174,.058)][k],rough=.43)
        orig=geom('庭院 · 樟叶',leaves,leafmat,C_NAT)
        twig=geom('庭院 · 末梢',twigs,M_bark,C_NAT)
        placeholders.append((orig,twig))
    # Branches at three different depths. Their silhouettes move relative to one another in the reverse shot.
    used=set()
    def crown(origin,axis,depth,r):
        p0=Vector(origin);pv=Vector(axis)
        p1=p0+pv+Vector((R.uniform(-.041,.041),R.uniform(-.064,.071),R.uniform(-.113,.147)))
        bark.append(pipe([p0,p0+.516*pv+Vector((0,.095,.046)),p1],r,6))
        if depth:
            for i in [-1,1]:
                d=Euler((R.uniform(-.85,.817),i*R.uniform(.388,.816),R.uniform(.0,2*pi))).to_matrix()@pv
                if d.z<-.4:d.z*=.5
                crown(p1,d*.693,depth-1,r*.58)
        else:
            k=R.randrange(len(placeholders));a=R.uniform(0,6.28)
            scl=R.uniform(.78,1.442)
            for obj in placeholders[k]:
                if k in used:
                    new=obj.copy();C_NAT.objects.link(new)
                else:new=obj
                new.location=p1;new.rotation_euler=(R.uniform(-.48,.468),R.uniform(-.4,.5),a)
                new.scale=(scl,scl,.826*scl)
            used.add(k)
    for k in range(13):
        x,y,z=-12.421-R.uniform(-.87,4.652),-32.21+k*3.05+R.uniform(-.855,.697),-3.023
        p=Vector((x,y,z))
        target=p+Vector((R.uniform(-.317,.373),R.uniform(-.56,.56),R.uniform(3.172,4.002)))
        bark.append(pipe([p,(p+target)*.5+Vector((-.081,.253,.0)),target],R.uniform(.107,.175),9))
        for j in range(4):
            a=2*pi*(j/4.+R.uniform(-.06,.06))
            crown(target,Vector((.865*cos(a),.865*sin(a),R.uniform(.455,1.227))),3,.0514)
    geom('庭院 · 干枝',bark,M_bark,C_NAT)
    hard('庭院 · 低位路灯',led,M_gardenlights,C_NAT,.001)
    hard('庭院 · 庭台',[box(-22,-42,-3.265,-7.4,7,-3.011)],M_gardenstone,C_NAT,.005)
garden()
