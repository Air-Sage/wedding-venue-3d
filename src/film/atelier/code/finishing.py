"""Satin sleeves, drape supports and the main-screen film."""
def glasshouse():
    # A true rounded rectangle, parametrised by edge length to distribute folds across straight sections.
    cr=.016;ha=.378;hb=.958
    l0=2*(hb-cr);l1=cr*pi*.5;l2=2*(ha-cr);L=2*(l0+l2+2*l1)
    def rim(q):
        q=q%L;sign=1
        if q>=L*.5:
            q-=L*.5;sign=-1
        if q<l0:dx,dy,nx,ny=ha,q-(hb-cr),1.,0.
        elif q<l0+l1:
            a=(q-l0)/cr;nx,ny=cos(a),sin(a);dx,dy=ha-cr+cr*nx,hb-cr+cr*ny
        elif q<l0+l1+l2:dx,dy,nx,ny=(ha-cr)-(q-l0-l1),hb,0.,1.
        else:
            a=(q-l0-l1-l2)/cr+pi*.5;nx,ny=cos(a),sin(a);dx,dy=-(ha-cr)+cr*nx,hb-cr+cr*ny
        return dx*sign,dy*sign,nx*sign,ny*sign
    def fabric(v,t):
        q=L*v;dx,dy,nx,ny=rim(q)
        pleat=q*pi*2*29/L+.438*sin(5.453*q+2.3*t)+.296*sin(8.11*q-1.93*t)
        shift=t**1.5*.026*sin(11.356*q+t*2.61)+t*.012*cos(5.126*q)
        dx,dy,nx,ny=rim(q+shift)
        q1=abs(abs(dy)-hb)+abs(abs(dx)-ha);corner=exp(-q1**2/.054)
        width=.0034+.007*t+.024*t**1.461+.0115*corner
        wr=section(pleat+t*.684,t+1.943)
        amp=.006+.0077*corner+.049*t**1.986+.052*corner*t**1.337
        spread=(amp+wr*width+.006*sin(2*pleat-.619*t)*t)*min(1.,t*22)
        spread+=.028*(t**11)*(.439+.561*sin(7.193*q))
        z=TOP-.003-(TOP-.006)*t+.0068*sin(pleat*.26+3.113*t)*t**2
        return tcx+dx+nx*spread,tcy+dy+ny*spread,max(.0021,z)
    geom('签到 · 真丝裙摆',[surface(601,44,fabric)],M_DRAPE,C_INSET)
    def topfold(t,v):
        dx,dy,nx,ny=rim(L*t)
        a=(1.-v)*pi*.5
        return tcx+dx-nx*.0253*(1.-cos(a)),tcy+dy-ny*.0253*(1.-cos(a)),TOP-.003+.0037*sin(1.571*v)
    geom('签到 · 卷边',[surface(583,7,topfold)],M_DRAPE,C_INSET)
    geom('签到 · 缝头',[sweep(lambda v:topfold(v,.022),.00281,652,7,(0,0,1))],M_paleSilk,C_INSET)
    geom('签到 · 缎边包条',[sweep(lambda v:fabric(v,.972),.00167,474,5,(0,0,1))],M_paleSilk,C_INSET)
    rods=[];finials=[];joins=[]
    for F,w,h,d in [(FP,5.,PZ+PH-.013,.32),(FS,4.,2.915,.264)]:
        rods.append(pipe([F.p(-.058,d,h),F.p(w+.058,d,h)],.0189,24))
        for u in [-.064,w+.064]:
            finials.append(sph(*F.p(u,d,h),.032,16,9))
        for k in range(43):
            u=(k+.15)*w/42.32
            joins.append(sweep(lambda v:F.p(u,d+.035*cos(2*pi*v),h+.032*sin(2*pi*v)),.0029,18,5,F.n(1,0,0)))
    geom('前厅 · 幕杆配件',rods,M_lampbrass,C_INSET)
    geom('前厅 · 端帽',finials,M_GOLD,C_INSET)
    geom('前厅 · 织带铜环',joins,M_roseGold,C_INSET)
    # The sign and rings need physical mounts. A pair of quiet brass hanger wires trace to the top rail.
    ob=geom('留影 · 双喜固定销',[pipe([FP.p(u,.585,z),FP.p(u,.707,z)],.00485,8) for u,z in [(4.032,1.8),(4.232,1.82),(4.134,1.617)]],M_burnished,C_INSET)
    R=random.Random(1550);petals=[[],[],[]]
    def island(F,c,t,sx,sy,n,z):
        for i in range(n):
            u=c+R.gauss(0,sx);d=t+R.gauss(0,sy);size=R.uniform(.019,.045)
            if d>2.82:continue
            a=R.uniform(-pi,pi)
            def dropped(x,v):
                b=x*2-1;r=(sin((v*.954+.02)*pi))**.69
                p=(.43*b*r)*size;q=(v-.49)*size*(1.-b*b*.16)
                h=z+.00049+size*(.14*b**2+.106*v**4+.032*sin(b*3)*v)+Rbias
                return F.p(u+p*cos(a)-q*sin(a),d+p*sin(a)+q*cos(a),h)
            Rbias=R.uniform(0,.00042)
            petals[R.randrange(3)].append(surface(6,5,dropped))
    for u,d,w,v,count in [(.28,1.66,.23,.117,34),(1.603,1.829,.35,.187,38),(2.272,1.916,.266,.15,24),(3.88,1.847,.323,.093,53)]:
        island(FS,u,d,w,v,count,.0009)
    for u,count in [(.898,29),(4.005,34)]:
        island(FP,u,1.679,.324,.203,count,PZ+.001)
    for i,c in enumerate([(.798,.651,.401),(.877,.674,.551),(.698,.333,.253)]):
        m=material('散瓣 · %d'%i,c,rough=.58)
        geom('前厅 · 散落花瓣',petals[i],m,C_INSET)
