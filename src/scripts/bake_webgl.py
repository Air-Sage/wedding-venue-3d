# WebGL version: bake the scene's lighting with Cycles and write everything the page needs to webgl/site/model/.
# exec'd by build_venue.py when --webgl is given (after the venue and the wedding set-up are built and lit). Typical run:
#   Blender -b --factory-startup -P scripts/build_venue.py -- --wedding --layout=airy --palette=elegant --light=elegant --webgl
# What it writes:
#   venue.wasm   the GLB (Draco). Large surfaces carry a second UV map 'LM' (TEXCOORD_1) and extras {lm: atlas, zone};
#                small dense parts (chairs, place settings, pipes) carry the baked light per face corner as float
#                attributes _LMR / _LMD (three.js: _lmr / _lmd) and extras {vb: 1, zone}
#   webgl/bake/png/<atlas>_<group>.png   sRGB-encoded irradiance x scale (tools/encode_webgl.cjs makes the WebP in lm/)
#   env/hall.hdr, env/foyer.hdr   equirectangular panoramas for reflections
#   scene.json   sizes, table list, atlases + scales, panoramas, flower instances with the baked light at each head
# Light groups (light adds up, so the page can re-weight them):
#   room  = the hotel's lights: chandelier / foyer area lights, wall wash, glowing fixtures, coves, downlights, windows, exit signs
#   decor = the decorator's: every other spot and glow, the fairy-light stand-in, candles, petal lamps, crystals, LED wall, gold letters
# Facts this relies on (tested 2026-12-11, Blender 5.3 / three r180):
#   - a DIFFUSE bake without the colour pass gives irradiance / pi; three.js shows a lightmap texel L as albedo * L / pi,
#     so the page multiplies baked values by pi (bake.toThree) to match the Cycles renders
#   - bake writes into the image node that is active AND selected in each material; uv_layer='LM' picks the map
#   - smart_project (AXIS_ALIGNED) packs denser and more evenly than lightmap_pack; check the UV bounds afterwards
#   - bake has no denoiser; OIDN runs through the compositor of a helper scene
#   - collections excluded from the view layer cost nothing per bake call (hide_render still does)
import numpy as np, struct, base64, time, mathutils, bmesh
from mathutils.bvhtree import BVHTree

T0 = time.time()
def log(*a): print('[webgl %5.0fs]' % (time.time() - T0), *a, flush=True)
OUT = os.path.join(ROOT, 'webgl', 'site', 'model'); WORK = os.path.join(ROOT, 'webgl', 'bake')
for d in (OUT, os.path.join(OUT, 'env'), os.path.join(WORK, 'png'), os.path.join(WORK, 'exr')): os.makedirs(d, exist_ok=True)
BAKE_SAMPLES = int(arg('bake-samples', '384'))
ATLAS = int(arg('atlas', '2048'))
DENSITY = float(arg('lm-density', '1.0'))            # scales the texel densities below (0.5 for a quick test)
F_BAKE = math.pi                                     # baked value x pi = irradiance as three.js reads a lightmap
GROUPS = ('room', 'decor')

# ----------------------------------------------------------------------------- what gets baked, and how
GLOW_MATS = {'吊灯_灯体', '吊灯_水晶', '吊灯_琥珀灯芯', '灯槽_暖光', '筒灯', '出口指示', '窗外日光', 'LED画面', '烛火', '蜡烛', '花瓣灯', '星光灯串', '水晶吊坠', '留影区_金字'}
SKIP_MATS = {'玻璃', '比例人', '婚礼布置_占位'}
ROOM_MATS = [M_LAMP, M_CRYSTAL, M_AMBER, M_COVE, M_SPOT, M_SIGN, M_GLASS]
DECOR_MATS = [M_FLAME, M_WAX, M_PETALLAMP, M_FAIRY, M_DROP, M_MONO, M_LEDIMG]
TABLE_PARTS = ('婚礼_桌布',)
# small, dense parts: their light goes into face-corner attributes instead of a lightmap (thousands of tiny faces would get a few
# texels each); matched by name, plus anything whose average face is under ~6 x 6 cm
VERTEX_PARTS = ('婚礼_竹节椅', '婚礼_金边垫盘', '婚礼_餐盘', '婚礼_口布', '婚礼_喜糖盒', '婚礼_转盘', '婚礼_花枝', '婚礼_金线',
                '婚礼_金色弧管', '婚礼_吊花环', '婚礼_水晶壁灯', '婚礼_金色架子', '吊灯_金色边框', '舞台侧百叶', '音箱')

