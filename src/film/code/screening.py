"""A portable local screening room. Assets are adjacent files, thumbnails are embedded. No server or CDN."""
from grade import *
from stills import choices
import base64,html,subprocess,shutil
def thumb(path,w):
    a=read(path)
    b=cv2.resize(a,(w,round(w*9/16)),interpolation=cv2.INTER_AREA if w<a.shape[1] else cv2.INTER_CUBIC)
    _,buf=cv2.imencode('.jpg',b,[cv2.IMWRITE_JPEG_QUALITY,90])
    return 'data:image/jpeg;base64,'+base64.b64encode(buf).decode()
def studies(cam,draft):
    # Keep the before & after pair registered to a single film frame. Local files, no requests.
    labels=[
      (605,'宴会厅','晶片之间留出明暗，侧窗透进庭院的冷光。桌脚下的蓝灰色地毯一直延伸到花径两侧。'),
      (217,'留影区','收拢花丛，为两个人留出站位。侧光擦过缎面褶皱，珍珠在弧线最低处接住一排亮点。'),
      (373,'签到区','木门保留顺纹，石材细缝延伸到墙边。签名簿和戒枕落在花枝与烛光之间。'),
      (695,'花径与 T 台','花丛深处有叶片、枝条和花萼。两道灯带勾出边线，台面中央留下柔和的枝影。')]
    out=[]
    for f,title,caption in labels:
        a,b=root/'frames',root/('atelier/test/v6' if draft else 'atelier/frames')
        imgs=[]
        for parent,mode in [(a,3),(b,4)]:
            raw=read(parent/f'{f:04d}.jpg')
            img=shade(raw,f,mode)
            sm=cv2.resize(img,(1264,711),interpolation=cv2.INTER_AREA)
            _,buf=cv2.imencode('.jpg',sm,[cv2.IMWRITE_JPEG_QUALITY,92])
            imgs.append('data:image/jpeg;base64,'+base64.b64encode(buf).decode())
            del raw,img,sm
        index,shot,(x,y,z),rot,mm,focus=cam[f-1]
        assert index==f
        out.append(dict(frame=f,title=title,caption=caption,lens=f'{mm:.1f}',z=f'{z:.2f}',a=imgs[0],b=imgs[1]))
    return out
def build(draft):
    if draft:
        folder=root/'check'/'local'
        folder.mkdir(exist_ok=True)
        stills=folder/'4K布景'
        stills.mkdir(exist_ok=True)
        paths={root/'check'/'plan.jpg':'良辰_穿越动线.jpg',root/'check'/'animatic.mp4':'良辰_婚礼穿越_1080p.mp4'}
        for p,v in paths.items():
            dst=folder/v
            if not dst.exists():shutil.copy(p,dst)
        for f,name in choices.items():
            # Dry run uses six-frame route previews. Production requires all ten stills at native size.
            key=round((f-1)/6)*6+1
            a=shade(read(root/'tests'/'route'/f'{key:04d}.jpg'),key,3)
            cv2.imwrite(str(stills/(name+'.jpg')),a,[cv2.IMWRITE_JPEG_QUALITY,94])
    else:
        folder=root/'output';stills=folder/'4K布景'
        assert (folder/'良辰_穿越动线.jpg').is_file() and (folder/'良辰_婚礼穿越_1080p.mp4').is_file()
    order=sorted(choices,key=choices.get)
    assert all(choices[f].startswith(f'{i:02d}_') for i,f in enumerate(order,1))
    photos=[]
    for f in order:
        path=stills/(choices[f]+'.jpg')
        if not draft:
            assert read(path).shape[:2]==(2160,3840)
        photos.append(dict(file=str(path.relative_to(folder)),label=choices[f][3:],time=(f-1)/24,frame=f,src=thumb(path,760 if len(photos)<4 else 640)))
    cam=json.loads((root/'atelier'/'proof'/'camera.json').read_text())
    path=[]
    for record in cam[360:864:2]:
        x,y,z=record[2]
        path.append([round(300+33*x,2),round(188-33*y,2)])
    indic=[]
    for f,name in zip((361,457,601,697,805),('迎宾','入厅','过花门','循花径','近舞台')):
        indic.append([*path[(f-361)//2],name,(f-1)/24])
    file=(root/'code'/'screening.html').read_text()
    for k,v in {'@PAIRS@':json.dumps(studies(cam,draft),ensure_ascii=False),'@POSTER@':thumb(stills/(choices[1309]+'.jpg'),1600),'@PHOTOS@':json.dumps(photos,ensure_ascii=False),'@SPOTS@':json.dumps(indic,ensure_ascii=False),'@TRACE@':json.dumps(path)}.items():
        assert k in file
        file=file.replace(k,v)
    if not draft and (folder/'良辰_布光对照.html').is_file():
        for picture in ('良辰_三处布景.jpg','良辰_主舞台三种布光.jpg'):
            assert (folder/picture).is_file()
        file=file.replace('<p>10 张独立渲染的 4K 布景图</p>',
            '<p class="extras">10 张 4K 原图<a download href="良辰_三处布景.jpg">保存三处布景长图 ↓</a></p>')
        file=file.replace('<p>左右拖动分界线，比较两次布景的材质与光影。</p>',
            '<p class="extras">拖动分界线对照细节<a href="良辰_布光对照.html" target="_blank" rel="noopener">比较三种布光 ↗</a></p>')
        file=file.replace('</style>', '.extras{display:flex;flex-wrap:wrap;align-items:baseline;gap:3px 18px}.extras a{color:var(--copper);padding-bottom:2px;border-bottom:1px solid #be9b7e88}.extras a:hover{border-color:currentColor}</style>')
        file=file.replace('<a href="#top">回到片头 ↑</a>', '<a href="良辰_主舞台三种布光.jpg" download>保存舞台布光长图 ↓</a>\n<a href="#top">回到片头 ↑</a>')
    from camera_view import render_page
    file=render_page(file,cam)
    (folder/'良辰_观影与布景.html').write_text(file)
    print(folder/'良辰_观影与布景.html',len(file))
if __name__=='__main__':build('--draft' in sys.argv)
