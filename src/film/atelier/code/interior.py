"""Fixed hotel structure. Millwork, inlaid marble, exposed shadow gaps, faceted pendants and real apertures."""
C_ARC=collection('20 | 酒店 · 节点与收口')
C_LUM=collection('21 | 顶棚 · 灯具与风口')
C_NAT=collection('22 | 窗畔 · 暮色庭院')
C_INSET=collection('23 | 席面 · 手作细节')
def soften(target,width=.002,segments=2):
    ob=target if not isinstance(target,str) else bpy.data.objects.get(target)
    if ob is None:return
    if ob.modifiers.get('实体倒角'):return
    m=ob.modifiers.new('实体倒角','BEVEL');m.width=width;m.segments=segments;m.angle_limit=radians(31);m.harden_normals=True
    w=ob.modifiers.new('大面加权','WEIGHTED_NORMAL');w.keep_sharp=True
def suppress(label):
    o=bpy.data.objects.get(label)
    if o is not None:
        o.hide_render=o.hide_viewport=True
def hard(name,pr,mat,col=C_ARC,w=.001):
    ob=geom(name,pr,mat,col,False)
    if w:soften(ob,w)
    return ob
M_uplight=material('暗槽 · 拉丝古铜',(.281,.166,.087),rough=.23,metallic=.92)
M_al=material('铝 · 阳极氧化',(.427,.42,.384),rough=.286,metallic=.93)
M_lampbrass=material('吊灯 · 雾金灯架',(.71,.472,.233),rough=.186,metallic=.95)
M_bakelite=material('深色喷涂',(.036,.03,.029),rough=.59)
M_fan=material('送风格栅',(.435,.413,.366),rough=.37,metallic=.215)
M_satinwhite=material('筒灯 · 烤漆饰边',(.756,.722,.67),rough=.28,metallic=.16)
M_plasterline=material('石膏线 · 象牙漆',(.662,.621,.538),rough=.52)
M_stonecut=material('石材 · 暖灰嵌缝',(.189,.151,.118),rough=.49)
M_gapseal=material('封边 · 隐缝',(.073,.047,.033),rough=.68)
M_prism=material('灯饰 · 棱晶玻璃',(.945,.86,.708),rough=.051,metallic=.10)
M_bead=material('灯饰 · 光学玻璃',(.942,.887,.779),rough=.052,metallic=.28)
M_lightplate=noemit(material('筒灯 · 微棱镜',(.741,.701,.645),emit=7.1,emit_rgb=(.89,.904,1.),rough=.23))
M_button=noemit(material('灯饰 · 透光琥珀',(.95,.712,.413),emit=5.8,emit_rgb=(1,.669,.348),rough=.312))
def ceiling_details():
    # Three stepped shadow gaps, and an accent reveal on the mirror wall.
    bevels=[];notch=[];vents=[];cutout=[];fin=[];louvers=[]
    for xoffset,z in ((.25,3.454),(.48,3.61),(.70,3.756)):
        inset=xoffset
        for s in (-1,1):
            x=s*(HW-inset)
            bevels.append(box(x-.022,-26+inset,z-.009,x+.022,-inset,z+.016))
            notch.append(box(x-.002,-26+inset,z+.112,x+.002,-inset,z+.116))
        for y in (-26+inset,-inset):
            bevels.append(box(-7+inset,y-.021,z-.009,7-inset,y+.021,z+.016))
            notch.append(box(-7+inset,y-.002,z+.112,7-inset,y+.002,z+.116))
    for y0,y1 in COF_Y:
        for lo,hi in ((-5.2,-.9),(.9,5.2)):
            center=(lo+hi)/2
            for delay,width,s in [(0,.042,0),(.039,.018,.03)]:
                bevels.extend(ring(lo-.012+s,y0-.012+s,hi+.012-s,y1+.012-s,width,H_SOF-.012+delay,H_SOF+.018+delay))
            for y,sg in [(y0,1),(y1,-1)]:
                if y0<-10 or sg==-1:
                    cutout.append(box(center-.592,y-.011,3.956,center+.592,y+.011,4.105))
                    for z in (3.95,4.102):
                        vents.append(box(center-.60,y-.016,z,center+.60,y+.016,z+.009))
                    for n in range(5):
                        x=center+.294*(n-2)
                        vents.append(box(x-.007,y-.015,3.95,x+.007,y+.015,4.11))
                    for n in range(1,9):
                        z=3.950+.0163*n
                        louvers.append(box(center-.596,y+sg*.014-.002,z,center+.596,y+sg*.014+.002,z+.0039))
            for xx,sd in [(lo,1),(hi,-1)]:
                yy=(y0+y1)*.5
                cutout.append(box(xx-.007,yy-.473,3.957,xx+.007,yy+.473,4.104))
                for n in range(7):
                    z=3.96+.022*n
                    louvers.append(box(xx+sd*.011-.0015,yy-.476,z,xx+sd*.011+.0015,yy+.476,z+.006))
                for k in (-1,0,1):vents.append(box(xx-.015,yy+k*.47-.006,3.95,xx+.015,yy+k*.47+.006,4.108))
    # Air-conditioning cassette covers and shadow recesses.
    for y in HALL_DOORS:
        cutout.append(box(-.28,y-.28,3.849,.28,y+.28,3.857))
        for j in range(1,31):
            d=.018*(j-15)
            louvers.extend((box(d-.002,y-.28,3.845,d+.002,y+.28,3.85),box(-.28,y+d-.002,3.845,.28,y+d+.002,3.85)))
        for sign in (-1,1):
            cutout.append(box(-.305,y+sign*.356-.036,3.846,.305,y+sign*.356+.036,3.864))
            cutout.append(box(sign*.356-.036,y-.305,3.846,sign*.356+.036,y+.305,3.864))
    hard('天花 · 圆角石膏收口',bevels,M_plasterline,C_LUM,.006)
    hard('天花 · 洗墙暗缝',notch,M_stonecut,C_LUM,0)
    hard('天花 · 风口暗腔',cutout,M_bakelite,C_LUM,.002)
    hard('天花 · 风口外框',vents,M_satinwhite,C_LUM,.0009)
    hard('天花 · 百叶叶片',louvers,M_fan,C_LUM,.0002)
    suppress('宴会厅_筒灯')
    base=[];taper=[];light=[];stainless=[];wash=[]
    loc=[]
    y=-1.4
    while y>-25:
        loc.extend([(-6.13,y),(6.13,y)]);y-=1.6
    for y in GRID[1:-1]+[-1.6,-2.6,-25.]:
        loc.extend([(x,y) for x in [-4.58,-3.12,-1.63,1.63,3.12,4.58]])
    for k,(x,y) in enumerate(loc):
        z=H_SOF
        base.append(lathe([(.066,z+.001),(.067,z-.007),(.063,z-.009),(.053,z-.009),(.051,z-.006),(.051,z+.004)],x=x,y=y,n=24))
        taper.append(lathe([(.053,z-.005),(.048,z-.013),(.0345,z-.012),(.027,z-.005)],x=x,y=y,n=24))
        light.append(cyl(x,y,z-.006,z-.003,.0267,24))
        stainless.append(hoop(x,y,z-.013,.042,.00115,24,5))
        if k%2==1:
            xx=x+(.157 if x<0 else -.157);yy=y+.53 if abs(x)>5.9 else y
            wash.append(cyl(xx,yy,z-.014,z,.019,16))
            taper.append(cyl(xx,yy,z-.023,z-.011,.010,12))
    geom('筒灯 · 陶瓷装饰圈',base,M_satinwhite,C_LUM)
    hard('筒灯 · 深藏反光杯',taper,M_al,C_LUM,0)
    hard('筒灯 · 微棱镜透光片',light,M_lightplate,C_LUM,0)
    geom('筒灯 · 不锈钢卡环',stainless,M_lampbrass,C_LUM)
    hard('天花 · 浅埋圆盖',wash,M_fan,C_LUM,0)
    for name in ['宴会厅_天花线脚','宴会厅_藻井','宴会厅_空调面板','宴会厅_天花平顶','宴会厅_壁柱','宴会厅_镜面墙']:
        soften(name,.003)
