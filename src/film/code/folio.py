"""Typeset the entrance plan, the contact print and stills from the actual cameras."""
from grade import *
from PIL import Image,ImageFont,ImageDraw,ImageFilter,ImageColor
from functools import lru_cache
from math import pi,sin,cos,atan2
from random import Random
import argparse
PAPER='#f9f5ef';IVORY='#fffdfa';TAUPE='#8a705d';INK='#422f29';GOLD='#a3764c';ROSE='#a14f40';HAIR='#d0bbaa'
fontbase=Path('/System/Library/Fonts')
FONTS={'cn':('Supplemental/Songti.ttc',6),'light':('Supplemental/Songti.ttc',3),'hei':('Hiragino Sans GB.ttc',0),'en':('Supplemental/GillSans.ttc',0),'serif':('Supplemental/Didot.ttc',0),'em':('Supplemental/Didot.ttc',1),'swing':('Supplemental/SnellRoundhand.ttc',0),'book':('Supplemental/Baskerville.ttc',0)}
@lru_cache(maxsize=90)
def font(f,size):
    path,i=FONTS[f]
    return ImageFont.truetype(str(fontbase/path),size,index=i)
def screen(folder,f,graded=False):
    path=root/folder/f'{f:04d}.jpg'
    lum=read(path)
    if not graded:lum=shade(lum,f,4)
    return Image.fromarray(cv2.cvtColor(lum,cv2.COLOR_BGR2RGB))
class Print:
    def __init__(self,w,h,zoom,bg=PAPER):
        self.z=zoom;self.im=Image.new('RGB',(w*zoom,h*zoom),bg);self.d=ImageDraw.Draw(self.im)
    def p(self,x):return round(x*self.z)
    def xy(self,x,y):return self.p(x),self.p(y)
    def path(self,points):return [self.xy(*p) for p in points]
    def line(self,points,c=GOLD,w=1):self.d.line(self.path(points),fill=c,width=max(1,self.p(w)),joint='curve')
    def poly(self,points,fill):self.d.polygon(self.path(points),fill=fill)
    def rect(self,x,y,ww,hh,fill,border=None,sw=1,rad=0):
        self.d.rounded_rectangle([*self.xy(x,y),*self.xy(x+ww,y+hh)],self.p(rad),fill=fill,outline=border,width=max(1,self.p(sw)))
    def circle(self,x,y,r,fill,border=None,sw=1):
        self.d.ellipse([*self.xy(x-r,y-r),*self.xy(x+r,y+r)],fill=fill,outline=border,width=max(1,self.p(sw)))
    def txt(self,x,y,text,f='cn',sz=20,color=INK,align='left',ls=0):
        ff=font(f,self.p(sz))
        a=self.xy(x,y)
        if not ls:
            an={'left':'lm','center':'mm','right':'rm'}[align]
            self.d.text(a,text,font=ff,fill=color,anchor=an)
        else:
            steps=[ff.getlength(q)+self.p(ls) for q in text]
            start=a[0]-{'left':0,'center':.5,'right':1}[align]*(sum(steps)-self.p(ls))
            for k,q in enumerate(text):
                self.d.text((round(start),a[1]),q,font=ff,fill=color,anchor='lm')
                start+=steps[k]
    def stamp(self,x,y):
        for s in (-1,1):self.circle(x+s*9.4,y,24.5,None,GOLD,1)
        self.txt(x,y-1,'囍','cn',23,GOLD,'center')
    def photo(self,im,x,y,w,h):
        im=im.resize(self.xy(w,h),Image.Resampling.LANCZOS)
        self.im.paste(im,self.xy(x,y))
    def save(self,path,w=0):
        a=self.im
        if w and w!=a.width:a=a.resize((w,round(w*a.height/a.width)),Image.Resampling.LANCZOS)
        a.save(path,quality=96,subsampling=0,dpi=(200,200))