def find_layer_collection(lc, name):
    if lc.collection.name == name: return lc
    for c in lc.children:
        r = find_layer_collection(c, name)
        if r: return r
def exclude(coll, on):
    lc = find_layer_collection(bpy.context.view_layer.layer_collection, coll.name)
    if lc: lc.exclude = on
def render_visible(ob):
    if ob.hide_render or not ob.visible_get(): return False
    return any(not c.hide_render for c in ob.users_collection)

# heads, pearls, crystals and bulbs are left out of the bake: the flower bodies stand in for them (same outline), so
# the bodies receive the light that reaches the flowers, and the floor still gets their shadows
for c in (C_FLW, C_PROTO, C_HAZE, C_SUN, C_REF): exclude(c, True)
for c in CEILING_COLLS + [C_WED, C_SKY, C_WLIT]: c.hide_render = False
bpy.context.view_layer.update()

def area(ob):
    s = ob.matrix_world.to_scale(); k = abs(s.x * s.y * s.z) ** (2 / 3)
    return sum(p.area for p in ob.data.polygons) * k
def split_by_zone():
    # a decor part that spans the hall and the foyer (the T-stage merged with the foyer platforms) is cut in two, so each half
    # reflects its own room's panorama
    n = 0
    for ob in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('婚礼_') and render_visible(o) and o.data.polygons]:
        mw = ob.matrix_world; side = [(mw @ p.center).x > HW + 0.15 for p in ob.data.polygons]
        if all(side) or not any(side): continue
        twin = ob.copy(); twin.data = ob.data.copy(); twin.name = ob.name + '_前厅'
        for c in ob.users_collection: c.objects.link(twin)
        for o2, foyer in ((ob, False), (twin, True)):
            bm = bmesh.new(); bm.from_mesh(o2.data); bm.faces.ensure_lookup_table()
            kill = [f for f in bm.faces if ((mw @ f.calc_center_median()).x > HW + 0.15) != foyer]
            bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o2.data); bm.free()
        n += 1; log('  split at the partition:', ob.name)
    return n
def zone(ob):
    c = sum((ob.matrix_world @ Vector(b) for b in ob.bound_box), Vector()) / 8
    return 'foyer' if c.x > HW + 0.15 else 'hall'

split_by_zone(); bpy.context.view_layer.update()
lm_objs, vb_objs = [], []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or not render_visible(ob) or not ob.data.polygons: continue
    names = {m.name for m in ob.data.materials if m}
    if not names or names & GLOW_MATS or names & SKIP_MATS: continue
    small = area(ob) / len(ob.data.polygons) < 0.0036
    (vb_objs if ob.name.startswith(VERTEX_PARTS) or small else lm_objs).append(ob)
log('lightmapped', len(lm_objs), 'vertex-baked', len(vb_objs), ':', ', '.join(sorted(o.name for o in vb_objs)))

