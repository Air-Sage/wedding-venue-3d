"""Native full-frame Cycles exposure in smaller, overlapping render borders.
No camera crop, rescaling, interpolation or sample reduction: same film coordinates and shutter.
"""
def shutter_strip(s,fp,parts,guard):
    import numpy as np
    from pathlib import Path
    import os,sys
    if str(FILM/'deps') not in sys.path:sys.path.append(str(FILM/'deps'))
    from PIL import Image
    from subframe import select
    r=s.render
    w=r.resolution_x; h=r.resolution_y
    assert parts in (2,4,6) and fp.suffix=='.jpg' and (w,h)==(1920,1080)
    assert not r.use_border and not s.cycles.use_auto_tile
    fmt=r.image_settings.file_format
    qos=r.image_settings.quality
    r.image_settings.file_format='PNG'
    r.image_settings.color_depth='8'
    r.image_settings.compression=8
    rgb=np.zeros((h,w,3),np.float32)
    blend=np.zeros((h,w),np.float32)
    def rim(a,b,t):
        u=np.arange(a,b,dtype='f')+.5
        m=np.ones_like(u)
        rad=.59*guard
        if a>0:m*=np.clip((u-a-guard+rad)/(2*rad),0.,1.)
        if b<t:m*=np.clip((b-guard+rad-u)/(2*rad),0.,1.)
        return m*m*(3.-2.*m)
    target=fp.parent/'subgate.png'
    cols=2 if parts<6 else 3
    rows=parts//cols
    try:
        for q in range(parts):
            i=q%cols;j=q//cols
            bounds=[max(0,i*w//cols-guard),max(0,j*h//rows-guard),min(w,(i+1)*w//cols+guard),min(h,(j+1)*h//rows+guard)]
            x,y,u,v=bounds
            select(s,bounds)
            r.filepath=str(target)
            bpy.ops.render.render(write_still=True)
            with Image.open(target) as im:
                assert im.mode=='RGB' and im.size==(u-x,v-y),(im.mode,im.size)
                pixels=np.array(im,dtype=np.float32)
            target.unlink()
            mask=rim(x,u,w)[None,:]*rim(y,v,h)[:,None]
            rgb[y:v,x:u]+=pixels*mask[:,:,None]
            blend[y:v,x:u]+=mask
            del pixels,mask
        assert np.abs(1.-blend).max()<.0001
        rgb+=.5
        np.clip(rgb,0.,255.,out=rgb)
        Image.fromarray(rgb.astype('uint8')).save(fp,quality=qos,subsampling=2)
    finally:
        r.image_settings.file_format=fmt
        r.image_settings.quality=qos
        r.use_border=False;r.use_crop_to_border=False
        target.unlink(missing_ok=True)
