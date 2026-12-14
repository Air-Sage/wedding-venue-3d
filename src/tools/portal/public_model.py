"""Remove custom inscriptions from flat Blender GLBs, including their binary geometry.

The GLB here has no hierarchy, animations, external buffers, morphs or skins. Rebuild
all indexes and the binary chunk for both Draco and the uncompressed GLBs. Fail
closed if a future export changes the assumptions.
"""
import json, struct, base64, gzip, re
from pathlib import Path
tag=re.compile(r'^留影区_字母|^签到牌_(?:姓名|日期|寄语|欢迎)')
def unpack(b):
    magic,version,n,nj,k=struct.unpack_from('<4sIII4s',b)
    assert (magic,version,n,k)==(b'glTF',2,len(b),b'JSON')
    d=json.loads(b[20:20+nj])
    nb,t=struct.unpack_from('<I4s',b,20+nj)
    assert t==b'BIN\x00' and len(b)==28+nj+nb
    return d,b[28+nj:]
def pack(d,data):
    j=json.dumps(d,ensure_ascii=False,separators=(',',':')).encode()
    j+=b' '*(-len(j)%4)
    bin_=data+b'\0'*(-len(data)%4)
    return struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(bin_),len(j),b'JSON')+j+struct.pack('<I4s',len(bin_),b'BIN\0')+bin_
def filter_glb(b):
    d,raw=unpack(b)
    assert not any(key in d for key in ('skins','animations','cameras'))
    assert len(d['buffers'])==1 and all('children' not in n for n in d['nodes'])
    keep=[i for i,n in enumerate(d['nodes']) if not tag.search(n['name'])]
    removed=len(d['nodes'])-len(keep)
    assert removed in (0,1,2,4,6),removed
    def remap(key,ids):
        original=d[key]
        d[key]=[original[i] for i in ids]
        return {old:new for new,old in enumerate(ids)}
    ids=remap('nodes',keep)
    for scene in d['scenes']:
        if 'nodes' in scene:scene['nodes']=[ids[n] for n in scene['nodes'] if n in ids]
    ids=remap('meshes',sorted({n['mesh'] for n in d['nodes']}))
    for n in d['nodes']:n['mesh']=ids[n['mesh']]
    prim=[p for m in d['meshes'] for p in m['primitives']]
    assert all('targets' not in p for p in prim)
    a={i for p in prim for i in p['attributes'].values()}|{p['indices'] for p in prim if 'indices' in p}
    ids=remap('accessors',sorted(a))
    for p in prim:
        p['attributes']={k:ids[v] for k,v in p['attributes'].items()}
        if 'indices' in p:p['indices']=ids[p['indices']]
    assert all('sparse' not in ac for ac in d['accessors'])
    refs=d['accessors']+d['images']+[p.get('extensions',{}).get('KHR_draco_mesh_compression',{}) for p in prim]
    ids=remap('bufferViews',sorted({v['bufferView'] for v in refs if 'bufferView' in v}))
    for ref in refs:
        if 'bufferView' in ref:ref['bufferView']=ids[ref['bufferView']]
    new=bytearray()
    for v in d['bufferViews']:
        assert v['buffer']==0
        offset,n=v.get('byteOffset',0),v['byteLength']
        new.extend(b'\0'*(-len(new)%4))
        v['byteOffset']=len(new)
        new.extend(raw[offset:offset+n])
    d['buffers'][0]['byteLength']=len(new)
    out=pack(d,new)
    checked,buf=unpack(out)
    assert all(not tag.search(n['name']) for n in checked['nodes']+checked['meshes'])
    assert all(v['byteOffset']+v['byteLength']<=len(buf) for v in checked['bufferViews'])
    assert not removed or len(out)<len(b)
    print('GLB',len(keep),'nodes,',removed,'engraved meshes removed,',len(b)-len(out),'bytes removed')
    return out
def clean(src,target):
    is_json=src.suffix=='.json'
    src_data=src.read_bytes()
    if is_json:src_data=gzip.decompress(base64.b64decode(json.loads(src_data)['gz']))
    buf=filter_glb(src_data)
    if is_json:
        payload=base64.b64encode(gzip.compress(buf,compresslevel=9,mtime=0)).decode('ascii')
        buf=json.dumps({'gz':payload},separators=(',',':')).encode('ascii')
    target.parent.mkdir(exist_ok=True,parents=True)
    target.write_bytes(buf)
