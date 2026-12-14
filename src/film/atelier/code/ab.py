"""Compare an alternate exposure of the same 1920 x 1080 frame with the last chosen one."""
import sys,os
from pathlib import Path
film=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(film/'code'))
from grade import *
cv2.setNumThreads(2)
def compare(x,y):
    a,b=[lum(v).astype('f') for v in (x,y)]
    def smooth(g):return cv2.GaussianBlur(g,(11,11),1.5)
    m,n=smooth(a),smooth(b)
    contrast=(2.*(smooth(a*b)-m*n)+58.5225)/((smooth(a*a)-m*m)+(smooth(b*b)-n*n)+58.5225)
    level=(2.*m*n+6.5025)/(m*m+n*n+6.5025)
    sim=(level*contrast).mean()
    def sharp(g):return float(cv2.absdiff(g,cv2.GaussianBlur(g,(5,5),.821)).mean())
    edge=cv2.dilate(a,None)-cv2.erode(a,None)
    delta=np.abs(a-b)
    print('mean Δ',round(float(b.mean()-a.mean()),3),'luma MAE',round(float(delta.mean()),3),'PSNR',round(cv2.PSNR(x,y),2),'mean SSIM',round(float(sim),5),'fine detail ratio',round(sharp(b)/sharp(a),3),'edge error',round(float(delta[edge>=50].mean()),3),'95th',np.percentile(delta,95),flush=True)
def run(k,src,dest):
    a,b=[read(film/'atelier'/folder/('%04d.jpg'%k)) for folder in (src,dest)]
    print('frame',k,'reference',src,'candidate',dest,flush=True)
    compare(a,b)
    return a,b
if __name__=='__main__':
    for j in map(int,sys.argv[3:]):run(j,sys.argv[1],sys.argv[2])
