"""Film-specific construction, before instancing the flower fields."""
import math as m
from math import pi, sin, cos, sqrt, exp
C_SET=collection('10 | 良辰 · 舞台双环与浮雕')
C_STARS=collection('11 | 星河 · 绸缎与水晶')
C_FINE=collection('12 | 宴席 · 餐瓷与金工')
C_LOBBY=collection('13 | 迎宾 · 书册与花烛')
C_DOORS=collection('14 | 四号厅门 · 进场通道')
C_AMBI=collection('15 | 光影 · 隐藏灯位')
C_BOT=collection('16 | 花园 · 弧形枝叶')
def geom(name,prims,mat,collection=C_SET,smooth=True,bevel=0):
    if not prims:return None
    ob=build(name,prims,collection,mat,smooth=smooth)
    if bevel:
        b=ob.modifiers.new('柔化边缘','BEVEL');b.width=bevel;b.segments=3;b.harden_normals=True
        try: ob.modifiers.new('加权法向','WEIGHTED_NORMAL')
        except:pass
    return ob

def surface(nx,ny,fn):
    vs=[tuple(fn(i/nx,j/ny)) for j in range(ny+1) for i in range(nx+1)]
    faces=[(k,k+1,k+nx+2,k+nx+1) for j in range(ny) for k in range((nx+1)*j,(nx+1)*j+nx)]
    return ('mesh',vs,faces)
def sweep(f,r=.006,n=56,sides=7,normal=None):
    return pipe([f(i/n) for i in range(n+1)],r,sides,side=normal)
def spinaxis(x,y,profile,segments=36):
    vs=[(x+r*cos(2*pi*i/segments),y+r*sin(2*pi*i/segments),z) for r,z in profile for i in range(segments)]
    fs=[(k*segments+i,k*segments+(i+1)%segments,(k+1)*segments+(i+1)%segments,(k+1)*segments+i) for k in range(len(profile)-1) for i in range(segments)]
    return ('mesh',vs,fs)
def noemit(m):
    try:m.cycles.emission_sampling='NONE'
    except:pass
    return m
def lamp_area(label,pt,aim,power,szx,szy,col):
    ld=bpy.data.lights.new(label,'AREA');ld.shape='RECTANGLE';ld.size=szx;ld.size_y=szy;ld.energy=power;ld.color=col
    ob=bpy.data.objects.new(label,ld);ob.location=pt;ob.rotation_euler=(Vector(aim)-Vector(pt)).to_track_quat('-Z','Y').to_euler();C_AMBI.objects.link(ob)
    ob.visible_camera=False
    return ob

M_roseGold=material('赤金 · 锻面',(.61,.31,.17),rough=.235,metallic=.90)
M_burnished=material('深铜 · 阴刻',(.26,.106,.047),rough=.235,metallic=.7)
M_filament=noemit(material('灯线 · 杏仁色',(.84,.58,.26),emit=3.9,emit_rgb=(1,.692,.36),rough=.25,metallic=.48))
M_fine=noemit(material('灯线 · 廊下微光',(.62,.36,.12),emit=1.25,emit_rgb=(1,.62,.25),rough=.26,metallic=.58))
M_bisque=satin('烟粉 · 真丝缎',(.54,.30,.245),.37,.44)
M_paleSilk=satin('羽纱 · 香槟杏',(.76,.57,.391),.365,.5)
M_sable=velvet('帷幕 · 浅茶褐',(.286,.167,.141))
M_linen=satin('香槟丝麻',(.56,.41,.285),.48,.32)
M_blossom=material('内透 · 蜜杏',(.9,.585,.35),emit=.68,emit_rgb=(.82,.456,.27),rough=.5)
M_thread=material('悬线 · 青金',(.47,.29,.14),rough=.22,metallic=.8)
for mm in (M_DROP,M_FAIRY,M_PETALLAMP,M_FLAME,M_CRYSTAL,M_AMBER):
    noemit(mm)

