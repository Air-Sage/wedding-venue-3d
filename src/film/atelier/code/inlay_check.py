"""Audit registration at the unaffected edges of each foreground replacement tile."""
from pathlib import Path
import sys,os
lab=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(lab.parent/'code'))
from grade import root,shade
from inlay import *
cv2.setNumThreads(1)
def examine(seq,complete):
    new=json.loads((lab/'proof'/'bronze_ready.json').read_text())
    receipts={}
    samples=[605,695,757,805,827,844]
    crops=[]
    for i in seq:
        src=cv2.imread(str(lab/'frames'/f'{i:04d}.jpg'))
        notes={}
        edit=apply_stamp(src.copy(),i,True,notes)
        assert notes['hash']==new['mesh']
        receipts[i]=notes
        if i in samples:
            a,b,c,d=notes['bounds']
            xc=min(1920-165,max(165,(a+c)//2));yc=min(1080-99,max(99,(b+d)//2))
            crops.append(np.hstack([shade(q,i,4)[yc-99:yc+99,xc-165:xc+165] for q in (src,edit)]))
    if crops:cv2.imwrite(str(lab/'proof'/'cast_closeup.jpg'),np.vstack(crops),[cv2.IMWRITE_JPEG_QUALITY,98])
    visible=[r for r in receipts.values() if r['bounds'] is not None]
    print('VISIBLE',len(visible))
    print('EDGES MEAN / 95TH',[(e['frame'],e['guard_avg'],e['guard_95']) for e in sorted(visible,key=lambda e:e['guard_avg'])[-6:]])
    print('CORE 99TH',[(e['frame'],e['center_99'],e['recolored']) for e in sorted(visible,key=lambda e:e['recolored'])[-4:]])
    if complete:
        assert len(visible)>275
        bad=[(r['frame'],r['guard_avg'],r['guard_95']) for r in visible if r['guard_avg']>4.5 or r['guard_95']>15.]
        print('CHECK',bad[:16])
        assert not bad,'review flagged edges'
        (lab/'proof'/'inlay_inspected.json').write_text(json.dumps(receipts,indent=1))
if __name__=='__main__':
    if len(sys.argv)>1:examine([int(k) for k in sys.argv[1].split(',')],False)
    else:examine(range(540,865),True)
