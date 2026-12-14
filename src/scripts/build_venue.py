# Model of the wedding venue: banquet hall + foyer corridor. Two versions from the same geometry:
#   white-box (default)  -> venue_whitebox.blend / .glb, renders/
#   --textured           -> venue_textured.blend / .glb, renders_textured/   (materials, textures, more detail)
# Run:  Blender -b --factory-startup -P scripts/build_venue.py -- [--textured] [--render] [--only=<camera>,<camera>] [--samples=N] [--pct=N]
#        WebGL version: --wedding --layout=airy --palette=elegant --light=elegant --webgl   (scripts/bake_webgl.py; then tools/encode_webgl.cjs, tools/build_webgl.mjs)
#        wedding version: --wedding [--light=<preset in lighting.json>] [--lights=key=value,...] [--accent=red] [--notext] [--web]
#
# Axes: X = east, Y = north, Z = up, metres. The stage wall of the hall is the NORTH wall, its inner
# face is Y = 0; the hall runs south to Y = -HALL_L. The window wall is WEST (X = -HW), the wall with
# the doors and mirrors is EAST (X = +HW); the foyer corridor lies east of that wall.
#
# All sizes are estimates read off the site photos (see README.md); change them here and re-run.
import bpy, math, os, sys, json
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DO_RENDER = '--render' in argv
WED = '--wedding' in argv                    # textured venue dressed for the wedding (T-stage, flowers, tables, photo area)
TEX = '--textured' in argv or WED
ONLY = [n for a in argv if a.startswith('--only=') for n in a.split('=', 1)[1].split(',')]
SAMPLES = int(([a.split('=', 1)[1] for a in argv if a.startswith('--samples=')] or ['96'])[0])
PCT = int(([a.split('=', 1)[1] for a in argv if a.startswith('--pct=')] or ['100'])[0])     # render size in percent, for quick previews
NAME = 'venue_wedding' if WED else ('venue_textured' if TEX else 'venue_whitebox')
RDIR = os.path.join(ROOT, 'renders_wedding' if WED else ('renders_textured' if TEX else 'renders'))
TDIR = os.path.join(ROOT, 'textures')
# wedding version: the lighting comes from lighting.json (presets; --light=<preset> picks one, --bright = --light=bright,
# --lights=key=value,... changes single numbers). Variants (another lighting, an accent colour, lettering left out)
# only add renders next to the main set, with the variant in the file name.
def arg(name, default=None):
    return ([a.split('=', 1)[1] for a in argv if a.startswith('--' + name + '=')] or [default])[0]
LIGHT_CFG, LIGHT_NAME, LIGHT, LIGHT_EDIT = None, '', {}, False
if WED:
    with open(os.path.join(ROOT, 'lighting.json'), encoding='utf-8') as f: LIGHT_CFG = json.load(f)
    LIGHT_NAME = arg('light', 'bright' if '--bright' in argv else LIGHT_CFG['default'])
    if LIGHT_NAME not in LIGHT_CFG['presets']: raise SystemExit('no lighting preset %r in lighting.json (have: %s)' % (LIGHT_NAME, ', '.join(LIGHT_CFG['presets'])))
    LIGHT = json.loads(json.dumps(LIGHT_CFG['presets'][LIGHT_NAME]))
    for kv in (arg('lights') or '').split(','):
        if '=' not in kv: continue
        k, v = kv.split('=', 1); LIGHT_EDIT = True
        if k.startswith('groups.'): LIGHT.setdefault('groups', {})[k[7:]] = float(v)
        else: LIGHT[k] = v if k in ('windows', 'label', 'note') else float(v)
ACCENT = arg('accent', '')                     # '' = champagne only; 'red' = a few wine-red roses and red favour boxes among the champagne
SUFFIX = ('' if not WED or LIGHT_NAME == LIGHT_CFG['default'] else '_' + LIGHT_NAME) + ('_custom' if LIGHT_EDIT else '') \
    + ('_' + ACCENT if ACCENT else '') + ('_airy' if arg('layout', 'grid') == 'airy' else '') + ('_notext' if '--notext' in argv else '')
import random
rng = random.Random(7)

# ----------------------------------------------------------------------------- sizes (metres)
HW = 7.0                      # half width of the hall  -> hall is 14.0 m wide
BAY = 6.5                     # spacing of the column lines along the hall
N_BAYS = 4                    # four bays -> 26 m long (the photographers stood 18-20 m from the stage wall)
GRID = [-BAY * i for i in range(N_BAYS + 1)]     # column lines north -> south; the last one is the rear wall
HALL_L = -GRID[-1]
T = 0.3                       # wall thickness
H_OPEN = 3.05                 # top of window / mirror bays
H_CORN = 3.45                 # bottom of the stepped cornice
H_SOF = 3.90                  # flat ceiling (underside of the beams)
H_COF = 4.40                  # ceiling inside the coffers
H_WALL = 4.70                 # top of the walls
STAGE_W, STAGE_D, STAGE_H = 8.6, 2.0, 0.35
LED_W, LED_H, LED_Z0 = 8.0, 2.9, 0.55
DOOR_W, DOOR_H = 1.8, 2.3
HALL_DOORS = [(GRID[i] + GRID[i + 1]) / 2 for i in range(N_BAYS)]   # one double door per bay, east wall
COF_X = (0.9, 5.2)            # coffers: from 0.9 m to 5.2 m either side of the centre line
BEAM = 1.5                    # width of the cross beams that sit on the column lines
COF_Y = [(GRID[1] + BEAM / 2, -3.10)]                              # short coffer in front of the stage
COF_Y += [(GRID[i + 1] + BEAM / 2, GRID[i] - BEAM / 2) for i in range(1, N_BAYS - 1)]
COF_Y += [(GRID[-1] + 1.5, GRID[-2] - BEAM / 2)]

# foyer corridor (east of the hall)
CX0, CX1 = HW + T, HW + T + 8.0      # 8.0 m wide
CYN = 3.0                            # north end wall (lift lobby beyond)
AYN = -HALL_L - 5.0                  # the foyer widens into a lobby from here southwards
CYS = AYN - 9.0                      # south end
AX1 = CX1 + 4.0                      # lobby is 4 m wider to the east
FH_SOF, FH_COF = 3.80, 4.15
F_FRAME_H = 3.4                      # tall door frames on the corridor side (door + fixed panel)
F_COF_X = (9.2, 13.4)
F_BEAMS = [2.5 - 6.5 * i for i in range(6)]                 # cross beams of the corridor ceiling
F_COF_Y = [(F_BEAMS[i + 1] + 0.3, F_BEAMS[i] - 0.3) for i in range(5)]
F_LOBBY_COF = (9.5, CYS + 1.5, 17.5, AYN - 0.8)
BACK_DOOR_Y = 1.6                    # door to the room behind the stage wall
SOUTH_DOOR_Y = -HALL_L - 7.0         # door of the next room south of the hall (inferred)
EAST_DOORS = [-6.5, -19.5]           # doors of the rooms across the corridor (inferred positions)

# wedding set-up sizes from the planner's note: T-stage 2 x 10 m, photo area 3 x 5 m
TSTAGE_W, TSTAGE_L = 2.0, 10.0
PHOTO_D, PHOTO_W, PHOTO_H = 3.0, 5.0, 3.0
PHOTO_Y = -13.0
# banquet tables for the wedding version: round, 1.8 m, ten seats; two columns either side of the aisle
TABLE_X = (2.95, 5.6)                # column centres, mirrored left and right (room for the flower borders of the T-stage)
TABLE_Y = [-4.6 - 3.3 * i for i in range(6)]
# --layout=airy (the WebGL version, 2026-12-11, "桌子可以少一点，不用太密"): 16 tables instead of 24, staggered: an inner
# column of 4 either side of the runway and an outer column of 4 set half a step further back, 5.2 m apart in each column,
# so there is a clear walk round every table. The default grid of 24 stays for the earlier renders.
LAYOUT = arg('layout', 'grid')
if LAYOUT == 'airy':
    # 14 tables: inner columns of 4, outer columns of 3. The outer pair nearest the arch is left out, so hall door 4 (y -22.75,
    # beside the sign-in desk and the arch) stays free as the entrance; x 5.25 keeps the chair backs 0.5 m off the walls and pilasters.
    TABLES = [(s * 3.3, -4.8 - 5.2 * i) for s in (-1, 1) for i in range(4)] + [(s * 5.25, -7.4 - 5.2 * i) for s in (-1, 1) for i in range(3)]
else:
    TABLES = [(x, y) for x in (-TABLE_X[1], -TABLE_X[0], TABLE_X[0], TABLE_X[1]) for y in TABLE_Y]
AISLE_END = -23.0                    # flower arch where the aisle starts, at the rear of the hall

# ----------------------------------------------------------------------------- geometry helpers
def box(x0, y0, z0, x1, y1, z1):
    return ('box', min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1))

def cyl(cx, cy, z0, z1, r, n=40):
    return ('cyl', cx, cy, z0, z1, r, n)

