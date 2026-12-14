"""Organise shader graphs and provide script-free exposure controls."""
def sixteenth(tree,inp,idx,panel,groups):
    value=float(inp.default_value)
    if inp.is_linked or value<=0:return
    x=tree.nodes.new('ShaderNodeMath');x.operation='POWER'
    x.inputs[0].default_value=2.;x.inputs[1].default_value=0.
    x.name='EV · '+groups[idx];x.label=x.name
    x['zone']=idx;x['watts']=value
    f=x.inputs[1].driver_add('default_value');dr=f.driver;dr.type='SUM'
    v=dr.variables.new();v.name='ev';v.type='SINGLE_PROP'
    target=v.targets[0];target.id_type='OBJECT';target.id=panel;target.data_path='["'+groups[idx]+'"]'
    y=tree.nodes.new('ShaderNodeMath');y.operation='MULTIPLY';y.inputs[1].default_value=value;y.label='基准亮度'
    tree.links.new(x.outputs[0],y.inputs[0]);tree.links.new(y.outputs[0],inp)
    return 1
def emitter_tree(s,panel,groups):
    count=0; count+=sixteenth(s.world.node_tree,s.world.node_tree.nodes.get('Background').inputs['Strength'],7,panel,groups)
    for m in list(bpy.data.materials):
        if m.node_tree is None or not m.users:continue
        if m.name.startswith('主屏 · '):idx=0
        elif m.name.startswith('花瓣灯'):idx=1
        elif m.name.startswith(('酒店 · ','灯饰 · 透光琥珀','筒灯','灯槽_暖光','吊灯_灯体','筒灯 · ')):idx=6
        elif m.name.startswith(('庭院 · 琥珀',)):idx=7
        elif m.name.startswith(('水晶吊坠','星光灯串','灯线 ·','灯饰 · 光学玻璃','灯饰 · 棱晶玻璃','内透 · 蜜杏')):idx=8
        elif m.name.startswith(('烛焰 ·','烛火','蜡烛')):idx=9
        else:continue
        for nd in list(m.node_tree.nodes):
            name={'BSDF_PRINCIPLED':'Emission Strength','EMISSION':'Strength'}.get(nd.type)
            if not name:continue
            count+=sixteenth(m.node_tree,nd.inputs[name],idx,panel,groups) or 0
    print('SURFACE CONTROLS',count,flush=True)
def arrange(tree):
    if tree is None or len(tree.nodes)<2:return
    height={'BSDF_PRINCIPLED':917,'TEX_IMAGE':359,'MAPPING':462,'TEX_COORD':263,'TEX_NOISE':444,'VALTORGB':279,
            'TEX_ENVIRONMENT':363,'BSDF_GLASS':286,'MATH':213,'MIX_RGB':243,'MIX_SHADER':188,'NORMAL_MAP':245,'MAP_RANGE':312,'BUMP':234}
    upto={}
    final=[p for p in tree.nodes if p.type in ('OUTPUT_MATERIAL','OUTPUT_WORLD')]
    if not final:return
    def step(o,n):
        if n>80 or n<=upto.get(o,-1):return
        upto[o]=n
        for s in o.inputs:
            for link in s.links:step(link.from_node,n+1)
    for o in final:step(o,0)
    shelves=collections.defaultdict(list)
    for node,k in upto.items():shelves[k].append(node)
    mx=0
    for k,arr in shelves.items():
        offsets=[height.get(v.type,324)+93 for v in arr]
        start=sum(offsets)/2 if len(offsets)>1 else height.get(arr[0].type,302)*.431
        mx=max(mx,start)
        for nd,drop in zip(arr,offsets):
            nd.width=232 if nd.type in ('BSDF_PRINCIPLED','VALTORGB','TEX_IMAGE','TEX_ENVIRONMENT') else 184
            nd.location=(306-310*k,start);start-=drop
    spare=[nd for nd in tree.nodes if nd not in upto]
    for i,nd in enumerate(spare):nd.location=(290-312*(i%6),-mx-278.-1260.*(i//6))
    for nd in tree.nodes:nd.select=False
    if final:
        tree.nodes.active=final[0]
        final[0].select=True
def view(sl):
    arrange(sl.world.node_tree)
    for m in list(bpy.data.materials):
        try:
            n=m.node_tree
            if not n:continue
            arrange(n)
            sf=n.nodes.get('Principled BSDF')
            if not sf:continue
            if not sf.inputs['Base Color'].is_linked:m.diffuse_color=tuple(min(1.,v) for v in sf.inputs['Base Color'].default_value)
            m.metallic=sf.inputs['Metallic'].default_value
            m.roughness=sf.inputs['Roughness'].default_value
        except Exception as e:print('NOTE viewport material',m.name,e)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.overlay.show_overlays=False
                sh=space.shading;sh.type='SOLID';sh.color_type='MATERIAL';sh.light='STUDIO'
                sh.show_specular_highlight=True
                sh.show_cavity=True;sh.cavity_type='SCREEN'
                sh.curvature_ridge_factor=.479;sh.curvature_valley_factor=.658
                sh.show_shadows=False;space.clip_start=.002
                if screen.name=='Layout':
                    space.region_3d.view_perspective='CAMERA'
                    space.region_3d.view_camera_zoom=10
    print('Node graphs organised',flush=True)
def audit_emitter_tree(s,panel,groups):
    graph=bpy.context.evaluated_depsgraph_get();passed=0
    for mat in [s.world]+[m for m in bpy.data.materials if m.node_tree]:
        tree=mat.node_tree
        for node in tree.nodes:
            if node.get('zone') is None:continue
            ev=mat.evaluated_get(graph).node_tree.nodes[node.name].inputs[1].default_value
            target=panel[groups[node['zone']]]
            live=[o.name for o in s.objects if o.type=='MESH' and not o.hide_render and mat.name in o.data.materials]
            print('TEST EV',mat.name,round(node.inputs[1].default_value,3),round(ev,3),round(target,3),[curve.driver.is_valid for curve in tree.animation_data.drivers],live[:2],flush=True)
            assert abs(ev-target)<1e-4 and all(cv.driver.is_valid for cv in tree.animation_data.drivers),(mat.name,ev,target)
            passed+=1
    assert passed>=18,passed
    print('SURFACE DRIVERS',passed,'OK',flush=True)