glasshouse()

def silk_screen():
    # A non-repeating luminous bias fold. Angular modulation at the edges leaves the centre clean for the lettering.
    m=bpy.data.objects['LED画面'].data.materials[0];nt=m.node_tree;new=nt.nodes.new;link=nt.links.new
    ni=nt.nodes['Principled BSDF'];b=ni.inputs['Emission Color'];prior=b.links[0].from_socket
    xy=new('ShaderNodeSeparateXYZ');co=new('ShaderNodeTexCoord');link(co.outputs['UV'],xy.inputs[0])
    U,V=xy.outputs[:2]
    def op(kind,a,b=0.):
        p=new('ShaderNodeMath');p.operation=kind
        for i,val in enumerate([a,b]):
            if type(val) in (float,int):p.inputs[i].default_value=val
            else:link(val,p.inputs[i])
        return p.outputs[0]
    X=op('SUBTRACT',U,.47);Y=op('SUBTRACT',V,.597)
    flow=op('MULTIPLY',X,1.077)
    bend=op('ADD',op('MULTIPLY',X,X),op('MULTIPLY',op('MULTIPLY',Y,Y),.544))
    dist=op('SQRT',bend)
    diag=op('ADD',dist,op('MULTIPLY',op('SINE',op('ADD',op('MULTIPLY',flow,6.624),op('MULTIPLY',V,1.657))),.05))
    lut=new('ShaderNodeValToRGB');cr=lut.color_ramp;cr.interpolation='EASE'
    cr.elements[0].position=.092;cr.elements[0].color=(1.019,.983,.949,1.)
    cr.elements[1].position=.687;cr.elements[1].color=(.893,.832,.814,1.)
    for p,c in [(.235,(1.112,1.055,1.016)),(.269,(1.226,1.181,1.143)),(.284,(.854,.794,.776)),(.302,(1.126,1.087,1.009)),(.374,(.843,.772,.808)),(.409,(1.34,1.274,1.305)),(.422,(.765,.659,.636)),(.452,(.915,.812,.771)),(.493,(1.41,1.302,1.26)),(.525,(.773,.712,.657)),(.581,(1.129,1.088,1.056))]:
        cr.elements.new(p).color=(*c,1.)
    link(diag,lut.inputs[0]);rub=new('ShaderNodeMixRGB');rub.blend_type='MULTIPLY';rub.inputs[0].default_value=.877
    link(prior,rub.inputs[1]);link(lut.outputs['Color'],rub.inputs[2]);link(rub.outputs[0],b)
    ni.inputs['Emission Strength'].default_value=.783
    ni.inputs['Base Color'].default_value=(.206,.156,.109,1.)
    # Tapered highlights, with visible lobe detail in the large floral luminaires.
    tune(M_PETALLAMP,Emission_Strength=.404,Base_Color=(.682,.552,.381,1),Emission_Color=(1.,.765,.562,1),Roughness=.305)
    for light in list(scene.objects):
        if light.type!='LIGHT':continue
        if light.name.startswith('签到_牌光'):light.data.energy*=.688
        if light.name.startswith('签到_桌光'):light.data.energy*=.773
        if light.name.startswith('留影 · 绸缎上沿'):light.data.energy*=.614
        if light.name.startswith('花瓣灯'):light.data.energy*=.63
    for ob in scene.objects:
        if ob.type=='LIGHT' and ob.name.startswith('特写 · 玻璃长条反射'):
            ob.data.energy*=.736
        if ob.type=='LIGHT' and ob.name.startswith('特写 · 桌面窗光'):
            ob.data.energy*=.767;ob.data.color=(.943,.926,1.)
    # Warm edge facets match the ivory petals, table linen remains a darker value than the sign.
    tune(M_MIRROR,Roughness=.079)
    tune(M_rings,Base_Color=(.929,.597,.367,1))
    tune(M_lampbrass,Base_Color=(.75,.526,.326,1))
    tune(M_GOLD,Base_Color=(.87,.677,.435,1))
    tune(M_BOARDTXT,Base_Color=(.077,.034,.017,1))
    tune(M_BOARD,Base_Color=(.701,.529,.378,1))
silk_screen()