def plate(x0, y0, x1, y1, z0, z1, holes=()):
    """Flat slab with rectangular holes (x0, y0, x1, y1), as a few boxes."""
    xs = sorted(set([x0, x1] + [h[0] for h in holes] + [h[2] for h in holes]))
    ys = sorted(set([y0, y1] + [h[1] for h in holes] + [h[3] for h in holes]))
    xs = [x for x in xs if x0 <= x <= x1]; ys = [y for y in ys if y0 <= y <= y1]
    out = []
    for j in range(len(ys) - 1):
        run = None
        for i in range(len(xs) - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if any(h[0] < cx < h[2] and h[1] < cy < h[3] for h in holes):
                if run: out.append(box(run[0], ys[j], z0, run[1], ys[j + 1], z1)); run = None
            elif run is None: run = [xs[i], xs[i + 1]]
            else: run[1] = xs[i + 1]
        if run: out.append(box(run[0], ys[j], z0, run[1], ys[j + 1], z1))
    return out

def ring(x0, y0, x1, y1, t, z0, z1):
    """Four thin walls standing just outside a rectangle."""
    return [box(x0 - t, y0 - t, z0, x1 + t, y0, z1), box(x0 - t, y1, z0, x1 + t, y1 + t, z1),
            box(x0 - t, y0, z0, x0, y1, z1), box(x1, y0, z0, x1 + t, y1, z1)]

def wall_y(xa, xb, y0, y1, h, openings=()):
    """Wall running along Y with openings (ya, yb, za, zb)."""
    out, cur = [], y0
    for (a, b, za, zb) in sorted(openings):
        if a > cur: out.append(box(xa, cur, 0, xb, a, h))
        if za > 0: out.append(box(xa, a, 0, xb, b, za))
        if zb < h: out.append(box(xa, a, zb, xb, b, h))
        cur = b
    if cur < y1: out.append(box(xa, cur, 0, xb, y1, h))
    return out

def wall_x(ya, yb, x0, x1, h, openings=()):
    out, cur = [], x0
    for (a, b, za, zb) in sorted(openings):
        if a > cur: out.append(box(cur, ya, 0, a, yb, h))
        if za > 0: out.append(box(a, ya, 0, b, yb, za))
        if zb < h: out.append(box(a, ya, zb, b, yb, h))
        cur = b
    if cur < x1: out.append(box(cur, ya, 0, x1, yb, h))
    return out

def curtain(xc, y0, y1, z0, z1, amp=0.04, pitch=0.11):
    """Hanging fabric as a folded sheet along Y."""
    n = max(8, int(abs(y1 - y0) / 0.018)); waves = abs(y1 - y0) / pitch
    vs, fs = [], []
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n; x = xc + amp * math.sin(2 * math.pi * waves * i / n)
        vs += [(x, y, z0), (x, y, z1)]
    for i in range(n): fs.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    return ('mesh', vs, fs)

def rbox(cx, cy, z0, z1, sx, sy, ang):
    """Box turned about the vertical axis: sx across, sy along the direction it faces."""
    c, s = math.cos(ang), math.sin(ang)
    pts = [(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)]
    vs = [(cx + x * c - y * s, cy + x * s + y * c, z) for z in (z0, z1) for (x, y) in pts]
    return ('mesh', vs, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

def sph(cx, cy, cz, r, seg=6, rings=4):
    """Small faceted ball (one flower head or a tuft of leaves)."""
    vs, fs = [(cx, cy, cz + r)], []
    for j in range(1, rings):
        ph = math.pi * j / rings
        vs += [(cx + r * math.sin(ph) * math.cos(2 * math.pi * k / seg), cy + r * math.sin(ph) * math.sin(2 * math.pi * k / seg), cz + r * math.cos(ph)) for k in range(seg)]
    vs.append((cx, cy, cz - r)); last = len(vs) - 1
    for k in range(seg):
        fs.append((0, 1 + k, 1 + (k + 1) % seg))
        fs.append((last, 1 + (rings - 2) * seg + (k + 1) % seg, 1 + (rings - 2) * seg + k))
    for j in range(rings - 2):
        a, b = 1 + j * seg, 1 + (j + 1) * seg
        fs += [(a + k, b + k, b + (k + 1) % seg, a + (k + 1) % seg) for k in range(seg)]
    return ('mesh', vs, fs)

FLOWERS = {'main': [], 'alt': [], 'leaf': []}
def blob(cx, cy, cz, r, n, squash=1.0):
    """A mass of flowers: many small heads packed towards the surface of a ball of radius r, mixed flower / second
    colour / greenery. n sets how full it is (about 3 heads per unit); big balls read as balloons, so heads stay small."""
    for _ in range(int(n * 3.2)):
        while True:
            x, y, z = rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)
            d = math.sqrt(x * x + y * y + z * z)
            if 0.05 < d <= 1: break
        k = (0.55 + 0.45 * rng.random() ** 0.5) / d            # push the heads out towards the surface
        t = rng.random(); kind = 'leaf' if t < 0.36 else ('alt' if t < 0.56 else 'main')
        head = min(0.075, r * 0.2) * rng.uniform(0.7, 1.25) * (0.75 if kind == 'leaf' else 1.0)
        FLOWERS[kind].append(sph(cx + x * k * r, cy + y * k * r, cz + z * k * r * squash, head))

def frame_xz(xc, y, w, h, z0, t=0.05):
    """Thin rectangular frame standing across the hall (in the X-Z plane): two posts and a beam."""
    return [box(xc - w / 2, y - t / 2, z0, xc - w / 2 + t, y + t / 2, z0 + h), box(xc + w / 2 - t, y - t / 2, z0, xc + w / 2, y + t / 2, z0 + h),
            box(xc - w / 2, y - t / 2, z0 + h - t, xc + w / 2, y + t / 2, z0 + h)]

def frame_yz(x, yc, w, h, z0, t=0.05):
    """Same, standing along the corridor wall (in the Y-Z plane)."""
    return [box(x - t / 2, yc - w / 2, z0, x + t / 2, yc - w / 2 + t, z0 + h), box(x - t / 2, yc + w / 2 - t, z0, x + t / 2, yc + w / 2, z0 + h),
            box(x - t / 2, yc - w / 2, z0 + h - t, x + t / 2, yc + w / 2, z0 + h)]

def rods_rect(cx, cy, hx, hy, z0, z1, step=0.07, t=0.011):
    """Row of thin hanging rods round a rectangle (crystal strands of a chandelier)."""
    out = []
    nx, ny = max(2, int(2 * hx / step)), max(2, int(2 * hy / step))
    for i in range(nx + 1):
        x = cx - hx + 2 * hx * i / nx
        out += [box(x - t, cy - hy - t, z0, x + t, cy - hy + t, z1), box(x - t, cy + hy - t, z0, x + t, cy + hy + t, z1)]
    for j in range(1, ny):
        y = cy - hy + 2 * hy * j / ny
        out += [box(cx - hx - t, y - t, z0, cx - hx + t, y + t, z1), box(cx + hx - t, y - t, z0, cx + hx + t, y + t, z1)]
    return out

def rods_circle(cx, cy, r, z0, z1, step=0.07, t=0.011):
    n = max(8, int(2 * math.pi * r / step))
    return [box(cx + r * math.cos(2 * math.pi * k / n) - t, cy + r * math.sin(2 * math.pi * k / n) - t, z0,
                cx + r * math.cos(2 * math.pi * k / n) + t, cy + r * math.sin(2 * math.pi * k / n) + t, z1) for k in range(n)]

def build(name, prims, coll, mat, smooth=False):
    verts, faces = [], []
    for p in prims:
        i = len(verts)
        if p[0] == 'box':
            _, x0, y0, z0, x1, y1, z1 = p
            if x1 - x0 < 1e-6 or y1 - y0 < 1e-6 or z1 - z0 < 1e-6: continue
            verts += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
            faces += [(i, i + 3, i + 2, i + 1), (i + 4, i + 5, i + 6, i + 7), (i, i + 1, i + 5, i + 4),
                      (i + 1, i + 2, i + 6, i + 5), (i + 2, i + 3, i + 7, i + 6), (i + 3, i, i + 4, i + 7)]
        elif p[0] == 'cyl':
            _, cx, cy, z0, z1, r, n = p
            for z in (z0, z1):
                verts += [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n), z) for k in range(n)]
            faces.append(tuple(i + k for k in reversed(range(n))))
            faces.append(tuple(i + n + k for k in range(n)))
            faces += [(i + k, i + (k + 1) % n, i + n + (k + 1) % n, i + n + k) for k in range(n)]
        else:
            _, vs, fs = p
            verts += vs; faces += [tuple(i + k for k in f) for f in fs]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    # UVs = world position in metres, projected along the face's main axis; materials scale them to the tile size
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        nrm = poly.normal; ax = max(range(3), key=lambda k: abs(nrm[k]))
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.x, co.y) if ax == 2 else ((co.x, co.z) if ax == 1 else (co.y, co.z))
        if smooth: poly.use_smooth = True
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); me.materials.append(mat)
    ob['layer'] = coll.name                                   # goes into the glTF as extras: the web page switches layers by it
    return ob

