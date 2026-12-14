from grade import *
from PIL import Image,ImageDraw,ImageFont
def sheet(directory,seq,cols=4,w=360,name='contact',style=2):
    h=round(w*9/16);folder=root/directory; H=h+22
    out=Image.new('RGB',(w*cols+6*(cols+1),((len(seq)+cols-1)//cols)*H+6),(21,17,18))
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Georgia.ttf',13)
    dr=ImageDraw.Draw(out)
    for i,f in enumerate(seq):
        path=folder/f'{f:04d}.jpg'
        if not path.is_file():continue
        a=read(path);a=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA)
        a=shade(a,f,mode=style)
        tile=Image.fromarray(a[:,:,::-1])
        x=6+i%cols*(w+6); y=6+i//cols*H
        out.paste(tile,(x,y))
        dr.text((x+2,y+h+1),'%04d     %02d:%02d +%02d'%(f,(f-1)//1440,(f-1)//24%60,(f-1)%24),font=font,fill=(233,211,190))
    out.save(root/'check'/f'{name}.jpg',quality=93,subsampling=0)
if __name__=='__main__':
    seq=[]
    for item in sys.argv[2].split(','):
        if '-' in item:
            fs,fe,step=map(int,item.split('-'))
            seq.extend(range(fs,fe+1,step))
        else:seq.append(int(item))
    sheet(sys.argv[1],seq,int(sys.argv[3]),int(sys.argv[4]),sys.argv[5],int(sys.argv[6]) if len(sys.argv)>6 else 2)
