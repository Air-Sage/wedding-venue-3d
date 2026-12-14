"""Early screening room. Same calibrated camera map, separate images and titles."""
import sys,json
from pathlib import Path
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'code'))
from screening import *
from folio import plan
cv2.setNumThreads(1)
folder=base/'output'/'先行版'
good=folder/'摄影试帧'
good.mkdir(exist_ok=True)
pictures=[
(695,6,'花径与主舞台'),(71,0,'对戒'),(217,7,'珍珠留影区'),(373,7,'签到与入场'),
(253,7,'签到簿'),(1001,6,'桌花与吊晶'),(605,6,'穿过花门'),(919,7,'烛光席间'),(1131,6,'舞台回望'),(1387,6,'双喜与金线')]
def prep():
    imgs=[]
    for i,(f,v,name) in enumerate(pictures,1):
        src=base/'atelier'/('frames' if v==0 else 'test/v'+str(v))/(f'{f:04d}.jpg')
        dst=good/(f'{i:02d}_'+name+'.jpg')
        if not dst.is_file():
            a=shade(read(src),f,4)
            cv2.imwrite(str(dst),a,[cv2.IMWRITE_JPEG_QUALITY,97])
        imgs.append(dict(file=str(dst.relative_to(folder)),label=name,time=round((f-1)/24,3),src=thumb(dst,720)))
    # Use the actual photography tests on the same rail in the overhead map.
    import folio
    scene=folio.screen
    path=folder/'良辰_入席路线.jpg'
    if not path.exists():
        folio.plan('tests/route','output/先行版/良辰_入席路线.jpg',True)
    cam=json.loads((base/'atelier'/'proof'/'camera.json').read_text())
    traj=[[round(300+33*r[2][0],2),round(188-33*r[2][1],2)] for r in cam[360:864:2]]
    nodes=[[*traj[(f-361)//2],title,(f-1)/24] for f,title in zip((361,457,601,697,805),('迎宾','入厅','过花门','循花径','近舞台'))]
    file=(base/'code'/'screening.html').read_text()
    rep={
    '良辰_婚礼穿越_1080p.mp4':'良辰_完整运镜预览_60秒.mp4',
    '良辰_穿越动线.jpg':'良辰_入席路线.jpg','10 张独立渲染的 4K 布景图':'10 张摄影版试渲图，点击可放大。',
    '保存 4K 原图':'保存试渲图','保存全高清影片':'保存运镜预览',
    '1920 × 1080':'1280 × 720','<strong>香槟色婚礼</strong>':'<strong>香槟色婚礼 · 运镜预览</strong>',
    '<title>良辰 · 香槟色婚礼</title>':'<title>良辰 · 运镜预览与摄影版布景</title>',
    '<section id="route">':'<p style="font-size:14px;line-height:1.9;color:#715243;margin:13px 0 0">本片供确认走位和节奏，沿用部分初稿布景。32.5 秒以后使用低分辨率动画预演和光流补帧。摄影版的花材、窗景与灯光请参照下方图集。</p><section id="route">',
    '@PAIRS@':json.dumps(studies(cam,True),ensure_ascii=False),'@POSTER@':thumb(folder/imgs[0]['file'],1232),'@PHOTOS@':json.dumps(imgs,ensure_ascii=False),
    '@SPOTS@':json.dumps(nodes,ensure_ascii=False),'@TRACE@':json.dumps(traj)}
    for k,v in rep.items():
        assert k in file,k
        file=file.replace(k,v)
    name=base/'atelier'/'proof'/'screening_preview.html'
    from camera_view import render_page
    file=render_page(file,cam)
    name.write_text(file)
    print(name,len(file),flush=True)
if __name__=='__main__':prep()