def collection(name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c

# ----------------------------------------------------------------------------- material helpers
def material(name, rgb, emit=0.0, emit_rgb=None, rough=0.85, metallic=0.0):
    m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, 1.0)
    try:
        m.use_nodes = True
    except Exception:
        pass
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
        bsdf.inputs['Roughness'].default_value = rough
        bsdf.inputs['Metallic'].default_value = metallic
        if emit > 0:
            bsdf.inputs['Emission Color'].default_value = (*(emit_rgb or rgb), 1.0)
            bsdf.inputs['Emission Strength'].default_value = emit
    return m

def marker_material(name, rgb):
    """Coloured to the eye, but bounces light like a grey surface, so it does not tint the room around it."""
    m = material(name, rgb)
    nt = m.node_tree
    bsdf, out = nt.nodes.get('Principled BSDF'), nt.nodes.get('Material Output')
    if not (bsdf and out): return m
    grey = nt.nodes.new('ShaderNodeBsdfDiffuse'); grey.inputs['Color'].default_value = (0.7, 0.7, 0.7, 1.0)
    path = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(path.outputs['Is Camera Ray'], mix.inputs['Fac'])
    nt.links.new(grey.outputs['BSDF'], mix.inputs[1]); nt.links.new(bsdf.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    m['relink_for_export'] = True
    return m

def neutral_bounce(m, grey):
    """Let the camera see the material as it is, but make it bounce light like a plain grey surface,
    so a strongly coloured floor does not tint the ceiling. Undone for the glTF export."""
    nt = m.node_tree; bsdf, out = nt.nodes.get('Principled BSDF'), nt.nodes.get('Material Output')
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse'); dif.inputs['Color'].default_value = (grey, grey, grey, 1.0)
    path = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(path.outputs['Is Camera Ray'], mix.inputs['Fac'])
    nt.links.new(dif.outputs['BSDF'], mix.inputs[1]); nt.links.new(bsdf.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    m['relink_for_export'] = True

def image_material(name, file, tile, rgb, rough, bump=0.0, tiled=True, mirror=True):
    """Image texture on the mesh UVs. tile = metres covered by one image. Tiles are mirrored so borders never show;
    mirror=False repeats the image as it is, for a texture that was made seamless (tools/prep_tex.cjs)."""
    m = material(name, rgb, rough=rough)
    path = os.path.join(TDIR, file)
    if not os.path.exists(path):
        print('texture missing, using flat colour:', file); return m
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); img = nt.nodes.new('ShaderNodeTexImage')
    img.image = bpy.data.images.load(path, check_existing=True)
    if tiled:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0 / tile, 1.0 / tile, 1.0)
        img.extension = 'MIRROR' if mirror else 'REPEAT'
        nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], img.inputs['Vector'])
    else:
        img.extension = 'EXTEND'; nt.links.new(tc.outputs['UV'], img.inputs['Vector'])
    nt.links.new(img.outputs['Color'], bsdf.inputs['Base Color'])
    if bump > 0:
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.01
        nt.links.new(img.outputs['Color'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    return m

def noise_material(name, stops, scale, rough, detail=6.0, metallic=0.0):
    """Procedural streaks or veins: noise in object space -> colour ramp. stops = [(pos, rgb), ...]; scale = (x, y, z)."""
    mid = tuple((a + b) / 2 for a, b in zip(stops[0][1], stops[-1][1]))      # plain colour used where the noise cannot go (glTF)
    m = material(name, mid, rough=rough, metallic=metallic); m['procedural'] = True
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1.0; ns.inputs['Detail'].default_value = detail
    cr = nt.nodes.new('ShaderNodeValToRGB')
    el = cr.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1.0)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1.0)
    for pos, rgb in stops[1:-1]:
        e = el.new(pos); e.color = (*rgb, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], ns.inputs['Vector'])
    nt.links.new(ns.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], bsdf.inputs['Base Color'])
    return m

def daylight_material(name):
    """Window pane that glows like a bright day outside: greenery low down, sky above."""
    m = material(name, (0.6, 0.75, 0.85)); m['procedural'] = True
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.7; mr.inputs['From Max'].default_value = H_OPEN
    cr = nt.nodes.new('ShaderNodeValToRGB'); el = cr.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.16, 0.30, 0.13, 1.0)
    el[1].position, el[1].color = 1.0, (0.70, 0.85, 1.0, 1.0)
    for pos, rgb in ((0.38, (0.42, 0.60, 0.36)), (0.52, (0.86, 0.92, 0.94))):
        e = el.new(pos); e.color = (*rgb, 1.0)
    nt.links.new(tc.outputs['Object'], sp.inputs['Vector']); nt.links.new(sp.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], cr.inputs['Fac'])
    bsdf.inputs['Emission Color'].default_value = (0.82, 0.90, 1.0, 1.0)      # plain sky colour where the gradient cannot go (glTF)
    nt.links.new(cr.outputs['Color'], bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = 2.2
    bsdf.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1.0); bsdf.inputs['Roughness'].default_value = 0.1
    return m