# One-sided cloth and shells (drapes, table skirts, flower bodies) were built with their faces pointing at the wall or inwards:
# Cycles renders both sides, but a bake records only the side the normal points to. Turn every open part to face the room:
#   - a part that wraps round a centre (skirt, flower body): normals outwards from its own centre
#   - a flat-ish sheet (curtain): away from whatever is close behind it (rays along +n and -n, 0.7 m)
def orient_open_surfaces(objs):
    dg = bpy.context.evaluated_depsgraph_get(); flipped = 0; rr = random.Random(5)
    for o in objs:
        me = o.data; bm = bmesh.new(); bm.from_mesh(me)
        if not any(e.is_boundary for e in bm.edges): bm.free(); continue
        bm.faces.ensure_lookup_table(); seen = set(); comps = []
        for f in bm.faces:
            if f.index in seen: continue
            stack, comp = [f], []; seen.add(f.index)
            while stack:
                g = stack.pop(); comp.append(g)
                for e in g.edges:
                    for h in e.link_faces:
                        if h.index not in seen: seen.add(h.index); stack.append(h)
            comps.append(comp)
        mw = o.matrix_world; nm = mw.to_3x3().inverted().transposed(); to_flip = []
        for comp in comps:
            if not any(e.is_boundary for f in comp for e in f.edges): continue
            ar = [f.calc_area() for f in comp]; A = sum(ar) or 1e-9
            cs = [f.calc_center_median() for f in comp]
            C = sum((c * a for c, a in zip(cs, ar)), Vector()) / A
            R = max((c - C).length for c in cs) or 1e-6
            sdot = sum(f.normal.dot(c - C) * a for f, c, a in zip(comp, cs, ar)) / (A * R)
            if sdot < -0.12: to_flip.extend(comp); continue
            if sdot > 0.12: continue
            front = back = 0
            for f in rr.sample(comp, min(24, len(comp))):
                P = mw @ f.calc_center_median(); n = (nm @ f.normal).normalized()
                front += scene.ray_cast(dg, P + n * 0.06, n, distance=0.7)[0]
                back += scene.ray_cast(dg, P - n * 0.06, -n, distance=0.7)[0]
            if front > back: to_flip.extend(comp)
        if to_flip:
            bmesh.ops.reverse_faces(bm, faces=to_flip); bm.to_mesh(me); me.update(); flipped += len(to_flip)
            log('  turned', o.name, len(to_flip), 'of', len(bm.faces), 'faces')
        bm.free()
    return flipped
log('faces turned to the room:', orient_open_surfaces([o for o in lm_objs + vb_objs if not o.name.startswith(('签到牌_', '留影区_字母'))]))

# atlases: architecture of the hall and of the foyer, the decor, the tables; each split again if it would not fit
groups = {}
for ob in lm_objs:
    wed = any(c in (C_WED, C_SKY) for c in ob.users_collection)
    key = ('tables' if ob.name.startswith(TABLE_PARTS) else 'decor') if wed else ('arch_' + zone(ob))
    groups.setdefault(key, []).append(ob)
DENS = {'arch_hall': 34, 'arch_foyer': 30, 'decor': 58, 'tables': 50}         # texels per metre
CAP = ATLAS * ATLAS * 0.50
atlases = {}
for key, obs in groups.items():
    d = DENS[key] * DENSITY
    cost = lambda o: area(o) * d * d + len(o.data.polygons) * 24
    obs.sort(key=cost, reverse=True)
    bins = []
    for o in obs:
        c = cost(o)
        for b in bins:
            if b[0] + c <= CAP: b[0] += c; b[1].append(o); break
        else: bins.append([c, [o]])
    for i, b in enumerate(bins):
        aid = key if len(bins) == 1 else '%s%d' % (key, i + 1); atlases[aid] = b[1]
        log('atlas', aid, len(b[1]), 'objects, fill %.0f%%,' % (100 * b[0] / CAP), sum(len(o.data.polygons) for o in b[1]), 'faces')

def select_only(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]

# ----------------------------------------------------------------------------- lightmap UVs ('LM', the second UV map), one shared layout per atlas
for aid, obs in atlases.items():
    for o in obs:
        if o.data.users > 1: o.data = o.data.copy()
        me = o.data
        if 'LM' in me.uv_layers: me.uv_layers.remove(me.uv_layers['LM'])
        me.uv_layers.new(name='LM'); me.uv_layers.active = me.uv_layers['LM']
    select_only(obs)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    margin = 1.5 / ATLAS
    for attempt in range(4):
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), margin_method='FRACTION', island_margin=margin, rotate_method='AXIS_ALIGNED', scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        lo, hi = 1.0, 0.0
        for o in obs:
            uv = o.data.uv_layers['LM']; a = np.empty(len(o.data.loops) * 2, np.float32); uv.data.foreach_get('uv', a)
            lo, hi = min(lo, float(a.min())), max(hi, float(a.max()))
        if lo >= 0 and hi <= 1: break
        log('uv', aid, 'overflow (%.3f..%.3f), smaller margin' % (lo, hi)); margin *= 0.5
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    for o in obs:
        me = o.data; me.uv_layers.active = me.uv_layers['UVMap'] if 'UVMap' in me.uv_layers else me.uv_layers[0]
        if 'UVMap' in me.uv_layers: me.uv_layers['UVMap'].active_render = True
    log('uv', aid, 'ok, range %.3f..%.3f, margin %.1f px' % (lo, hi, margin * ATLAS))

