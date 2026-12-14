"""Physical material calibration, in metres. Diffuse maps in sRGB. Tangent normals and roughness in linear data."""
import math
def surface_work():
    class Surface:
        def __init__(s,m,tile=1.,spin=0,uv='UV',offset=(0,0,0)):
            s.m=m;s.nt=m.node_tree;s.b=s.nt.nodes.get('Principled BSDF');s.new=s.nt.nodes.new;s.link=s.nt.links.new
            s.plug=s.b.inputs['Base Color']
            co=s.new('ShaderNodeTexCoord');s.coord=co.outputs[uv]
            mp=s.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=tuple(1./max(.00001,x) for x in ((tile,tile,tile) if isinstance(tile,(float,int)) else tile))
            mp.inputs['Rotation'].default_value=(0,0,spin);mp.inputs['Location'].default_value=offset
            s.link(s.coord,mp.inputs['Vector']);s.uv=mp.outputs[0]
        def image(s,id,suffix):
            f=LAB/'tex'/(id+'_'+suffix+'.jpg')
            if not f.is_file():return
            n=s.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(f),check_existing=True)
            if suffix!='Diffuse':n.image.colorspace_settings.name='Non-Color'
            n.label=id+'  '+suffix
            n.interpolation='Linear';n.extension='REPEAT';s.link(s.uv,n.inputs['Vector'])
            return n.outputs['Color']
        def map(s,fac,lo,hi,center=(0.,1.)):
            p=s.new('ShaderNodeMapRange')
            p.inputs['From Min'].default_value=center[0];p.inputs['From Max'].default_value=center[1]
            p.inputs['To Min'].default_value=lo;p.inputs['To Max'].default_value=hi
            s.link(fac,p.inputs['Value']);return p.outputs[0]
        def source(s,inp):
            if inp.is_linked:return inp.links[0].from_socket
            return tuple(inp.default_value)
        def blend(s,a,b,frac=1.,op='MULTIPLY'):
            x=s.new('ShaderNodeMixRGB');x.blend_type=op
            if isinstance(frac,(float,int)):x.inputs[0].default_value=frac
            else:s.link(frac,x.inputs[0])
            for inp,val in [(x.inputs[1],a),(x.inputs[2],b)]:
                if isinstance(val,(tuple,list)):inp.default_value=(*val[:3],1.)
                else:s.link(val,inp)
            return x.outputs[0]
        def micro(s,id,amp=.28,range_=(.25,.55)):
            if amp:
                nm=s.new('ShaderNodeNormalMap');nm.space='TANGENT';nm.inputs[0].default_value=amp
                s.link(s.image(id,'nor_gl'),nm.inputs[1]);s.link(nm.outputs[0],s.b.inputs['Normal'])
            if range_:
                fac=s.image(id,'Rough')
                if fac:s.link(s.map(fac,*range_),s.b.inputs['Roughness'])
        def noise(s,k,oct=3,jitter=.0,uv=None):
            n=s.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=k;n.inputs['Detail'].default_value=oct
            n.inputs['Distortion'].default_value=jitter
            s.link(s.uv if uv is None else uv,n.inputs['Vector']);return n.outputs['Fac']
        def relief(s,fac,amp,dist):
            m=s.new('ShaderNodeBump');s.link(fac,m.inputs['Height']);m.inputs['Distance'].default_value=dist;m.inputs['Strength'].default_value=amp
            if s.b.inputs['Normal'].is_linked:s.link(s.b.inputs['Normal'].links[0].from_socket,m.inputs['Normal'])
            s.link(m.outputs[0],s.b.inputs['Normal'])
        def coat(s,coef,lo,hi):s.link(s.map(coef,lo,hi),s.b.inputs['Coat Roughness'])
        def apply(s,base):s.link(base,s.plug)
    # Opposite sides of the door are stained differently. Grain runs up each stile.
    for m,id,tile,tint in [(M_DOOR_HALL,'rosewood_veneer_02',2.213,(.842,.554,.421)),(M_DOOR_FOY,'smoked_walnut_veneer',2.278,(.295,.239,.203))]:
        p=Surface(m,tile,pi/2)
        p.micro(id,.35,(.229,.362))
        p.apply(p.blend(p.image(id,'Diffuse'),tint))
        tune(m,Coat_Weight=.42,Coat_Roughness=.212,Specular_IOR_Level=.38,Anisotropic=.203)
        p.coat(p.noise(3.6,3),.156,.292)
    # Low frequency reflectance from the venue. Extra fine detail from a measured stone finish.
    for m,st in [(M_FOY_FLOOR,0),(M_FOY_WALL,1),(M_WALL,2)]:
        tile=(5.478,5.16,5.478) if st==0 else (4.74,4.662,4.74)
        p=Surface(m,tile,offset=(-7.3/tile[0],-.054/tile[1],0.))
        old=p.source(p.plug)
        stone=p.image('marble_01','Diffuse')
        pal=[(.662,.61,.56),(.911,.892,.865),(.868,.852,.824)][st]
        tone=p.blend(old,pal)
        p.apply(p.blend(tone,stone,.202 if not st else .059,'MIX'))
        p.micro('marble_01',.091 if not st else .045,(.092,.214) if not st else (.191,.36))
        tune(m,Coat_Weight=.432 if not st else .25,Coat_IOR=1.53)
        var=p.noise(6.9,4,.16)
        p.coat(var,.041 if not st else .11,.156 if not st else .281)
        if not st:p.relief(p.noise(4.,2),.102,.00041)
    for m in (M_CEIL,M_plasterline,M_fan,M_satinwhite):
        p=Surface(m,2.4);p.micro('white_plaster_02',.174,(.395,.826))
        fac=p.map(p.image('white_plaster_02','Diffuse'),.878,1.097,(.035,.672))
        p.apply(p.blend(p.source(p.plug),fac))
    tune(M_CEIL,Base_Color=(.757,.727,.68,1))
    # A dark blue cloud carpet as in the location photos. Less blue in the bounced light.
    bpy.data.objects['宴会厅_地面'].data.materials[0]=M_HALL_FLOOR
    p=Surface(M_HALL_FLOOR,.458)
    p.micro('rough_linen',.355,None)
    t=p.blend(p.source(p.plug),(.028,.052,.075),.402,'MIX')
    p.apply(p.blend(t,(.89,.844,.74)))
    tune(M_HALL_FLOOR,Sheen_Weight=.091,Sheen_Roughness=.713,Sheen_Tint=(.503,.546,.60,1),Roughness=.909)
    for mm in [k for k in bpy.data.materials if k.name.startswith(('通道地毯','迎宾 · 弧形','迎宾 · 弯道'))]:
        p=Surface(mm,.606)
        p.micro('quatrefoil_jacquard_fabric',.537,None)
        p.apply(p.blend(p.source(p.plug),(.837,.818,.765)))
    # Satin top coat with small patches of directional, partly polished reflection.
    p=Surface(M_TSTAGE,(.76,1.31,1.));s1=p.noise(1.91,2,.288);s2=p.noise(41.,3)
    tune(M_TSTAGE,Base_Color=(.637,.554,.471,1),Metallic=.371,Coat_Weight=.631,Coat_IOR=1.475,Anisotropic=.13)
    p.link(p.map(s1,.086,.29,(.25,.741)),p.b.inputs['Roughness'])
    p.coat(s2,.041,.117)
    p.relief(s1,.125,.00074)
    # Upholstery: preserve the palette and fabric images. Only the variation in luminance is borrowed from the scans.
    cloths=[
      (M_DRAPE,'crepe_satin',.358,.55,(.20,.492)),(M_paleSilk,'crepe_satin',.475,.54,(.226,.488)),
      (M_DRAPE_BACK,'velour_velvet',.411,.273,(.47,.763)),(M_veld,'velour_velvet',.448,.31,(.427,.768)),
      (M_sable,'velour_velvet',.42,.436,(.468,.791)),(M_velour,'velour_velvet',.079,.406,(.386,.652)),
      (M_bisque,'crepe_satin',.163,.60,(.272,.489)),(M_sheer,'rough_linen',.328,.35,None),
      (M_CLOTH,'quatrefoil_jacquard_fabric',.536,.577,(.285,.591)),(M_linen,'rough_linen',.263,.463,None),
      (M_CUSHION,'quatrefoil_jacquard_fabric',.29,.393,(.362,.661)),(M_NAPKIN,'crepe_satin',.209,.568,(.343,.621)),
      (M_FAVOR,'crepe_satin',.19,.48,(.331,.591)),(M_paper,'rough_linen',.077,.149,None),
      (M_BOARD,'white_plaster_02',.63,.063,(.2,.38)),(M_PANEL,'quatrefoil_jacquard_fabric',.71,.52,(.34,.58))]
    for m,id,tile,amt,rr in cloths:
        p=Surface(m,tile);p.micro(id,amt,rr)
        if id!='white_plaster_02':
            src=p.image(id,'Diffuse')
            lo,hi={'crepe_satin':(.345,.50),'velour_velvet':(.044,.165),'quatrefoil_jacquard_fabric':(.018,.098),'rough_linen':(.227,.571)}[id]
            coeff=p.map(src,.867,1.083,(lo,hi))
            irregular=p.map(p.noise(1.841,2),.938,1.04,(.18,.78))
            p.apply(p.blend(p.blend(p.source(p.plug),coeff),irregular))
            if id=='crepe_satin':
                tune(m,Anisotropic=.34,Sheen_Weight=.355,Sheen_Roughness=.438)
        if id=='velour_velvet':tune(m,Sheen_Weight=.413,Sheen_Roughness=.535)
    # Paper and vellum have a slightly wavy gloss. Honey wax is gently translucent.
    tune(M_BOARD,Coat_Weight=.292,Coat_Roughness=.194)
    tune(M_Warmwax,Subsurface_Weight=.054,Subsurface_Scale=.008,Subsurface_Radius=(1.,.581,.242))
    tune(M_WAX,Subsurface_Weight=.038,Subsurface_Scale=.011,Subsurface_Radius=(1.,.65,.243))
    tune(M_CHINA,Base_Color=(.829,.772,.656,1),Roughness=.207,Coat_Weight=.591,Coat_Roughness=.123)
    # Frosted and polished metals get different broad and microscopic reflection lobes.
    for m,rough,amount in [(M_rings,.107,.062),(M_lampbrass,.26,.107),(M_GOLD,.231,.171),(M_burnished,.245,.133),(M_roseGold,.218,.127),(M_TRIM,.24,.166),(M_uplight,.264,.23)]:
        macro=m==M_rings
        p=Surface(m,(.0046,.00017,.00021) if macro else (.21,.013,.028),uv='Object')
        val=p.noise(1.73,2)
        p.link(p.map(val,rough-amount*.35,rough+amount*.65,(.242,.768)),p.b.inputs['Roughness'])
        tune(m,Anisotropic=.181 if macro else .318,Coat_Weight=.153,Coat_Roughness=.153 if macro else .21)
        if macro:p.relief(val,.167,.0000019)
    tune(M_PEARL,Base_Color=(.806,.694,.552,1),Metallic=.259,Roughness=.289,Coat_Weight=.554,Coat_Roughness=.135,Coat_IOR=1.52,Subsurface_Weight=.04,Subsurface_Scale=.002)
    # Facets: tiny bronze pins sit between individual glass prisms. Keep emission below reflection levels.
    def dielectric(m,trans,rough,glow,ior=1.537,tint=(.967,.938,.869)):
        tune(m,Base_Color=(*tint,1),Metallic=.051,Roughness=rough,IOR=ior,Transmission_Weight=trans,Coat_Weight=.12,
             Coat_Roughness=rough,Emission_Color=(1.,.802,.571,1),Emission_Strength=glow)
        nt=m.node_tree;sf=nt.nodes['Principled BSDF'];out=nt.nodes.get('Material Output')
        nt.links.new(sf.outputs[0],out.inputs[0]);noemit(m)
    for m,tr,ro,gl in [(M_prism,.79,.047,.183),(M_bead,.766,.053,.143),(M_DROP,.721,.044,.347),(M_CRYSTAL,.752,.041,.377)]:
        dielectric(m,tr,ro,gl)
    dielectric(M_SUSAN,.734,.084,.0,1.52,(.749,.839,.83))
    # Real bowl, foot and stem section, separate inside and outside surfaces.
    M_coupe=material('玻璃 · 无铅水晶杯',(.949,.968,.994),rough=.03)
    dielectric(M_coupe,.993,.029,0.,1.51,(.988,.997,1.))
    templ=bpy.data.objects['水晶 · 郁金香杯']
    templ.data.materials[0]=M_coupe
    # Revolved inner profile avoids an unwanted hollow stem when using a solidify modifier.
    pr=[(.0,.00012),(.027,.00016),(.032,.00115),(.0326,.00195),(.0319,.00288),(.015,.004),(.007,.0054),(.0041,.0098),(.00308,.019),(.00268,.061),(.0035,.084),(.0057,.089),
        (.016,.095),(.0251,.102),(.0313,.110),(.0348,.121),(.036,.13),(.0348,.150),(.0319,.173),(.02879,.1897),
        (.02842,.19004),(.02802,.18983),(.02797,.18956),(.03096,.17237),(.03375,.15),(.03481,.13),(.03361,.1213),(.03013,.1107),(.02431,.1029),(.0143,.09695),(.00847,.0957),(0,.0952)]
    cup=lathe(pr,n=54)
    tmpl=templ.data;tmpl.clear_geometry();tmpl.from_pydata(cup[1],[],cup[2]);tmpl.update()
    for poly in tmpl.polygons:poly.use_smooth=True
    if not tmpl.materials:tmpl.materials.append(M_coupe)
    # Reduce the old fill on the gem. The reflected flags and the glass now produce the scintillation.
    nt=M_diamond.node_tree;bs=nt.nodes['Principled BSDF'];bs.inputs['Emission Strength'].default_value=.456
    for n in nt.nodes:
        if n.type=='MIX_SHADER':n.inputs[0].default_value=.683
        if n.type=='BSDF_GLASS':n.inputs['IOR'].default_value=2.416
    # Fresher whites at the edges, richer cores and a few tea roses for contrast in the shaded areas.
    hues={'ivory':(.89,.779,.657),'cream':(.865,.671,.432),'champ':(.759,.480,.267),
          'blush':(.828,.373,.357),'nude':(.823,.51,.357),'white':(.93,.842,.741),
          'peach':(.651,.303,.172),'caramel':(.479,.112,.137)}
    for key,m in M_PETAL.items():
        for n in m.node_tree.nodes:
            if n.type=='HUE_SAT':n.inputs['Color'].default_value=(*hues[key],1)
            if n.type=='MIX_SHADER':n.inputs[0].default_value=.223 if key!='white' else .287
        tune(m,Roughness=.482,Sheen_Weight=.107,Sheen_Roughness=.618,Specular_IOR_Level=.311,
             Emission_Strength=.036 if key not in ('peach','caramel') else .018)
    tune(M_BODY,Base_Color=(.161,.085,.052,1))
    for m,shade in [(M_LEAF_S,(.142,.212,.079)),(M_LEAF_O,(.043,.108,.021))]:
        for n in m.node_tree.nodes:
            if n.type=='HUE_SAT':n.inputs['Color'].default_value=(*shade,1)
        tune(m,Roughness=.419,Coat_Weight=.1,Coat_Roughness=.293)
surface_work()
