"""Processional line. Inlaid runner turns behind the portal, edge lit in the direction of travel."""
def foyer_joinery():
    def route(t):
        a=Vector((7.08,-22.75,0.005));b=Vector((4.54,-22.75,.005));c=Vector((3.354,-24.873,.005));d=Vector((1.615,-24.873,.005))
        e=Vector((.656,-24.873,.005));f=Vector((0,-24.691,.005));g=Vector((0,-23.67,.005))
        if t<=.72:t=t/.72
        else:t=(t-.72)/.28;a,b,c,d=d,e,f,g
        return a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+d*t**3
    def ribbon(t,v):
        pt=route(t)
        heading=(route(t+.0002)-route(t-.0002)).normalized()
        n=Vector((-heading.y,heading.x,0))
        hw=.691-.069*sin(pi*t)**2+.298*(t**8)
        pt.z+=.00692*(t**3)
        return pt+n*(2*v-1)*hw
    ps=[]
    path_mat=tune(M_RUNNER.copy(),Sheen_Weight=.13)
    bs=path_mat.node_tree.nodes['Principled BSDF'];nt=path_mat.node_tree
    tc=bs.inputs['Base Color'].links[0].from_socket
    tone=nt.nodes.new('ShaderNodeVectorMath');tone.operation='MULTIPLY';tone.inputs[1].default_value=(.635,.526,.489)
    nt.links.new(tc,tone.inputs[0]);nt.links.new(tone.outputs['Vector'],bs.inputs['Base Color'])
    geom('迎宾 · 回转香槟织毯',[surface(178,7,ribbon)],M_RUNNER,C_DOORS)
    for v in (.022,.053,.947,.978):
        ps.append(sweep(lambda t:tuple(ribbon(t,v)+Vector((0,0,.0035))),.0046 if v<.03 or v>.97 else .00235,143,5,(0,0,1)))
    geom('迎宾 · 转弯双金线',ps,M_GOLD,C_DOORS)
    F=Frame(7.3,-22.75,0,1,1,0)
    for s in (-1,1):
        x=7.67; y=-22.75+s*1.215
        floral(F,(s*1.254,.331,.028),(.292,.249,.369),zmin=.02,dens=1.17)
        sprays(F,(s*1.296,.30,.274),4,.545,up=(s*.29,.14,1),spread=.38,size=.046)
        for j in range(3):
            z0=0;h=[.458,.318,.232][j];xx=x+.26+j*.092;yy=y+s*(-.175+j*.123)
            geom('迎宾 · 灯座',[cyl(xx,yy,z0,h,.036,22)],M_Warmwax,C_DOORS,False,.002)
            geom('迎宾 · 烛罩',[tube(xx,yy,z0,h+.068,.052,28)],M_glasswork,C_DOORS)
            geom('迎宾 · 烛罩金边',[hoop(xx,yy,h+.068,.052,.0012,36)],M_roseGold,C_DOORS)
            geom('迎宾 · 火苗',[surface(9,8,lambda t,v:(xx+.008*sin(pi*t**.68)*cos(2*pi*v),yy+.008*sin(pi*t**.68)*sin(2*pi*v)+.004*t*t,h+.035*t))],M_FLAME,C_DOORS)
        g=glow('门侧 · 花烛',(x+.265,y,.347),1.3,rgb=(1,.58,.29),radius=.115);g.visible_glossy=False
    for px,py,power in [(6.54,-22.83,83),(4.326,-23.73,88),(2.22,-24.755,63),(.038,-24.43,66)]:
        spot('迎宾 · 脚下光斑',(px+.325,py+.032,2.745),(px,py,0),power,36,.97,(1,.756,.594),radius=.10)
    for sg in (-1,1):
        spot('迎宾 · 花门高光',(sg*3.73,-24.273,2.367),(sg*1.62,-23.305,1.17),99,40,.89,(1,.828,.69),radius=.18)
        spot('迎宾 · 拱顶前光',(sg*.74,-24.775,1.716),(sg*.95,-23.293,2.806),102,42,.83,(1,.785,.636),radius=.12)
        spot('回望 · 轮廓光',(sg*1.21,-22,2.12),(sg*1.48,-23.26,2.378),56,61,.84,(1,.792,.695),radius=.119)
        spot('前厅 · 迎宾立牌洗墙',(7.72,-22.75+sg*1.172,.2),(7.37,-22.75+sg*1.285,2.77),9,38,.88,(1,.58,.37),radius=.06)
    # Drapery in front of the existing header. Pleats gathered on the outside, so even the top of the door stays clear.
    for s in [-1,1]:
        geom('迎宾 · 门楣花饰',[tieback(F,0,s*1.275,3.325,(s*1.195,2.492),d=.163,sag=.235,pitch=.136,amp=.039,bulge=.047,NT=35)],M_DRAPE,C_DOORS)
        floral(F,(s*1.148,.226,2.511),(.192,.119,.155),zmin=-1,mix='small',dens=1.4)
        for a in range(3):
            z0=2.478-.014*a;garland(F,(s*(1.188+a*.036),z0),(s*(1.188+a*.036),z0-.286-.08*a),.0,.292,size=.018,key='crystal')
    twin(F,.0,.314,2.863,.342,C_DOORS,True)
    xi_symbol(F,.0,.341,2.863,.219,M_burnished,C_DOORS)
    spot('迎宾 · 门楣光',(8.936,-22.777,3.619),(7.558,-22.79,2.717),46,68,.85,(1,.84,.732),.165)