# Pocket of softer colour inside the existing banquet room. Fine trim follows the runway.
tune(M_TSTAGE,Base_Color=(.66,.50,.395,1),Metallic=.63,Roughness=.145,Coat_Weight=.47,Coat_Roughness=.08)
tune(M_CEIL,Base_Color=(.65,.554,.492,1))
tune(M_SOFT,Base_Color=(.162,.121,.132,1))
tune(M_GOLD,Base_Color=(.824,.6,.345,1),Metallic=.91,Roughness=.225)
tune(M_CUSHION,Base_Color=(.668,.463,.328,1))
tune(M_CHINA,Base_Color=(.83,.702,.519,1),Coat_Weight=.25,Coat_Roughness=.14)
tune(M_SUSAN,Base_Color=(.34,.24,.183,1),Metallic=.69,Roughness=.175)
tune(M_MIRROR,Roughness=.11)
tune(M_NAPKIN,Base_Color=(.45,.234,.172,1))
tune(M_PETALLAMP,Emission_Strength=.55,Base_Color=(.741,.462,.285,1),Emission_Color=(1,.625,.381,1),Metallic=.16)
tune(M_BOARD,Base_Color=(.766,.551,.4,1),Metallic=.22,Roughness=.35)
tune(M_BOARDTXT,Base_Color=(.135,.065,.037,1),Metallic=.38)
tune(M_CRYSTAL,Roughness=.1)
# Dark bronze-toned woven flooring over the original blue hotel carpet, matching the aisle trim.
M_BROADLOOM=noise_material('宴会厅 · 烟茶暗纹满铺地毯',[(.15,(.095,.060,.053)),(.43,(.163,.114,.108)),(.59,(.208,.15,.142)),(.75,(.122,.084,.08))],(1.05,1.18,1),.91,detail=4)
bpy.data.objects['宴会厅_地面'].data.materials[0]=M_BROADLOOM
skirting=[]
for sg in (-1,1):
    skirting += [FH.box(sg*.94-.008,2.36,.1504,sg*.94+.008,11.94,.154),FH.box(sg*.995-.004,2.02,.102,sg*.995+.004,11.99,.132)]
for y0,z0 in [(12.002,.118),(2.322,.219),(2.013,.313)]:
    skirting += [FH.box(-.982,y0,z0,.982,y0+.003,z0+.014)]
geom('花径 · 台阶嵌灯',skirting,M_filament,C_SET,False)
geom('留影台 · 下沿暖光',[FP.box(.008,3.001,.036,4.992,3.003,.047),FP.box(-.002,.1,.035,.001,3,.047),FP.box(4.999,.1,.035,5.002,3,.047)],M_fine,C_LOBBY,False)

# Carved doorway and brass, open inward; the door corner is outside the dolly's physical envelope.
def opened_door():
    for side in (-1,1):
        u=-22.75+side*.865
        a=side*radians(83)
        def piece(l,w,span,thick,z1,z2):
            return rbox(7.14-l*cos(a)+w*sin(a),u-l*sin(a)-w*cos(a),z1,z2,span,thick,a)
        # local x points into the hall (-X), near the jamb when open
        def leafpart(dist,bias,w,t,z0,z1):
            return rbox(7.102-dist*sin(abs(a))+side*bias*cos(abs(a)),u-side*dist*cos(abs(a))-bias*sin(abs(a)),z0,z1,w,t,side*radians(7))
        seq=[leafpart(.435,0,.87,.062,.014,2.285)]
        lines=[];handle=[]
        for face in (-1,1):
            for z1,z2 in [(.16,.88),(1.047,2.162)]:
                seq.append(leafpart(.435,.035*face,.64,.013,z1,z2))
                for d0 in [.104,.766]:lines.append(leafpart(d0,.041*face,.009,.009,z1-.01,z2+.01))
                for zz in [z1-.01,z2+.01]:lines.append(leafpart(.435,.041*face,.67,.009,zz,zz+.009))
            handle.append(leafpart(.774,.096*face,.021,.027,.635,1.60))
            for z0 in (.699,1.525):handle.append(leafpart(.774,.066*face,.022,.067,z0,z0+.023))
        geom('入口 · 对开实木门',seq,M_DOOR_FOY,C_DOORS,False,.004)
        geom('入口 · 门扇金属条',lines+handle,M_GOLD,C_DOORS,False,.002)
    geom('入口 · 黄铜门槛',[box(6.956,-23.644,.0005,7.327,-21.856,.005)],M_roseGold,C_DOORS,False,.001)
    geom('入口 · 发光细门套',[box(7.379,-23.736,0,7.39,-23.724,2.376),box(7.379,-21.776,0,7.39,-21.764,2.376),box(7.379,-23.736,2.364,7.39,-21.764,2.376)],M_fine,C_DOORS,False)
opened_door()