def crystal_material(name, rgb, strength):
    """Glittering strands: half glowing, half mirror-like."""
    m = material(name, rgb, emit=strength, rough=0.05); m['procedural'] = True; m['relink_for_export'] = True
    nt = m.node_tree; out = nt.nodes['Material Output']
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*rgb, 1.0); em.inputs['Strength'].default_value = strength
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.04
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.inputs['Fac'].default_value = 0.45
    nt.links.new(em.outputs['Emission'], mix.inputs[1]); nt.links.new(gl.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return m

def area_light(name, loc, size, power, coll, size_y=None, rgb=(1.0, 0.97, 0.93)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = power; ld.color = rgb
    if size_y is None: ld.shape = 'DISK'; ld.size = size
    else: ld.shape = 'RECTANGLE'; ld.size = size; ld.size_y = size_y
    ob = bpy.data.objects.new(name, ld); ob.location = loc; coll.objects.link(ob); ob.visible_camera = False
    return ob

def image_quad(name, bl, br, tr, tl, mat, coll):
    """One picture: a quad whose UVs run 0..1, corners given as the viewer sees them."""
    me = bpy.data.meshes.new(name); me.from_pydata([bl, br, tr, tl], [], [(0, 1, 2, 3)]); me.update()
    uv = me.uv_layers.new(name='UVMap')
    for li, c in zip(me.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[li].uv = c
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); me.materials.append(mat); ob['layer'] = coll.name
    return ob

# ----------------------------------------------------------------------------- scene
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'

if not TEX:
    M_WHITE = material('白模_墙体', (0.86, 0.86, 0.85))
    M_FLOOR = material('白模_地面', (0.70, 0.70, 0.69))
    M_CEIL = material('白模_天花', (0.90, 0.90, 0.89))
    M_DARK = material('白模_屏幕', (0.10, 0.10, 0.12))
    M_GLASS = material('白模_窗玻璃', (0.55, 0.70, 0.82), emit=0.45, emit_rgb=(0.75, 0.86, 1.0))
    M_MIRROR = material('白模_镜面', (0.58, 0.61, 0.66))
    M_DOOR = material('白模_门', (0.55, 0.50, 0.46))
    M_LAMP = material('白模_灯具', (1.0, 0.93, 0.76), emit=0.3, emit_rgb=(1.0, 0.92, 0.78))
    M_SPOT = material('白模_筒灯', (1.0, 0.96, 0.86), emit=1.6)
    M_SOFT = material('白模_窗帘', (0.56, 0.64, 0.76))
    M_BAND = material('白模_地面拼花', (0.46, 0.42, 0.39))
    M_PIC = material('白模_挂画', (0.66, 0.68, 0.66))
    M_SIGN = material('白模_出口指示', (0.35, 0.75, 0.50), emit=0.6)
    # the white model uses one material for each broad group
    M_WALL = M_FOY_WALL = M_FRAME = M_CUP = M_WHITE
    M_HALL_FLOOR = M_FOY_FLOOR = M_STAGE = M_AC = M_FLOOR
    M_DOOR_HALL = M_DOOR_FOY = M_LOUV = M_TRIM = M_DOOR
    M_HANDLE = M_PIC
    LIGHT_RGB, HALL_W, FOY_W, LOBBY_W, LIFT_W = (1.0, 0.97, 0.93), 34, 15, 34, 10
else:
    WOOD = (40.0, 40.0, 1.4)                                  # stretches the noise into vertical grain
    M_WALL = image_material('墙面_米黄大理石', 'marble_wall_soft.png', 2.6, (0.82, 0.76, 0.66), 0.22)
    M_FOY_WALL = image_material('前厅墙面_浅米石材', 'marble_floor_light.png', 2.4, (0.86, 0.82, 0.75), 0.30)
    M_HALL_FLOOR = image_material('地毯_蓝底云纹', 'carpet_seamless.png', 2.9, (0.16, 0.30, 0.38), 1.0, bump=0.25, mirror=False)
    neutral_bounce(M_HALL_FLOOR, 0.30)                        # otherwise the teal carpet turns the white ceiling green
    M_FOY_FLOOR = image_material('前厅地面_抛光大理石', 'marble_floor.png', 2.0, (0.84, 0.76, 0.64), 0.07)
    M_CEIL = material('天花_白色乳胶漆', (0.92, 0.91, 0.89), rough=0.6)
    M_DARK = material('黑色_屏幕与音箱', (0.012, 0.012, 0.014), rough=0.28)
    M_GLASS = daylight_material('窗外日光')
    M_MIRROR = material('茶色镜面', (0.66, 0.60, 0.52), rough=0.03, metallic=1.0)
    M_DOOR_HALL = noise_material('红木门', [(0.30, (0.25, 0.055, 0.026)), (0.70, (0.43, 0.125, 0.052))], WOOD, 0.28)
    M_DOOR_FOY = noise_material('深棕木门', [(0.30, (0.055, 0.024, 0.012)), (0.70, (0.13, 0.058, 0.028))], WOOD, 0.30)
    M_STAGE = noise_material('舞台_红棕木', [(0.30, (0.22, 0.08, 0.045)), (0.70, (0.36, 0.14, 0.075))], (1.4, 40.0, 40.0), 0.35)
    M_LOUV = material('百叶_深棕', (0.09, 0.055, 0.04), rough=0.5)
    M_CUP = material('柜体_米白漆', (0.84, 0.80, 0.72), rough=0.45)
    M_TRIM = material('金色金属', (0.88, 0.72, 0.48) if arg('palette', '') == 'elegant' else (0.83, 0.60, 0.24), rough=0.22, metallic=1.0)
    M_HANDLE = M_TRIM
    M_FRAME = material('窗框_深灰铝', (0.07, 0.075, 0.08), rough=0.4, metallic=0.6)
    M_AC = material('空调面板', (0.80, 0.80, 0.78), rough=0.5)
    M_LAMP = material('吊灯_灯体', (1.0, 0.90, 0.70), emit=3.0, emit_rgb=(1.0, 0.88, 0.68))
    M_CRYSTAL = crystal_material('吊灯_水晶', (1.0, 0.93, 0.80), 2.2)
    M_AMBER = material('吊灯_琥珀灯芯', (1.0, 0.55, 0.10), emit=6.0, emit_rgb=(1.0, 0.50, 0.08))
    M_COVE = material('灯槽_暖光', (1.0, 0.84, 0.58), emit=14.0, emit_rgb=(1.0, 0.82, 0.55))
    M_SPOT = material('筒灯', (1.0, 0.96, 0.88), emit=14.0)
    M_SOFT = material('窗帘_蓝绿绒布', (0.05, 0.17, 0.26), rough=0.95)
    DARK_MARBLE = [(0.0, (0.055, 0.028, 0.016)), (0.56, (0.075, 0.036, 0.02)), (0.62, (0.36, 0.24, 0.15)), (0.67, (0.06, 0.03, 0.018))]
    M_BAND = noise_material('深啡网大理石', DARK_MARBLE, (2.2, 2.2, 2.2), 0.07, detail=9.0)
    M_SKIRT = M_BAND
    M_PIC = noise_material('画框_深木', [(0.30, (0.06, 0.03, 0.018)), (0.70, (0.12, 0.06, 0.03))], WOOD, 0.35)
    M_SIGN = material('出口指示', (0.10, 0.70, 0.35), emit=3.0)
    LIGHT_RGB, HALL_W, FOY_W, LOBBY_W, LIFT_W = (1.0, 0.93, 0.82), 34, 13, 30, 9
M_WED = marker_material('婚礼布置_占位', (0.92, 0.42, 0.46))
M_MAN = marker_material('比例人', (0.20, 0.45, 0.85))

C_HALL = collection('宴会厅_结构')
C_HSTG = collection('宴会厅_舞台与屏幕')
C_HOPN = collection('宴会厅_门窗')
C_HCEI = collection('宴会厅_天花')
C_HLMP = collection('宴会厅_灯具')
C_FOY = collection('前厅_结构')
C_FOPN = collection('前厅_门与挂画')
C_FCEI = collection('前厅_天花')
C_FLMP = collection('前厅_灯具')
C_WED = collection('婚礼布置_占位')
C_REF = collection('比例参考')
C_SUN = collection('鸟瞰用日光')
CEILING_COLLS = [C_HCEI, C_HLMP, C_FCEI, C_FLMP]

def door_panels(x_face, sgn, a, b):
    """Raised panels on one face of a pair of door leaves (leaf pair spans a..b along Y; sgn = which way the face looks)."""
    out, c = [], (a + b) / 2
    for lo, hi in ((a, c), (c, b)):
        for z0, z1 in ((0.22, 1.02), (1.22, 2.10)):
            out.append(box(x_face, lo + 0.13, z0, x_face + sgn * 0.012, hi - 0.13, z1))
    return out

def cove(x0, y0, x1, y1, z_top):
    """Light shelf just under a coffer ceiling, with a glowing strip lying on it (hidden from below)."""
    shelf = plate(x0, y0, x1, y1, z_top - 0.13, z_top - 0.10, holes=[(x0 + 0.13, y0 + 0.13, x1 - 0.13, y1 - 0.13)])
    strip = plate(x0 + 0.02, y0 + 0.02, x1 - 0.02, y1 - 0.02, z_top - 0.10, z_top - 0.085, holes=[(x0 + 0.09, y0 + 0.09, x1 - 0.09, y1 - 0.09)])
    return shelf, strip

# ============================================================================= banquet hall
L = HALL_L
build('宴会厅_地面', [box(-HW - T, -L - T, -0.1, HW, T, 0)], C_HALL, M_HALL_FLOOR)

# west wall with two windows per bay, glass, frames, curtains
win, glass, frames, curtains = [], [], [], []
for k in range(N_BAYS):
    c = (GRID[k] + GRID[k + 1]) / 2
    for lo, hi, side in ((c + 0.875, c + 2.475, +1), (c - 2.475, c - 0.875, -1)):
        win.append((lo, hi, 0.7, H_OPEN))
        glass.append(box(-HW - 0.17, lo, 0.7, -HW - 0.13, hi, H_OPEN))
        mid = (lo + hi) / 2
        frames += [box(-HW - 0.2, mid - 0.03, 0.7, -HW - 0.1, mid + 0.03, H_OPEN),
                   box(-HW - 0.2, lo, 2.27, -HW - 0.1, hi, 2.33),
                   box(-HW - 0.2, lo, 0.7, -HW - 0.1, lo + 0.06, H_OPEN), box(-HW - 0.2, hi - 0.06, 0.7, -HW - 0.1, hi, H_OPEN),
                   box(-HW - 0.2, lo, 0.7, -HW - 0.1, hi, 0.76), box(-HW - 0.2, lo, H_OPEN - 0.06, -HW - 0.1, hi, H_OPEN)]
        ya, yb = (hi - 0.08, hi + 0.36) if side > 0 else (lo - 0.36, lo + 0.08)
        curtains.append(curtain(-HW + 0.10, ya, yb, 0.05, H_OPEN) if TEX else box(-HW + 0.03, ya, 0.05, -HW + 0.17, yb, H_OPEN))
walls = wall_y(-HW - T, -HW, -L - T, T, H_WALL, win)
walls += [box(-HW, 0, 0, HW, T, H_WALL)]                  # north (stage) wall
walls += [box(-HW, -L - T, 0, HW, -L, H_WALL)]            # south (rear) wall: not in any photo, kept plain
build('宴会厅_墙体', walls, C_HALL, M_WALL)
build('宴会厅_窗玻璃', glass, C_HOPN, M_GLASS)
build('宴会厅_窗框', frames, C_HOPN, M_FRAME)
build('宴会厅_窗帘', curtains, C_HOPN, M_SOFT, smooth=TEX)

# wall between hall and corridor, with all door openings
part_doors = [(y - DOOR_W / 2, y + DOOR_W / 2, 0, DOOR_H) for y in HALL_DOORS + [BACK_DOOR_Y, SOUTH_DOOR_Y]]
build('隔墙_宴会厅与前厅', wall_y(HW, HW + T, CYS - T, CYN + T, H_WALL, part_doors), C_HALL, M_WALL)

# pilasters on the column lines
cols = []
for g in GRID[1:-1]:
    cols.append(box(-HW, g - 0.4, 0, -HW + 0.25, g + 0.4, H_CORN))
    cols.append(box(HW - 0.3, g - 0.45, 0, HW, g + 0.45, H_CORN))
build('宴会厅_壁柱', cols, C_HALL, M_WALL)

# east wall inside the hall: door frames, leaves, handles, exit signs, mirror bays
fr, leaves, handles, signs, mirror_segs = [], [], [], [], []
for k, c in enumerate(HALL_DOORS):
    a, b = c - DOOR_W / 2, c + DOOR_W / 2
    fr += [box(HW - 0.06, a - 0.12, 0, HW, a, DOOR_H + 0.12), box(HW - 0.06, b, 0, HW, b + 0.12, DOOR_H + 0.12),
           box(HW - 0.06, a - 0.12, DOOR_H, HW, b + 0.12, DOOR_H + 0.12)]
    leaves += [box(HW + 0.12, a, 0, HW + 0.17, c - 0.005, DOOR_H), box(HW + 0.12, c + 0.005, 0, HW + 0.17, b, DOOR_H)]
    handles += [box(HW + 0.06, c - 0.11, 0.45, HW + 0.10, c - 0.07, 1.85), box(HW + 0.06, c + 0.07, 0.45, HW + 0.10, c + 0.11, 1.85)]
    if TEX:
        leaves += door_panels(HW + 0.12, -1, a, b)
        handles += [box(HW + 0.17, c - 0.10, 0.95, HW + 0.21, c - 0.07, 1.25), box(HW + 0.17, c + 0.07, 0.95, HW + 0.21, c + 0.10, 1.25)]
    signs.append(box(HW - 0.05, c - 0.2, DOOR_H + 0.2, HW, c + 0.2, DOOR_H + 0.34))
    north = -0.15 if k == 0 else GRID[k] - 0.45
    south = -L + 0.15 if k == N_BAYS - 1 else GRID[k + 1] + 0.45
    mirror_segs += [(b + 0.12, north, 0.15, H_OPEN), (south, a - 0.12, 0.15, H_OPEN), (a - 0.12, b + 0.12, DOOR_H + 0.42, H_OPEN)]
mirrors = [box(HW - 0.03, ya, z0, HW, yb, z1) for (ya, yb, z0, z1) in mirror_segs]
build('宴会厅_门套', fr, C_HOPN, M_DOOR_HALL)
build('宴会厅_门扇', leaves, C_HOPN, M_DOOR_HALL)
build('宴会厅_门拉手', handles, C_HOPN, M_HANDLE)
build('宴会厅_出口指示', signs, C_HOPN, M_SIGN)
build('宴会厅_镜面墙', mirrors, C_HOPN, M_MIRROR)
if TEX:
    seams = []
    for (ya, yb, z0, z1) in mirror_segs:
        y = ya + 0.9
        while y < yb - 0.3: seams.append(box(HW - 0.034, y - 0.005, z0, HW - 0.03, y + 0.005, z1)); y += 0.9
        seams += [box(HW - 0.034, ya, z - 0.005, HW - 0.03, yb, z + 0.005) for z in (1.10, 2.05) if z0 < z < z1]
    build('宴会厅_镜面分缝', seams, C_HOPN, M_FRAME)
    sk = wall_y(-HW, -HW + 0.02, -L, 0, 0.12)
    sk += wall_y(HW - 0.02, HW, -L, 0, 0.12, [(c - DOOR_W / 2 - 0.12, c + DOOR_W / 2 + 0.12, 0, 0.12) for c in HALL_DOORS])
    sk += [box(-HW, -0.02, 0, -STAGE_W / 2, 0, 0.12), box(STAGE_W / 2, -0.02, 0, HW, 0, 0.12), box(-HW, -L, 0, HW, -L + 0.02, 0.12)]
    build('宴会厅_踢脚线', sk, C_HALL, M_SKIRT)

# stage, LED wall, loudspeakers, louvered cupboards either side
build('舞台', [box(-STAGE_W / 2, -STAGE_D, 0, STAGE_W / 2, 0, STAGE_H)], C_HSTG, M_STAGE)
build('LED大屏', [box(-LED_W / 2, -0.15, LED_Z0, LED_W / 2, 0, LED_Z0 + LED_H)], C_HSTG, M_DARK)
build('LED屏边框',
      [box(-LED_W / 2 - 0.05, -0.17, LED_Z0 - 0.05, LED_W / 2 + 0.05, 0, LED_Z0),
       box(-LED_W / 2 - 0.05, -0.17, LED_Z0 + LED_H, LED_W / 2 + 0.05, 0, LED_Z0 + LED_H + 0.05),
       box(-LED_W / 2 - 0.05, -0.17, LED_Z0, -LED_W / 2, 0, LED_Z0 + LED_H),
       box(LED_W / 2, -0.17, LED_Z0, LED_W / 2 + 0.05, 0, LED_Z0 + LED_H)], C_HSTG, M_TRIM)
spk, cup, louv = [], [], []
for s in (-1, 1):
    spk.append(box(s * (LED_W / 2 + 0.15), -0.45, 2.55, s * (LED_W / 2 + 0.60), -0.05, 3.30))
    cup.append(box(s * 4.95, -0.04, 0.10, s * 6.55, 0, 3.10))
    for xa, xb in ((s * 5.05, s * 5.70), (s * 5.80, s * 6.45)):
        for z0, z1 in ((0.30, 1.65), (1.85, 2.95)):
            if not TEX: louv.append(box(xa, -0.07, z0, xb, -0.04, z1)); continue
            louv.append(box(xa, -0.05, z0, xb, -0.04, z1))                     # dark back, then the slats
            z = z0
            while z < z1 - 0.03: louv.append(box(xa, -0.085, z, xb, -0.05, z + 0.035)); z += 0.06
build('音箱', spk, C_HSTG, M_DARK)
build('舞台侧百叶柜', cup, C_HSTG, M_CUP)
build('舞台侧百叶', louv, C_HSTG, M_LOUV)

# ceiling: stepped cornice, flat soffit with the coffers, chandeliers, AC cassettes, downlights
room = (-HW, -L, HW, 0)
corn = []
for d, z0, z1 in ((0.25, H_CORN, H_CORN + 0.15), (0.48, H_CORN + 0.15, H_CORN + 0.30), (0.70, H_CORN + 0.30, H_SOF)):
    corn += plate(*room, z0, z1, holes=[(-HW + d, -L + d, HW - d, -d)])
build('宴会厅_天花线脚', corn, C_HCEI, M_CEIL)
holes = [(sx0, y0, sx1, y1) for (y0, y1) in COF_Y for (sx0, sx1) in ((-COF_X[1], -COF_X[0]), (COF_X[0], COF_X[1]))]
build('宴会厅_天花平顶', plate(*room, H_SOF, H_SOF + 0.08, holes=holes), C_HCEI, M_CEIL)
cof, lamps, crystal, gold, coves = [], [], [], [], []
for n, (x0, y0, x1, y1) in enumerate(holes):
    s = 0.30
    cof += ring(x0, y0, x1, y1, 0.06, H_SOF, H_SOF + 0.25)
    cof += plate(x0 - 0.06, y0 - 0.06, x1 + 0.06, y1 + 0.06, H_SOF + 0.25, H_SOF + 0.31, holes=[(x0 + s, y0 + s, x1 - s, y1 - s)])
    cof += ring(x0 + s, y0 + s, x1 - s, y1 - s, 0.06, H_SOF + 0.31, H_COF)
    cof.append(box(x0 + s - 0.06, y0 + s - 0.06, H_COF, x1 - s + 0.06, y1 - s + 0.06, H_COF + 0.06))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ly = min(1.6, (y1 - y0) - 2 * s - 0.5)            # chandelier is shorter in the short front coffers
    if not TEX:
        lamps += [box(cx - 1.0, cy - ly / 2, H_COF - 0.28, cx + 1.0, cy + ly / 2, H_COF),
                  box(cx - 0.7, cy - ly / 2 + 0.25, H_COF - 0.48, cx + 0.7, cy + ly / 2 - 0.25, H_COF - 0.28)]
    else:
        lamps += [box(cx - 0.93, cy - ly / 2 + 0.07, H_COF - 0.24, cx + 0.93, cy + ly / 2 - 0.07, H_COF - 0.03),
                  box(cx - 0.63, cy - ly / 2 + 0.32, H_COF - 0.44, cx + 0.63, cy + ly / 2 - 0.32, H_COF - 0.24)]
        crystal += rods_rect(cx, cy, 1.0, ly / 2, H_COF - 0.34, H_COF - 0.03)
        crystal += rods_rect(cx, cy, 0.86, ly / 2 - 0.14, H_COF - 0.42, H_COF - 0.10)
        crystal += rods_rect(cx, cy, 0.70, ly / 2 - 0.25, H_COF - 0.56, H_COF - 0.26)
        crystal += rods_rect(cx, cy, 0.52, ly / 2 - 0.40, H_COF - 0.62, H_COF - 0.40)
        gold += ring(cx - 1.01, cy - ly / 2 - 0.01, cx + 1.01, cy + ly / 2 + 0.01, 0.02, H_COF - 0.04, H_COF)
        shelf, strip = cove(x0 + s, y0 + s, x1 - s, y1 - s, H_COF); cof += shelf; coves += strip
    area_light('宴会厅_吊灯光_%d' % n, (cx, cy, H_COF - (0.66 if TEX else 0.52)), 1.8, HALL_W, C_HLMP, size_y=ly, rgb=LIGHT_RGB)
build('宴会厅_藻井', cof, C_HCEI, M_CEIL)
build('宴会厅_水晶吊灯', lamps, C_HLMP, M_LAMP)
ac = [box(-0.45, c - 0.45, H_SOF - 0.04, 0.45, c + 0.45, H_SOF) for c in HALL_DOORS]
build('宴会厅_空调面板', ac, C_HLMP, M_AC)
spots = []
y = -1.4
while y > -L + 1.0:
    spots += [cyl(-6.15, y, H_SOF - 0.012, H_SOF, 0.075, 16), cyl(6.15, y, H_SOF - 0.012, H_SOF, 0.075, 16)]; y -= 1.6
for g in GRID[1:-1] + [-1.6, -2.6, -L + 1.0]:
    spots += [cyl(x, g, H_SOF - 0.012, H_SOF, 0.075, 16) for x in (-4.6, -3.1, -1.6, 1.6, 3.1, 4.6)]
build('宴会厅_筒灯', spots, C_HLMP, M_SPOT)

# ============================================================================= foyer corridor
build('前厅_地面', [box(HW, CYS - T, -0.1, CX1 + T, CYN + T, 0), box(CX1 + T, CYS - T, -0.1, AX1 + T, AYN + T, 0),
                 box(10.9, CYN + T, -0.1, 14.5, 8.0, 0)], C_FOY, M_FOY_FLOOR)
fw = wall_x(CYN, CYN + T, HW, CX1 + T, H_WALL, [(10.9, 14.5, 0, 3.2)])             # north end, opening to the lift lobby
fw += wall_y(CX1, CX1 + T, AYN + T, CYN, H_WALL, [(y - DOOR_W / 2, y + DOOR_W / 2, 0, DOOR_H) for y in EAST_DOORS])
fw += [box(CX1, AYN, 0, AX1 + T, AYN + T, H_WALL), box(AX1, CYS - T, 0, AX1 + T, AYN, H_WALL),
       box(HW, CYS - T, 0, AX1 + T, CYS, H_WALL)]
fw += [box(10.6, CYN + T, 0, 10.9, 8.3, H_WALL), box(14.5, CYN + T, 0, 14.8, 8.3, H_WALL), box(10.6, 8.0, 0, 14.8, 8.3, H_WALL)]
fw += [box(CX1, AYN - 0.9, 0, CX1 + 0.9, AYN, FH_SOF)]                              # square column at the lobby corner
build('前厅_墙体', fw, C_FOY, M_FOY_WALL)
build('电梯厅_门', [box(11.7, 7.95, 0, 13.7, 8.0, 2.6)], C_FOPN, M_DARK)

# tall door frames with a fixed panel above, on the corridor side; closed leaves in the east wall
ffr, fpanel, fleaf, fhandle, hall_leaf_c = [], [], [], [], []      # hall_leaf_c: corridor face of the hall doors, its own object so the web page can open them
def corridor_door(c, xw, sgn):       # xw = wall face, sgn = +1 if the corridor is on the +X side of that face
    a, b = c - DOOR_W / 2, c + DOOR_W / 2
    x0, x1 = xw, xw + sgn * 0.08
    ffr.extend([box(x0, a - 0.15, 0, x1, a, F_FRAME_H), box(x0, b, 0, x1, b + 0.15, F_FRAME_H),
                box(x0, a - 0.15, F_FRAME_H - 0.12, x1, b + 0.15, F_FRAME_H), box(x0, a, DOOR_H, x1, b, DOOR_H + 0.1)])
    fpanel.append(box(xw, a, DOOR_H + 0.1, xw + sgn * 0.03, b, F_FRAME_H - 0.12))
    if TEX:
        for lo, hi in ((a, c), (c, b)): fpanel.append(box(xw + sgn * 0.03, lo + 0.13, DOOR_H + 0.22, xw + sgn * 0.042, hi - 0.13, F_FRAME_H - 0.24))
for c in HALL_DOORS + [BACK_DOOR_Y, SOUTH_DOOR_Y]:
    corridor_door(c, CX0, +1)
    if TEX and c in HALL_DOORS:     # the hall doors are red wood inside, dark brown towards the corridor: a thin dark skin + panels
        hall_leaf_c += [box(HW + 0.17, c - DOOR_W / 2, 0, HW + 0.176, c - 0.005, DOOR_H), box(HW + 0.17, c + 0.005, 0, HW + 0.176, c + DOOR_W / 2, DOOR_H)]
        hall_leaf_c += door_panels(HW + 0.176, +1, c - DOOR_W / 2, c + DOOR_W / 2)
    elif TEX:
        fleaf += door_panels(HW + 0.17, +1, c - DOOR_W / 2, c + DOOR_W / 2)
for c in EAST_DOORS:
    corridor_door(c, CX1, -1)
    fleaf += [box(CX1 + 0.12, c - DOOR_W / 2, 0, CX1 + 0.17, c - 0.005, DOOR_H), box(CX1 + 0.12, c + 0.005, 0, CX1 + 0.17, c + DOOR_W / 2, DOOR_H)]
    if TEX:
        fleaf += door_panels(CX1 + 0.12, -1, c - DOOR_W / 2, c + DOOR_W / 2)
        fhandle += [box(CX1 + 0.07, c - 0.10, 0.95, CX1 + 0.11, c - 0.07, 1.25), box(CX1 + 0.07, c + 0.07, 0.95, CX1 + 0.11, c + 0.10, 1.25)]
for c in (BACK_DOOR_Y, SOUTH_DOOR_Y):
    fleaf += [box(HW + 0.12, c - DOOR_W / 2, 0, HW + 0.17, c - 0.005, DOOR_H), box(HW + 0.12, c + 0.005, 0, HW + 0.17, c + DOOR_W / 2, DOOR_H)]
    if TEX: fhandle += [box(HW + 0.17, c - 0.10, 0.95, HW + 0.21, c - 0.07, 1.25), box(HW + 0.17, c + 0.07, 0.95, HW + 0.21, c + 0.10, 1.25)]
build('前厅_门套', ffr, C_FOPN, M_DOOR_FOY)
build('前厅_门头板', fpanel, C_FOPN, M_DOOR_FOY)
build('前厅_门扇', fleaf, C_FOPN, M_DOOR_FOY)
if TEX: build('宴会厅_门扇_走廊侧', hall_leaf_c, C_FOPN, M_DOOR_FOY)
if TEX: build('前厅_门拉手', fhandle, C_FOPN, M_HANDLE)

# framed pictures: (wall face x, which way it looks, centre y, half width, z0, z1)
PICS = [(CX0, +1, y, 0.9, 1.4, 2.6) for y in GRID[1:-1] + [GRID[-1] - 2.5]]
PICS += [(CX1, -1, -0.3, 0.9, 1.4, 2.6), (CX1, -1, -25.5, 0.9, 1.4, 2.6), (AX1, -1, (CYS + AYN) / 2, 1.1, 1.4, 2.8)]
if not TEX:
    build('前厅_挂画', [box(x, y - hw, z0, x + sg * 0.04, y + hw, z1) for (x, sg, y, hw, z0, z1) in PICS], C_FOPN, M_PIC)
else:
    paint = [image_material('水墨画_A', 'painting_a.png', 1.0, (0.85, 0.83, 0.78), 0.55, tiled=False),
             image_material('水墨画_B', 'painting_b.png', 1.0, (0.85, 0.83, 0.78), 0.55, tiled=False)]
    pframes = []
    for i, (x, sg, y, hw, z0, z1) in enumerate(PICS):
        pframes += [box(x, y - hw - 0.06, z0 - 0.06, x + sg * 0.05, y - hw, z1 + 0.06), box(x, y + hw, z0 - 0.06, x + sg * 0.05, y + hw + 0.06, z1 + 0.06),
                    box(x, y - hw, z0 - 0.06, x + sg * 0.05, y + hw, z0), box(x, y - hw, z1, x + sg * 0.05, y + hw, z1 + 0.06)]
        xq, lft, rgt = x + sg * 0.02, y - sg * hw, y + sg * hw          # the viewer's left is south on a wall that looks east
        image_quad('挂画_%d' % i, (xq, lft, z0), (xq, rgt, z0), (xq, rgt, z1), (xq, lft, z1), paint[i % 2], C_FOPN)
    build('前厅_画框', pframes, C_FOPN, M_PIC)
    fsk = wall_y(CX0, CX0 + 0.02, CYS, CYN, 0.12, [(c - DOOR_W / 2 - 0.15, c + DOOR_W / 2 + 0.15, 0, 0.12) for c in HALL_DOORS + [BACK_DOOR_Y, SOUTH_DOOR_Y]])
    fsk += wall_y(CX1 - 0.02, CX1, AYN, CYN, 0.12, [(c - DOOR_W / 2 - 0.15, c + DOOR_W / 2 + 0.15, 0, 0.12) for c in EAST_DOORS])
    fsk += [box(AX1 - 0.02, CYS, 0, AX1, AYN, 0.12), box(CX0, CYS, 0, AX1, CYS + 0.02, 0.12), box(CX1 + 0.9, AYN - 0.02, 0, AX1, AYN, 0.12),
            box(CX0, CYN - 0.02, 0, 10.9, CYN, 0.12), box(14.5, CYN - 0.02, 0, CX1, CYN, 0.12)]
    build('前厅_踢脚线', fsk, C_FOY, M_SKIRT)

# marble floor bands
bands = [box(8.4, F_BEAMS[-1], 0, 8.6, F_BEAMS[0], 0.004), box(14.0, F_BEAMS[-1], 0, 14.2, F_BEAMS[0], 0.004)]
bands += [box(8.4, y - 0.1, 0, 14.2, y + 0.1, 0.004) for y in F_BEAMS]
bands += [box(8.4, CYS + 0.8, 0, 18.4, CYS + 1.0, 0.004), box(8.4, AYN - 0.6, 0, 18.4, AYN - 0.4, 0.004),
          box(8.4, CYS + 0.8, 0, 8.6, AYN - 0.4, 0.004), box(18.2, CYS + 0.8, 0, 18.4, AYN - 0.4, 0.004)]
build('前厅_地面拼花', bands, C_FOY, M_BAND)

# ceiling: flat soffit, coffer bays with pairs of round chandeliers, one big lobby coffer
fholes = [(F_COF_X[0], y0, F_COF_X[1], y1) for (y0, y1) in F_COF_Y]
fc = plate(CX0, AYN, CX1, CYN, FH_SOF, FH_SOF + 0.08, holes=fholes)
fc += plate(CX0, CYS, AX1, AYN, FH_SOF, FH_SOF + 0.08, holes=[F_LOBBY_COF])
fc += [box(10.9, CYN + T, 3.2, 14.5, 8.0, 3.3)]
for (x0, y0, x1, y1) in fholes + [F_LOBBY_COF]:
    fc += ring(x0, y0, x1, y1, 0.06, FH_SOF, FH_COF)
    fc.append(box(x0 - 0.06, y0 - 0.06, FH_COF, x1 + 0.06, y1 + 0.06, FH_COF + 0.06))
    if TEX:
        shelf, strip = cove(x0, y0, x1, y1, FH_COF); fc += shelf; coves += strip
build('前厅_天花', fc, C_FCEI, M_CEIL)
fl, f_amber = [], []
def round_lamp(cx, cy, r, power):
    tiers = ((FH_COF - 0.25, FH_COF, r), (FH_COF - 0.45, FH_COF - 0.25, r * 0.72), (FH_COF - 0.63, FH_COF - 0.45, r * 0.45))
    for z0, z1, rr in tiers:
        if not TEX: fl.append(cyl(cx, cy, z0, z1, rr)); continue
        fl.append(cyl(cx, cy, z0 + 0.02, z1 - 0.03, rr * 0.93))
        crystal.extend(rods_circle(cx, cy, rr, z0 - 0.06, z1 - 0.03))
        gold.append(cyl(cx, cy, z1 - 0.03, z1, rr + 0.02))
    (f_amber if TEX else fl).append(cyl(cx, cy, FH_COF - 0.78, FH_COF - 0.63, r * 0.25))
    area_light('前厅_吊灯光_%d' % len(fl), (cx, cy, FH_COF - 0.82), r * 1.4, power, C_FLMP, rgb=LIGHT_RGB)
for (y0, y1) in F_COF_Y:
    cy = (y0 + y1) / 2
    round_lamp(11.3, cy + 1.2, 0.8, FOY_W); round_lamp(11.3, cy - 1.2, 0.8, FOY_W)
round_lamp((F_LOBBY_COF[0] + F_LOBBY_COF[2]) / 2, (F_LOBBY_COF[1] + F_LOBBY_COF[3]) / 2, 1.3, LOBBY_W)
area_light('电梯厅_光', (12.7, 5.6, 3.15), 1.5, LIFT_W, C_FLMP, rgb=LIGHT_RGB)
build('前厅_圆形吊灯', fl, C_FLMP, M_LAMP)
fs = []
y = 2.0
while y > AYN + 0.5:
    fs += [cyl(8.2, y, FH_SOF - 0.012, FH_SOF, 0.075, 16), cyl(14.4, y, FH_SOF - 0.012, FH_SOF, 0.075, 16)]; y -= 1.8
build('前厅_筒灯', fs, C_FLMP, M_SPOT)
if TEX:
    build('吊灯_水晶挂件', crystal, C_HLMP, M_CRYSTAL)
    build('吊灯_金色边框', gold, C_HLMP, M_TRIM)
    build('前厅_吊灯灯芯', f_amber, C_FLMP, M_AMBER)
    build('天花_灯槽', coves, C_HLMP, M_COVE)

# ============================================================================= wedding: placeholders, or the full set-up
if not WED:
    build('T台_2x10m', [box(-TSTAGE_W / 2, -STAGE_D - TSTAGE_L, 0, TSTAGE_W / 2, -STAGE_D, STAGE_H)], C_WED, M_WED)
    build('留影区_地台_3x5m', [box(CX1 - PHOTO_D, PHOTO_Y - PHOTO_W / 2, 0, CX1, PHOTO_Y + PHOTO_W / 2, 0.06)], C_WED, M_WED)
    build('留影区_背景板_5x3m', [box(CX1 - 0.3, PHOTO_Y - PHOTO_W / 2, 0.06, CX1 - 0.02, PHOTO_Y + PHOTO_W / 2, PHOTO_H)], C_WED, M_WED)
else:
    # the whole wedding set-up (champagne scheme after the planner's reference pictures) lives in its own file
    with open(os.path.join(ROOT, 'scripts', 'wedding_decor.py')) as f: exec(compile(f.read(), 'wedding_decor.py', 'exec'), globals())
men = []
for (x, y, z) in ((4.6, -8.5, 0), (-3.0, -1.0, STAGE_H), (11.0, -14.0, 0)):
    men += [cyl(x, y, z, z + 1.45, 0.19, 20), cyl(x, y, z + 1.48, z + 1.70, 0.11, 20)]
build('比例人_1.7m', men, C_REF, M_MAN)

# daylight for the roofless bird's-eye views
sd = bpy.data.lights.new('日光', 'SUN'); sd.energy = 3.2; sd.angle = math.radians(12)
sun = bpy.data.objects.new('日光', sd); C_SUN.objects.link(sun)
sun.rotation_euler = Vector((0.45, -0.35, -0.82)).normalized().to_track_quat('-Z', 'Y').to_euler()

# ============================================================================= cameras
def add_cam(name, pos, yaw_deg, pitch_deg, lens, res, ortho=None, kind='inside', look_at=None):
    cd = bpy.data.cameras.new(name); ob = bpy.data.objects.new(name, cd); scene.collection.objects.link(ob)
    ob.location = pos
    if look_at is not None:
        d = (Vector(look_at) - Vector(pos)).normalized()
    else:
        yw, pt = math.radians(yaw_deg), math.radians(pitch_deg)
        d = Vector((math.sin(yw) * math.cos(pt), math.cos(yw) * math.cos(pt), math.sin(pt)))
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.lens = lens; cd.clip_start = 0.05; cd.clip_end = 400
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho; cd.sensor_fit = 'AUTO'; cd.clip_start = 0.001
    ob['res'] = res; ob['kind'] = kind
    return ob

MIDY = (CYN + 6 + CYS) / 2
PLAN = {'centre': [6.25, MIDY], 'ortho_scale_m': 60.0, 'res': [1650, 2800]}     # room round the plan for dimension lines
CAMS = [
    # matched to the site photos: pose fitted to the LED wall corners with tools/fitcam.cjs (yaw east of north, pitch up)
    add_cam('match_hall_a', (1.83, -17.92, 1.40), -2.99, 5.32, 25.0, (2000, 1500)),
    add_cam('match_hall_b', (5.2, -19.8, 1.45), -30.0, 8.7, 25.0, (2000, 1500)),      # LED fit gave (4.2, -20.5); moved 1 m east so the nearest chandelier sits where the photo has it
    add_cam('match_hall_c', (2.90, -12.20, 1.40), -10.51, -3.17, 33.4, (1280, 1706)),
    add_cam('match_foyer_b', (11.3, -26.0, 1.30), -8.7, 3.0, 54.0, (1500, 2000)),
    add_cam('match_foyer_a', (13.4, CYS + 1.0, 1.50), -17.0, 6.0, 15.0, (2000, 1500)),
    # presentation views
    add_cam('view_hall_to_stage', (0.0, -L + 0.8, 1.6), 0, 3.0, 19.0, (2000, 1200)),
    add_cam('view_hall_from_stage', (0.0, -1.85 if WED else -0.6, 2.0), 180, 1.0, 17.0, (2000, 1200)),     # wedding: in front of the stage frames
    add_cam('view_hall_windows', (5.6, -L + 1.5, 1.6), -40, 4.0, 19.0, (2000, 1200)),
    add_cam('view_hall_doors', (-5.6, -L + 1.5, 1.6), 36, 4.0, 19.0, (2000, 1200)),
    add_cam('view_foyer_north', (11.3, AYN + 1.0, 1.6), 0, 3.0, 20.0, (2000, 1200)),
    add_cam('view_foyer_south', (11.3, 2.0, 1.6), 180, 3.0, 20.0, (2000, 1200)),
    add_cam('bird_southeast', (44, -70, 40), 0, 0, 52.0, (2200, 1400), kind='bird', look_at=(6.5, -18.5, 0)),
    add_cam('bird_northwest', (-30, 24, 36), 0, 0, 41.0, (2200, 1400), kind='bird', look_at=(5.0, -16.5, 0)),
    add_cam('bird_hall_wedding', (13.0, -44.0, 23.0), 0, 0, 36.0, (2200, 1400), kind='bird', look_at=(1.5, -13.5, 0.8)),
    # floor plan: straight down from 1.6 m, so the walls are cut and show black
    add_cam('plan_floor', (PLAN['centre'][0], PLAN['centre'][1], 1.6), 0, 0, 50, tuple(PLAN['res']), ortho=PLAN['ortho_scale_m'], kind='plan', look_at=(PLAN['centre'][0], PLAN['centre'][1], 0)),
]
# reflected ceiling plan: straight up from 3.4 m (picture comes out mirrored top to bottom; flipped afterwards)
cam_rcp = add_cam('plan_ceiling', (PLAN['centre'][0], PLAN['centre'][1], 3.4), 0, 0, 50, tuple(PLAN['res']), ortho=PLAN['ortho_scale_m'], kind='plan')
cam_rcp.rotation_euler = (math.pi, 0, 0)
CAMS.append(cam_rcp)
scene.camera = CAMS[5]
if WED:
    CAMS += decor_cameras()
    scene.camera = CAMS[-11]
WED_VIEWS = ('wed_stage', 'wed_aisle', 'wed_overview', 'wed_stage_side', 'wed_tables', 'wed_table_close', 'wed_photo', 'wed_photo_side', 'wed_photo_close',
             'wed_signin', 'wed_signin_side', 'view_hall_from_stage', 'view_foyer_north', 'bird_hall_wedding', 'bird_southeast', 'plan_floor')

summary = {
    'hall': {'width_m': 2 * HW, 'length_m': HALL_L, 'bays': N_BAYS, 'cornice_bottom_m': H_CORN, 'ceiling_m': H_SOF, 'coffer_m': H_COF,
             'stage_m': [STAGE_W, STAGE_D, STAGE_H], 'led_m': [LED_W, LED_H], 'door_m': [DOOR_W, DOOR_H], 'door_y': HALL_DOORS},
    'foyer': {'width_m': CX1 - CX0, 'length_m': CYN - CYS, 'ceiling_m': FH_SOF, 'lobby_extra_width_m': AX1 - CX1,
              'x': [CX0, CX1, AX1], 'y': [CYN, AYN, CYS]},
    'wedding': {'t_stage_m': [TSTAGE_W, TSTAGE_L], 'photo_area_m': [PHOTO_D, PHOTO_W], 'photo_y': PHOTO_Y,
                'table_x': list(TABLE_X) if LAYOUT != 'airy' else sorted({abs(x) for x, _ in TABLES}), 'table_y': TABLE_Y if LAYOUT != 'airy' else sorted({y for _, y in TABLES}, reverse=True), 'aisle_end_y': AISLE_END,
                'tables': ({'count': len(TABLES), 'columns': 4, 'rows': 4, 'seats': 10, 'layout': 'airy'} if LAYOUT == 'airy' else
                           {'count': len(TABLES), 'columns': 4, 'rows': len(TABLE_Y), 'seats': 10, 'layout': 'grid'}) if WED else None,
                'table_list': [list(t) for t in TABLES] if WED else None,
                'theme': ('红金' if ACCENT == 'red' else '香槟金') if WED else None, 't_stage_h': 0.15 if WED else STAGE_H,
                'sign_in': {'y': -19.5, 'width_m': 4.0} if WED else None,
                'lighting': {'default': LIGHT_CFG['default'], 'presets': LIGHT_CFG['presets']} if WED else None},
    'plan_view': PLAN,
}
os.makedirs(RDIR, exist_ok=True)
with open(os.path.join(RDIR, 'summary.json'), 'w') as f: json.dump(summary, f, indent=1)

# render set-up is saved in the .blend too, so F12 in Blender gives the same look
scene.render.engine = 'CYCLES'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'; prefs.get_devices()
    for d in prefs.devices: d.use = (d.type == 'METAL')
    scene.cycles.device = 'GPU'
except Exception as e:
    print('GPU not set:', e)
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6; scene.cycles.diffuse_bounces = 4
scene.cycles.sample_clamp_indirect = 8.0
world = bpy.data.worlds.new('天光'); scene.world = world
try: world.use_nodes = True
except Exception: pass
bg = world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.86, 0.90, 1.0, 1.0); bg.inputs['Strength'].default_value = 0.9
try: scene.view_settings.view_transform = 'AgX' if TEX else 'Standard'
except Exception as e: print('view transform:', e)
if TEX:
    try: scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as e: print('look:', e)
scene.render.film_transparent = False
scene.render.image_settings.file_format = 'PNG'
C_SUN.hide_render = True
# exposure per kind of view: white model reads best bright and flat, the textured one a little darker and warmer
EXPO = {'inside': WED_EXPO if WED else 1.1, 'bird': 0.15 if WED else 0.35, 'plan': 1.3 if WED else 1.5} if TEX else {'inside': 0.7, 'bird': -0.25, 'plan': 1.0}
scene.view_settings.exposure = EXPO['inside']

if TEX:
    try: bpy.ops.file.pack_all()
    except Exception as e: print('pack:', e)
if not SUFFIX: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, NAME + '.blend'))      # other colour schemes do not replace the saved model