# face-corner float attributes for the vertex-baked parts
for o in vb_objs:
    if o.data.users > 1: o.data = o.data.copy()
    for nm in ('_LMR', '_LMD'):
        if nm not in o.data.color_attributes: o.data.color_attributes.new(nm, 'FLOAT_COLOR', 'CORNER')

# ----------------------------------------------------------------------------- light groups
EMIT_SAVED = {}
def set_emission(mats, on):
    for m in mats:
        if not m or not m.node_tree: continue
        for n in m.node_tree.nodes:
            sock = n.inputs.get('Emission Strength') if n.type == 'BSDF_PRINCIPLED' else (n.inputs.get('Strength') if n.type == 'EMISSION' else None)
            if sock is None: continue
            k = (m.name, n.name)
            if k not in EMIT_SAVED: EMIT_SAVED[k] = sock.default_value
            sock.default_value = EMIT_SAVED[k] if on else 0.0
def room_light(ob): return ob.name.startswith(('宴会厅_吊灯光', '前厅_吊灯光', '电梯厅', '洗墙灯'))
WORLD_BG = scene.world.node_tree.nodes.get('Background') if scene.world and scene.world.node_tree else None
WORLD_STRENGTH = WORLD_BG.inputs['Strength'].default_value if WORLD_BG else 0.0
WORLD_COLOR = tuple(WORLD_BG.inputs['Color'].default_value) if WORLD_BG else None
WORLD_BAKE = (0.62, 0.50, 0.38, 1.0)     # baked sky on the outside of the shell: warm taupe at about a third, so the cut walls
                                          # seen from above read mid-tone champagne, not a white frame
def set_group(g):
    # the sky (set up for the roofless bird's-eye renders) lights only the outside of walls and roof: give it to one group only
    if WORLD_BG:
        WORLD_BG.inputs['Strength'].default_value = WORLD_STRENGTH * 0.55 if g == 'room' else 0.0; WORLD_BG.inputs['Color'].default_value = WORLD_BAKE
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT' and ob.name != '日光': ob.hide_render = (room_light(ob) != (g == 'room'))
    set_emission(ROOM_MATS, g == 'room'); set_emission(DECOR_MATS, g == 'decor')
def all_lights_on():
    if WORLD_BG: WORLD_BG.inputs['Strength'].default_value = WORLD_STRENGTH; WORLD_BG.inputs['Color'].default_value = WORLD_COLOR
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT' and ob.name != '日光': ob.hide_render = False
    set_emission(ROOM_MATS, True); set_emission(DECOR_MATS, True)
# metals have no diffuse closure and would bake black: bake everything as matte (the page uses their light to dim reflections)
METAL_SAVED = {}
def matte_for_bake(on):
    for ob in lm_objs + vb_objs:
        for m in ob.data.materials:
            b = m and m.node_tree and m.node_tree.nodes.get('Principled BSDF')
            if not b: continue
            s = b.inputs['Metallic']
            if m.name not in METAL_SAVED: METAL_SAVED[m.name] = s.default_value
            s.default_value = 0.0 if on else METAL_SAVED[m.name]

# ----------------------------------------------------------------------------- bake
scene.render.engine = 'CYCLES'; scene.cycles.samples = BAKE_SAMPLES; scene.cycles.use_denoising = False
scene.render.bake.margin_type = 'EXTEND'; scene.render.bake.use_selected_to_active = False
def bake_node(m, img):
    nt = m.node_tree; n = nt.nodes.get('LM_BAKE')
    if n is None: n = nt.nodes.new('ShaderNodeTexImage'); n.name = 'LM_BAKE'
    n.image = img; n.select = True; nt.nodes.active = n