# Stylised linked gold wedding bands, Chinese double happiness mark built with turned, chamfered strokes.
def twin(F,u,d,z,r,coll,ink=False,theta=.04):
    rings=[]; filament=[]
    for s in (-1,1):
        def path(t,offset=0):
            a=2*pi*t
            xx=.824*cos(a)+s*.283; zz=.835*sin(a)
            return F.p(u+r*(xx*cos(theta)-zz*sin(theta)),d+r*(s*.027*sin(a)+offset),z+r*(xx*sin(theta)+zz*cos(theta)))
        rings.append(sweep(path,.0125*r,128,9,F.n(0,1,0)))
        filament.append(sweep(lambda t:path(t,.012),.0032*r,116,6,F.n(0,1,0)))
    geom('金工 · 合璧',rings,M_burnished if ink else M_GOLD,coll)
    geom('金工 · 嵌线',filament,M_fine,coll)
def xi_symbol(F,u,d,z,h,mat,coll):
    # Two matched 喜 glyphs with a single shared middle crossbar; use a local grid to maintain legibility.
    made=[]
    def stroke(x0,z0,x1,z1):
        made.append(F.box(u+x0*h/100,d,z+(z0-50)*h/100,u+x1*h/100,d+.015*h,z+(z1-50)*h/100))
    for centre in (-25.2,25.2):
        def horiz(w,yy,t):stroke(centre-w/2,yy-t/2,centre+w/2,yy+t/2)
        def vert(xp,b,t,w):stroke(centre+xp-w/2,b,centre+xp+w/2,t)
        horiz(48,91.4,4.6);vert(0,77,100,5.65);horiz(38.6,77,4.4)
        for bottom,top,width in [(47.3,67.6,35.3),(.7,23.9,36.65)]:
            horiz(width,top-2.05,4.1);horiz(width,bottom+2.05,4.1)
            vert(-width/2+2.6,bottom,top,5.2);vert(width/2-2.6,bottom,top,5.2)
        vert(-9.7,33.5,47.6,4.8);vert(9.7,33.5,47.6,4.8)
    stroke(-51,31.12,51,35.8)
    return geom('良辰 · 双喜纹章',made,mat,coll,False,.0025*h)
