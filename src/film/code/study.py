"""Publish a colour and materials test sheet from the same points along the moving rail."""
from folio import *
def proof(folder='atelier/test/v6',path='atelier/proof/frame_study.jpg',final=False):
    W=2296;tx=76;w=1055;h=round(w*9/16)
    w2=W-tx-w
    note=[
    (217,'留影区','重做绢花、珠串和水晶灯，向两侧收拢花堆，为合影留出空间。'),
    (373,'签到处','胡桃木门、石材拼缝和垂地缎面加入不同尺度的反射与纹理。'),
    (605,'穿过花门','恢复蓝灰云纹地毯，补足吊灯、回风口和窗外树冠的纵深。'),
    (695,'通往舞台','花萼和内层枝叶托住外侧花头。切光片在台面投下柔和的枝影。')]
    yt=240;pitch=h+98
    im=Image.new('RGB',(W,yt+pitch*len(note)+34),PAPER);dr=ImageDraw.Draw(im)
    def txt(s,x,y,f,z,col=INK,anchor='lm'):
        dr.text((x,y),s,font=font(f,z),fill=col,anchor=anchor)
    txt('良辰',tx,82,'cn',71)
    txt('同机位光影对照',tx+201,88,'cn',49)
    txt('L I G H T   &   S U R F A C E      /      C Y C L E S',W-tx,89,'en',25,TAUPE,'rm')
    dr.line((tx,146,W-tx,146),HAIR,2)
    txt('01   初次试渲',tx,196,'hei',30,TAUPE);txt('02   摄影版' if final else '02   摄影版试渲',w2,196,'hei',30,INK)
    for j,(f,name,label) in enumerate(note):
        y=yt+j*pitch
        for x,sub,style in [(tx,'frames',3),(w2,folder,4)]:
            a=read(root/sub/f'{f:04d}.jpg')
            b=shade(a,f,style)
            im.paste(Image.fromarray(cv2.resize(b,(w,h),interpolation=cv2.INTER_AREA)[:,:,::-1]),(x,y))
        txt(name,tx,y+h+39,'cn',35,INK);txt(label,tx+297,y+h+39,'hei',26,TAUPE)
        txt('%02d : %02d  + %02d'%((f-1)//1440,(f-1)//24%60,(f-1)%24),W-tx,y+h+39,'book',31,GOLD,'rm')
    im.save(root/path,quality=94,subsampling=0)
if __name__=='__main__':
    if '--final' in sys.argv:proof('atelier/frames','output/良辰_同机位对照.jpg',True)
    else:proof()