# ----------------------------------------------------------------------------- WebGL version: bake the lighting, export for webgl/
if '--webgl' in argv and WED:
    with open(os.path.join(ROOT, 'scripts', 'bake_webgl.py')) as f: exec(compile(f.read(), 'bake_webgl.py', 'exec'), globals())
    DO_RENDER = False; ONLY = ['--webgl']          # nothing else to render or export in this run

# ----------------------------------------------------------------------------- renders (Cycles)
if DO_RENDER:
    for cam in CAMS:
        if ONLY and cam.name not in ONLY: continue
        if TEX and cam.name == 'plan_ceiling' and not ONLY: continue
        if WED and not ONLY and cam.name not in WED_VIEWS: continue
        scene.camera = cam
        scene.render.resolution_x, scene.render.resolution_y = cam['res']
        scene.render.resolution_percentage = PCT
        bird = cam['kind'] == 'bird'
        for c in CEILING_COLLS: c.hide_render = bird          # roof off for the bird's-eye views
        C_SUN.hide_render = not bird
        C_WED.hide_render = cam.name.startswith('match_') or cam.name == 'plan_ceiling'       # the photos have no wedding set-up
        C_REF.hide_render = TEX or cam.name.startswith('match_') or cam['kind'] == 'plan'
        scene.view_settings.exposure = EXPO[cam['kind']]
        if WED: decor_before_render(cam)
        # keep the sun off to one side of the camera: straight from behind it flattens and burns out the walls
        sun_dir = (0.50, 0.30, -0.80) if cam.name == 'bird_northwest' else (0.45, -0.35, -0.82)
        sun.rotation_euler = Vector(sun_dir).normalized().to_track_quat('-Z', 'Y').to_euler()
        if cam.name == 'bird_northwest': scene.view_settings.exposure = EXPO['bird'] - 0.35
        scene.render.filepath = os.path.join(RDIR, cam.name + SUFFIX + '.png')
        bpy.ops.render.render(write_still=True)
        print('rendered', cam.name, flush=True)

