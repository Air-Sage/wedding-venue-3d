"""Package an artist-friendly copy. No render or enabled Python snippets. All drivers are native sums."""
import bpy,sys,os,json,math,time,collections
from pathlib import Path
lab=Path(__file__).resolve().parents[1]
base=lab.parent
exec(compile((lab/'code'/'bookify.py').read_text(),'bookify.py','exec'),globals())
out=base/'output'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
opt={a.split('=',1)[0]:a.split('=',1)[-1] for a in args}
work=lab/'source'/'光影母版.blend'
published=out/'良辰_摄影版_可调光.blend'
copy=lab/'proof'/'整装_摄影版.blend'
ctrl='00 | 分区调光 · EV'
groups=['01 舞台','02 花径与 T 台','03 宴席与桌花','04 花门与迎宾','05 留影区','06 签到与戒指','07 顶光与墙面','08 窗光与天色','09 星幕与吊晶','10 烛光与焰芯']
def sector(name):
    if name.startswith(('窗光 · ','庭院 · ')):return 7
    if name.startswith(('星光','吊花光','花环 · ','绸光 · ')):return 8
    if name.startswith(('烛杯 ·','签到台 · 蜜色','烛光 · ')):return 9
    if name.startswith(('舞台','后缘光','花门 · 舞台')):return 0
    if name.startswith(('T台','花径','通道','花瓣灯','花球','星河','烛光','烛路')):return 1
    if name.startswith(('席间','餐桌','烛杯','桌花','特写')):return 2
    if name.startswith(('门侧','迎宾','入口','回望','花门','前厅 · 迎宾')):return 3
    if name.startswith(('留影','前厅 · 轮廓光')):return 4
    if name.startswith(('定情','签到','前厅 · 签到')):return 5
    return 6
frames=[1,64,108,109,211,252,253,360,361,486,601,701,864,865,972,973,1080,1081,1224,1225,1251,1278,1306,1353,1387,1440]
def shot(s,f):
    return max((m for m in s.timeline_markers if m.frame<=f),key=lambda m:m.frame).camera
def snapshot(s):
    records=[]
    for f in frames:
        s.frame_set(f)
        assert s.camera==shot(s,f)
        records.append([f,s.camera.name,list(s.camera.matrix_world.translation),tuple(s.camera.rotation_quaternion),s.camera.data.lens,s.camera.data.dof.focus_distance,[[l.name,l.energy,l.exposure] for l in sorted(bpy.data.lights,key=lambda l:l.name)]])
    return records
def openfile(path):
    print('OPEN',path,flush=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=True,use_scripts=False)
    return bpy.context.scene
