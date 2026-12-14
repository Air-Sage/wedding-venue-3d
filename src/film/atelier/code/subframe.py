"""Exact integer pixel borders with guard bands. Blender normalised origin is lower left."""
def cuts_for(w,h,n,b):
    def floorcut(size,i):return round(size*i/n)
    for j in range(n):
      for i in range(n):
        core=(floorcut(w,i),floorcut(h,j),floorcut(w,i+1),floorcut(h,j+1))
        a,c,d,e=core
        extent=(max(0,a-b),max(0,c-b),min(w,d+b),min(h,e+b))
        yield f'{j*n+i+1:02d}',core,extent
def polar(px,total):
    # Blender's conversion to integer borders uses the floor of full resolution × coordinate.
    if px<=0:return 0.
    if px>=total:return 1.
    return (px+.105)/total
def select(s,extent):
    r=s.render;w=r.resolution_x;h=r.resolution_y
    a,b,c,d=extent
    r.use_border=True;r.use_crop_to_border=True
    r.border_min_x=0.;r.border_min_y=0.
    r.border_max_x=polar(c,w);r.border_max_y=polar(h-b,h)
    r.border_min_x=polar(a,w);r.border_min_y=polar(h-d,h)
def sizepng(f):
    import struct
    if not f.is_file() or f.stat().st_size<512:return None
    with open(f,'rb') as fi:
        b=fi.read(24)
        if b[:8]!=b'\x89PNG\r\n\x1a\n':return None
        fi.seek(-8,2)
        if fi.read(4)!=b'IEND':return None
        return struct.unpack('>II',b[16:24])
def expose(s,f,folder,n,b,floor):
    import time,shutil
    r=s.render;r.image_settings.color_depth='16';r.image_settings.compression=33
    w=r.resolution_x;h=r.resolution_y
    s.cycles.adaptive_min_samples=16
    s.cycles.denoising_prefilter='ACCURATE'
    s.cycles.samples=max(16,s.cycles.samples)
    exposed=0
    for q,core,extent in cuts_for(w,h,n,b):
        if 'tile' in opt and q not in opt['tile'].split(','):continue
        if exposed>=int(opt.get('portion',n*n)):break
        if time.time()>=float(opt.get('until',3e10)):
            print('END_OF_WINDOW',q,flush=True)
            break
        name=f'{f:04d}_{q}.png'
        dest=folder/name;tmp=folder/('prep_'+name)
        x1,y1,x2,y2=extent
        if sizepng(dest)==(x2-x1,y2-y1):continue
        if (folder/'STOP').exists() or (folder.parent/'STOP').exists():return
        if shutil.disk_usage(folder).free<floor*1048576:print('PLATE_PAUSE',q,flush=True);return
        select(s,extent)
        r.filepath=str(tmp)
        start=time.monotonic()
        bpy.ops.render.render(write_still=True)
        size=sizepng(tmp)
        if size!=(x2-x1,y2-y1):raise ValueError((dest,size,extent))
        tmp.replace(dest)
        exposed+=1
        print('SUBFRAME',name,extent,size,round(time.monotonic()-start,2),'s',flush=True)
