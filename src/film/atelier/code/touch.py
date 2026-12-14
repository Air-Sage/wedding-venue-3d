"""Macro surfaces, edge construction, candle glass and live flames."""
def couture():
    # Tailor the twin openings to the actual angles of the rings, with a soft microscopic nap.
    X,Y,Z=RING_ORIGIN
    suppress('戒枕 · 缎面内托');suppress('定情 · 软枕压缝')
    R=random.Random(2178)
    surface_velvet=velvet('戒枕 · 粉杏短绒',(.461,.172,.138))
    tune(surface_velvet,Sheen_Weight=.393,Sheen_Roughness=.539,Sheen_Tint=(.844,.536,.415,1))
    nt=surface_velvet.node_tree;new=nt.nodes.new;link=nt.links.new;bs=nt.nodes['Principled BSDF']
    tc=new('ShaderNodeTexCoord');pos=new('ShaderNodeVectorMath');pos.operation='MULTIPLY';pos.inputs[1].default_value=(14.,9.1,12.)
    link(tc.outputs['Object'],pos.inputs[0])
    tex=new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(LAB/'tex'/'velour_velvet_nor_gl.jpg'),check_existing=True)
    tex.image.colorspace_settings.name='Non-Color';link(pos.outputs[0],tex.inputs[0])
    nm=new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.857;link(tex.outputs[0],nm.inputs[1])
    pat=new('ShaderNodeTexNoise');pat.inputs['Scale'].default_value=552.;pat.inputs['Detail'].default_value=2
    link(pos.outputs[0],pat.inputs[0])
    bm=new('ShaderNodeBump');bm.inputs['Strength'].default_value=.473;bm.inputs['Distance'].default_value=.000064
    link(nm.outputs[0],bm.inputs['Normal']);link(pat.outputs[0],bm.inputs['Height']);link(bm.outputs[0],bs.inputs['Normal'])
    tint=new('ShaderNodeValToRGB');link(pat.outputs[0],tint.inputs[0]);link(tint.outputs[0],bs.inputs['Base Color'])
    tint.color_ramp.elements[0].color=(.236,.068,.062,1);tint.color_ramp.elements[1].color=(.57,.271,.235,1)
    def slit(u,d):
        h=0.
        for pu,pd,slope,L,W in [(-.01092,-.00552,-.325,.0108,.00262),(.00856,.00198,.321,.01019,.00158)]:
            a=(u-pu)/L;b=(d-pd-(u-pu)*slope)/W
            if abs(a)<1.8 and abs(b)<6:
                h+=.00142*exp(-a**6-2.364*b*b)+.00034*exp(-a**4-.344*b*b)-.000211*exp(-a**4-4.31*(abs(b)-1.263)**2)
        return h
    def ztop(u,d):
        return .0283+.00431*(1-(u*u+d*d)/.0503**2)-slit(u,d)+.000098*sin(594*u+77*d)*sin(264*d)
    def pad(t,v):
        a=2*pi*t
        u=.0505*cos(a)*v;d=.0505*sin(a)*v
        return X+d,Y+u,Z+ztop(u,d)
    geom('戒台 · 植绒分缝',[surface(320,168,pad)],surface_velvet,C_INSET)
    tufts=[];moraine=[]
    for j in range(27180):
        u=R.uniform(-.0366,.0366);d=R.uniform(-.0199,.0275)
        if u*u+d*d>.048**2:continue
        z=Z+ztop(u,d)
        height=R.uniform(.000053,.000273)*(1.48 if j%153==2 else 1.)
        x=X+d;y=Y+u;sw=R.uniform(.000006,.000021);dx=R.uniform(-.00007,.000106)
        hair=('mesh',[(x,y-sw,z-.000034),(x+sw,y+sw,z-.000034),(x+dx+.000017,y+R.uniform(-.000082,.000082),z+height)],[(0,1,2)])
        (moraine if j%4==0 else tufts).append(hair)
    for name,parts,color in [('暗绒',tufts,(.232,.078,.073)),('迎光绒',moraine,(.69,.334,.314))]:
        mm=tune(material('植绒 · '+name,color,rough=.8),Sheen_Weight=.269)
        ob=hard('戒台 · '+name,parts,mm,C_INSET,0);ob.visible_shadow=False
    # Keep controlled dispersion highlights in the brightest facets.
    bs_g=M_diamond.node_tree.nodes['Principled BSDF']
    bs_g.inputs['Emission Strength'].default_value=.943
    for node in M_diamond.node_tree.nodes:
        if node.type=='MIX_SHADER':node.inputs[0].default_value=.538
    # Brush the reflection with two broad white cards, one narrow silver rim, and a pin glint.
    for delta,aim,power,size,sz,clr in [((.04,.018,.119),(.004,.008,.048),.009,.058,.006,(.814,.933,1.)),
                ((-.029,.036,.072),(.003,.01,.054),.00183,.038,.009,(1.,.95,.835)),
                ((.002,-.066,.088),(-.001,-.008,.044),.0041,.006,.052,(.964,.927,1.))]:
        lamp=lamp_area('定情 · 白卡',Vector(RING_ORIGIN)+Vector(delta),Vector(RING_ORIGIN)+Vector(aim),power,size,sz,clr)
        lamp.visible_diffuse=False
    # Brushed writing instrument with two cap bands and a tapering paper clip.
    p=Vector((8.555,-19.376,.7663));d=Vector((.965,-.235,0)).normalized();parts=[]
    for b in (-.046,-.043,.009,.011,.046,.05):
        c=p+b*d
        parts.append(pipe([c,c+d*.00067],.00608,20))
    parts.append(pipe([p-.044*d+Vector((0,0,.0057)),p-.042*d+Vector((0,0,.0072)),p-.018*d+Vector((0,0,.0069)),p-.014*d+Vector((0,0,.0058))],.00093,8))
    geom('签到 · 金笔夹',parts,M_rings,C_INSET)
    # Silk page markers and round seal on the right hand title page.
    leaves=[]
    def paperpos(u,v,w=.00029):return 8.546+v,-19.11+u,.779+.015*(max(.0,sin(abs(u)*pi/.218))**.77)+.0024*v+w
    for side in [-1,1]:
        for r in (.0102,.0111):
            leaves.append(sweep(lambda t:paperpos(side*.099+r*cos(2*pi*t),-.101+r*sin(2*pi*t)),.000231,54,6))
        for side_ in [-1,1]:
            leaves.append(sweep(lambda t:paperpos(side*(.099+side_*(.017+.051*t)),-.101),.00032,30,5))
            leaves.append(sweep(lambda t:paperpos(side*(.099+.0091*cos(2*pi*t)+.004*side_),-.101+.0064*sin(2*pi*t)),.000437,44,6))
    geom('签到簿 · 烫金压花',leaves,M_burnished,C_INSET)
    def ribbon(t,v):
        x=8.548+t*.214+.0024*sin(2.1*t+v*.7)
        z=.781+.001*sin(t*3.75)-.013*(1+math.tanh((t-.76)*25))*.5+.0021*sin(9.52*t)
        return (x,-19.112+.007*(v-.5)+t**3*.0245,z+.00038*sin(v*5.08))
    geom('签到簿 · 双层书签',[surface(57,7,ribbon)],M_bisque,C_INSET)