RAW = {}                                             # (atlas, group) -> float32 H x W x 3, NaN where nothing was baked
matte_for_bake(True)
for g in GROUPS:
    set_group(g)
    for aid, obs in atlases.items():
        img = bpy.data.images.new('LM_%s_%s' % (aid, g), ATLAS, ATLAS, alpha=True, float_buffer=True)
        init = np.zeros((ATLAS, ATLAS, 4), np.float32); init[..., :3] = -1.0; img.pixels.foreach_set(init.ravel())
        for o in obs:
            for m in o.data.materials: bake_node(m, img)
        select_only(obs); t = time.time()
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, use_clear=False, margin=6, margin_type='EXTEND', uv_layer='LM', target='IMAGE_TEXTURES')
        a = np.empty(ATLAS * ATLAS * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(ATLAS, ATLAS, 4)[..., :3].copy()
        a[a[..., 0] < 0] = np.nan; RAW[(aid, g)] = a
        log('baked', aid, g, '%.0fs' % (time.time() - t), 'covered %.0f%%' % (100 * np.isfinite(a[..., 0]).mean()))
        bpy.data.images.remove(img)
    if vb_objs:
        for o in vb_objs: o.data.color_attributes.active_color = o.data.color_attributes['_LMR' if g == 'room' else '_LMD']
        select_only(vb_objs); t = time.time()
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target='VERTEX_COLORS')
        log('baked vertex parts', g, '%.0fs' % (time.time() - t))
matte_for_bake(False)
all_lights_on()

# ----------------------------------------------------------------------------- denoise (OIDN through the compositor of a helper scene)
def oidn(rgb):
    h, w = rgb.shape[:2]
    src = bpy.data.images.new('dn_src', w, h, alpha=True, float_buffer=True)
    px = np.ones((h, w, 4), np.float32); px[..., :3] = np.nan_to_num(rgb); src.pixels.foreach_set(px.ravel())
    sc = bpy.data.scenes.get('Denoise') or bpy.data.scenes.new('Denoise')
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.use_compositing = True
    ims = sc.render.image_settings; ims.file_format = 'OPEN_EXR'; ims.color_depth = '32'; ims.color_mode = 'RGBA'
    ng = bpy.data.node_groups.get('DenoiseComp')
    if ng is None:
        ng = bpy.data.node_groups.new('DenoiseComp', 'CompositorNodeTree')
        ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        ni = ng.nodes.new('CompositorNodeImage'); ni.name = 'IN'
        dn = ng.nodes.new('CompositorNodeDenoise'); dn.inputs['HDR'].default_value = True
        try: dn.inputs['Prefilter'].default_value = 'Accurate'
        except Exception as e: print('prefilter:', e)
        go = ng.nodes.new('NodeGroupOutput')
        ng.links.new(ni.outputs['Image'], dn.inputs['Image']); ng.links.new(dn.outputs['Image'], go.inputs[0])
        try: eff = sc.compositor_effects.new(name='Denoise'); eff.node_group = ng
        except Exception: sc.compositing_node_group = ng
    ng.nodes['IN'].image = src
    path = os.path.join(WORK, 'exr', '_denoise.exr'); sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)
    res = bpy.data.images.load(path, check_existing=False); res.reload()
    a = np.empty(w * h * 4, np.float32); res.pixels.foreach_get(a)
    bpy.data.images.remove(res); bpy.data.images.remove(src)
    return a.reshape(h, w, 4)[..., :3]
