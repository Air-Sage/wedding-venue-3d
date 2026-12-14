"""Sample the look controller directly from the packed artist file for the light comparison."""
from pathlib import Path
exec(compile(Path(__file__).with_name('studio.py').read_text(),'studio.py','exec'),globals())
profile=json.loads((LAB/'code'/'atmospheres.json').read_text())
key=profile['key']
panel=bpy.data.objects['00 | 分区调光 · EV']
looks=profile['scenes']
cams=[int(c) for c in opt.get('ids','1309,1001,217,373').split(',')]
assert scene.render.use_sequencer==False and key in panel
scene.cycles.denoising_prefilter='ACCURATE'
scene.render.threads_mode='FIXED';scene.render.threads=int(opt.get('threads',2))
opt.update(mb='0',quality='98',skip='skip')
w=int(opt['w']);spp=int(opt['samples'])
dest=f'atelier/test/light_{w}_{spp}'
camsok=[d['frame'] for d in profile['views']]
assert set(cams)<=set(camsok)
done=0
for f in cams:
    for i in [int(i) for i in opt.get('order','1,2,0').split(',')]:
        lk=looks[i]
        folder=FILM/dest/lk['id']
        fp=folder/f'{f:04d}.jpg'
        if fp.is_file():
            assert fp.stat().st_size>4096
            continue
        if done>=int(opt.get('portion',12)) or (FILM/dest/'STOP').is_file() or time.time()>float(opt.get('until',3e10)):break
        if shutil.disk_usage(FILM).free<int(opt.get('floor',1500))*1048576:print('DISK_PAUSE',flush=True);break
        panel[key]=float(lk['value']);panel.update_tag()
        scene.frame_set(f);bpy.context.view_layer.update()
        counters=collections.Counter()
        for light in bpy.data.lights:
            d=light.animation_data.drivers[0].driver
            assert d.is_simple_expression and d.is_valid
            target=d.variables[0].targets[0].data_path[2:-2]
            zone=int(target[:2])-1
            assert abs(light.exposure-lk['gain'][zone])<.001,(light.name,target,light.exposure)
            counters[zone]+=1
        assert sum(counters.values())==374
        opt.update(frames=str(f),dest=str(folder.relative_to(FILM)))
        print('LOOK',f,lk['id'],lk['gain'],time.time(),flush=True)
        render_frames()
        if fp.is_file():done+=1
print('COMPLETED',done,'images from the 374-light preset',flush=True)
