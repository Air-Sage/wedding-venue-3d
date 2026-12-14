import sys
from pathlib import Path
from publish_bronze import lab,digest,json
sys.path.insert(0,str(lab.parent/'code'))
from grade import read,cv2,np,shade
cv2.setNumThreads(1)
proof=lab/'proof';test=lab/'test'
old=test/'exposures'/'1309_3840_96_3_88'/'1309_05.png'
new=test/'casting'/'1309_05.png'
mats=[];crops=[];data=[]
for src in [old,new]:
    a=cv2.imread(str(src),-1)
    assert a.dtype==np.uint16 and a.shape==(896,1456,3)
    im=np.round(a.astype('f')/257).astype('uint8')
    mats.append(im)
    cut=im[206:490,545:931]
    crops.append(cut)
    g=cv2.cvtColor(cut,cv2.COLOR_BGR2GRAY)[32:213,88:283]
    ys,xs=np.where(g<109)
    dark=(g<30).sum()
    data.append(dict(dark_pixels=int(dark),inside=int(len(ys)),median=round(float(np.median(g[ys,xs])),2),
                     bounds=list(map(int,[xs.min(),ys.min(),xs.max(),ys.max()]))))
delta=cv2.absdiff(*mats)
delta[206:490,545:931]=0
oldrect,newrect=[u['bounds'] for u in data]
good=(all(abs(a-b)<=2 for a,b in zip(oldrect,newrect)) and data[1]['dark_pixels']<.5*data[0]['dark_pixels'] and delta.mean()<2.6)
q=dict(before=digest(old),after=digest(new),patch_comparison=data,mean_outside=round(float(delta.mean()),4),validated=bool(good))
print(json.dumps(q,indent=1))
cv2.imwrite(str(proof/'badge_review.png'),np.hstack(crops))
(proof/'plaque_qc.json').write_text(json.dumps(q,indent=1))
