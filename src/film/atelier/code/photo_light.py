"""Cinematography. Separate the lighting families through their direction and the colour of their bounce."""
def motivate():
    R=random.Random(20353323)
    def gain(d,q):
        if d.animation_data and d.animation_data.action:
            for layer in d.animation_data.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for curve in bag.fcurves:
                            if curve.data_path!='energy':continue
                            for k in curve.keyframe_points:
                                k.co.y*=q;k.handle_left.y*=q;k.handle_right.y*=q
                            curve.update()
        d.energy*=q
    def soft(name,pt,aim,power,sx,sy,rgb,angle=140.,gloss=False):
        ob=lamp_area(name,pt,aim,power,sx,sy,rgb)
        ob.visible_glossy=gloss;ob.data.spread=radians(angle)
        return ob
    def kick(name,pt,aim,power,width,hue,blend=.82,r=.11):
        return spot(name,pt,aim,power,width,blend,hue,r)
    # Warmer pools of centre light sit against neutral ice-blue edge light. Slight manufacturing differences per bulb.
    for ob in list(scene.objects):
        if ob.type!='LIGHT':continue
        n=ob.name;d=ob.data
        if d.type=='SPOT':
            d.shadow_soft_size=max(.05,d.shadow_soft_size)*R.uniform(.82,1.21)
            gain(d,R.uniform(.879,1.137))
        if n.startswith('宴会厅_吊灯光'):
            d.color=(1.,.862,.722);gain(d,1.96)
        if n.startswith('窗光 ·'):
            d.color=(.408,.643,1);gain(d,1.84)
        if n.startswith('席间 · 天际光'):gain(d,.76)
        if n.startswith('餐桌追光'):
            gain(d,1.32);d.color=(1.,.816,.648)
        if n.startswith('桌花 · 摄影边光'):
            d.color=(1.,.823,.766);gain(d,1.29 if ob.location.x<0 else .96)
        if n.startswith('餐桌柔光'):
            d.color=(.938,.892,1.);gain(d,1.12)
        if n.startswith('舞台面光'):
            gain(d,.693 if abs(ob.location.x)<.01 else .9);d.color=(1.,.899,.802)
        if n.startswith('舞台 · 柔光箱'):gain(d,.711)
        if n.startswith('后缘光'):gain(d,1.41)
        if n.startswith('通道花艺光'):
            gain(d,1.34);d.color=(1.,.934,.847)
        if n.startswith(('花径 · 路引','T台花艺光','T台花艺侧光')):
            d.color=(1.,.845,.781) if ob.location.x<0 else (.947,.922,1.)
            gain(d,1.34)
        if n.startswith('T台中线光'):
            d.color=(1.,.95,.819);gain(d,.847)
        if n.startswith('吊花光'):
            d.color=(1.,.894,.825);gain(d,.918)
        if n.startswith('花门光'):
            d.color=(1.,.87,.771);gain(d,1.152)
        if n.startswith('留影区_壁灯光'):gain(d,.368)
        if n.startswith('留影区_射灯'):
            d.color=(1,.79,.609)
            gain(d,.843 if ob.location.y<-13 else .911)
        if n.startswith('留影区_面光'):
            d.color=(.963,.948,1.);gain(d,.833 if ob.location.y<-13.05 else .68)
        if n.startswith('签到_幕光'):
            d.color=(1.,.781,.659);gain(d,.872)
        if n.startswith('签到_桌光'):
            d.color=(.882,.894,1.);gain(d,1.132)
        if n.startswith('签到_牌光'):d.color=(1.,.854,.74);gain(d,.903)
        if n.startswith('星光幕'):gain(d,.917)
        if n.startswith('烛杯 · 蜜色'):gain(d,1.32)
    # Subtle fanning over the bevel of the recessed ceiling. The light source remains tucked behind the cornice.
    for y0,y1 in COF_Y:
        for xi in (-3.05,3.05):
            for k in [-1,1]:
                y=(y0+y1)*.5+k*((y1-y0)*.5-.417)
                soft('酒店 · 内槽反光',(xi,y,4.335),(xi,y-.236*k,4.439),3.82,3.44,.061,(1,.829,.623),114.)
                x=xi+k*1.74
                soft('酒店 · 侧槽反光',(x,(y0+y1)/2.,4.335),(x-.236*k,(y0+y1)/2.,4.439),3.89,min(3.86,y1-y0-.89),.061,(1,.86,.72),118.)
            soft('酒店 · 水晶反射',(xi,(y0+y1)*.5,3.68),(xi,(y0+y1)*.5,4.43),3.66,1.63,1.16,(.915,.944,1.),109.)
    # Evening window wash. A neutral strip shapes the right-hand mirror cladding.
    for y in (-5.71,-12.38,-18.,-24.16):
        soft('窗光 · 天际线',(-6.37,y,2.76),(-1.342,y+2.45,.17),24.6,1.76,.659,(.48,.691,1.),77.)
    for y in (-6.53,-13.03,-19.61):
        soft('酒店 · 铜镜掠光',(6.301,y-.768,.314),(6.729,y,2.705),6.94,.187,.279,(1.,.733,.426),83.)
    # Pools and profile lighting on the path. Narrow spots skim the fabric from the direction of the adjoining windows.
    for sg in [-1,1]:
        for j,y in enumerate([-22.24,-19.55,-16.21,-13.49]):
            kick('烛路 · 叶影',(sg*2.083,y-1.135,2.866),(sg*.921,y,.183),64.363+(j%2)*11.1,22.7,(1.,.768,.497),.861,.067)
        kick('花门 · 交叉背光',(-sg*2.43,-23.836,2.370),(sg*.967,-23.49,1.781),73.5,34.,(.878,.896,1.) if sg==1 else (1.,.804,.603),.843,.153)
        for y in (-5.12,-8.49,-11.285):
            kick('T台 · 纱光',(sg*2.194,y-.132,2.827),(sg*1.36,y-.02,.351),52.78,26.,(1.,.765,.545) if sg<0 else (1.,.876,.718),.87,.118)
        kick('舞台 · 花枝勾边',(sg*3.071,-.641,2.969),(sg*2.541,-2.213,1.389),44.,43.,(1,.782,.572),.911,.128)
        soft('舞台 · 丝幕上光',(sg*4.721,-1.08,.359),(sg*4.984,-.611,2.146),10.4,1.246,.135,(1.,.661,.422),99.)
        kick('舞台 · 轮廓窄光',(sg*1.98,-3.258,2.779),(sg*.221,-.388,2.127),27.81,24.36,(1.,.898,.762),.95,.118)
    for i,y in enumerate((-20.88,-17.812,-14.53)):
        kick('通道 · 香槟光斑',(-1.36,y-.86,3.011),(.114,y,.02),72.4,19.9,(1.,.851,.663),.91,.184)
    # Deliberate left-right exposure split keeps the silk pleats from losing shape under the frontal wash.
    soft('留影 · 侧逆光',FP.p(-.29,2.03,2.138),FP.p(2.196,.71,1.378),29.,.821,1.29,(1.,.837,.666),88.)
    soft('留影 · 右颊柔光',FP.p(5.376,2.064,2.438),FP.p(3.406,.514,1.112),24.11,.715,1.21,(.706,.795,1.),97.)
    for u in (.17,4.823):
        soft('留影 · 绸缎上沿',FP.p(u,.92,3.226),FP.p(.81*u+.42,.33,2.51),5.1,.812,.214,(1.,.864,.671),99.)
    kick('留影 · 中心花蕊',FP.p(1.943,2.378,3.192),FP.p(2.474,.788,1.902),18.36,29.,(1.,.921,.817),.865,.105)
    soft('签到 · 大柔光',FS.p(3.746,2.179,2.072),FS.p(1.45,.991,.752),13.53,1.426,.465,(1.,.718,.589),96.)
    soft('签到 · 返光',FS.p(-.082,1.553,1.46),FS.p(1.614,.419,1.413),10.411,1.11,.156,(.844,.866,1.),74.)
    soft('入口 · 亮边',(8.757,-21.131,2.292),(7.21,-23.276,1.01),14.528,.697,.812,(1.,.86,.669),74.)
    # Stripe reflections in the candle sleeve and the rolled rim of the coupe sell the glass.
    for k,(loc,aim,size,power,tint) in enumerate([
      ((-4.147,-4.953,1.261),(-3.34,-5.161,.865),(.106,.789),1.331,(1.,.853,.691)),
      ((-2.613,-4.313,1.223),(-3.34,-5.161,.865),(.136,.819),1.119,(1.,.936,.85)),
      ((-3.835,-5.996,1.173),(-3.34,-5.161,.865),(.029,.726),.627,(.692,.818,1.)),
      ((-2.809,-5.663,1.075),(-3.261,-5.,.917),(.026,.641),.372,(1.,.93,.881))]):
        light=soft('特写 · 玻璃长条反射',loc,aim,power,*size,tint,100.,True)
        light.visible_diffuse=False
    soft('特写 · 桌面窗光',(-3.85,-4.907,1.544),(-3.51,-5.207,.807),1.163,.491,.593,(.817,.884,1),97.)
    tune(M_COVE,Emission_Strength=4.6,Emission_Color=(1.,.851,.711,1))
    tune(M_lightplate,Emission_Strength=10.6)
    tune(M_button,Emission_Strength=3.34,Emission_Color=(1.,.731,.392,1))
    tune(M_bead,Emission_Strength=.165)
    tune(M_prism,Emission_Strength=.201)
    tune(M_DROP,Emission_Strength=.393,Emission_Color=(1.,.918,.801,1))
    tune(M_CRYSTAL,Emission_Strength=.132,Emission_Color=(1.,.878,.744,1))
    tune(M_filament,Emission_Strength=3.13,Emission_Color=(1.,.651,.329,1))
    tune(M_FAIRY,Emission_Strength=6.21,Emission_Color=(1.,.815,.564,1))
    tune(M_PETALLAMP,Emission_Strength=.703,Emission_Color=(1.,.802,.551,1))
    tune(M_ORGANZA,Sheen_Weight=.274,Roughness=.39)
    tune(M_CENTRE,Base_Color=(.781,.46,.116,1),Metallic=.681,Roughness=.29)
    scene.view_settings.exposure=.032
    # Local tonal shaping on the existing LED: moiré-free silk folds behind the bronze lettering.
    m=bpy.data.objects['LED画面'].data.materials[0]
    nt=m.node_tree;n=nt.nodes.new;link=nt.links.new
    b=nt.nodes['Principled BSDF'];inp=b.inputs['Emission Color'];old=inp.links[0].from_socket
    co=n('ShaderNodeTexCoord');v=n('ShaderNodeMapping');v.inputs['Scale'].default_value=(5.71,.624,1);v.inputs['Rotation'].default_value=(0,0,.281)
    link(co.outputs['UV'],v.inputs['Vector']);noise=n('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.96;noise.inputs['Detail'].default_value=1.535;noise.inputs['Distortion'].default_value=.218;link(v.outputs[0],noise.inputs['Vector'])
    mul=n('ShaderNodeMapRange');mul.inputs['From Min'].default_value=.19;mul.inputs['From Max'].default_value=.806
    mul.inputs['To Min'].default_value=.781;mul.inputs['To Max'].default_value=1.11;link(noise.outputs['Fac'],mul.inputs[0])
    a=n('ShaderNodeMixRGB');a.blend_type='MULTIPLY';a.inputs[0].default_value=.805;link(old,a.inputs[1]);link(mul.outputs[0],a.inputs[2]);link(a.outputs[0],inp)
    b.inputs['Emission Strength'].default_value=.547
    b.inputs['Base Color'].default_value=(.353,.287,.216,1.)
motivate()
