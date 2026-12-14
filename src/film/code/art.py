"""Light, specular control and staging."""
# Soft emitting fraction keeps the translucent petals luminous between the pools of light.
for k,mm in M_PETAL.items():
    nt=mm.node_tree; b=nt.nodes['Principled BSDF']
    nt.links.new(b.inputs['Base Color'].links[0].from_socket,b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value=.095 if k not in ('caramel','peach') else .059
    noemit(mm)
for m_ in [M_LAMP,M_COVE,M_SPOT,M_GLASS]:
    noemit(m_)
for ob in C_HLMP.objects:
    if ob.type=='LIGHT': ob.data.energy*=.60
for name,k in [('吊灯_灯体',.48),('吊灯_水晶',.46),('灯槽_暖光',.47),('筒灯',.18)]:
    for nd in bpy.data.materials[name].node_tree.nodes:
        if nd.type=='BSDF_PRINCIPLED':nd.inputs['Emission Strength'].default_value*=k
        if nd.type=='EMISSION':nd.inputs['Strength'].default_value*=k
for l in C_WLIT.objects:
    if l.type!='LIGHT':continue
    p=l.data
    if p.type=='SPOT':
        # broaden the spot slightly when the canopy cuts through the steep angle
        p.shadow_soft_size=max(p.shadow_soft_size,.115)
        if l.name.startswith(('舞台','T台','吊花','花球','花门')):
            p.energy*=1.12
        if l.name.startswith('餐桌追光'):
            p.spot_size=radians(22.0)
        if l.name.startswith('洗墙灯'):p.energy*=.73
for s in (-1,1):
    lamp_area('舞台 · 柔光箱',(s*2.65,-4.32,2.90),(s*3.05,-1.12,1.62),68,1.82,.79,(1,.82,.765))
    lamp_area('后缘光 · 玫瑰金',(s*2.42,-.61,1.98),(s*3.51,-1.61,1.54),18,.38,1.24,(1,.573,.385))
    lamp_area('席间 · 天际光',(s*4.7,-13.13,3.35),(s*3.4,-14.84,1.08),23,1.25,10.0,(.82,.836,1))
    lamp_area('花径 · 侧缘',(s*2.86,-7.4,2.28),(s*.84,-7.71,.11),39,.68,8.6,(1,.831,.76))
    lamp_area('入口 · 花门逆光',(s*1.1,-25.21,2.4),(s*1.23,-23.20,1.51),26,.6,1.56,(1,.74,.59))
    lamp_area('烛光 · 碎光',(s*.59,-17.65,2.70),(s*1.45,-17.9,.25),26,.4,7.8,(1,.661,.46))
lamp_area('前厅 · 轮廓光',(13.53,-15.36,2.97),(14.45,-12.52,1.27),24,1.30,.6,(1,.61,.53))
lamp_area('前厅 · 签到簿',(9.67,-20.66,2.46),(8.62,-19.27,.76),18,.85,.42,(1,.82,.75))
# Light paths matter for the beauty of the metalwork. Existing bulbs are visible but never used as sampled lights.
for ob in bpy.data.objects:
    if ob.type=='LIGHT' and ob.data.type=='AREA':
        ob.visible_camera=False
        if ob.users_collection[0]==C_AMBI: ob.visible_glossy=False
C_WED.name='09 | 婚礼 · 基础陈设'
C_PROTO.hide_viewport=C_PROTO.hide_render=True
# Rim and side light for the veil and centrepieces. Candle reflections come from the wick instead of a glossy sphere.
for ob in C_WLIT.objects:
    if ob.type!='LIGHT':continue
    ld=ob.data
    if ld.type=='POINT':
        ob.visible_glossy=False
        ld.energy*=.73
    if ob.name.startswith('餐桌追光'):
        ob.location+=Vector((.283 if ob.location.x>0 else -.283,-.41,-.75))
        ld.energy*=1.06
        ld.spot_size=radians(33)
    if ob.name.startswith('吊花光'):
        ob.location.z=3.115
        ld.energy*=.52
        ld.spot_size=radians(37)
    if ob.name.startswith('T台花艺光'):
        ob.location.z=2.81
        ld.energy*=.51
        ld.spot_size=radians(40)
    if ob.name.startswith('T台尽头'):
        ob.location.z=2.966
        ld.energy*=.58
        ld.spot_size=radians(43)
    if ob.name.startswith('星光顶'):
        ld.energy*=.33
    if ob.name.startswith('星光幕'):
        ld.energy*=.48
for ob in C_AMBI.objects:
    if ob.name.startswith('席间'):ob.data.energy*=.41
    if ob.name.startswith('花径'):ob.data.energy*=.58
for ob in C_HLMP.objects:
    if ob.type=='LIGHT':ob.data.energy*=.46
for s in [-1,1]:
    for d in (4.9,10.1,15.31,20.41):
        spot('桌花 · 摄影边光',(s*1.36,-d+.22,2.9),(s*3.3,-d,1.57),88,24,.86,(1,.717,.587),.12)
        spot('桌花 · 前面光',(s*3.25,-d-1.66,3.064),(s*3.3,-d,1.65),36,26,.87,(1,.88,.798),.13)
    spot('星河 · 两侧花球光',(s*.54,-8.52,2.47),(s*1.86,-7.4,1.36),66,30,.51,(1,.784,.68),.106)
    for y in (-23.2,-19.4,-15.6):
        spot('烛路 · 逆光',(s*1.25,y+1.69,2.54),(s*1.29,y,.05),59,30,.85,(1,.663,.441),.096)
    for y in (-4.3,-7.25,-10.5):
        spot('花环 · 底光',(s*.96,y-1.51,2.22),(s*.314,y,3.22),42,38,.79,(1,.795,.71),.14)
# Soft neutral kick to stop the champagne shadow from turning ochre.
for s in [-1,1]:
    lamp_area('绸光 · 折边',(s*2.88,-11.64,3.03),(s*1.4,-11.73,3.5),30,.384,16,(.921,.815,1)).visible_glossy=False
# Functional lights are hidden in reflection, physically modelled sources are visible.
def lights_to_music():
    # Quiet receding pools in the distance, a gentle sequential lift at each flower bed on the final dolly.
    cues=[]
    for ld in C_WLIT.objects:
        if ld.type!='LIGHT':continue
        d=ld.data;pw=d.energy
        if ld.name.startswith(('花径 · 路引','星河 · 两侧','桌花 · 前面','花环 · 底光','花门 · 舞台左冠','吊花光','舞台花艺光','T台尽头','T台花艺光')):
            distance=min(14,max(0,-ld.location.y))
            t=52.28+3.94*(14-distance)/14
            keys=[(0,1),(50.65,1),(50.96,.56),(t-1.16,.56),(t,1.22),(t+1.35,1.10),(60,1.10)]
            for tm,mult in keys:
                d.energy=pw*mult;d.keyframe_insert(data_path='energy',frame=round(24*tm)+1)
            cues.append(ld.name)
    print('DYNAMIC POOLS',len(cues),flush=True)
lights_to_music()
lamp_area('特写 · 席花前侧',(-4.981,-11.545,2.418),(-3.3,-10,1.56),22,.638,.884,(1,.842,.773)).visible_glossy=False
lamp_area('特写 · 席花轮廓',(-2.355,-9.287,1.898),(-3.3,-10,1.56),7.2,.552,.361,(1,.657,.457)).visible_glossy=False