ceiling_details()

def crystal_work():
    # The original hotel has square three-tier chandeliers. Build once and link the same cut pattern in every coffer.
    suppress('吊灯_水晶挂件')
    suppress('宴会厅_水晶吊灯')
    R=random.Random(19248)
    g=[];warm=[];prism=[];points=[];trim=[];baskets=[]
    def cut(x,y,profile,count=6,phi=0):
        v=[];f=[]
        for j,(r,z) in enumerate(profile):
            for i in range(count):
                a=2*pi*i/count+phi
                v.append((x+r*cos(a),y+r*sin(a),z))
        for j in range(len(profile)-1):
            for i in range(count):
                a=j*count+i;b=j*count+(i+1)%count
                f.append((a,b,b+count,a+count))
        return 'mesh',v,f
    for depth,w,l,z in [(.042,.999,.776,.304),(.257,.827,.604,.446),(.381,.635,.454,.566)]:
        g+=ring(-w-.014,-l-.014,w+.014,l+.014,.032,-depth-.028,-depth+.012)
        trim+=ring(-w-.012,-l-.012,w+.012,l+.012,.009,-depth-.046,-depth-.032)
        for side in (-1,1):
            for axis in (0,1):
                width=l if axis else w; n=2*round(width/.046)
                for i in range(n+1):
                    off=-width+2*width*i/n
                    x,y=(side*w,off) if axis else (off,side*l)
                    foot=-z+R.uniform(-.006,.008)+.031*((i//7)%2)
                    r=.0197*R.uniform(.94,1.027)
                    prism.append(cut(x,y,[(.0004,foot-.014),(r,foot+.018),(r,-depth-.062),(.003,-depth-.025)],5,R.uniform(0,1.25)))
                    if i%2==0:points.append(cut(x,y,[(.001,foot-.047),(.018,foot-.026),(.012,foot-.018),(.0007,foot-.009)],6,R.uniform(-1,1)))
        for sx in (-1,1):
            for sy in (-1,1):
                trim.append(cyl(sx*(w-.059),sy*(l-.059),-z+.048,-.006,.009,9))
    # Subdivided metal chassis with a matrix of fine drops suspended beneath it.
    g.append(box(-.99,-.765,-.035,.99,.765,-.021))
    for m in range(-3,4):
        for n in range(-2,3):
            warm.append(cyl(m*.245,n*.266,-.253,-.197,.046,16))
    for j in range(-4,5):
        for i in range(-5,6):
            xx=i*.113;yy=j*.093
            if abs(j)<3 and abs(i)<4:
                warm.append(cyl(xx,yy,-.434,-.395,.017,9))
            for k,l in [(-1,-1),(-1,1),(1,-1),(1,1)]:
                x=xx+k*.026;y=yy+l*.022
                f=-.538-.019*int(abs(i)<3)-.02*int(abs(j)<3)+R.uniform(-.008,.013)
                points.append(cut(x,y,[(.0001,f-.019),(.0213,f+.008),(.025,f+.025),(.008,f+.049),(.001,f+.072)],6,R.uniform(0,1.15)))
    for k in (-2,-1,0,1,2):trim.append(box(.28*k-.005,-.457,-.554,.28*k+.005,.457,-.545))
    for k in (-1,0,1):trim.append(box(-.603,.356*k-.005,-.554,.603,.356*k+.005,-.545))
    stations=[(((lo+hi)*.5,(y0+y1)/2,H_COF),0) for y0,y1 in COF_Y for lo,hi in ((-5.2,-.9),(.9,5.2))]
    for key,parts,mat in [('基座',g,M_lampbrass),('钛金线脚',trim,M_al),('石英灯珠',warm,M_button),('刻面长晶',prism,M_prism),('菱形垂珠',points,M_bead)]:
        ob=hard('酒店吊灯 · '+key,parts,mat,C_LUM,0)
        if key in ['基座','钛金线脚']:soften(ob,.0014)
        duplicate(ob,stations)
crystal_work()
def stonework():
    seams=[];wall=[];beads=[];roses=[];keylines=[];foot=[];steel=[]
    # Narrow grouted joints across cut stone, kept below the marble inlay strips.
    for j in range(-32,3):
        y=j*.86+.054
        seams.append(box(7.20,y-.00155,.00009,15.3,y+.00155,.00066))
    for j in range(9):
        x=7.3+j*.913
        seams.append(box(x-.00125,-29,.00009,x+.00125,2,.00066))
    for z in (.797,1.574,2.351,3.128):
        for xx,doorlist in [(7.3005,HALL_DOORS),(15.2987,EAST_DOORS)]:
            start=-26.
            for d in sorted(doorlist):
                wall.append(box(xx,start,z,xx+.00092,d-1.074,z+.0032))
                start=d+1.074
            wall.append(box(xx,start,z,xx+.00092,0.,z+.0032))
    for x in [7.3018,15.2982]:
        for y in (-16.81,-17.38,-21.54,-21.79,-24.025,-24.86,-25.88,-8.99,-10.33,-11.91,-13.55,-15.05,-15.92):
            if any(abs(y-door)<1.095 for door in (HALL_DOORS if x<10 else EAST_DOORS)):continue
            wall.append(box(x-.001,y,.002,x+.001,y+.003,3.416))
    for s in [-1,1]:
        xx=s*6.959
        if s==-1:foot.append(box(xx-.008,-25.83,.125,xx+.008,-.21,.151))
        else:
            foot+=[box(xx-.008,a,.125,xx+.008,b,.151) for a,b in [(-25.95,-23.776),(-21.724,-17.276),(-15.224,-10.776),(-8.724,-4.276),(-2.224,-.21)]]
        for y in GRID[1:-1]:
            x=s*(6.699 if s==1 else 6.74)
            for bias in (-.309,.309):keylines.append(box(x-.003,y+bias-.006,.102,x+.003,y+bias+.006,3.38))
            for z in (.137,1.043,2.011,3.048):
                wall.append(box(x-.0015,y-.397,z,x+.0015,y+.397,z+.0042))
        for y in ([-2.-i for i in range(11)] if s==1 else []):
            if y==-2. or y==-12.:continue
            keylines.append(box(-.977,y-.001,.15005,.977,y+.001,.15042))
    for y in HALL_DOORS:
        # Recessed mirror frames and raised mouldings on the entrance wall.
        for dy in (-1.026,1.026):
            keylines.append(box(6.922,y+dy-.009,.12,6.956,y+dy+.009,3.051))
        keylines.append(box(6.923,y-1.052,2.419,6.954,y+1.052,2.432))
        steel.append(box(6.94,y-2.652,3.05,6.973,y+2.652,3.071))
        if y>-22.:
            for s in [-1,1]:
                for z in (.54,1.762):
                    a=y+s*.095
                    roses.append(pipe([(7.095,a,z),(7.127,a,z)],.046,22))
                    roses.append(pipe([(7.04,a,z),(7.105,a,z)],.016,10))
                for d in (.149,.774):
                    for z0,z1 in ((.151,.914),(1.046,2.122)):
                        keylines.append(box(7.102,y+s*d-.003,z0,7.106,y+s*d+.003,z1))
    # Hinges, latch plate and an inlaid threshold of three metal sections.
    for s in (-1,1):
        y=-22.75+s*.865
        for z in (.19,1.056,1.965):
            roses.extend([cyl(7.105,y,z,z+.143,.018,18),cyl(7.105,y,z+.064,z+.081,.020,18)])
            steel.append(box(7.034,y-.021,z,7.139,y+.021,z+.142))
        xx=7.102-.871*cos(radians(7));yy=y-.871*s*sin(radians(7))
        steel.append(rbox(xx,yy,1.020,1.156,.004,.036,s*radians(7)))
        roses.append(rbox(xx-.004,yy,1.063,1.081,.011,.016,s*radians(7)))
        for ax in (-1,1):
            for z in (.710,1.536):
                x=7.102-.774*cos(radians(7))+s*ax*.043*sin(radians(7))
                v=y-s*.774*sin(radians(7))-ax*.043*cos(radians(7))
                roses.append(pipe([(x,v,z),(x,v-.018*ax,z)],.031,20))
    for x in (6.974,7.305):
        steel.append(box(x-.004,-23.628,.005,x+.004,-21.872,.006))
    for name,ps,mat,width in [('大理石 · 拼接灰线',seams,M_stonecut,0),('墙面 · 湿贴细缝',wall,M_stonecut,0),('门厅 · 五金',roses,M_lampbrass,.00065),('墙地 · 铜分界',keylines,M_uplight,.00063),('门厅 · 铰链与压条',steel,M_al,.001)]:
        hard(name,ps,mat,C_ARC,width)
    hard('墙脚 · 黄铜收口',foot,M_uplight,C_ARC,.0012)
    for o in ('前厅_门套','前厅_门头板','宴会厅_门套','宴会厅_门扇','宴会厅_门拉手','婚礼_T台与地台','婚礼_签到牌','婚礼_桌布台面','婚礼_椅垫','婚礼_喜糖盒','婚礼_金线'):
        soften(o,.0026)
stonework()