def masked_blur(a, mask, r=2):
    """(blur of value x mask) / (blur of mask), box (2r+1)^2: smooths without bleeding light across island borders."""
    m = mask.astype(np.float32); v = np.nan_to_num(a) * m[..., None]
    for ax in (0, 1):
        v = sum(np.roll(v, k, ax) for k in range(-r, r + 1)); m = sum(np.roll(m, k, ax) for k in range(-r, r + 1))
    return v / np.maximum(m, 1e-6)[..., None]
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)
def srgb(x): return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.maximum(x, 0), 1 / 2.4) - 0.055)
PIX, SCALES = {}, {}
for (aid, g), a in RAW.items():
    t = time.time(); mask = np.isfinite(a[..., 0])
    # OIDN for the brightness only (on flat colour it shifted blue by ~10 %); the colour comes from a light blur of the bake
    dn = np.maximum(oidn(a), 0); bl = masked_blur(a, mask)
    d = bl / np.maximum(bl @ LUM, 1e-6)[..., None] * (dn @ LUM)[..., None]; d[~mask] = 0
    PIX[(aid, g)] = d
    mx = d[mask].max(axis=1) if mask.any() else np.ones(1, np.float32)
    peak = np.percentile(mx, 99.0)                   # the hottest 1 % (next to lamps) may clip
    log('  levels', aid, g, 'p50 %.3g p90 %.3g p99 %.3g max %.3g' % tuple(np.percentile(mx, (50, 90, 99, 100))))
    s = 0.95 / max(float(peak), 1e-6); SCALES[(aid, g)] = s
    enc = np.clip(srgb(np.clip(d * s, 0, 1)), 0, 1)
    out = np.concatenate([enc, np.ones_like(enc[..., :1])], axis=2).astype(np.float32)
    img = bpy.data.images.new('ENC_%s_%s' % (aid, g), ATLAS, ATLAS, alpha=False)
    img.colorspace_settings.name = 'Non-Color'; img.pixels.foreach_set(out.ravel())
    img.filepath_raw = os.path.join(WORK, 'png', '%s_%s.png' % (aid, g)); img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)
    log('denoised + encoded', aid, g, '%.1fs' % (time.time() - t), 'scale %.4g' % s)

# ----------------------------------------------------------------------------- light at every flower head (from the nearest baked surface)
# only lightmapped surfaces are searched: thin pipes (stems) bake badly per corner and would pass that on
tri_v, src_info, polys = [], [], []                  # src_info per triangle: ('lm', atlas, uv(3x2))
for aid, obs in atlases.items():
    for o in obs:
        me = o.data; me.calc_loop_triangles(); mw = o.matrix_world; uvl = me.uv_layers['LM'].data
        for t in me.loop_triangles:
            base = len(tri_v); tri_v.extend(tuple(mw @ me.vertices[v].co) for v in t.vertices); polys.append((base, base + 1, base + 2))
            src_info.append(('lm', aid, [tuple(uvl[l].uv) for l in t.loops]))
bvh = BVHTree.FromPolygons(tri_v, polys, all_triangles=True)
def sample(a, u, v):
    if not (math.isfinite(u) and math.isfinite(v)): return np.zeros(3, np.float32)
    x = min(max(u * ATLAS - 0.5, 0), ATLAS - 1.001); y = min(max(v * ATLAS - 0.5, 0), ATLAS - 1.001)
    x0, y0 = int(x), int(y); fx, fy = x - x0, y - y0; p = a[y0:y0 + 2, x0:x0 + 2]
    return (p[0, 0] * (1 - fx) + p[0, 1] * fx) * (1 - fy) + (p[1, 0] * (1 - fx) + p[1, 1] * fx) * fy