twin(FP,4.134,.672,1.664,.279,C_LOBBY,True,-.058)
xi_symbol(FP,4.134,.704,1.664,.207,M_burnished,C_LOBBY)
twin(FS,.9,1.025,.63,.242,C_LOBBY,True)
xi_symbol(FS,.9,1.04,.63,.157,M_burnished,C_LOBBY)
# Inset brushed copper centre on the stage, an actual relief with a glowing perimeter and tablet, in front of the 8 m LED.
def stage_inset():
    # Satin background, warm edge falloff and no sample names.
    mat=material('主屏 · 金霞渐变',(.75,.526,.36),rough=.75)
    nt=mat.node_tree;n=nt.nodes.new;link=nt.links.new
    tc=n('ShaderNodeTexCoord');sub=n('ShaderNodeVectorMath');sub.operation='SUBTRACT';sub.inputs[1].default_value=(.50,.50,0)
    link(tc.outputs['UV'],sub.inputs[0]);mul=n('ShaderNodeVectorMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=(2.2,1.58,1);link(sub.outputs[0],mul.inputs[0])
    dist=n('ShaderNodeVectorMath');dist.operation='LENGTH';link(mul.outputs[0],dist.inputs[0])
    ramp=n('ShaderNodeValToRGB');link(dist.outputs['Value'],ramp.inputs[0])
    rr=ramp.color_ramp;rr.interpolation='B_SPLINE'
    rr.elements[0].color=(1,.822,.599,1);rr.elements[1].color=(.30,.126,.096,1)
    rr.elements.new(.4).color=(.918,.659,.50,1);rr.elements.new(.78).color=(.652,.314,.243,1)
    bs=nt.nodes['Principled BSDF'];bs.inputs['Emission Strength'].default_value=.68
    bs.inputs['Base Color'].default_value=(.31,.20,.12,1)
    link(ramp.outputs[0],bs.inputs['Emission Color'])
    bpy.data.objects['LED画面'].data.materials[0]=mat
    twin(FH,0,.309,2.12,1.13,C_SET,True,-.102)
    xi_symbol(FH,0,.45,2.12,.742,M_burnished,C_SET)
    text3d('结婚 · 主题细字','T H E   W E D D I N G',FH,0,.355,.863,.134,M_burnished,'Didot.ttc',extrude=.004,spacing=1.03,weight=.0012)
    # Asymmetrical scalloped petals and hairline contours rising from the bottom corners.
    for s in (-1,1):
        rims=[];lines=[]
        for j in range(3):
            def edge(t,r,side=s,j=j):
                x=.69+j*.30+(4.30-j*.32-.6)*t
                z=.46+(2.98-.39*j)*(max(0,sin(t*pi/2))**(2.84+.34*j))+s*.128*sin(2*pi*t)
                x-=.21*sin(2*pi*t+.12*s)
                zz=.34+(z-.34)*r
                return (s*x,-(.203+.087*j+.051*sin(pi*r)+.031*sin(pi*t*2+.3*j)+.00*r),zz)
            geom('叠扇 · 浮雕绸翼',[surface(100,15,edge)],[M_paleSilk,M_bisque,M_DRAPE][j])
            rims.append(sweep(lambda t:edge(t,1),.012,100,7,(0,1,0)))
            for k in range(1,6):
                lines.append(sweep(lambda t:(lambda x,y,z:(x,y-.004,z))(*edge(t,1-k*.016)),.0024,100,5,(0,1,0)))
        geom('叠扇 · 金丝',lines,M_GOLD)
        geom('叠扇 · 光边',rims,M_filament)
        # Gold filigree traced in large arcs over the pleated side walls.
        for j in range(4):
            def rail(t):
                a=(.0+t)*pi
                return (s*(5.48+(1.42-j*.104)*cos(a)),-.67-.035*j,.04+(3.235-.108*j)*sin(a))
            geom('边屏 · 轮廓',[sweep(rail,.011,120,8,(0,1,0))],M_GOLD if j%2 else M_fine)
stage_inset()
# Gathered fabric vanes run along the aisle. Outer edge and inner edge trade height along the run.
def heavens():
    def ribbon(side,t,v):
        phase=2*pi*(t*2.52-.137)+side*.28
        y=-1.68-21.0*t
        centre=1.153+.225*sin(phase+.19)
        width=.719+.18*cos(phase)
        x=(centre+width*v+.125*sin(2*phase+2.4*v))*side
        fold=.018*cos(16.2*pi*v+1.15*sin(2*phase))+.013*sin(23*pi*v+phase)
        drape=(.35+.172*sin(phase+v*1.87+.2)+.071*sin(2*phase+.45))*min(1,t*28,(1-t)*28)
        z=3.795-(.55+.43*sin(v*pi))*drape+.22*(v-.5)*cos(phase)-fold
        return (x,y,z)
    for s in (-1,1):
        geom('流云 · 飘带',[surface(196,92,lambda t,v:ribbon(s,t,v))],M_paleSilk,C_STARS)
        ropes=[];also=[]
        for j in range(3):
            v=[0,.982,.045][j]
            ropes.append(sweep(lambda t:ribbon(s,t,v),.006 if j!=2 else .003,210,6,(1,0,0)))
        geom('流云 · 织边',ropes,M_GOLD,C_STARS)
        for i in range(96):
            t=(i+.37)/96; x,y,z=ribbon(s,t,.035)
            l=.068+.275*(.5+.5*sin(t*10*pi+s*.68))**1.4+rng.uniform(.012,.115)
            if i%4==1:l*=1.34
            also.append(pipe([(x,y,z+.015),(x,y,z-l)],.0017,4))
            if i%3==0:put('bulb',(x,y,z-l+.01),(0,0,1),.022)
            put('crystal',(x,y,z-l),(0,0,1),.033)
            if i%6==0:
                x1,y1,z1=ribbon(s,t,.80)
                also.append(pipe([(x1,y1,z1),(x1,y1,3.896)],.002,4))
        geom('星穗 · 悬线',also,M_thread,C_STARS)
    # Soft back wall, paired with the entrance arch on the reverse move.
    FB=Frame(0,-26,-1,0,0,1)
    geom('后场 · 花门丝绒衬景',[sheet(FB,-6.87,6.87,.008,3.43,d=.151,amp=.055,pitch=.256)],M_sable,C_STARS)
    for s in (-1,1):
        geom('后场 · 斜垂绸缎',[tieback(FB,s*.05,s*5.8,3.41,(s*3.54,1.09),d=.33,sag=.188,pitch=.23,amp=.057,bulge=.145,NT=38),sheet(FB,s*3.32,s*3.76,0,1.10,d=.3,amp=.065,pitch=.12,flare=.9)],M_DRAPE,C_STARS)
        for k in range(20):
            u=s*(.11+k*.159)
            bulbs(FB,[(u,.279,3.42),(u,.28,.14+rng.random()*.48)],step=.16,size=(.012,.019))
        spot('花门后 · 丝绒光',(s*3.65,-24.9,.08),(s*3.4,-25.8,2.21),106,68,rgb=(1,.66,.478),radius=.14)
GROUP[0]=SKY_INST
heavens()
GROUP[0]=''
exec_film('code/detail.py')
exec_film('code/finery.py')
exec_film('code/entrance.py')
