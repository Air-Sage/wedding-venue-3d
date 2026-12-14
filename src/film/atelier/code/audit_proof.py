"""Check every playback frame of the moving preview, including the join at 32.5 s."""
from motionproof import *
from audit import verify_sound
cv2.setNumThreads(1)
info=probe(out)
vc,ac=info['streams']
assert (vc['width'],vc['height'],vc['codec_name'],vc['avg_frame_rate'])==(1280,720,'h264','24/1')
assert vc['color_space']==vc['color_transfer']==vc['color_primaries']=='bt709'
assert ac['channels']==2 and ac['sample_rate']=='48000'
assert all(abs(float(s['duration'])-60)<.001 for s in (vc,ac))
info['sound']=verify_sound(out)
stamps=[1,109,253,361,865,973,1081,1225]
stats=[]
vid=source(out)
last=None
picks=[15,71,180,215,251,275,355,373,463,485,523,557,603,685,733,779,780,781,802,841,869,895,915,932,955,990,1014,1046,1115,1160,1190,1257,1309,1341,1379,1407]
frames=[]
for k in range(1,1441):
    ret,image=vid.read();assert ret,(k,out)
    ms=vid.get(cv2.CAP_PROP_POS_MSEC)
    assert abs(ms/1000-(k-1)/24)<.0003,(k,ms)
    rgb=cv2.resize(image,(320,180),interpolation=cv2.INTER_AREA)
    gray=lum(rgb)
    if k in picks:frames.append(rgb)
    ma=0. if last is None else float(cv2.absdiff(gray,last).mean())
    last=gray
    stats.append([k,round(float(gray.mean()),3),round(float(gray.std()),3),round(ma,3)])
assert not vid.read()[0]
vid.release()
issues=[(k,y,d,ma) for k,y,d,ma in stats if 16<=k<=1404 and (ma<.025 or d<5. or y>229 or ma>45 and k not in stamps)]
assert stats[0][1]<3 and stats[-1][1]<3
print('STARTS',[(k,ma) for k,y,d,ma in stats if k in stamps])
print('SPLICE',stats[778:782])
print('ISSUES',len(issues),issues[:9])
info['issues']=issues;info['frame_data']=stats
(base/'atelier'/'proof'/'motionproof.json').write_text(json.dumps(info,indent=1))
cv2.imwrite(str(base/'atelier'/'proof'/'motionproof.jpg'),np.vstack([np.hstack(frames[i:i+6]) for i in range(0,len(frames),6)]),[cv2.IMWRITE_JPEG_QUALITY,92])
print('VERIFIED',len(stats),out,flush=True)