E3 = (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
def light_at(pos):
    loc, nrm, i, dist = bvh.find_nearest(pos, 0.9)
    if loc is None: loc, nrm, i, dist = bvh.find_nearest(pos, 4.0)
    if loc is None: return None
    A, Bv, C = (Vector(tri_v[polys[i][k]]) for k in range(3))
    w = mathutils.geometry.barycentric_transform(loc, A, Bv, C, *E3)
    if not all(math.isfinite(x) for x in w): w = Vector((1, 0, 0))        # degenerate (zero-area) triangle
    info = src_info[i]
    if info[0] == 'lm':
        uv = [sum(info[2][k][j] * w[k] for k in range(3)) for j in range(2)]
        return [sample(PIX[(info[1], g)], uv[0], uv[1]) for g in GROUPS]
    return [np.array([sum(info[1 + gi][k][j] * w[k] for k in range(3)) for j in range(3)], np.float32) for gi in range(2)]
# thin pipes (flower stems, gold tubes): their corner bake is unreliable at 3 mm radius; take the light of the nearest big surface
THIN = ('婚礼_花枝', '婚礼_金色弧管', '婚礼_吊花环金架', '婚礼_吊花环吊杆')
for o in vb_objs:
    if not o.name.startswith(THIN): continue
    me = o.data; mw = o.matrix_world; cr, cd = me.color_attributes['_LMR'].data, me.color_attributes['_LMD'].data; cache = {}
    for li, lp in enumerate(me.loops):
        v = lp.vertex_index
        if v not in cache: cache[v] = light_at(mw @ me.vertices[v].co) or [np.zeros(3), np.zeros(3)]
        r, dd = cache[v]; cr[li].color = (float(r[0]), float(r[1]), float(r[2]), 1.0); cd[li].color = (float(dd[0]), float(dd[1]), float(dd[2]), 1.0)
    log('  relit from surroundings', o.name, len(cache), 'vertices')
WEB_KEEP = 0.62
inst, vals = {}, []; rng_t = random.Random(11)
for key, pos, nrm, size, spin, grp in INST:
    thin = key not in ('pearl', 'organza', 'lamp', 'pampas', 'bulb', 'crystal')
    if thin and rng_t.random() > WEB_KEEP: continue
    q = Vector((0, 0, 1)).rotation_difference(nrm) @ Quaternion((0, 0, 1), spin)
    L = None if key == 'bulb' else light_at(pos + nrm * 0.02)
    if L is None: L = [np.zeros(3, np.float32), np.zeros(3, np.float32)]
    if key != 'bulb': vals.append(np.concatenate(L))
    d = inst.setdefault(key + '|' + grp, {'m': [], 'L': [], 'P': []})
    d['m'].extend([pos.x, pos.z, -pos.y, q.x, q.z, -q.y, q.w, size * (1.22 if thin else 1.0)]); d['L'].append(L); d['P'].append(tuple(pos))
# a head whose nearest surface was a hidden face (inside a body, under a cloth) gets almost no light and shows as a black hole:
# give it the light of its nearest well-lit neighbours of the same kind
fixed = 0
for k, d in inst.items():
    if k.startswith('bulb'): continue
    Ls = np.array([np.concatenate(L) for L in d['L']], np.float32); P = np.array(d['P'], np.float32)
    lum = Ls.reshape(-1, 2, 3).sum(axis=1) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    good = lum > 0
    if good.sum() < 3: continue
    med = float(np.median(lum[good])); low = np.where(lum < 0.12 * med)[0]; ok = np.where(lum >= 0.12 * med)[0]
    for i in low:
        nn = ok[np.argsort(((P[ok] - P[i]) ** 2).sum(axis=1))[:6]]; m6 = Ls[nn].mean(axis=0)
        d['L'][i] = [m6[:3], m6[3:]]; fixed += 1
log('dark heads relit from neighbours:', fixed)
allv = np.array(vals) if vals else np.ones((1, 6), np.float32)
isc = {g: 0.95 / max(float(np.percentile(allv[:, k * 3:k * 3 + 3].max(axis=1), 99.5)), 1e-6) for k, g in enumerate(GROUPS)}
INST_OUT = {}
for k, d in inst.items():
    Lb = bytearray()
    for r, dd in d['L']:
        for v, g in ((r, 'room'), (dd, 'decor')):
            e = np.clip(np.power(np.clip(np.asarray(v) * isc[g], 0, 1), 1 / 2.2), 0, 1); Lb.extend(int(round(float(c) * 255)) for c in e)
    INST_OUT[k] = {'m': base64.b64encode(struct.pack('<%df' % len(d['m']), *d['m'])).decode(), 'l': base64.b64encode(bytes(Lb)).decode()}
log('instances', sum(len(v['L']) for v in inst.values()), 'scales', {g: round(v, 3) for g, v in isc.items()})

# reference light for the specular dimming in the page: median irradiance of the hall architecture with both groups at 1
ha = [k for k in atlases if k.startswith('arch_hall')]
if ha:
    a = PIX[(ha[0], 'room')] + PIX[(ha[0], 'decor')]; m = np.isfinite(RAW[(ha[0], 'room')][..., 0])
    ENV_REF = float(np.median(a[m] @ np.array([0.2126, 0.7152, 0.0722], np.float32))) * F_BAKE
else: ENV_REF = 1.0
log('envRef %.4g' % ENV_REF)

# ----------------------------------------------------------------------------- reflection panoramas (everything visible, both groups on)
exclude(C_FLW, False); exclude(C_REF, True)
for c in list(C_GROUPS.values()): c.hide_render = False
bpy.context.view_layer.update()
pano = bpy.data.cameras.new('pano'); pano.type = 'PANO'; pano.panorama_type = 'EQUIRECTANGULAR'
pob = bpy.data.objects.new('pano', pano); scene.collection.objects.link(pob)
pob.rotation_euler = (math.pi / 2, 0, -math.pi / 2)             # image centre = Blender +X = the three.js convention
scene.camera = pob; P = int(arg('pano', '1024'))
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = P, P // 2, 100
scene.cycles.samples = int(arg('pano-samples', '256')); scene.cycles.use_denoising = True
scene.render.image_settings.file_format = 'HDR'; scene.view_settings.exposure = 0.0
ENV = {}
for z, loc in (('hall', (0.0, -12.5, 1.7)), ('foyer', ((CX0 + CX1) / 2, -14.0, 1.6))):
    pob.location = loc; scene.render.filepath = os.path.join(OUT, 'env', z)
    t = time.time(); bpy.ops.render.render(write_still=True, scene=scene.name); ENV[z] = 'model/env/%s.hdr' % z
    log('panorama', z, '%.0fs' % (time.time() - t))
bpy.data.objects.remove(pob)

# ----------------------------------------------------------------------------- export
for aid, obs in atlases.items():
    for o in obs: o['lm'] = aid; o['zone'] = zone(o)
for o in vb_objs: o['vb'] = 1; o['zone'] = zone(o)
for m in bpy.data.materials:
    if m.node_tree and m.node_tree.nodes.get('LM_BAKE'): m.node_tree.nodes.remove(m.node_tree.nodes['LM_BAKE'])
for c in [C_HAZE, C_WLIT, C_FLW]:
    try: scene.collection.children.unlink(c)
    except Exception as e: print('unlink:', e)
exclude(C_PROTO, False); C_PROTO.hide_render = False
for m in bpy.data.materials:
    if m.get('relink_for_export') and m.node_tree:
        nt = m.node_tree; nt.links.new(nt.nodes['Principled BSDF'].outputs['BSDF'], nt.nodes['Material Output'].inputs['Surface'])
    if m.get('procedural') and m.node_tree:
        for l in list(m.node_tree.links):
            if l.to_socket.name in ('Base Color', 'Emission Color') and l.from_node.type != 'TEX_IMAGE': m.node_tree.links.remove(l)
# the window glass loses its gradient in glTF and keeps only its plain emission colour: make that the dusk blue it shows here
if LT.get('windows', 'dusk') == 'dusk':
    b = M_GLASS.node_tree.nodes.get('Principled BSDF')
    if b: b.inputs['Emission Color'].default_value = (0.035, 0.05, 0.12, 1.0); b.inputs['Emission Strength'].default_value = 1.0
glb = os.path.join(OUT, 'venue.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', export_cameras=False, export_lights=False, export_extras=True,
                          export_image_format='JPEG', export_image_quality=85, export_texcoords=True,
                          export_vertex_color='NAME', export_vertex_color_name='Col', export_all_vertex_colors=False,
                          export_active_vertex_color_when_no_material=False, export_attributes=True,
                          export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
                          export_draco_position_quantization=14, export_draco_normal_quantization=8, export_draco_texcoord_quantization=14)
os.replace(glb, os.path.join(OUT, 'venue.wasm'))
summary['wedding'].pop('instances', None)
data = {'version': 1, 'summary': summary,
        'bake': {'toThree': F_BAKE, 'groups': list(GROUPS), 'samples': BAKE_SAMPLES, 'size': ATLAS,
                 'kelvin': {'room': lv('house_kelvin', 3700), 'decor': lv('spot_kelvin', 4100)},
                 'atlases': {aid: {'room': 'model/lm/%s_room.webp' % aid, 'decor': 'model/lm/%s_decor.webp' % aid,
                                   'scale': {g: SCALES[(aid, g)] for g in GROUPS}} for aid in atlases},
                 'inst': {'scale': {g: float(v) for g, v in isc.items()}}, 'envRef': ENV_REF, 'env': ENV},
        'instances': INST_OUT}
with open(os.path.join(OUT, 'scene.json'), 'w') as f: json.dump(data, f, ensure_ascii=False)
log('wrote', OUT)