foyer_joinery()

# Slits in the cushioned ring stand, hairline piping at the bottom of each band.
def silkslot():
    X,Y,Z=RING_ORIGIN
    ins=[]
    for u,d,k in [(-.00958,-.0032,-.31),(.01095,.00456,.31)]:
        def at(t,v):
            du=(t-.5)*.0258
            pu=u+du; width=.00145*max(0,sin(pi*t))**.6
            pd=d+du*k-.0015+(v-.5)*width
            pp=.0283+.00429*(1-(pu*pu+pd*pd)/.0503**2)-.0012*exp(-((pd-.002)/.0025)**2)
            return X+pd,Y+pu,Z+pp+.00008
        ins.append(surface(48,6,at))
    geom('定情 · 软枕压缝',ins,M_velour,C_LOBBY)
silkslot()
# Air between the main flower sculpture and the wall.
for s in (-1,1):
    lamp_area('舞台 · 花面光',(s*2.231,-3.616,2.556),(s*3.55,-1.399,1.792),31,.725,1.288,(1,.80,.747))
    for y_dist in [3.5,6.8,10.35]:
        spot('花径 · 路引补光',(s*.339,-y_dist-1.278,1.94),(s*1.316,-y_dist,.327),48,34,.86,(1,.813,.672),.13)
    spot('花门 · 舞台左冠',(s*3.33,-3.398,1.352),(s*3.59,-1.26,2.449),51,52,.86,(1,.839,.747),.154)
# Aperture detail on the backs of the four lamps, visible when looking from stage to entrance.
wire=[];cups=[]
for key,pt,normal,size,spin,g in INST:
    if key!='lamp':continue
    axis=Vector((0,0,1)).rotation_difference(normal)@Quaternion((0,0,1),spin)
    def at(r,a,h):
        return tuple(pt+axis@Vector((r*size*cos(a),r*size*sin(a),size*h)))
    for i in range(7):
        a=i*2*pi/7
        wire.append(sweep(lambda t:at(.113+.71*sin(t*pi)**.84,a+.348*cos(t*pi),-.067+.128*sin(t*pi)),.0029,24,6,normal))
    for i in [0,1]:
        wire.append(sweep(lambda t:at(.384+.15*i,t*2*pi,-.055+.001*i),.00228,42,6,normal))
    cups.append(sph(*at(0,0,-.094),.174*size,19,12))
geom('花灯 · 萼片',[*wire],M_GOLD,C_STARS);geom('花灯 · 铜座',cups,M_roseGold,C_STARS)