def plan(folder='atelier/frames',target='output/良辰_穿越动线.jpg',draft=False):
    p=Print(1580,1184,3 if not draft else 2);txt=p.txt
    p.stamp(101,76)
    txt(159,68,'良辰','cn',47,INK,ls=6)
    p.line([(294,53),(294,99)],HAIR,.7)
    txt(330,58,'入席长镜头','cn',29,INK,ls=2)
    txt(330,94,'THE PROCESSION','en',12,GOLD,ls=3)
    txt(1511,64,'00:15   —   00:36','serif',29,INK,'right')
    txt(1510,99,'21 秒    /    连续穿越约 34 米','hei',14,TAUPE,'right',1.0)
    p.line([(68,137),(1512,137)],HAIR,.85)
    # Dimensions in metres. The plan shows only the length of foyer facing the banquet hall.
    u=33.;left=69;top=188;cx=left+7*u
    def coord(x,d):return cx+x*u,top+d*u
    def rect(x,d,w,h,fill,border=None,sw=.7,rad=0):p.rect(*coord(x,d),w*u,h*u,fill,border,sw,rad)
    def line(pts,c=GOLD,w=1):p.line([coord(x,y) for x,y in pts],c,w)
    def circ(x,d,r,fill,border=None,sw=.7):p.circle(*coord(x,d),r*u,fill,border,sw)
    def label(x,d,t,sz=15,colour=INK):txt(*coord(x,d),t,'cn',sz,colour,'center')
    # Warm pale stone, running carpet and brass inlay.
    rect(-7.02,0,14.1,26,'#f0e7da')
    rect(7.17,0,8.13,26,'#f5eee4')
    for y in np.arange(0,26.1,2):line([(7.18,y),(15.3,y)],'#ebe2d7',.45)
    for x in np.arange(7.30,15.31,2):line([(x,0),(x,26)],'#ebe2d7',.45)
    rect(-7,0,.34,26,'#dfcfba')
    for d in np.arange(.09,25.91,.20):line([(-6.98,d-.06),(-6.69,d+.015),(-6.98,d+.1)],'#bca281',.62)
    rect(-4.3,.02,8.6,1.98,'#e7d0b5',GOLD,.96)
    rect(-3.75,.10,7.5,.22,'#cfa887')
    rect(-1,2,2,10,'#f8dfcf',GOLD,.9)
    rect(-.99,12,1.98,11.76,'#e0c4a7',HAIR)
    rect(-.97,2,1.94,.32,'#ddbb95')
    for s in [-1,1]:
        line([(s*.865,2.53),(s*.865,23.62)],'#fffaea',.85)
    # The last turn sits behind the arch. The dashed approach is the real sequence of camera centres.
    records=json.loads((root/'atelier'/'proof'/'camera.json').read_text())
    rail=[(r[2][0],-r[2][1]) for r in records[360:864]]
    aisle=[xy for xy in rail if xy[0]<7.14 and xy[1]>22.6 and (xy[0]>.06 or xy[1]>23.45)]
    line(aisle,'#e5cdb1',36)
    # The two sets of doors and oak walls.
    wall='#6c5545'
    line([(-7,26),(-7,0),(7.15,0)],wall,4)
    line([(-7,26),(7.15,26)],wall,4)
    for x,holes,l,R in [(7.15,[3.25,9.75,16.25,22.75],0,26),(15.30,[6.50,19.50],0,26)]:
        cursor=l
        for d in holes:
            line([(x,cursor),(x,d-.9)],wall,5.4)
            cursor=d+.9
            if d==22.75:
                for s in (-1,1):
                    line([(x,d+s*.9),(x-.86,d+s*.9)],TAUPE,2.4)
                    line([(x-.86*sin(a),d+s*(.9-.86*cos(a))) for a in np.linspace(0,pi/2,41)],HAIR,.79)
            else:
                line([(x,d-.90),(x,d+.90)],TAUPE,1.32)
                line([(x-.075,d),(x+.075,d)],TAUPE,1.15)
        line([(x,cursor),(x,R)],wall,5.4)
    gen=Random(136)
    def spray(x,d,w=.3,h=.23,num=12,k=.1):
        for j in range(num):
            ang=gen.random()*pi*2; r=gen.random()**.5
            circ(x+w*cos(ang)*r,d+h*sin(ang)*r,k*gen.uniform(.51,1.36),gen.choice(['#dca793','#fcf1da','#fff8e6','#dab894','#e2b9a0','#b98b76']),'#b99372',.42)
    for s in (-1,1):
        spray(s*3.24,1.31,.95,.62,113,.19)
        for d in np.arange(2.2,12,.26):spray(s*1.29,d,.186,.22,8,.106)
        for d in [6.25,9.55]:circ(s*1.54,d,.268,'#af875a');spray(s*1.54,d,.258,.258,21,.097)
        for d in (13.35,15.59,17.93,20.18,22.91):
            spray(s*1.336,d,.226,.38,21,.112)
            for extra in (-.24,.0,.15):circ(s*(1.19+gen.random()*.21),d+extra,.053,'#fffcde')
        spray(s*1.53,23.27,.382,.35,45,.143)
        for off in (0,.15):
            line([(s*1.57,23.10+off),(s*.64,23.1+off)],GOLD,1.48)
        for xx,dd in [(3.30,4.8+i*5.20) for i in range(4)]+[(5.25,7.4+i*5.2) for i in range(3)]:
            x=xx*s
            for i in range(10):
                a=i*.2*pi+.21
                circ(x+1.032*cos(a),dd+1.032*sin(a),.202,'#ebd1ae',GOLD,.78)
            circ(x,dd,.915,'#fbf2e5','#c59868',1.3)
            for i in range(10):
                a=i*.2*pi+.21
                circ(x+.681*cos(a),dd+.681*sin(a),.126,'#fffdf4','#c69c70',.61)
                circ(x+.681*cos(a),dd+.681*sin(a),.060,'#eccab6')
            circ(x,dd,.435,'#f2dfc6',HAIR,.8)
            spray(x,dd,.25,.26,17,.091)
    # 5 × 3 m photo platform. Two offset bouquets leave a clear standing pocket.
    rect(12.30,10.50,3,5,'#f0d7c5',GOLD,1)
    rect(14.94,10.55,.29,4.90,'#cfac91')
    for j in np.arange(10.56,15.40,.158):line([(15.22,j),(14.99,j+.07),(15.22,j+.16)],'#946a4b',.65)
    for dd in (11.07,14.93):spray(14.32,dd,.66,.40,91,.132)
    rect(7.34,17.55,.21,3.92,'#d9b191',GOLD)
    rect(8.08,17.88,.74,1.9,'#e5c5a7',GOLD,1,3)
    rect(8.23,20.01,.13,1.04,'#dbb995',GOLD)
    spray(8.57,20.96,.39,.34,38,.12)
    spray(8.78,18.27,.26,.38,25,.105)
    label(0,1.15,'主舞台',18)
    label(13.72,12.60,'留影区',16)
    txt(*coord(13.72,13.32),'5 × 3 m','book',14,TAUPE,'center')
    label(10.1,18.08,'签到区',15)
    label(9.49,21.94,'四号门',15)
    label(-3.02,23.22,'花门',15)
    txt(*coord(11.23,3.34),'前 厅','cn',23,TAUPE,'center')
    txt(*coord(11.23,4.15),'FOYER','en',11,GOLD,'center',2)
    # A key in the unoccupied portion of the corridor, intentionally isolated above the alcove.
    line([(9.13,5.53),(13.37,5.53)],HAIR,.86)
    for d,title,amount in [(6.47,'宴会厅','约 14 × 26 m'),(7.54,'T 台','2 × 10 m'),(8.61,'圆桌','14 桌')]:
        txt(*coord(9.19,d),title,'hei',13,TAUPE)
        txt(*coord(13.33,d),amount,'hei',13,INK,'right')
    # Smoothed camera path is taken from the camera trajectory, never hand-drawn.
    line(rail,'#fff8ef',5.3)
    line(rail,ROSE,2.5)
    def arrow(frame):
        j=frame-361
        cur=rail[j];previous=rail[j-5]
        a=atan2(cur[1]-previous[1],cur[0]-previous[0])
        x,y=coord(*cur)
        p.poly([(x+cos(a)*5.1,y+sin(a)*5.1)]+[(x-cos(a+s*.51)*7.7,y-sin(a+s*.51)*7.7) for s in [-1,1]],ROSE)
    for f in (413,522,577,654,751,854):arrow(f)
    rows=[
    (361,'迎宾','从签到桌外侧起步，向厅门侧移。'),
    (457,'入厅','贴近打开的双扇门，穿入宴会厅。'),
    (601,'过花门','绕到花门后方，转向舞台中轴。'),
    (697,'循花径','沿烛光向前，两侧花艺逐渐入画。'),
    (805,'近舞台','掠过 T 台，抬升并转向花瓣灯。')]
    for i,(f,title,caption) in enumerate(rows,1):
        x,y=coord(*rail[f-361])
        p.circle(x,y,13.55,ROSE,'#fffdf7',1.74)
        txt(x,y-.6,str(i),'en',16,IVORY,'center')
        yt=188+(i-1)*174.5
        p.photo(screen(folder,f),856,yt,288,162)
        p.circle(1189,yt+31,12.6,ROSE)
        txt(1189,yt+30.7,str(i),'en',16,IVORY,'center')
        tm=(f-1)/24
        txt(1221,yt+31,f'00:{tm:04.1f}','en',14.5,ROSE,ls=1.65)
        txt(1176,yt+79,title,'cn',29,INK,ls=2.3)
        txt(1176,yt+124,caption,'hei',15.2,TAUPE)
        if i<5:p.line([(1176,yt+166.5),(1512,yt+166.5)],HAIR,.7)
    p.line([(68,1092),(1512,1092)],HAIR,.9)
    p.line([(69,1134),(112,1134)],ROSE,2)
    txt(130,1134,'摄影机路线','hei',14,INK)
    txt(1512,1134,'平面根据现场照片推算，门位及桌位按本次布景方案绘制。','hei',14,TAUPE,'right')
    p.save(root/target,1580 if draft else 3160)