def setup():
    s=openfile(work)
    assert ctrl not in bpy.data.objects
    sequence=s.sequence_editor_create()
    assert not sequence.strips
    print('READING FRAMES',flush=True)
    initial=snapshot(s)
    (lab/'proof'/'native_ref.json').write_text(json.dumps(initial,ensure_ascii=False))
    s.frame_set(1)
    # Native gains in stops. The original 46 intensity envelopes stay on the energy channels.
    panel=bpy.data.objects.new(ctrl,None)
    panel.empty_display_type='PLAIN_AXES';panel.empty_display_size=.24;panel.location=(0,0,-.25)
    s.collection.objects.link(panel)
    count=collections.Counter()
    for name in groups:
        panel[name]=0.0
        panel.id_properties_ui(name).update(default=0.,min=-4.,max=3.,soft_min=-1.5,soft_max=1.5,precision=2,description=name[3:]+'光照补偿。0 为成片设置，+1 为两倍，-1 为一半。')
    for l in bpy.data.objects:
        if l.type!='LIGHT':continue
        d=l.data
        assert d.exposure==0
        k=sector(l.name)
        f=d.driver_add('exposure')
        dr=f.driver;dr.type='SUM'
        v=dr.variables.new();v.name='ev';v.type='SINGLE_PROP'
        t=v.targets[0];t.id_type='OBJECT';t.id=panel;t.data_path='["'+groups[k]+'"]'
        count[groups[k]]+=1
    print('ZONES',dict(count),flush=True)
    assert len(count)==len(groups),(count,groups)
    emitter_tree(s,panel,groups)
    view(s)
    s.cycles.samples=96;s.cycles.adaptive_threshold=.032
    s.render.filepath='//渲染/良辰_'
    s.world.cycles.sampling_method='NONE'
    sound=sequence.strips.new_sound('良辰 · 钢琴与弦乐',str(out/'良辰_原创配乐.wav'),1,1)
    print('SOUND',sound.frame_final_start,sound.frame_final_end,flush=True)
    assert sound.frame_final_start==1 and sound.frame_final_end==1441
    sound.show_waveform=True
    s.sync_mode='AUDIO_SYNC'
    s.render.use_sequencer=False
    for o in list(bpy.context.selected_objects):o.select_set(False)
    panel.select_set(True);bpy.context.view_layer.objects.active=panel
    for a in bpy.context.screen.areas:
        if a.type=='PROPERTIES':
            try:a.spaces.active.context='OBJECT'
            except:pass
    desc=bpy.data.texts['00_影片说明']
    desc.clear();desc.use_fake_user=True
    desc.write("""良辰    /    THE WEDDING      摄影版

60 秒，24 fps，1920 × 1080。按空格播放，8 台摄影机自动切换。
时间轴标记对应剪辑点。完整穿越镜头在 361 至 864 帧。
第 485 帧经过厅门，第 601 帧经过花门，第 755 帧掠上 T 台。
第 217 帧看留影区，第 373 帧看签到区，第 1309 帧看舞台全景。

场景以酒店照片为依据，入口和桌位为设计推定。T 台 2 × 10 米，留影区 5 × 3 米。
花材按区域和品种分组，可编辑点的位置、diameter 和 inclination 属性。
布景使用双环、囍字与 Forever。签到牌未填写新人姓名和日期。
窗外为合成的蓝调庭院。樟树、灯柱和近处的纱帘均为立体模型，远景使用环境贴图。
扫描材料和环境光源采用 Poly Haven CC0 素材。详细资产链接见交付说明。
默认先显示实体预览。按 F12 可查看当前机位原始 Cycles 画面。

调光
选中“00 | 分区调光 · EV”，打开物体属性下的自定义属性。
十个分区的默认值均为 0。加 1 档让这组灯的光强翻倍，减 1 档让光强减半。
46 盏灯保留片尾渐亮的动画，分区调光仍可叠加。窗外天光、烛焰、主屏和灯串等发光材质也绑定了分区。

放映与输出
贴图和配乐已打包，所有文字已转换为网格。音乐位于视频序列编辑器，播放时按音轨同步，较慢的设备可能跳过预览帧。
相机走位与灯光在场景时间轴上。动画按帧输出原始 Cycles 画面，不会把音轨当成黑色视频层。
交付 MP4 还进行了相邻帧降闪、调色、柔光、片头片尾淡化与音乐混合。
""")
    bpy.ops.file.pack_all()
    assert sound.sound.packed_file
    sound.sound.filepath='//良辰_原创配乐.wav'
    s.frame_set(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(copy),compress=True,relative_remap=False)
    print('SAVED',copy,flush=True)
def verify(path):
    s=openfile(path)
    assert s.frame_start==1 and s.frame_end==1440 and s.render.fps==24 and s.frame_current==1
    assert s.render.use_sequencer==False
    assert s.render.resolution_x==1920 and s.render.resolution_y==1080
    assert len(s.timeline_markers)==8
    imgs=[i.name for i in bpy.data.images if i.source=='FILE']
    for i in imgs:assert bpy.data.images[i].packed_file,i
    assert len(imgs)>=7 and bpy.data.objects['签到牌_题词'].type=='MESH'
    assert not any(o.type=='FONT' for o in bpy.data.objects)
    fonts=[x for x in bpy.data.fonts if x.filepath!='<builtin>' and not x.name.startswith('Bfont')]
    for font in fonts:assert font.packed_file
    snd=s.sequence_editor.strips[0]
    assert snd.sound.packed_file and snd.sound.packed_file.size>16000000
    assert snd.frame_final_end==1441
    print('PACKED',len(imgs),'images',len(fonts),'fonts',snd.sound.packed_file.size,'bytes music',flush=True)
    count=sum(len(o.data.vertices) for o in bpy.data.objects if o.type=='MESH' and o.data.attributes.get('diameter') is not None and len(o.modifiers))
    print('NATIVE',len(bpy.data.objects),'objects',count,'instances',len(bpy.data.lights),'lights',flush=True)
    original=json.loads((lab/'proof'/'native_ref.json').read_text())
    seq=json.loads(json.dumps(snapshot(s)))
    for a,b in zip(original,seq):
        assert a==b,(a[:6],b[:6],[(x,y) for x,y in zip(a[6],b[6]) if x!=y][:4])
    print('MATCH',len(seq),'checkpoints all camera/light values',flush=True)
    panel=bpy.data.objects[ctrl]
    s.frame_set(1387)
    for k,key in enumerate(groups):panel[key]=.125*(k+1)
    panel.update_tag()
    s.frame_set(1388)
    bpy.context.view_layer.update()
    checked=0
    for o in bpy.data.objects:
        if o.type!='LIGHT':continue
        v=panel[groups[sector(o.name)]]
        assert abs(o.data.exposure-v)<.0001,(o.name,o.data.exposure,v)
        assert o.data.animation_data.drivers[0].driver.is_valid
        checked+=1
    audit_emitter_tree(s,panel,groups)
    assert checked>=350
    print('DIMMERS',checked,'working without Python auto-execution',flush=True)
    print('VERIFIED',flush=True)
if 'make' in opt:setup()
if 'check' in opt:verify(published if 'published' in opt else copy)