# ----------------------------------------------------------------------------- glTF export (last: it edits materials)
if not ONLY and not SUFFIX:
    if WED:
        heads = decor_before_export('--web' in argv)
        if heads: summary['wedding']['instances'] = heads
    # glTF cannot carry the procedural colours: unlink them for the export only (the saved .blend keeps them)
    for m in bpy.data.materials:
        if m.get('relink_for_export') and m.node_tree:
            nt = m.node_tree; nt.links.new(nt.nodes['Principled BSDF'].outputs['BSDF'], nt.nodes['Material Output'].inputs['Surface'])
        if m.get('procedural') and m.node_tree:
            for l in list(m.node_tree.links):
                if l.to_socket.name in ('Base Color', 'Emission Color') and l.from_node.type != 'TEX_IMAGE': m.node_tree.links.remove(l)
    if '--web' in argv:
        # small copy for the web page: Draco-compressed meshes, JPEG textures, layer names kept as extras.
        # Saved with a .wasm ending because the page host refuses .glb; it is an ordinary GLB.
        os.makedirs(os.path.join(ROOT, 'web', 'model'), exist_ok=True)
        try:
            bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, 'web', 'model', 'venue.glb'), export_format='GLB', export_cameras=False, export_lights=False,
                                      export_extras=True, export_image_format='JPEG', export_image_quality=82, export_vertex_color='ACTIVE',
                                      export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
                                      export_draco_position_quantization=14, export_draco_normal_quantization=8, export_draco_texcoord_quantization=12)
            os.replace(os.path.join(ROOT, 'web', 'model', 'venue.glb'), os.path.join(ROOT, 'web', 'model', 'venue_glb.wasm'))
            with open(os.path.join(ROOT, 'web', 'model', 'summary.json'), 'w') as f: json.dump(summary, f)
        except Exception as e:
            print('web export failed:', e)
    else:
        try:
            bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, NAME + '.glb'), export_format='GLB', export_cameras=False, export_lights=False, export_vertex_color='ACTIVE')
        except Exception as e:
            print('GLB export failed:', e)
print('DONE', json.dumps(summary))