def album(folder='atelier/frames',target='output/良辰_画面预览.jpg',draft=False,frames=(1309,71,217,373,919,1003)):
    p=Print(1620,1178,1 if draft else 2,'#211918')
    blush='#f2d8be'
    p.txt(50,70,'良辰','light',60,'#fff6e5',ls=9)
    p.line([(216,44),(216,98)],'#93715b',.65)
    p.txt(250,76,'The Wedding','swing',50,blush)
    p.txt(1571,55,'香槟色婚礼','cn',24,'#f7e7d7','right',5)
    p.txt(1571,94,'A FILM IN EIGHT SHOTS','en',13,blush,'right',3)
    a=50;top=148;w=500;h=281.25;gap=10
    places=[(a,top,2*w+gap,2*h+gap),(a+2*(w+gap),top,w,h),(a+2*(w+gap),top+h+gap,w,h)]
    places.extend((a+(w+gap)*i,top+2*(h+gap),w,h) for i in range(3))
    for i,(f,space) in enumerate(zip(frames,places)):
        photo=screen(folder,f,False)
        p.photo(photo,*space)
    p.line([(50,1051),(1570,1051)],'#765444',.7)
    p.txt(50,1109,'双环  ·  珍珠  ·  烛光花径','cn',21,blush,ls=2)
    p.txt(1570,1110,'01:00   /   24 FPS    ·    BLENDER','en',15,'#dec5b2','right',2)
    p.save(root/target)
if __name__=='__main__':
    if '--draft' in sys.argv:
        plan('tests/route','check/plan.jpg',True)
        album('tests/route','check/album.jpg',True)
    else:
        plan()
        album()