couture()

def candleglass():
    # Sufficient transmission depth for four interfaces in the front and a second glass in the background.
    scene.cycles.max_bounces=8;scene.cycles.transmission_bounces=7
    scene.cycles.glossy_bounces=4;scene.cycles.diffuse_bounces=2
    scene.cycles.sample_clamp_indirect=4.1;scene.cycles.blur_glossy=.711
    R=random.Random(173424)
    def shadow_tint(m,clear=0.):
        nt=m.node_tree;n=nt.nodes.new;link=nt.links.new
        bs=nt.nodes['Principled BSDF'];out=nt.nodes.get('Material Output')
        path=n('ShaderNodeLightPath');tr=n('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.978,.978,.982,1)
        al=n('ShaderNodeMath');al.operation='MAXIMUM';al.inputs[1].default_value=clear;link(path.outputs['Is Shadow Ray'],al.inputs[0])
        mix=n('ShaderNodeMixShader');link(al.outputs[0],mix.inputs[0]);link(bs.outputs[0],mix.inputs[1]);link(tr.outputs[0],mix.inputs[2])
        link(mix.outputs[0],out.inputs[0])
    for name in ['玻璃 · 无铅水晶杯','转盘玻璃']:
        if name in bpy.data.materials:shadow_tint(bpy.data.materials[name])
    # Save bounces for the stemware and let the votive wall retain its Fresnel reflection.
    ob=bpy.data.objects.get('婚礼_玻璃');suppress('婚礼_玻璃');suppress('烛杯 · 厚底磨边')
    sheaths=[];bases=[];lines=[]
    for shape in PARTS['glass']:
        points=shape[1];p0=Vector(points[0]);p1=Vector(points[-1]);centre=sum([Vector(p) for p in points],Vector((0,0,0)))/len(points)
        x,y=centre[:2];r=p0.x-x;z0,z1=p0.z,p1.z
        sheaths.append(tube(x,y,z0+.0037,z1,r,56))
        bases.append(lathe([(.00001,z0),(r-.002,z0),(r-.0005,z0+.0013),(r,z0+.004),(r-.001,z0+.00479),(.00002,z0+.00479)],x=x,y=y,n=56))
        lines+=[hoop(x,y,z1,r,.00094,56,7),hoop(x,y,z0+.0022,r-.00048,.00159,56,7)]
    geom('烛盏 · 高硼硅罩',sheaths,M_glasswork,C_INSET)
    geom('烛盏 · 旋压底座',bases,M_gardenstone,C_INSET)
    geom('烛盏 · 描金口',lines,M_lampbrass,C_INSET)
    nt=M_glasswork.node_tree
    for n in nt.nodes:
        if n.type=='MATH' and n.operation=='MULTIPLY_ADD':
            n.inputs[1].default_value=.726;n.inputs[2].default_value=.025
        if n.type=='BSDF_TRANSPARENT':n.inputs[0].default_value=(.985,.964,.929,1)
        if n.type in ('BSDF_ANISOTROPIC','BSDF_GLOSSY'):n.inputs['Roughness'].default_value=.031
    # Replace flat discs with a shallow pool of liquid wax and a translucent rim around the wick.
    balm=[];glob=[];wickblack=[];edges=[];fuels=[]
    for pr in wax:
        _,x,y,z0,z1,r,n_=pr
        if z0<.75 or abs(x)>6.94 or r<.018:continue
        rad=r*(1.125 if z1-z0<.18 else 1.26)
        phase=R.random()*6.28
        def wickpool(t,v):
            a=2*pi*t;rho=rad*(1.013-.883*v**.79)
            h=z1+.00114+.00056*cos(a*4.5+phase)+.00077*sin(a*2+phase)
            h-=.00365*v**.74-.0018*sin(pi*v*1.266)
            return (x+rho*cos(a),y+rho*sin(a),h)
        balm.append(surface(51,9,wickpool))
        def softside(t,v):
            x0,y0,zc=wickpool(t,0.)
            a=2*pi*t
            r0=rad*(.9977+.0178*v**.697)
            return (x+r0*cos(a),y+r0*sin(a),zc*v+(z1-.006)*(1-v))
        balm.append(surface(51,5,softside))
        glob.append(lathe([(0,z1-.0011),(.0051,z1-.00113),(.0077,z1-.00108),(.0099,z1-.00058)],x=x,y=y,n=32))
        wickblack.append(pipe([(x,y,z1-.001),(x+.00013,y-.00014,z1+.0053),(x+.00069,y-.00011,z1+.0092)],.00078,8))
        edges.append(hoop(x,y,z0+.005,rad+.00006,.00024,42,5))
        fuels.append([x,y,z1,phase])
    geom('烛盏 · 起伏蜡檐',balm,M_Warmwax,C_INSET)
    geom('烛盏 · 燃芯',wickblack,material('烛芯 · 炭黑',(.016,.009,.007),rough=.936),C_INSET)
    geom('烛盏 · 蜜蜡',glob,material('融蜡',(.942,.621,.278),rough=.093),C_INSET)
    geom('烛盏 · 压纹',edges,M_Warmwax,C_INSET)
    # Layered emission gradient. Thin blue base and near-white core with amber, slightly translucent edges.
    fire=bpy.data.objects.get('烛杯 · 火焰')
    mesh=fire.data
    fac=mesh.attributes.new('flamet','FLOAT','POINT')
    shapes=[];offset=0
    for part in flame_turn:
        verts=part[1];zs=[v[2] for v in verts];z0=min(zs);span=max(zs)-z0
        phase=R.random()*6.28
        for i,v in enumerate(verts):
            t=(v[2]-z0)/span
            fac.data[offset+i].value=t
            shapes.append((t,phase))
        offset+=len(verts)
    m=noemit(material('烛焰 · 内焰与余辉',(1.,.564,.156),rough=.3))
    mesh.materials[0]=m;nt=m.node_tree;n=nt.nodes.new;link=nt.links.new
    attr=n('ShaderNodeAttribute');attr.attribute_name='flamet';ramp=n('ShaderNodeValToRGB');cr=ramp.color_ramp
    cr.interpolation='EASE'
    cr.elements[0].color=(.086,.071,.322,1.);cr.elements[1].color=(2.7,.38,.046,1.)
    for t,col in [(.080,(.473,.25,.193)),(.175,(2.86,.795,.073)),(.379,(14.2,6.811,.994)),(.629,(21.8,12.1,3.456)),(.818,(10.67,4.51,.651))]:
        cr.elements.new(t).color=(*col,1.)
    link(attr.outputs['Fac'],ramp.inputs[0])
    em=n('ShaderNodeEmission');link(ramp.outputs[0],em.inputs[0]);em.inputs[1].default_value=1.13
    trans=n('ShaderNodeBsdfTransparent');layer=n('ShaderNodeLayerWeight');fade=n('ShaderNodeMapRange')
    fade.inputs['To Min'].default_value=.054;fade.inputs['To Max'].default_value=.721
    link(layer.outputs['Facing'],fade.inputs[0]);mix=n('ShaderNodeMixShader');link(fade.outputs[0],mix.inputs[0])
    link(em.outputs[0],mix.inputs[1]);link(trans.outputs[0],mix.inputs[2]);link(mix.outputs[0],nt.nodes['Material Output'].inputs[0])
    # Independent nonrepeating width, lift and lean keys. A gentle lateral draft, no conspicuous camera shake.
    fire.shape_key_add(name='静置')
    for axis in (0,1):
        sh=fire.shape_key_add(name='微风' if axis==0 else '呼吸')
        sh.slider_min=-1.0;sh.slider_max=1.
        for i,(t,phase) in enumerate(shapes):
            sh.data[i].co.x+=.0031*t**2.27*cos(phase+axis*1.5)
            sh.data[i].co.y+=.00234*t**1.85*sin(phase+axis*1.5)
            sh.data[i].co.z+=.00326*t**2*sin(phase*2.1+axis*1.5)
        for f in range(-3,1448,3 if axis==0 else 4):
            sh.value=.427*sin(f*.2462+axis*3.)+.369*sin(f*.61736+axis*2.)+.146*sin(f*.1567)
            sh.keyframe_insert(data_path='value',frame=f)
    # Smooth, realistically thick turntable with a clear-green edge and a bearing ring.
    suppress('婚礼_转盘');discs=[];bands=[]
    for tx,ty in TABLES:
        discs.append(lathe([(.0,.76),(.446,.76),(.4497,.7611),(.45,.762),(.45,.772),(.448,.7739),(.446,.774),(0,.774)],x=tx,y=ty,n=96))
        bands.append(hoop(tx,ty,.7598,.317,.00305,72,7))
    geom('席面 · 玻璃转盘',discs,M_SUSAN,C_INSET)
    geom('席面 · 托轨',bands,M_al,C_INSET)
    tune(M_SUSAN,Base_Color=(.863,.908,.892,1),Roughness=.071,Transmission_Weight=.84)
candleglass()
