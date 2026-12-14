# Wedding set-up in champagne, after the planner's three reference pictures (refs/).
# Champagne here means champagne GOLD in several depths (cream gold, apricot, champagne, caramel, bronze): nothing is white,
# because large white surfaces (white flowers, white drapes, white candles) read as mourning at a Chinese wedding.
# --accent=red builds the red-and-gold alternative that was tried and set aside (same shapes, red in place of the deep tones).
# Layout of the three areas:
#   photo area  = refs/ref_photo_area.jpg   (drape backdrop, pearl swags, centre flower piece, monogram)
#   stage + T   = refs/ref_stage.jpg        (LED picture, drapes beside it, flower borders down the T-stage, petal lamps)
#   sign-in     = refs/ref_signin.jpg       (name board + satin table, recoloured from pink to champagne)
# exec'd by build_venue.py when --wedding is given: it shares that script's sizes, helpers, materials and collections.
# Flower heads are instances of a few small prototype meshes (roses, peonies, blossoms ...), scattered over simple volumes.
import base64, struct
from mathutils import Quaternion, Matrix

LT = LIGHT                             # the lighting preset in use (lighting.json; picked with --light=, edited with --lights=)
def lv(key, default=1.0): return float(LT.get(key, default))
def kelvin_rgb(k):
    """Colour of a lamp as it looks after the camera's white balance: 2700 K amber, 3500 K warm white, 5000 K near white."""
    w = max(0.0, min(1.25, (5000.0 - k) / 2300.0)); return (1.0, 0.97 - 0.23 * w, 0.93 - 0.46 * w)
WEB_KEEP = 0.62                        # share of the flower heads that go into the web model
WED_EXPO = lv('exposure', -0.1)
RED = ACCENT == 'red'                  # the red-and-gold alternative; the default is champagne
ELEGANT = arg('palette', '') == 'elegant'  # the WebGL version (2026-12-11, "高雅的香槟色"): softer, less orange champagne; still nothing white
WARM, SOFT = kelvin_rgb(lv('spot_kelvin', 3500)), kelvin_rgb(lv('spot_kelvin', 3500) + 900)     # flower spots; softer wash for faces and fabric
TS_H = 0.15                            # the T-stage is lower than the stage (0.35), one step between them, as in the reference
PZ = 0.08                              # height of the photo-area platform
SIGN_W, SIGN_Y = 4.0, -19.5            # sign-in set: 4 m of the corridor's west wall, between the hall's third and fourth door

C_FLW = collection('婚礼布置_花艺'); C_PROTO = collection('花艺_原型'); C_WLIT = collection('婚礼布置_灯光'); C_HAZE = collection('婚礼布置_薄雾')
C_SKY = collection('婚礼布置_吊顶灯饰')   # frames of what hangs from the ceiling; its flowers, crystals and lights are the group SKY_INST
SKY_INST = '吊顶灯饰_实例'                # both are left out of the roofless bird's-eye views, where they would float over the tables
RESTORE = []                           # (socket, full value) of the venue's own lamps, put back before the glTF export

class Frame:
    """Local coordinates of one set piece: u = to the viewer's right, d = out from the wall towards the viewer, z = up."""
    def __init__(s, ox, oy, ux, uy, dx, dy): s.o = (ox, oy); s.u = (ux, uy); s.d = (dx, dy)
    def p(s, u, d, z): return (s.o[0] + u * s.u[0] + d * s.d[0], s.o[1] + u * s.u[1] + d * s.d[1], z)
    def n(s, u, d, z): return Vector((u * s.u[0] + d * s.d[0], u * s.u[1] + d * s.d[1], z))
    def box(s, u0, d0, z0, u1, d1, z1):
        a, b = s.p(u0, d0, z0), s.p(u1, d1, z1); return box(a[0], a[1], a[2], b[0], b[1], b[2])
    def cyl(s, u, d, z0, z1, r, n=16):
        c = s.p(u, d, 0); return cyl(c[0], c[1], z0, z1, r, n)

FH = Frame(0.0, 0.0, 1, 0, 0, -1)                                # hall, seen from the audience: u = east, d = south of the stage wall
FH_INV = lambda p: (p[0], -p[1], p[2])                           # world point -> hall frame
FP = Frame(CX1, PHOTO_Y + PHOTO_W / 2, 0, -1, -1, 0)             # photo area on the corridor's east wall
FS = Frame(CX0, SIGN_Y - SIGN_W / 2, 0, 1, 1, 0)                 # sign-in set on the corridor's west wall

# ----------------------------------------------------------------------------- materials
def petal_material(name, rgb, trans=0.22, rough=0.55, jitter=0.10, glow_=0.0, hue=0.012):
    """Petals: a little light passes through; every flower head gets its own slightly different brightness and hue; and the
    prototype's vertex colours (deep at the heart of the flower, full colour at the petal tips) are multiplied in. The vertex
    colours also go into the glTF, so the web page shows the same shading."""
    m = material(name, rgb, rough=rough); m['procedural'] = True; m['relink_for_export'] = True
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    info = nt.nodes.new('ShaderNodeObjectInfo'); mr = nt.nodes.new('ShaderNodeMapRange'); mh = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = 1 - jitter; mr.inputs['To Max'].default_value = 1 + jitter * 0.4
    mh.inputs['To Min'].default_value = 0.5 - hue; mh.inputs['To Max'].default_value = 0.5 + hue
    hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Color'].default_value = (*rgb, 1.0)
    nt.links.new(info.outputs['Random'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], hsv.inputs['Value'])
    nt.links.new(info.outputs['Random'], mh.inputs['Value']); nt.links.new(mh.outputs['Result'], hsv.inputs['Hue'])
    att = nt.nodes.new('ShaderNodeAttribute'); att.attribute_name = 'Col'
    mul = nt.nodes.new('ShaderNodeVectorMath'); mul.operation = 'MULTIPLY'
    nt.links.new(hsv.outputs['Color'], mul.inputs[0]); nt.links.new(att.outputs['Color'], mul.inputs[1]); col = mul.outputs['Vector']
    nt.links.new(col, bsdf.inputs['Base Color'])
    if glow_: nt.links.new(col, bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = glow_
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(col, tr.inputs['Color'])
    ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs['Fac'].default_value = trans
    nt.links.new(bsdf.outputs['BSDF'], ms.inputs[1]); nt.links.new(tr.outputs['BSDF'], ms.inputs[2]); nt.links.new(ms.outputs['Shader'], out.inputs['Surface'])
    return m

def tune(m, **kw):
    b = m.node_tree.nodes['Principled BSDF']
    for k, v in kw.items():
        try: b.inputs[k.replace('_', ' ')].default_value = v
        except Exception as e: print('material input missing:', k, e)
    return m

def weave(m, scale=900.0, strength=0.10):
    """Fine cloth grain as a tiny bump (render only: the glTF keeps the plain surface)."""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = scale; ns.inputs['Detail'].default_value = 2.0
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector']); nt.links.new(ns.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def satin(name, rgb, rough=0.40, sheen=0.45):
    return weave(tune(material(name, rgb, rough=rough), Sheen_Weight=sheen, Sheen_Roughness=0.35))

def velvet(name, rgb):
    """Deep pile: dull straight on, a soft lighter bloom at grazing angles."""
    return weave(tune(material(name, rgb, rough=0.85), Sheen_Weight=0.5, Sheen_Roughness=0.5, Sheen_Tint=(min(1.0, rgb[0] * 1.8), rgb[1] * 2 + 0.02, rgb[2] * 2 + 0.02, 1.0), Specular_IOR_Level=0.2), 420.0, 0.18)

def cloth_image(name, file, tile, rgb, rough, sheen=0.4, bump=0.12):
    """Patterned cloth from a repeating picture (falls back to the plain colour if the picture is missing)."""
    return tune(image_material(name, file, tile, rgb, rough, bump=bump, mirror=False), Sheen_Weight=sheen, Sheen_Roughness=0.4)

def glass_material(name):
    """Thin clear glass without refraction: mostly see-through, a little mirror. (glTF gets a plain transparent surface.)"""
    m = tune(material(name, (0.92, 0.94, 0.94), rough=0.03), Alpha=0.22); m['relink_for_export'] = True
    nt = m.node_tree; out = nt.nodes['Material Output']
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.02
    ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs['Fac'].default_value = 0.14
    nt.links.new(tr.outputs['BSDF'], ms.inputs[1]); nt.links.new(gl.outputs['BSDF'], ms.inputs[2]); nt.links.new(ms.outputs['Shader'], out.inputs['Surface'])
    return m

# Petal colours. The names of the slots are historical (the first version was ivory): the lightest is now a warm cream-gold.
# The last two slots are the deep tones: caramel and bronze in the champagne scheme, Chinese red and wine red in the red one.
if RED:
    IVORY, CREAM, CHAMP, BLUSH, NUDE, WHITE = (0.90, 0.65, 0.36), (0.90, 0.56, 0.28), (0.80, 0.49, 0.19), (0.86, 0.37, 0.33), (0.90, 0.50, 0.34), (0.90, 0.69, 0.42)
    PEACH, CARAMEL = (0.62, 0.030, 0.035), (0.36, 0.012, 0.030)
else:
    IVORY, CREAM, CHAMP, BLUSH, NUDE, WHITE = (0.91, 0.74, 0.52), (0.91, 0.66, 0.42), (0.86, 0.62, 0.34), (0.90, 0.61, 0.48), (0.91, 0.65, 0.46), (0.92, 0.78, 0.56)
    PEACH, CARAMEL = (0.80, 0.52, 0.27), (0.88, 0.53, 0.40)                # caramel gold and a warm rose
if ELEGANT:     # sRGB #EBD3B1 #DDBB8E #C9A46E #E2BBA8 #E6C3A4 #EED9BC #B98E5C #C99A8C: beige champagne with dusty rose, lighter than the gold set, never white
    # deep tones lifted towards gold (darker read as brown dead leaves in the web view); the lightest is a blush champagne, never ivory
    IVORY, CREAM, CHAMP, BLUSH, NUDE, WHITE = (0.83, 0.65, 0.44), (0.78, 0.58, 0.38), (0.70, 0.52, 0.32), (0.76, 0.50, 0.39), (0.79, 0.55, 0.37), (0.84, 0.64, 0.52)
    PEACH, CARAMEL = (0.62, 0.42, 0.28), (0.58, 0.32, 0.26)
M_PETAL = {k: petal_material('花瓣_' + n, c, glow_=lv('petal_glow', 0.05) * (0.5 if k in ('peach', 'caramel') else 1.0)) for k, n, c in (
    ('ivory', '香槟奶油', IVORY), ('cream', '杏金', CREAM), ('champ', '香槟金', CHAMP), ('blush', '珊瑚粉' if RED else '藕粉', BLUSH), ('nude', '蜜桃', NUDE), ('white', '浅香槟', WHITE),
    ('peach', '正红' if RED else '焦糖金', PEACH), ('caramel', '酒红' if RED else '暖玫瑰', CARAMEL))}
M_LEAF_S = petal_material('叶_灰绿', (0.27, 0.32, 0.20), trans=0.10, rough=0.6)
M_LEAF_O = petal_material('叶_橄榄绿', (0.17, 0.20, 0.10), trans=0.10, rough=0.6)
M_PAMPAS = petal_material('蒲苇', (0.82, 0.64, 0.38), trans=0.30, rough=0.9)
M_ORGANZA = tune(petal_material('大绢花', (0.84, 0.50, 0.19) if RED else ((0.80, 0.60, 0.40) if ELEGANT else (0.86, 0.58, 0.29)), trans=0.22, rough=0.30, jitter=0.03), Sheen_Weight=0.5, Sheen_Tint=(1.0, 0.80, 0.45, 1.0))
M_STEM = material('花枝', (0.40, 0.33, 0.18), rough=0.7)
M_CENTRE = material('花蕊', (0.88, 0.62, 0.16), rough=0.5, metallic=0.4)
M_BODY = material('花艺_底托', (0.40, 0.17, 0.10) if RED else ((0.50, 0.37, 0.25) if ELEGANT else (0.70, 0.52, 0.32)), rough=0.95)
M_PEARL = tune(material('珍珠', (0.86, 0.58, 0.24) if RED else (0.90, 0.70, 0.42), rough=0.20, metallic=0.6 if RED else 0.4), Coat_Weight=1.0, Coat_Roughness=0.05)     # gold pearls, not white ones
M_DRAPE = tune(satin('布幔_香槟金缎', (0.70, 0.46, 0.19) if RED else ((0.69, 0.54, 0.36) if ELEGANT else (0.80, 0.63, 0.40)), 0.36, sheen=0.5), Sheen_Tint=(1.0, 0.78, 0.42, 1.0) if RED else (1.0, 0.88, 0.66, 1.0))
M_DRAPE_BACK = velvet('底幔_酒红丝绒', (0.30, 0.014, 0.024)) if RED else velvet('底幔_深香槟丝绒', (0.50, 0.38, 0.26) if ELEGANT else (0.60, 0.42, 0.22))
M_CLOTH = cloth_image('桌布_香槟金提花', 'jacquard_champagne_seamless.png' if ELEGANT else 'jacquard_gold_seamless.png', 0.9, (0.78, 0.60, 0.36), 0.42)
M_NAPKIN = satin('口布_酒红', (0.46, 0.028, 0.042), 0.45) if RED else satin('口布_深香槟', (0.56, 0.40, 0.27) if ELEGANT else (0.66, 0.44, 0.22), 0.45)
M_PANEL = cloth_image('背板_香槟金提花', 'jacquard_champagne_seamless.png' if ELEGANT else 'jacquard_gold_seamless.png', 1.3, (0.78, 0.60, 0.36), 0.5, sheen=0.3, bump=0.2)
M_BOARD = tune(material('签到牌_香槟金烤漆', (0.72, 0.47, 0.19) if RED else (0.80, 0.60, 0.34), rough=0.30, metallic=0.45 if RED else 0.3), Coat_Weight=0.5, Coat_Roughness=0.08)
M_GOLD = material('香槟金', (0.90, 0.76, 0.54) if ELEGANT else (0.86, 0.67, 0.37), rough=0.26 if ELEGANT else 0.24, metallic=1.0)
M_GOLDLEAF = material('金叶', (0.92, 0.78, 0.54) if ELEGANT else (0.92, 0.70, 0.34), rough=0.34, metallic=1.0)
M_FAVOR = satin('喜糖盒', (0.58, 0.03, 0.04) if RED else ((0.72, 0.53, 0.33) if ELEGANT else (0.72, 0.45, 0.17)), 0.35)
M_FAIRY = material('星光灯串', (1.0, 0.86, 0.62), emit=55.0 * lv('fairy'), emit_rgb=(1.0, 0.80, 0.50))
try: M_FAIRY.cycles.emission_sampling = 'NONE'        # thousands of tiny bulbs: seen by the camera, not sampled as lamps
except Exception as e: print('emission sampling:', e)
M_DROP = crystal_material('水晶吊坠', (1.0, 0.90, 0.70), 0.9 * (0.35 + 0.65 * lv('fairy')))
M_BOARDTXT = tune(material('签到牌_红字' if RED else '签到牌_古铜字', (0.40, 0.018, 0.028) if RED else (0.13, 0.065, 0.022), rough=0.25), Coat_Weight=0.8)
M_MONO = material('留影区_金字', (1.0, 0.78, 0.36), emit=0.7, emit_rgb=(1.0, 0.64, 0.18), rough=0.18, metallic=1.0)      # pale bright gold: reads on the gold swag and on the red curtain
M_TSTAGE = tune(material('T台_香槟金亮面', (0.76, 0.62, 0.44) if ELEGANT else (0.80, 0.60, 0.32), rough=0.20, metallic=0.4 if ELEGANT else 0.5), Coat_Weight=0.4, Coat_Roughness=0.04)
M_RUNNER = tune(image_material('红毯' if RED else '通道地毯_香槟金提花', 'carpet_red_seamless.png' if RED else ('carpet_champagne_seamless.png' if ELEGANT else 'carpet_gold_seamless.png'), 2.0, (0.45, 0.025, 0.035) if RED else (0.70, 0.50, 0.26), 0.95, bump=0.3, mirror=False),
                Sheen_Weight=0.2, Sheen_Roughness=0.5, Sheen_Tint=(1.0, 0.10, 0.08, 1.0) if RED else (1.0, 0.78, 0.45, 1.0), Specular_IOR_Level=0.1)
M_CUSHION = weave(material('椅垫_香槟金', (0.70, 0.46, 0.20) if RED else ((0.74, 0.60, 0.43) if ELEGANT else (0.80, 0.61, 0.36)), rough=0.8), 600.0, 0.15)
M_CHINA = material('餐具', (0.92, 0.87, 0.77), rough=0.22)
M_SUSAN = material('转盘玻璃', (0.42, 0.44, 0.44), rough=0.05, metallic=0.85)
M_GLASSF = glass_material('玻璃')
M_WAX = (material('蜡烛', (0.52, 0.022, 0.028), emit=0.05 * lv('candles'), emit_rgb=(0.9, 0.05, 0.03), rough=0.40) if RED else       # red pillar candles / champagne-gold ones: never white
         material('蜡烛', (0.78, 0.58, 0.34) if ELEGANT else (0.76, 0.50, 0.21), emit=0.035 * lv('candles'), emit_rgb=(1.0, 0.56, 0.20), rough=0.45))
M_FLAME = material('烛火', (1.0, 0.62, 0.22), emit=60.0 * (0.4 + 0.6 * lv('candles')), emit_rgb=(1.0, 0.56, 0.18))
M_PETALLAMP = material('花瓣灯', (0.80, 0.60, 0.40) if ELEGANT else (0.92, 0.56, 0.18), emit=0.55 * (0.3 + 0.7 * lv('fairy')), emit_rgb=(1.0, 0.84, 0.62) if ELEGANT else (1.0, 0.50, 0.14), rough=0.35)      # amber-gold glass, not white
led_file = 'led_wedding_band_red.png' if RED else ('led_wedding_band_elegant.png' if ELEGANT else 'led_wedding_band.png')
M_LEDIMG = image_material('LED画面', led_file, 1.0, (0.60, 0.08, 0.05) if RED else (0.80, 0.60, 0.34), 0.4, tiled=False)
for n in M_LEDIMG.node_tree.nodes:
    if n.type == 'TEX_IMAGE':
        M_LEDIMG.node_tree.links.new(n.outputs['Color'], M_LEDIMG.node_tree.nodes['Principled BSDF'].inputs['Emission Color'])
        M_LEDIMG.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = lv('led', 0.75)

# ----------------------------------------------------------------------------- small mesh builders
def octa(vs, fs, c, r, sz=1.0):
    i = len(vs); x, y, z = c
    vs += [(x + r, y, z), (x, y + r, z), (x - r, y, z), (x, y - r, z), (x, y, z + r * sz), (x, y, z - r * sz)]
    fs += [(i, i + 1, i + 4), (i + 1, i + 2, i + 4), (i + 2, i + 3, i + 4), (i + 3, i, i + 4), (i + 1, i, i + 5), (i + 2, i + 1, i + 5), (i + 3, i + 2, i + 5), (i, i + 3, i + 5)]

def pipe(pts, r, n=6, side=None):
    """Tube along a polyline of world points; side = a direction square to the path, kept for the whole tube so it does not twist."""
    P = [Vector(p) for p in pts]; vs, fs = [], []
    if side is None: side = (P[-1] - P[0]).normalized().orthogonal()
    side = Vector(side).normalized()
    for i, p in enumerate(P):
        ax = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        t = ax.cross(side); t = t.normalized() if t.length > 1e-6 else ax.orthogonal().normalized()
        s = t.cross(ax)
        vs += [tuple(p + r * (math.cos(2 * math.pi * k / n) * s + math.sin(2 * math.pi * k / n) * t)) for k in range(n)]
    for i in range(len(P) - 1):
        fs += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    return ('mesh', vs, fs)

def tube(cx, cy, z0, z1, r, n=14):
    """Open cylinder wall (a glass candle holder)."""
    vs = [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n), z) for z in (z0, z1) for k in range(n)]
    return ('mesh', vs, [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)])

def ell_mesh(F, c, r, zmin=-1.0, seg=14, rings=8):
    """Ellipsoid (the part whose outward direction has z >= zmin), in a frame."""
    vs, fs = [], []; lo = math.acos(max(-1.0, min(1.0, zmin)))
    for j in range(rings + 1):
        ph = lo * j / rings
        for k in range(seg):
            a = 2 * math.pi * k / seg
            vs.append(F.p(c[0] + r[0] * math.sin(ph) * math.cos(a), c[1] + r[1] * math.sin(ph) * math.sin(a), c[2] + r[2] * math.cos(ph)))
    for j in range(rings):
        for k in range(seg):
            a, b = j * seg + k, j * seg + (k + 1) % seg; fs.append((a, b, b + seg, a + seg))
    return ('mesh', vs, fs)

def petals(vs, fs, n, r0, r1, z0, z1, hw, phase=0.0, cup=0.0, curl=0.0, rows=3, cols=3, ruffle=0.0, notch=0.0):
    """n petals round the Z axis. Each runs from radius r0 / height z0 at its base to r1 / z1 at its tip; hw = half width as an
    angle. cup lifts the side edges, curl rolls the tip down, ruffle waves the edge, notch cuts a heart-shaped tip."""
    for k in range(n):
        a0 = phase + 2 * math.pi * k / n; b = len(vs)
        for j in range(rows):
            v = j / (rows - 1); w = hw * (0.35 + 0.65 * math.sin(math.pi * (0.12 + 0.70 * v)))
            for i in range(cols):
                u = 2 * i / (cols - 1) - 1
                r = (r0 + (r1 - r0) * v) * (1 - 0.18 * u * u * v * v) * (1 - notch * (v ** 3) * (1 - u * u))
                z = z0 + (z1 - z0) * math.sin(v * math.pi / 2) + cup * u * u * (0.3 + 0.7 * v) - curl * v ** 3
                if ruffle: z += ruffle * math.sin(5.0 * u + 3.0 * k) * v
                vs.append((r * math.cos(a0 + u * w), r * math.sin(a0 + u * w), z))
        for j in range(rows - 1):
            for i in range(cols - 1):
                p = b + j * cols + i; fs.append((p, p + 1, p + cols + 1, p + cols))

# ----------------------------------------------------------------------------- flower prototypes (unit size, opening towards +Z)
PROTO = {}
def make_proto(key, vs, fs, mats, split=None):
    """split = index of the first face that takes the second material."""
    me = bpy.data.meshes.new('花_' + key); me.from_pydata(vs, [], fs); me.update()
    for m in mats: me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
        if split is not None and p.index >= split: p.material_index = 1
    # vertex colours: flowers are deeper at the heart and full colour towards the petal tips; everything else stays plain
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); flower = key.split('_')[0] in ('rose', 'peony', 'blossom', 'organza')
    for v in me.vertices:
        t = min(1.0, math.hypot(v.co.x, v.co.y) / 0.5); k_ = ((0.50 if RED else 0.70) + (0.50 if RED else 0.30) * t ** 0.7) if flower else 1.0
        ca.data[v.index].color = (k_, k_ * (0.94 + 0.06 * t) if flower else k_, k_ * (0.90 + 0.10 * t) if flower else k_, 1.0)
    me.color_attributes.active_color = ca
    try: me.color_attributes.render_color_index = 0
    except Exception as e: print('render colour index:', e)
    ob = bpy.data.objects.new('proto_' + key, me); ob.scale = (0.01, 0.01, 0.01); ob.location = (0.0, -1.0, -0.5)
    C_PROTO.objects.link(ob); ob['layer'] = C_PROTO.name; ob['proto'] = key
    PROTO[key] = me

def rose_mesh():
    vs, fs = [], []
    petals(vs, fs, 3, 0.03, 0.10, 0.20, 0.62, 1.25, phase=0.3)
    petals(vs, fs, 3, 0.07, 0.20, 0.14, 0.60, 1.05, phase=1.4)
    petals(vs, fs, 4, 0.11, 0.33, 0.08, 0.52, 0.80, phase=0.2, curl=0.03)
    petals(vs, fs, 5, 0.14, 0.50, 0.02, 0.36, 0.66, phase=0.9, curl=0.08)
    return vs, fs
def peony_mesh():
    vs, fs = [], []
    petals(vs, fs, 4, 0.04, 0.14, 0.15, 0.44, 1.10, phase=0.1)
    petals(vs, fs, 5, 0.08, 0.28, 0.10, 0.42, 0.80, phase=0.7, cup=0.03)
    petals(vs, fs, 6, 0.12, 0.42, 0.05, 0.32, 0.62, phase=0.3, curl=0.05, ruffle=0.02)
    petals(vs, fs, 7, 0.15, 0.52, 0.00, 0.18, 0.50, phase=1.0, curl=0.08, ruffle=0.03)
    return vs, fs
def blossom_mesh():
    vs, fs = [], []
    petals(vs, fs, 5, 0.05, 0.50, 0.06, 0.15, 0.56, cup=0.05, curl=0.02)
    split = len(fs); i = len(vs)
    vs += [(0.075 * math.cos(1.047 * k), 0.075 * math.sin(1.047 * k), 0.10) for k in range(6)] + [(0, 0, 0.17)]
    fs += [(i + k, i + (k + 1) % 6, i + 6) for k in range(6)]
    return vs, fs, split
def gyp_mesh():
    vs, fs = [], []; r = random.Random(3); tips = []
    for k in range(11):
        a, t, h = r.uniform(0, 6.283), r.uniform(0.15, 0.75), r.uniform(0.55, 1.0)
        tips.append((math.cos(a) * t * 0.6, math.sin(a) * t * 0.6, h)); octa(vs, fs, tips[-1], r.uniform(0.05, 0.085))
    split = len(fs)
    for tip in tips:
        pv, pf = pipe([(0, 0, 0), tip], 0.004, 3)[1:]; i = len(vs); vs += pv; fs += [tuple(i + q for q in f) for f in pf]
    return vs, fs, split
def leaf_mesh():
    vs, fs = [], []
    for j in range(5):
        v = j / 4; w = 0.19 * math.sin(math.pi * (0.06 + 0.94 * v)) ** 0.8
        for i in range(3):
            u = i - 1; vs.append((u * w, 0.32 * v * v - 0.035 * abs(u), v - 0.10 * v * v))
    for j in range(4):
        for i in range(2):
            p = j * 3 + i; fs.append((p, p + 1, p + 4, p + 3))
    return vs, fs
def pampas_mesh():
    """A plume: thin barbs leaving a curved spine in three planes."""
    vs, fs = [], []; r = random.Random(5)
    spine = lambda v: Vector((0.20 * v * v, 0.0, v - 0.08 * v * v))
    for plane in range(3):
        ang = plane * math.pi / 3 + 0.2; side = Vector((math.cos(ang), math.sin(ang), 0))
        for k in range(18):
            v = 0.20 + 0.78 * k / 17; w = 0.075 * math.sin(math.pi * (0.1 + 0.85 * v)) ** 0.7 + 0.012
            for sgn in (-1, 1):
                p0, p1 = spine(v), spine(v + 0.03); tip = p0 + side * sgn * w * r.uniform(0.7, 1.2) + Vector((0, 0, 0.10 * r.uniform(0.6, 1.3)))
                i = len(vs); vs += [tuple(p0), tuple(p1), tuple(tip)]; fs.append((i, i + 1, i + 2))
    pv, pf = pipe([tuple(spine(t)) for t in (0, 0.3, 0.6, 0.95)], 0.006, 3)[1:]; i = len(vs); vs += pv; fs += [tuple(i + q for q in f) for f in pf]
    return vs, fs
def organza_mesh():
    vs, fs = [], []
    petals(vs, fs, 7, 0.10, 1.00, 0.00, 0.10, 0.52, cup=0.06, curl=0.10, rows=6, cols=7, ruffle=0.05)
    petals(vs, fs, 6, 0.08, 0.72, 0.06, 0.26, 0.56, phase=0.4, cup=0.08, curl=0.04, rows=6, cols=7, ruffle=0.05)
    petals(vs, fs, 5, 0.05, 0.45, 0.10, 0.36, 0.62, phase=0.9, cup=0.08, rows=5, cols=5, ruffle=0.03)
    petals(vs, fs, 4, 0.03, 0.22, 0.12, 0.36, 0.80, phase=0.2, rows=4, cols=4)
    split = len(fs); r = random.Random(9)
    for k in range(14):
        a, t = r.uniform(0, 6.283), r.uniform(0, 0.07); octa(vs, fs, (t * math.cos(a), t * math.sin(a), r.uniform(0.2, 0.3)), 0.022)
    return vs, fs, split
def lamp_mesh():
    vs, fs = [], []
    petals(vs, fs, 5, 0.10, 1.00, 0.00, 0.20, 0.58, cup=0.10, rows=5, cols=7, notch=0.22)
    octa(vs, fs, (0, 0, 0.08), 0.11)
    return vs, fs

for col in ('ivory', 'cream', 'champ', 'blush', 'peach', 'caramel'): make_proto('rose_' + col, *rose_mesh(), [M_PETAL[col]])
for col, m in (('ivory', 'ivory'), ('nude', 'nude'), ('red', 'peach')): make_proto('peony_' + col, *peony_mesh(), [M_PETAL[m]])
for col, m in (('white', 'white'), ('cream', 'cream')):
    v_, f_, s_ = blossom_mesh(); make_proto('blossom_' + col, v_, f_, [M_PETAL[m], M_CENTRE], split=s_)
v_, f_, s_ = gyp_mesh(); make_proto('gyp', v_, f_, [M_GOLDLEAF, M_PETAL['champ']], split=s_)              # gilded baby's breath
make_proto('leaf_sage', *leaf_mesh(), [M_LEAF_S]); make_proto('leaf_olive', *leaf_mesh(), [M_LEAF_O]); make_proto('leaf_gold', *leaf_mesh(), [M_GOLDLEAF])
make_proto('pampas', *pampas_mesh(), [M_PAMPAS])
make_proto('pearl', sph(0, 0, 0, 0.5, seg=10, rings=6)[1], sph(0, 0, 0, 0.5, seg=10, rings=6)[2], [M_PEARL])
v_, f_, s_ = organza_mesh(); make_proto('organza', v_, f_, [M_ORGANZA, M_CENTRE], split=s_)
make_proto('lamp', *lamp_mesh(), [M_PETALLAMP])
make_proto('bulb', sph(0, 0, 0, 0.5, seg=6, rings=4)[1], sph(0, 0, 0, 0.5, seg=6, rings=4)[2], [M_FAIRY])
v_, f_ = [], []; octa(v_, f_, (0, 0, 0), 0.5, sz=1.5); make_proto('crystal', v_, f_, [M_DROP])
for k_ in ('crystal',): [setattr(p_, 'use_smooth', False) for p_ in PROTO[k_].polygons]

# flower mixes: (prototype, weight, smallest size, largest size); size = diameter of the head in metres
MIX_DENS = {'lush': 0.94, 'pale': 0.96, 'small': 1.6, 'airy': 1.1}     # smaller heads need more of them to cover the same surface
MIXES_RED = {
    'lush': [('rose_peach', 20, .10, .14), ('rose_caramel', 9, .095, .13), ('peony_red', 8, .15, .20), ('rose_champ', 12, .095, .13), ('rose_cream', 10, .10, .14),
             ('rose_blush', 9, .095, .125), ('rose_ivory', 6, .10, .14), ('peony_nude', 6, .15, .19), ('peony_ivory', 4, .15, .20), ('blossom_cream', 4, .085, .115),
             ('blossom_white', 2, .085, .12), ('gyp', 2, .14, .22), ('leaf_gold', 5, .11, .17), ('leaf_sage', 1, .10, .16)],
    'pale': [('rose_peach', 16, .10, .14), ('peony_red', 8, .15, .19), ('rose_cream', 16, .10, .135), ('rose_champ', 14, .095, .13), ('rose_ivory', 12, .10, .14),
             ('rose_blush', 8, .095, .125), ('peony_ivory', 6, .15, .19), ('blossom_white', 6, .085, .12), ('gyp', 3, .14, .20), ('leaf_gold', 4, .10, .15)],
    'small': [('rose_peach', 18, .065, .09), ('rose_caramel', 7, .06, .08), ('peony_red', 5, .10, .13), ('rose_champ', 14, .065, .09), ('rose_cream', 12, .07, .09),
              ('rose_blush', 8, .065, .085), ('rose_ivory', 8, .07, .095), ('blossom_white', 6, .06, .085), ('peony_ivory', 4, .10, .13), ('gyp', 3, .10, .15),
              ('leaf_gold', 4, .075, .11)],
    'airy': [('gyp', 20, .16, .26), ('blossom_white', 26, .06, .09), ('blossom_cream', 12, .06, .09), ('rose_blush', 14, .07, .09), ('rose_peach', 14, .065, .085),
             ('leaf_gold', 6, .08, .12)],
}
MIXES = MIXES_RED if RED else {      # champagne: tonal, with a little caramel and bronze for depth
    'lush': [('rose_ivory', 15, .10, .14), ('rose_cream', 14, .10, .14), ('rose_champ', 13, .095, .13), ('rose_blush', 9, .095, .125), ('rose_peach', 6, .10, .14),
             ('rose_caramel', 4, .095, .13), ('peony_nude', 9, .15, .19), ('peony_ivory', 8, .15, .20), ('peony_red', 2, .15, .20), ('blossom_cream', 5, .085, .115),
             ('blossom_white', 4, .085, .12), ('gyp', 3, .14, .22), ('leaf_gold', 5, .11, .17), ('leaf_sage', 1, .10, .16)],
    'pale': [('rose_ivory', 18, .10, .14), ('rose_cream', 18, .10, .135), ('rose_champ', 14, .095, .13), ('rose_blush', 8, .095, .125), ('rose_peach', 7, .10, .14),
             ('peony_ivory', 9, .15, .19), ('peony_red', 3, .15, .19), ('blossom_white', 6, .085, .12), ('gyp', 4, .14, .20), ('leaf_gold', 4, .10, .15)],
    'small': [('rose_champ', 14, .065, .09), ('rose_cream', 14, .07, .09), ('rose_ivory', 15, .07, .095), ('rose_blush', 8, .065, .085), ('rose_peach', 5, .065, .09),
              ('rose_caramel', 4, .06, .08), ('blossom_white', 7, .06, .085), ('peony_ivory', 6, .10, .13), ('peony_red', 2, .10, .13), ('gyp', 4, .10, .15),
              ('leaf_gold', 4, .075, .11)],
    'airy': [('gyp', 22, .16, .26), ('blossom_white', 26, .06, .09), ('blossom_cream', 14, .06, .09), ('rose_blush', 12, .07, .09), ('rose_ivory', 10, .07, .09),
             ('leaf_gold', 6, .08, .12)],
}
def pick(mix):
    items = MIXES[mix]; t = rng.uniform(0, sum(i[1] for i in items))
    for key, w, s0, s1 in items:
        t -= w
        if t <= 0: return key, s0, s1
    return items[-1][0], items[-1][2], items[-1][3]

INST = []          # every flower head / pearl: (prototype, position, direction it faces, size, spin, group)
GROUP = ['']       # current group; a group becomes its own collection (the centre piece of the photo area can be hidden on its own)
PARTS = {}
def part(name): return PARTS.setdefault(name, [])
def put(key, pos, nrm, size, spin=None):
    nrm = Vector(nrm); nrm = nrm.normalized() if nrm.length > 1e-6 else Vector((0, 0, 1))
    INST.append((key, Vector(pos), nrm, size, rng.uniform(0, 6.283) if spin is None else spin, GROUP[0]))

def floral(F, c, r, zmin=-0.3, dens=1.0, mix='lush', front=None, body=True):
    """Flowers packed over an ellipsoid: c = centre (u, d, z), r = radii (u, d, z). Only the part whose outward direction has
    z >= zmin gets flowers (zmin 0 = a dome standing on c), and with front only the side towards the viewer (d >= front)."""
    ru, rd, rz = r
    area = 4 * math.pi * (((ru * rd) ** 1.6 + (ru * rz) ** 1.6 + (rd * rz) ** 1.6) / 3) ** 0.625
    # heads are spread evenly (a spiral of points over the whole ellipsoid, each nudged a little), then the part that is not
    # wanted is left out: purely random points left bald patches where the body showed through
    N = max(6, int(area * 175 * dens * MIX_DENS[mix])); off = rng.uniform(0, 6.283); jit_ = 0.42 * math.sqrt(4 * math.pi / N)
    for i in range(N):
        z = 1 - 2 * (i + 0.5) / N; q = math.sqrt(max(0.0, 1 - z * z)); a = off + 2.399963 * i
        x, y, z = q * math.cos(a) + rng.gauss(0, jit_), q * math.sin(a) + rng.gauss(0, jit_), z + rng.gauss(0, jit_)
        l = math.sqrt(x * x + y * y + z * z) or 1.0; x, y, z = x / l, y / l, z / l
        if z < zmin or (front is not None and y < front): continue
        key, s0, s1 = pick(mix); k = 1.0 + rng.uniform(-0.10, 0.05); jit = 0.9 if key.startswith('leaf') else 0.35
        nrm = F.n(x / ru, y / rd, z / rz).normalized() + jit * Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        put(key, F.p(c[0] + x * ru * k, c[1] + y * rd * k, c[2] + z * rz * k), nrm, rng.uniform(s0, s1))
    if body: part('body').append(ell_mesh(F, c, (ru * 0.86, rd * 0.86, rz * 0.86), zmin=max(-1.0, zmin - 0.15)))

def sprays(F, c, n, length, up=(0, 0, 1), spread=0.4, key='blossom_white', size=0.06):
    """Tall thin stems with small flowers up their top half (delphinium, orchid sprays): the airy outline of an arrangement."""
    for _ in range(n):
        v = (Vector(up).normalized() + spread * Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.2, 0.5)))).normalized()
        L = length * rng.uniform(0.7, 1.15); bend = Vector((v.x, v.y, -0.25)) * 0.22
        at = lambda t: Vector(c) + v * L * t + bend * L * t * t
        part('stems').append(pipe([F.p(*at(t)) for t in (0, 0.35, 0.7, 1.0)], 0.0035, 3))
        m = max(4, int(L / 0.045)); bud = rng.choice(('blossom_white', 'blossom_cream', 'rose_peach', 'rose_blush')) if key == 'blossom_white' else key
        for i in range(m):
            t = 0.4 + 0.6 * i / (m - 1); side = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.8)))
            put(bud, F.p(*at(t)), F.n(*(v * 0.4 + side)), size * (1.2 - 0.6 * t) * rng.uniform(0.8, 1.2))

def plumes(F, c, n, length, up=(0, 0, 1), spread=0.45):
    for _ in range(n):
        v = Vector(up).normalized() + spread * Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.6)))
        put('pampas', F.p(*c), F.n(*v), length * rng.uniform(0.75, 1.15))

def garland(F, a, b, sag, d, size=0.05, dsag=0.0, key='pearl'):
    """String of pearls hanging between a = (u, z) and b = (u, z); sag = how far the middle hangs below the straight line."""
    pts = []
    for i in range(121):
        t = i / 120; q = 4 * t * (1 - t)
        pts.append(Vector((a[0] + (b[0] - a[0]) * t, d + dsag * q, a[1] + (b[1] - a[1]) * t - sag * q)))
    acc, nxt = 0.0, 0.0
    for i in range(1, len(pts)):
        seg = (pts[i] - pts[i - 1]).length
        while seg > 0 and nxt <= acc + seg:
            put(key, F.p(*pts[i - 1].lerp(pts[i], (nxt - acc) / seg)), (0, 0, 1), size, spin=0.0); nxt += size * 0.97
        acc += seg

def bulbs(F, pts, step=0.085, size=(0.018, 0.026)):
    """A string of fairy lights along a polyline of frame points (u, d, z)."""
    P = [Vector(p) for p in pts]; acc, nxt = 0.0, rng.uniform(0, step)
    for i in range(1, len(P)):
        seg = (P[i] - P[i - 1]).length
        while seg > 0 and nxt <= acc + seg:
            put('bulb', F.p(*P[i - 1].lerp(P[i], (nxt - acc) / seg)), (0, 0, 1), rng.uniform(*size), spin=0.0); nxt += step * rng.uniform(0.85, 1.15)
        acc += seg

def sheet(F, u0, u1, z0, z1, d=0.0, amp=0.035, pitch=0.16, flare=0.0):
    """Pleated fabric hanging in the plane d; flare makes the folds deeper towards the floor."""
    n = max(8, int(abs(u1 - u0) / 0.02)); k = 2 * math.pi / pitch; rows = 5 if flare else 1; ph = rng.uniform(0, 6.28)
    vs, fs = [], []
    for j in range(rows + 1):
        t = j / rows; a = amp * (1 + flare * t * t)
        for i in range(n + 1):
            u = u0 + (u1 - u0) * i / n
            vs.append(F.p(u, d + a * math.sin(k * u + ph) + 0.35 * a * math.sin(2.3 * k * u + 1.3 * ph), z1 + (z0 - z1) * t))
    for j in range(rows):
        for i in range(n):
            p = j * (n + 1) + i; fs.append((p, p + 1, p + n + 2, p + n + 1))
    return ('mesh', vs, fs)

def tieback(F, ua, ub, ztop, tie, d=0.12, sag=0.34, pitch=0.13, amp=0.058, bulge=0.10, NT=16):
    """Curtain panel hung along the top from ua to ub and gathered to the point tie = (u, z): every fold runs from the rail to the
    tie and hangs below the straight line, more the further it has to travel, which gives the scooped lower edge."""
    ut, zt = tie; n = max(10, int(abs(ub - ua) / 0.02)); k = 2 * math.pi / pitch; ph = rng.uniform(0, 6.28)
    far = max(abs(ua - ut), abs(ub - ut), 0.01); vs, fs = [], []
    for j in range(NT + 1):
        t = 0.985 * j / NT; q = 4 * t * (1 - t)
        for i in range(n + 1):
            u0 = ua + (ub - ua) * i / n; run = abs(u0 - ut)
            vs.append(F.p(u0 + (ut - u0) * t, d + bulge * math.sin(math.pi * t) * run / far + amp * (1 - 0.55 * t) * math.sin(k * u0 + ph),
                          ztop + (zt - ztop) * t - sag * run * q))
    for j in range(NT):
        for i in range(n):
            p = j * (n + 1) + i; fs.append((p, p + 1, p + n + 2, p + n + 1))
    return ('mesh', vs, fs)

def skirt(loop, n, z_top, z_bot, flare=0.05, waves=18, wamp=0.035, rows=6):
    """Cloth hanging from a table edge to the floor. loop(s), s in 0..1 -> (x, y, nx, ny): edge point and outward direction."""
    vs, fs = [], []; ph = rng.uniform(0, 6.28)
    for j in range(rows + 1):
        t = j / rows
        for i in range(n):
            s = i / n; x, y, nx, ny = loop(s)
            off = flare * t + wamp * (t ** 0.8) * (1 + math.sin(2 * math.pi * waves * s + ph) + 0.4 * math.sin(2 * math.pi * waves * 2.3 * s + 2 * ph))
            vs.append((x + nx * off, y + ny * off, z_top + (z_bot - z_top) * t))
    for j in range(rows):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n; fs.append((a, b, b + n, a + n))
    return ('mesh', vs, fs)

def candle(x, y, z0, h, glass=True):
    part('wax').append(cyl(x, y, z0, z0 + h * 0.72, 0.022, 10))
    vs, fs = [], []; octa(vs, fs, (x, y, z0 + h * 0.72 + 0.024), 0.008, sz=2.6); part('flame').append(('mesh', vs, fs))
    if glass: part('glass').append(tube(x, y, z0, z0 + h, 0.05, 14))

def spot(name, pos, target, power, angle, blend=0.6, rgb=None, radius=0.06):
    if power <= 0: return None
    ld = bpy.data.lights.new(name, 'SPOT'); ld.energy = power; ld.color = rgb or WARM; ld.spot_size = math.radians(angle); ld.spot_blend = blend; ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld); ob.location = pos
    ob.rotation_euler = (Vector(target) - Vector(pos)).normalized().to_track_quat('-Z', 'Y').to_euler(); C_WLIT.objects.link(ob)
    return ob

def glow(name, pos, power, rgb=(1.0, 0.78, 0.52), radius=0.08):
    if power <= 0: return None
    ld = bpy.data.lights.new(name, 'POINT'); ld.energy = power; ld.color = rgb; ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld); ob.location = pos; C_WLIT.objects.link(ob); return ob

FONTS = {}
def text3d(name, body, F, u, d, z, size, mat, file, extrude=0.005, shear=0.0, spacing=1.0, weight=0.0):
    """Raised lettering standing in a frame's wall plane, centred on u, baseline at z. Fonts are the Mac's own."""
    if '--notext' in argv: return None          # names and monogram left out (pictures that go to an outside image service)
    if file not in FONTS:
        try: FONTS[file] = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/' + file)
        except Exception as e: print('font missing:', file, e); FONTS[file] = None
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = 'CENTER'; cu.shear = shear
    cu.space_character = spacing; cu.resolution_u = 4; cu.offset = weight
    if FONTS[file]: cu.font = FONTS[file]
    ob = bpy.data.objects.new(name + '_曲线', cu); scene.collection.objects.link(ob)
    M = Matrix(((F.u[0], 0, F.d[0], 0), (F.u[1], 0, F.d[1], 0), (0, 1, 0, 0), (0, 0, 0, 1))); M.translation = Vector(F.p(u, d, z)); ob.matrix_world = M
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob, do_unlink=True)
    mo = bpy.data.objects.new(name, me); mo.matrix_world = M; C_WED.objects.link(mo); me.materials.clear(); me.materials.append(mat); mo['layer'] = C_WED.name
    return mo

# ============================================================================= hall: stage, LED, T-stage
image_quad('LED画面', (-LED_W / 2, -0.152, LED_Z0), (LED_W / 2, -0.152, LED_Z0), (LED_W / 2, -0.152, LED_Z0 + LED_H), (-LED_W / 2, -0.152, LED_Z0 + LED_H), M_LEDIMG, C_WED)
END_D = STAGE_D + TSTAGE_L                                       # far end of the T-stage, measured from the stage wall
part('tstage').extend([FH.box(-TSTAGE_W / 2, STAGE_D, 0, TSTAGE_W / 2, END_D, TS_H), FH.box(-TSTAGE_W / 2, STAGE_D, TS_H, TSTAGE_W / 2, STAGE_D + 0.32, 0.25)])
for s in (-1, 1): part('goldline').append(FH.box(s * 0.84 - 0.015, STAGE_D + 0.47, TS_H, s * 0.84 + 0.015, END_D - 0.16, TS_H + 0.009))
part('goldline').append(FH.box(-0.855, END_D - 0.19, TS_H, 0.855, END_D - 0.16, TS_H + 0.009))
# a damask carpet (champagne gold; red in the red scheme) runs the length of the glossy runway, between the two gold lines, and up the step
part('carpet').extend([FH.box(-0.825, STAGE_D + 0.32, TS_H, 0.825, END_D - 0.19, TS_H + 0.007), FH.box(-0.825, STAGE_D, 0.25, 0.825, STAGE_D + 0.32, 0.257)])
part('carpet').extend([FH.box(-STAGE_W / 2, 0, STAGE_H, STAGE_W / 2, STAGE_D + 0.012, STAGE_H + 0.012),
                       FH.box(-STAGE_W / 2, STAGE_D, 0, -TSTAGE_W / 2, STAGE_D + 0.012, STAGE_H), FH.box(TSTAGE_W / 2, STAGE_D, 0, STAGE_W / 2, STAGE_D + 0.012, STAGE_H)])
part('carpet').append(FH.box(-TSTAGE_W / 2, END_D, 0, TSTAGE_W / 2, -AISLE_END + 0.8, 0.012))            # aisle runner from the T-stage to the arch
for s in (-1, 1): part('goldline').append(FH.box(s * 0.88 - 0.012, END_D + 0.1, 0.012, s * 0.88 + 0.012, -AISLE_END + 0.7, 0.014))

# ivory panels and pleated drapes either side of the LED wall (they also hide the louvred cupboards and the loudspeakers)
for s in (-1, 1):
    part('panel').append(FH.box(s * (LED_W / 2 + 0.05), 0.0, STAGE_H, s * 4.36, 0.20, 3.44))
    part('drape').append(sheet(FH, s * 4.36, s * 6.93, 0.02, 3.42, d=0.52, amp=0.05, pitch=0.21))
    part('gold').append(FH.box(s * 4.32, 0.49, 3.42, s * 6.96, 0.55, 3.46))

# stage: one large arrangement on the left, a tall slim one climbing the right edge of the screen, beds along the stage front
part('gold').extend([FH.cyl(-3.55, 0.95, STAGE_H, STAGE_H + 1.25, 0.03, 10), FH.cyl(-3.55, 0.95, STAGE_H, STAGE_H + 0.03, 0.25, 20)])
floral(FH, (-3.55, 0.95, 2.20), (0.78, 0.60, 0.80))
floral(FH, (-2.95, 1.05, 1.62), (0.46, 0.42, 0.46)); floral(FH, (-3.85, 1.00, 1.30), (0.38, 0.38, 0.55))
plumes(FH, (-3.95, 0.85, 2.45), 7, 0.95, up=(-0.55, 0.1, 1)); plumes(FH, (-3.1, 0.9, 2.75), 4, 0.8, up=(0.2, 0.1, 1))
sprays(FH, (-3.45, 0.95, 2.75), 9, 0.80, up=(0.05, 0.1, 1), spread=0.5); sprays(FH, (-2.75, 1.05, 1.75), 5, 0.6, up=(0.7, 0.3, 0.6))
for i, (u, z, r) in enumerate(((3.80, 0.75, 0.42), (3.72, 1.35, 0.36), (3.62, 1.90, 0.38), (3.70, 2.45, 0.34), (3.82, 2.95, 0.30))):
    floral(FH, (u, 0.85, z), (r, r * 0.9, r * 1.15), zmin=-0.6 if i else 0.0)
part('gold').append(FH.cyl(3.72, 0.85, STAGE_H, 2.9, 0.025, 10))
plumes(FH, (3.9, 0.8, 3.0), 5, 0.75, up=(0.5, 0.1, 1)); sprays(FH, (3.65, 0.85, 3.1), 7, 0.65, up=(-0.35, 0.1, 1), spread=0.5)
sprays(FH, (3.4, 0.9, 2.0), 5, 0.6, up=(-0.8, 0.3, 0.5))
for s in (-1, 1):
    u = 1.45
    while u < 4.15:
        floral(FH, (s * u, 1.70 + rng.uniform(-0.05, 0.05), STAGE_H), (0.42, 0.30, rng.uniform(0.34, 0.62) + (0.25 if u > 3.2 else 0.0)), zmin=0.02)
        if rng.random() < 0.6: sprays(FH, (s * u, 1.65, STAGE_H + 0.35), 3, 0.5, up=(0, 0.1, 1))
        u += 0.62
put('organza', FH.p(-2.55, 1.62, 1.18), FH.n(0.25, 1, 0.35), 0.36); put('organza', FH.p(3.05, 1.80, 0.98), FH.n(-0.2, 1, 0.5), 0.30)

# flower borders along both sides of the T-stage: high by the stage, a low swell in the middle, full again at the far end
def tstage_h(d):
    t = (d - STAGE_D) / TSTAGE_L
    return 0.48 + 0.34 * max(0.0, 1 - t / 0.22) + 0.09 * math.sin(7.0 * t) + 0.16 * max(0.0, (t - 0.82) / 0.18)
for s in (-1, 1):
    d = STAGE_D + 0.42
    while d < END_D - 0.05:
        h = tstage_h(d) * rng.uniform(0.9, 1.12)
        floral(FH, (s * (1.33 + rng.uniform(-0.03, 0.03)), d, 0.0), (0.30, 0.40, h), zmin=0.02)
        if rng.random() < 0.45: sprays(FH, (s * 1.36, d, h * 0.8), 3, 0.45, up=(s * 0.3, 0, 1))
        d += 0.60
    # the big arrangements at the far end, with a petal lamp rising out of each
    floral(FH, (s * 1.64, END_D + 0.85, 0.0), (0.60, 0.70, 0.95), zmin=0.02)
    floral(FH, (s * 1.28, END_D + 0.30, 0.0), (0.30, 0.42, 0.62), zmin=0.02); floral(FH, (s * 1.72, END_D + 1.50, 0.0), (0.42, 0.36, 0.40), zmin=0.02)
    floral(FH, (s * 1.95, END_D + 0.55, 0.0), (0.32, 0.36, 0.52), zmin=0.02, mix='airy', body=False)
    plumes(FH, (s * 1.85, END_D + 0.8, 0.75), 6, 0.9, up=(s * 0.6, 0.3, 1)); sprays(FH, (s * 1.6, END_D + 0.8, 0.85), 7, 0.7, up=(s * 0.2, 0.2, 1), spread=0.5)
    put('organza', FH.p(s * 1.30, END_D + 1.42, 0.50), FH.n(-s * 0.5, 1, 0.6), 0.27)
    for du, dd, h in ((0.0, 0.0, 0.52), (0.13, 0.15, 0.36), (-0.02, 0.30, 0.24)):                       # pillar candles on the aisle carpet, in front of the end arrangement
        c = FH.p(s * ((0.94 + 0.4 * abs(du)) if LAYOUT == 'airy' else (0.84 - du)), END_D + 0.95 + dd, 0); candle(c[0], c[1], 0.012, h)   # airy: at the runner edge, the step stays clear
    # petal lamps (far end and beside the stage) and flower balls on stands in the gaps between the table rows
    for (u, d, h, r) in ((1.78, END_D + 0.95, 2.05, 0.42), (2.02, 3.10, 1.90, 0.38)):
        c = FH.p(s * u, d, 0); part('goldtube').append(pipe([(c[0], c[1], 0.0), (c[0] + s * 0.03, c[1], h * 0.6), (c[0], c[1] - 0.04, h)], 0.012, 6))
        part('gold').append(cyl(c[0], c[1], 0.0, 0.02, 0.16, 16))
        put('lamp', (c[0], c[1] - 0.05, h), FH.n(-s * 0.15, 1, 0.22), r, spin=0.3)
        glow('花瓣灯光', (c[0], c[1] - 0.35, h - 0.25), 7 * lv('fairy'), rgb=(1.0, 0.82, 0.60) if ELEGANT else (1.0, 0.62, 0.28))
    for d in ((7.4,) if LAYOUT == 'airy' else (6.25, 9.55)):          # in the gaps between the inner tables
        c = FH.p(s * 1.86, d, 0); part('gold').extend([cyl(c[0], c[1], 0.0, 1.05, 0.02, 10), cyl(c[0], c[1], 0.0, 0.02, 0.17, 16)])
        floral(FH, (s * 1.86, d, 1.36), (0.36, 0.36, 0.36), zmin=-1.0, mix='pale', dens=1.3)
    # rear half of the aisle: low arrangements with candles, alternating with single lanterns
    for i, d in enumerate((14.5, 16.15, 17.8, 19.45, 21.1)):
        c = FH.p(s * 1.30, d, 0)
        if i % 2:
            floral(FH, (s * 1.30, d, 0.0), (0.27, 0.36, 0.42), zmin=0.02); sprays(FH, (s * 1.30, d, 0.35), 3, 0.45)
            for k, (dx, h) in enumerate(((-0.08, 0.50), (0.10, 0.34), (0.02, 0.22))): candle(c[0] - s * 0.34 + dx * 0.5, c[1] + (k - 1) * 0.16, 0.012, h)
        else:
            floral(FH, (s * 1.30, d, 0.0), (0.18, 0.22, 0.22), zmin=0.02, mix='small')
            candle(c[0] - s * 0.05, c[1] + 0.27, 0.012, 0.42); candle(c[0], c[1] - 0.27, 0.012, 0.28)

# ----------------------------------------------------------------------------- over the runway: a river of fairy lights, hanging flower rings
# The flat strip of ceiling between the two rows of coffers runs from the stage to the arch: seven strings of warm fairy lights
# hang along it in staggered scallops, with short drops over the runway.
SKY_Z, SPAN = H_SOF - 0.05, 1.45
GROUP[0] = SKY_INST
RINGS = ((4.25, 3.08, 0.55), (6.35, 2.98, 0.78), (8.45, 3.08, 0.55))       # flower rings: distance from the stage wall, height of the hoop, radius
for i in range(7):
    u = -0.78 + 0.26 * i; d = 2.35 + (SPAN / 2 if i % 2 else 0.0); pts = []
    while d < 22.6:
        sag = rng.uniform(0.16, 0.30)
        pts += [(u + 0.03 * math.sin(3 * d + i), d + SPAN * k / 8, SKY_Z - sag * 4 * (k / 8) * (1 - k / 8)) for k in range(8)]
        d += SPAN
    bulbs(FH, pts)
for _ in range(64):
    u, d = rng.uniform(-0.85, 0.85), rng.uniform(STAGE_D + 0.4, END_D + 0.5)
    if any((d - rd) ** 2 + u * u < (rr + 0.14) ** 2 for rd, rz, rr in RINGS): continue
    bulbs(FH, [(u, d, SKY_Z), (u, d, SKY_Z - rng.uniform(0.22, 0.72))], step=0.075)

def flower_ring(d, z, R):
    """A hanging ring: gold hoop with flowers along it, crystal strands below in three circles (short outside, long in the middle, like a
    chandelier) with small lights among them, hung on three thin rods."""
    circle = lambda r, n=40: [FH.p(r * math.cos(2 * math.pi * k / n), d + r * math.sin(2 * math.pi * k / n), z) for k in range(n + 1)]
    part('skytube').append(pipe(circle(R), 0.016, 6, side=(0, 0, 1)))
    for r in (R * 0.62, R * 0.28): part('skytube').append(pipe(circle(r, 28), 0.007, 5, side=(0, 0, 1)))
    for k in range(3):
        a = 1.047 * k + 0.3; part('skytube').append(pipe([FH.p(R * math.cos(a), d + R * math.sin(a), z), FH.p(-R * math.cos(a), d - R * math.sin(a), z)], 0.006, 5, side=(0, 0, 1)))
        a = 2.094 * k + 0.6; x, y, _ = FH.p(R * math.cos(a), d + R * math.sin(a), 0); part('skyrod').append(cyl(x, y, z, H_SOF, 0.005, 6))
    n = max(8, int(2 * math.pi * R / 0.25))
    for k in range(n):
        a = 2 * math.pi * (k + rng.uniform(-0.2, 0.2)) / n; r = rng.uniform(0.13, 0.18) * (1.15 if R > 0.7 else 1.0)
        floral(FH, (R * math.cos(a), d + R * math.sin(a), z + 0.05), (r * 1.1, r * 1.1, r * 0.95), zmin=-1.0, mix='small', dens=1.55)
        if rng.random() < 0.5: sprays(FH, (R * math.cos(a), d + R * math.sin(a), z - 0.05), 2, 0.34, up=(math.cos(a) * 0.5, math.sin(a) * 0.5, -1), spread=0.3, size=0.04)
    for rr, pitch, l0, l1 in ((R, 0.085, 0.14, 0.28), (R * 0.62, 0.10, 0.26, 0.40), (R * 0.28, 0.10, 0.38, 0.50)):
        m = max(5, int(2 * math.pi * rr / pitch))
        for k in range(m):
            a = 2 * math.pi * k / m; ln = rng.uniform(l0, l1); top = z - 0.10 if rr == R else z - 0.01
            garland(FH, (rr * math.cos(a), top), (rr * math.cos(a), top - ln), 0.0, d + rr * math.sin(a), size=0.026, key='crystal')
            if k % 3 == 0: put('bulb', FH.p(rr * math.cos(a) * 0.95, d + rr * math.sin(a) * 0.95, top - ln * rng.uniform(0.15, 0.9)), (0, 0, 1), 0.022, spin=0.0)
    c = FH.p(0, d, 0); glow('吊花水晶灯光', (c[0], c[1], z - 0.42), 34 * lv('fairy'), radius=0.10)
for rd, rz, rr in RINGS: flower_ring(rd, rz, rr)
GROUP[0] = ''

# star curtains: fairy-light strings hanging in front of the drapes either side of the LED wall
for s in (-1, 1):
    u = 4.46
    while u < 6.90:
        bulbs(FH, [(s * u, 0.61 + rng.uniform(-0.01, 0.01), 3.38), (s * u, 0.61, rng.uniform(0.45, 1.05))], step=0.105)
        u += 0.15
    glow('星光幕光', FH.p(s * 5.65, 1.3, 1.9), 30 * lv('fairy'), radius=0.5)

# arch where the aisle starts: two round-topped gold hoops, flowers climbing the left side and over the top, a smaller group on the right
AD = -AISLE_END
for dd in (0.0, 0.5):
    pts = [FH.p(-1.6, AD + dd, 0.0), FH.p(-1.6, AD + dd, 1.75)] + [FH.p(-1.6 * math.cos(math.pi * k / 16), AD + dd, 1.75 + 1.6 * math.sin(math.pi * k / 16)) for k in range(1, 16)]
    pts += [FH.p(1.6, AD + dd, 1.75), FH.p(1.6, AD + dd, 0.0)]
    part('goldtube').append(pipe(pts, 0.03, 8, side=(0, 1, 0)))
    if dd: bulbs(FH, [FH_INV(p) for p in pts[1:-1]], step=0.07)                                           # fairy lights wound along the front hoop
for k in range(12):
    a = math.pi * (1.0 - 0.72 * k / 11); r = 0.38 - 0.012 * k
    floral(FH, (1.6 * math.cos(a), AD + 0.25, 1.75 + 1.6 * math.sin(a)), (r, 0.36, r), zmin=-1.0, dens=0.9)
for z, r in ((0.0, 0.50), (0.55, 0.42), (1.1, 0.38)): floral(FH, (-1.6, AD + 0.25, z), (r, 0.42, 0.5), zmin=-0.2 if z else 0.02)
floral(FH, (1.6, AD + 0.25, 0.0), (0.48, 0.42, 0.62), zmin=0.02); floral(FH, (1.62, AD + 0.25, 0.75), (0.30, 0.30, 0.40), zmin=-0.3)
plumes(FH, (-1.75, AD + 0.25, 2.3), 6, 0.9, up=(-0.8, 0, 0.8)); plumes(FH, (0.3, AD + 0.25, 3.4), 4, 0.7, up=(0.6, 0, 0.8))
sprays(FH, (-0.9, AD + 0.25, 3.2), 7, 0.6, up=(-0.2, 0, 1), spread=0.6); sprays(FH, (1.6, AD + 0.25, 1.0), 5, 0.7, up=(0.3, 0, 1))
for u, ln in ((-1.15, 0.9), (-0.8, 0.55), (-0.45, 0.75), (-0.1, 0.4), (0.3, 0.6)):                      # pearl strands hanging from the top of the arch
    z = 1.75 + math.sqrt(max(0.0, 1.6 ** 2 - u ** 2)) - 0.3; garland(FH, (u, z), (u, z - ln), 0.0, AD + 0.25, size=0.035)

# ============================================================================= hall: banquet tables
def lbox(cx, cy, ang, lx, ly, sx, sy, z0, z1):
    """Box sx by sy at the local offset (lx across, ly forwards) of something standing at (cx, cy) and facing ang."""
    c, s = math.cos(ang), math.sin(ang)
    return rbox(cx + lx * c - ly * s, cy + lx * s + ly * c, z0, z1, sx, sy, ang)

def chiavari(cx, cy, ang):
    g = part('chair')
    for lx in (-0.185, 0.185):
        g.append(lbox(cx, cy, ang, lx, 0.185, 0.03, 0.03, 0, 0.44)); g.append(lbox(cx, cy, ang, lx, -0.185, 0.03, 0.03, 0, 0.90))
        g.append(lbox(cx, cy, ang, lx, 0, 0.018, 0.34, 0.17, 0.19))
    g.append(lbox(cx, cy, ang, 0, 0, 0.40, 0.40, 0.42, 0.45)); g.append(lbox(cx, cy, ang, 0, -0.185, 0.40, 0.03, 0.865, 0.90))
    g.append(lbox(cx, cy, ang, 0, -0.185, 0.36, 0.02, 0.60, 0.62)); g.append(lbox(cx, cy, ang, 0, 0.185, 0.36, 0.018, 0.17, 0.19))
    for lx in (-0.11, -0.055, 0, 0.055, 0.11): g.append(lbox(cx, cy, ang, lx, -0.185, 0.014, 0.014, 0.62, 0.865))
    part('cushion').append(lbox(cx, cy, ang, 0, 0.005, 0.38, 0.38, 0.45, 0.50))

TOP = 0.76
for tx, ty in TABLES:
    if True:
        part('clothtop').append(cyl(tx, ty, TOP - 0.02, TOP, 0.915, 48))
        part('cloth').append(skirt(lambda s, tx=tx, ty=ty: (tx + 0.915 * math.cos(6.2832 * s), ty + 0.915 * math.sin(6.2832 * s), math.cos(6.2832 * s), math.sin(6.2832 * s)),
                                   120, TOP - 0.004, 0.01, flare=0.03, waves=rng.choice((16, 17, 19)), wamp=0.03))
        part('susan').append(cyl(tx, ty, TOP, TOP + 0.014, 0.45, 32))
        # tall centrepiece: a flower dome on a slim gold stand, candles round its foot
        part('gold').extend([cyl(tx, ty, TOP + 0.014, TOP + 0.03, 0.11, 16), cyl(tx, ty, TOP + 0.03, 1.40, 0.012, 8), cyl(tx, ty, 1.40, 1.43, 0.10, 12)])
        floral(FH, (tx, -ty, 1.62), (0.28, 0.28, 0.23), zmin=-1.0, mix='small', dens=1.5)
        sprays(FH, (tx, -ty, 1.70), 4, 0.32, spread=0.9, size=0.045)
        off = rng.uniform(0, 0.6)
        for k in range(3): a = off + 2.094 * k; candle(tx + 0.25 * math.cos(a), ty + 0.25 * math.sin(a), TOP + 0.014, (0.16, 0.11, 0.20)[k])
        for k in range(10):
            a = 2 * math.pi * k / 10 + off; ca, sa = math.cos(a), math.sin(a)
            chiavari(tx + 1.02 * ca, ty + 1.02 * sa, a + math.pi / 2)
            part('charger').append(cyl(tx + 0.68 * ca, ty + 0.68 * sa, TOP, TOP + 0.007, 0.155, 20))
            part('china').append(cyl(tx + 0.68 * ca, ty + 0.68 * sa, TOP + 0.007, TOP + 0.017, 0.118, 20))
            part('napkin').append(rbox(tx + 0.68 * ca, ty + 0.68 * sa, TOP + 0.017, TOP + 0.034, 0.055, 0.17, a + math.pi / 2))
            fb = a - 0.21; fx_, fy_ = tx + 0.50 * math.cos(fb), ty + 0.50 * math.sin(fb)                    # a small favour box with a gold ribbon at every place
            part('favor').append(rbox(fx_, fy_, TOP + 0.001, TOP + 0.052, 0.064, 0.064, fb))
            part('goldline').extend([rbox(fx_, fy_, TOP + 0.001, TOP + 0.0535, 0.066, 0.011, fb), rbox(fx_, fy_, TOP + 0.001, TOP + 0.0535, 0.011, 0.066, fb)])
            vs_, fs_ = [], []; octa(vs_, fs_, (fx_, fy_, TOP + 0.062), 0.016, sz=0.6); part('goldknot').append(('mesh', vs_, fs_))
            b = a + 0.20; part('glass').append(tube(tx + 0.50 * math.cos(b), ty + 0.50 * math.sin(b), TOP + 0.002, TOP + 0.16, 0.032, 10))

# ============================================================================= foyer: photo area 3 x 5 m (refs/ref_photo_area.jpg)
PW, PH = PHOTO_W, PHOTO_H
part('tstage').append(FP.box(0, 0, 0, PW, PHOTO_D, PZ))                                                  # glossy platform
part('panel').append(FP.box(-0.02, 0.02, PZ, PW + 0.02, 0.22, PZ + PH + 0.03))                           # the backdrop's box, closed at the sides
part('drapeback').append(sheet(FP, 0.0, PW, PZ, PZ + PH, d=0.27, amp=0.045, pitch=0.17))       # deeper velvet behind the gold swags
TIES = (1.42, PW - 1.42); TIE_Z = PZ + 1.52
for ua, ub, ut, sg, dd in ((0.0, TIES[0], TIES[0], 0.36, 0.38), (TIES[0], PW / 2, TIES[0], 0.30, 0.43), (PW / 2, TIES[1], TIES[1], 0.30, 0.43), (TIES[1], PW, TIES[1], 0.36, 0.38)):
    part('drape').append(tieback(FP, ua, ub, PZ + PH, (ut, TIE_Z), d=dd, sag=sg))
for ut in TIES:
    part('drape').append(sheet(FP, ut - 0.17, ut + 0.17, PZ, TIE_Z + 0.03, d=0.46, amp=0.06, pitch=0.085, flare=0.5))
    part('goldtube').append(pipe([FP.p(ut + 0.19 * math.cos(a), 0.47 + 0.14 * math.sin(a), TIE_Z) for a in [2 * math.pi * k / 16 for k in range(17)]], 0.014, 6, side=(0, 0, 1)))
    floral(FP, (ut, 0.60, TIE_Z + 0.02), (0.15, 0.08, 0.14), zmin=-1.0, mix='small', front=-0.2)
# pearl swags: three nested strings under the centre, two out to each edge
for sag, sz in ((0.52, 0.042), (0.76, 0.048)): garland(FP, (TIES[0], TIE_Z - 0.03), (TIES[1], TIE_Z - 0.03), sag, 0.62, size=sz, dsag=0.05)
for sag, sz in ((0.34, 0.038), (0.52, 0.042)):
    garland(FP, (0.06, PZ + 1.78), (TIES[0], TIE_Z - 0.03), sag, 0.60, size=sz); garland(FP, (TIES[1], TIE_Z - 0.03), (PW - 0.06, PZ + 1.78), sag, 0.60, size=sz)
# centre piece (the part circled on the reference): flowers on the curtain, one large silk flower, hanging pearls and a pampas tuft
GROUP[0] = '留影区_中心花艺'
CZ = PZ + 1.82
floral(FP, (2.50, 0.50, CZ), (0.62, 0.20, 0.36), zmin=-1.0, front=-0.15)
floral(FP, (2.02, 0.48, CZ + 0.10), (0.36, 0.16, 0.25), zmin=-1.0, front=-0.15); floral(FP, (3.00, 0.48, CZ - 0.10), (0.40, 0.16, 0.27), zmin=-1.0, front=-0.15)
floral(FP, (2.55, 0.52, CZ + 0.30), (0.42, 0.14, 0.22), zmin=-1.0, front=-0.15, mix='airy', body=False)
sprays(FP, (2.30, 0.55, CZ + 0.25), 7, 0.48, up=(-0.35, 0.25, 1), spread=0.5); sprays(FP, (2.85, 0.55, CZ + 0.20), 5, 0.42, up=(0.5, 0.25, 1), spread=0.5)
sprays(FP, (3.25, 0.52, CZ - 0.15), 5, 0.50, up=(1, 0.2, -0.25), spread=0.4); sprays(FP, (1.80, 0.52, CZ), 4, 0.42, up=(-1, 0.2, -0.1), spread=0.4)
put('organza', FP.p(2.40, 0.70, CZ - 0.24), FP.n(-0.05, 1, -0.12), 0.40, spin=0.4)
put('organza', FP.p(2.93, 0.66, CZ + 0.14), FP.n(0.25, 1, 0.2), 0.17, spin=1.1)
for u, top, ln in ((1.86, CZ - 0.10, 0.62), (1.99, CZ - 0.18, 0.95), (2.12, CZ - 0.22, 0.70), (2.42, CZ - 0.62, 0.50), (2.74, CZ - 0.36, 0.98), (2.86, CZ - 0.30, 0.55)):
    garland(FP, (u, top), (u, top - ln), 0.0, 0.66, size=0.03)
plumes(FP, (2.62, 0.62, CZ - 0.30), 3, 0.62, up=(0.1, 0.25, -1), spread=0.2)
GROUP[0] = ''
# floor arrangements at both ends: tall at the outer edge, stepping down towards the middle
for s in (0, 1):
    U = (lambda u: u) if s == 0 else (lambda u: PW - u); sx = 1 if s == 0 else -1
    floral(FP, (U(0.32), 0.62, PZ), (0.50, 0.46, 1.48), zmin=0.02); floral(FP, (U(0.95), 0.70, PZ), (0.50, 0.50, 0.95), zmin=0.02)
    floral(FP, (U(1.50), 0.78, PZ), (0.44, 0.48, 0.56), zmin=0.02); floral(FP, (U(0.62), 1.15, PZ), (0.56, 0.36, 0.40), zmin=0.02)
    floral(FP, (U(1.98), 0.85, PZ), (0.30, 0.34, 0.30), zmin=0.02, mix='small'); floral(FP, (U(0.02), 0.85, PZ), (0.34, 0.40, 0.70), zmin=0.02, mix='airy', body=False)
    floral(FP, (U(1.25), 1.25, PZ), (0.34, 0.26, 0.26), zmin=0.02, mix='airy', body=False)
    sprays(FP, (U(0.35), 0.62, PZ + 1.30), 9, 0.70, up=(-sx * 0.15, 0.15, 1), spread=0.45); sprays(FP, (U(1.0), 0.75, PZ + 0.85), 5, 0.55, up=(sx * 0.3, 0.2, 1))
    plumes(FP, (U(0.25), 0.60, PZ + 1.05), 5, 0.85, up=(-sx * 0.7, 0.2, 0.8))
    put('organza', FP.p(U(1.10), 1.12, PZ + 0.92), FP.n(sx * 0.25, 1, 0.3), 0.30, spin=0.2 + s)
    for k, (u, ln) in enumerate(((0.78, 0.50), (0.88, 0.62), (0.98, 0.46))): garland(FP, (U(u), PZ + 0.86), (U(u), PZ + 0.86 - ln), 0.0, 1.20, size=0.035)
    # crystal wall lamp in front of the swag
    c = FP.p(U(0.80), 0.72, 0); z = PZ + 2.22
    part('gold').extend([cyl(c[0], c[1], z - 0.30, z + 0.34, 0.012, 8), cyl(c[0], c[1], z + 0.02, z + 0.04, 0.21, 16), cyl(c[0], c[1], z + 0.30, z + 0.33, 0.075, 12)])
    for r, z0, z1 in ((0.20, z - 0.12, z + 0.02), (0.14, z - 0.24, z - 0.10), (0.08, z - 0.34, z - 0.22), (0.07, z + 0.18, z + 0.31)):
        part('crystal').extend(rods_circle(c[0], c[1], r, z0, z1, step=0.034, t=0.006))
    for k in range(5):
        a = 1.2566 * k + 0.3; x, y = c[0] + 0.23 * math.cos(a), c[1] + 0.23 * math.sin(a)
        part('wax').append(cyl(x, y, z + 0.04, z + 0.13, 0.011, 8)); vs_, fs_ = [], []; octa(vs_, fs_, (x, y, z + 0.155), 0.009, sz=2.4); part('flame').append(('mesh', vs_, fs_))
    glow('留影区_壁灯光', (c[0] - 0.12, c[1], z - 0.05), 15 * min(1.2, lv('candles')))
# monogram, standing off the fabric to the right of the centre as in the reference



# ============================================================================= foyer: sign-in set (refs/ref_signin.jpg, in champagne)
SW = SIGN_W
part('gold').extend([FS.box(-0.04, 0.10, 0, 0.0, 0.14, 2.96), FS.box(SW, 0.10, 0, SW + 0.04, 0.14, 2.96), FS.box(-0.04, 0.10, 2.92, SW + 0.04, 0.14, 2.96)])
part('drapeback').append(sheet(FS, 0.0, SW, 0.02, 2.92, d=0.16, amp=0.035, pitch=0.17))
for ua, ub, ut in ((0.0, SW / 2, 0.14), (SW / 2, SW, SW - 0.14)):
    part('drape').append(tieback(FS, ua, ub, 2.92, (ut, 1.42), d=0.26, sag=0.26))
    part('drape').append(sheet(FS, ut - 0.13, ut + 0.13, 0.02, 1.45, d=0.32, amp=0.05, pitch=0.08, flare=0.5))
    floral(FS, (ut, 0.44, 1.44), (0.14, 0.08, 0.13), zmin=-1.0, mix='small', front=-0.2)
# name board: champagne lacquer, fine double gold line, raised gold lettering
BU, BD, BW_, BH_ = 0.90, 1.00, 1.05, 2.20
part('board').append(FS.box(BU - BW_ / 2, BD - 0.05, 0.03, BU + BW_ / 2, BD, 0.03 + BH_))
part('gold').append(FS.box(BU - BW_ / 2 - 0.05, BD - 0.20, 0.0, BU + BW_ / 2 + 0.05, BD + 0.14, 0.03))
for ins, t in ((0.06, 0.008), (0.085, 0.004)):
    a0, a1, z0, z1 = BU - BW_ / 2 + ins, BU + BW_ / 2 - ins, 0.03 + ins, 0.03 + BH_ - ins
    part('goldline').extend([FS.box(a0, BD, z0, a1, BD + 0.003, z0 + t), FS.box(a0, BD, z1 - t, a1, BD + 0.003, z1), FS.box(a0, BD, z0, a0 + t, BD + 0.003, z1), FS.box(a1 - t, BD, z0, a1, BD + 0.003, z1)])
text3d('签到牌_欢迎', 'WELCOME TO OUR WEDDING', FS, BU, BD, 1.92, 0.042, M_BOARDTXT, 'Baskerville.ttc', extrude=0.003, spacing=1.3, weight=0.0006)


part('goldline').append(FS.box(BU - 0.19, BD, 1.115, BU + 0.19, BD + 0.003, 1.120))
text3d('签到牌_寄语', 'FOREVER BEGINS WITH YOU', FS, BU, BD, 1.00, 0.042, M_BOARDTXT, 'Baskerville.ttc', extrude=0.003, spacing=1.3, weight=0.0006)
floral(FS, (BU - 0.42, BD + 0.20, 0.0), (0.42, 0.30, 0.52), zmin=0.02); floral(FS, (BU - 0.05, BD + 0.32, 0.0), (0.30, 0.24, 0.26), zmin=0.02, mix='small')
sprays(FS, (BU - 0.45, BD + 0.2, 0.42), 6, 0.6, up=(0.1, 0.2, 1)); plumes(FS, (BU - 0.6, BD + 0.15, 0.35), 3, 0.7, up=(-0.5, 0.1, 1))
for k in range(7):                                                                                         # a sprig climbing the board's right edge
    t = k / 6; floral(FS, (BU + BW_ / 2 + 0.02 - 0.05 * math.sin(3 * t), BD + 0.05, 0.75 + 0.95 * t), (0.085, 0.06, 0.10), zmin=-1.0, mix='small', front=-0.3, body=False)
sprays(FS, (BU + BW_ / 2, BD + 0.05, 1.6), 4, 0.42, up=(0.15, 0.2, 1), spread=0.35, size=0.045)
# table with a satin cloth to the floor, flowers cascading across its front
TU0, TU1, TD0, TD1 = 1.72, 3.62, 0.78, 1.52
tcx, tcy = FS.p((TU0 + TU1) / 2, (TD0 + TD1) / 2, 0)[:2]; ha, hb = (TD1 - TD0) / 2, (TU1 - TU0) / 2          # half sizes in world x and y
part('clothtop').append(FS.box(TU0, TD0, TOP - 0.02, TU1, TD1, TOP))
def table_edge(s):
    a = 2 * math.pi * s; c, sn = math.cos(a), math.sin(a); e = 0.25                                         # superellipse: a rectangle with rounded corners
    x, y = ha * math.copysign(abs(c) ** e, c), hb * math.copysign(abs(sn) ** e, sn)
    nx, ny = math.copysign(abs(c) ** (2 - e), c) / ha, math.copysign(abs(sn) ** (2 - e), sn) / hb; l = math.hypot(nx, ny) or 1
    return tcx + x, tcy + y, nx / l, ny / l
part('cloth').append(skirt(table_edge, 220, TOP - 0.004, 0.005, flare=0.05, waves=26, wamp=0.03))
floral(FS, (3.18, 1.20, TOP), (0.44, 0.28, 0.30), zmin=0.02); floral(FS, (2.78, 1.36, TOP), (0.26, 0.16, 0.16), zmin=0.02, mix='small')
sprays(FS, (3.22, 1.18, TOP + 0.22), 8, 0.55, up=(0.1, 0.1, 1), spread=0.5); sprays(FS, (3.0, 1.25, TOP + 0.15), 4, 0.45, up=(-0.6, 0.2, 0.7))
for k in range(9):                                                                                         # the cascade down the front of the cloth
    t = k / 8; floral(FS, (3.30 - 1.15 * t, TD1 + 0.06 + 0.05 * t, TOP - 0.02 - 0.58 * t ** 1.3), (0.17 - 0.07 * t, 0.07, 0.13 - 0.05 * t), zmin=-1.0, mix='small', front=-0.2, body=False, dens=1.4)
sprays(FS, (2.2, TD1 + 0.12, 0.22), 4, 0.45, up=(-1, 0.3, -0.1), spread=0.35, size=0.045)
for u, top, ln in ((3.42, 0.70, 0.42), (3.30, 0.66, 0.56), (3.16, 0.60, 0.40), (2.98, 0.52, 0.34)): garland(FS, (u, top), (u, top - ln), 0.0, TD1 + 0.13, size=0.028)
put('organza', FS.p(3.05, 1.42, TOP + 0.10), FS.n(-0.2, 1, 0.55), 0.20)
floral(FS, (3.78, 1.62, 0.0), (0.30, 0.28, 0.26), zmin=0.02, mix='small')
for u, d, h in ((1.55, 1.62, 0.46), (1.42, 1.78, 0.30), (3.98, 1.38, 0.38)): c = FS.p(u, d, 0); candle(c[0], c[1], 0.0, h)

# ============================================================================= build everything
NAMES = {'tstage': ('婚礼_T台与地台', M_TSTAGE, False), 'goldline': ('婚礼_金线', M_GOLD, False), 'carpet': ('婚礼_地毯', M_RUNNER, False), 'panel': ('婚礼_香槟金背板', M_PANEL, False), 'drapeback': ('婚礼_底幔', M_DRAPE_BACK, True),
         'drape': ('婚礼_布幔', M_DRAPE, True), 'gold': ('婚礼_金色架子', M_GOLD, False), 'goldtube': ('婚礼_金色弧管', M_GOLD, True), 'body': ('婚礼_花艺底托', M_BODY, True),
         'stems': ('婚礼_花枝', M_STEM, True), 'cloth': ('婚礼_桌布垂边', M_CLOTH, True), 'clothtop': ('婚礼_桌布台面', M_CLOTH, False), 'chair': ('婚礼_竹节椅', M_GOLD, False),
         'cushion': ('婚礼_椅垫', M_CUSHION, False), 'charger': ('婚礼_金边垫盘', M_GOLD, False), 'china': ('婚礼_餐盘', M_CHINA, False), 'napkin': ('婚礼_口布', M_NAPKIN, False),
         'susan': ('婚礼_转盘', M_SUSAN, False), 'glass': ('婚礼_玻璃', M_GLASSF, True), 'wax': ('婚礼_蜡烛', M_WAX, False), 'flame': ('婚礼_烛火', M_FLAME, True),
         'crystal': ('婚礼_水晶壁灯', M_CRYSTAL, False), 'board': ('婚礼_签到牌', M_BOARD, False), 'favor': ('婚礼_喜糖盒', M_FAVOR, False),
         'goldknot': ('婚礼_喜糖盒丝带结', M_GOLD, False), 'skytube': ('婚礼_吊花环金架', M_GOLD, True), 'skyrod': ('婚礼_吊花环吊杆', M_GOLD, False)}
# the bodies of the hanging flower rings belong with the rest of the rings (hidden in the web page's view from above)
PARTS['skybody'] = [p for p in PARTS.get('body', []) if p[0] == 'mesh' and p[1] and sum(v[2] for v in p[1]) / len(p[1]) > 3.0]
PARTS['body'] = [p for p in PARTS.get('body', []) if not (p[0] == 'mesh' and p[1] and sum(v[2] for v in p[1]) / len(p[1]) > 3.0)]
NAMES['skybody'] = ('婚礼_吊花环底托', M_BODY, True)
for key, prims in PARTS.items():
    if not prims: continue
    nm, mat, sm = NAMES[key]; build(nm, prims, C_SKY if key.startswith('sky') else C_WED, mat, smooth=sm)
C_GROUPS = {'': C_FLW}
for i, (key, pos, nrm, size, spin, grp) in enumerate(INST):
    if grp not in C_GROUPS:
        C_GROUPS[grp] = bpy.data.collections.new(grp); C_FLW.children.link(C_GROUPS[grp])
    ob = bpy.data.objects.new('花_' + key, PROTO[key]); ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(nrm) @ Quaternion((0, 0, 1), spin)
    ob.location = pos; ob.scale = (size, size, size); C_GROUPS[grp].objects.link(ob); ob['layer'] = C_WED.name
print('wedding decor: %d flower heads and pearls, %d mesh parts' % (len(INST), len(PARTS)), flush=True)

# ============================================================================= lighting (every number comes from lighting.json)
def dim(sock, k):
    RESTORE.append((sock, sock.default_value)); sock.default_value = sock.default_value * k
# the venue's own lights: chandeliers, coves and downlights turned down to the preset's level
for ob in bpy.data.objects:
    if ob.type != 'LIGHT': continue
    if ob.name.startswith('宴会厅_吊灯光'): ob.data.energy *= lv('house'); ob.data.color = kelvin_rgb(lv('house_kelvin', 4600))
    if ob.name.startswith('前厅_吊灯光') or ob.name.startswith('电梯厅'): ob.data.energy *= lv('foyer')
for m, k in ((M_LAMP, lv('fixtures')), (M_CRYSTAL, lv('fixtures')), (M_AMBER, max(0.25, lv('fixtures'))), (M_COVE, lv('cove')), (M_SPOT, lv('fixtures'))):
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': dim(n.inputs['Emission Strength'], k)
        if n.type == 'EMISSION': dim(n.inputs['Strength'], k)
if LT.get('windows', 'dusk') == 'dusk':
    for n in M_GLASS.node_tree.nodes:
        if n.type == 'VALTORGB':
            for e, c in zip(n.color_ramp.elements, ((0.010, 0.014, 0.03), (0.03, 0.04, 0.09), (0.07, 0.08, 0.18), (0.035, 0.05, 0.14))): e.color = (*c, 1.0)
        if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value = 1.0

# the decorator's lights: warm spots on every flower group, one master level and one level per area
SP, GROUPS = lv('spots'), LT.get('groups', {})
def lvl(group): return SP * float(GROUPS.get(group, 1.0))
Z = H_SOF - 0.06
# stage: wash from the front, two side lights for the big arrangements
k = lvl('stage')
for x in (-2.6, 0.0, 2.6): spot('舞台面光', (x, -6.4, Z), (x * 1.15, -1.0, 1.3), 200 * k, 46, rgb=SOFT)
spot('舞台花艺光_左', (-5.6, -4.6, Z), (-3.5, -0.95, 2.0), 260 * k, 30); spot('舞台花艺光_右', (5.6, -4.6, Z), (3.7, -0.9, 1.9), 240 * k, 28)
# T-stage: each flower border is lit from over the far edge of the runway (the side people on the runway and in the aisle see),
# a weaker light from the table side, and soft pools down the centre line (these also fall through the hanging rings)
k = lvl('tstage')
for i in range(5):
    y = -3.2 - 2.1 * i
    for s in (-1, 1):
        spot('T台花艺光', (-s * 0.7, y, Z), (s * 1.3, y - 0.3, 0.35), 200 * k, 30); spot('T台花艺侧光', (s * 3.3, y - 1.0, Z), (s * 1.45, y - 1.0, 0.4), 95 * k, 26)
    spot('T台中线光', (0.0, y - 1.0, Z), (0.0, y - 1.0, 0.0), 115 * k, 40, blend=1.0, rgb=SOFT)
for rd, rz, rr in RINGS:                                                                                  # the hanging rings, from the audience side
    for s in (-1, 1): spot('吊花光', (s * 2.4, -rd - 1.2, Z), (s * rr * 0.5, -rd, rz), 60 * k, 22)
for s in (-1, 1):
    spot('T台尽头花艺光', (-s * 0.4, -12.0, Z), (s * 1.65, -12.9, 0.5), 260 * k, 34); spot('T台尽头补光', (s * 2.2, -15.6, Z), (s * 1.6, -13.0, 0.6), 170 * k, 30)
    for y in ((-7.4,) if LAYOUT == 'airy' else (-6.25, -9.55)): spot('花球光', (s * 0.6, y - 1.2, Z), (s * 1.86, y, 1.36), 120 * k, 16)
k = lvl('aisle')
for s in (-1, 1):
    spot('花门光', (s * 2.6, -20.4, Z), (s * 1.0, -23.2, 1.9), 280 * k, 40)
    for y in (-16.15, -19.45): spot('通道花艺光', (-s * 0.3, y + 0.4, Z), (s * 1.3, y, 0.2), 110 * k, 24)
# a pin spot on every table centrepiece
k = lvl('tables')
for tx, ty in TABLES:
    if True: spot('餐桌追光', (tx, ty, Z), (tx, ty, TOP), 110 * k, 14, blend=0.8); spot('餐桌柔光', (tx, ty, Z), (tx, ty, TOP), 26 * k, 44, blend=1.0)
# photo area: four scallops down the drape, front fill
k = lvl('photo')
for u in (0.75, 1.9, 3.1, 4.25): spot('留影区_射灯', FP.p(u, 1.9, FH_SOF - 0.06), FP.p(u, 0.25, PZ + 1.2), 520 * k, 46, blend=0.75)
for u in (1.2, 3.8): spot('留影区_面光', FP.p(u, 4.6, FH_SOF - 0.06), FP.p(u * 0.8 + 0.5, 0.6, 1.0), 800 * k, 46, blend=0.9, rgb=SOFT)
# sign-in: board, table, backdrop
k = lvl('signin')
spot('签到_牌光', FS.p(BU, 3.0, FH_SOF - 0.06), FS.p(BU, 1.0, 1.3), 500 * k, 34, blend=0.8); spot('签到_桌光', FS.p(2.9, 3.2, FH_SOF - 0.06), FS.p(2.9, 1.2, 0.8), 600 * k, 38, blend=0.8)
for u in (0.9, 2.0, 3.1): spot('签到_幕光', FS.p(u, 1.6, FH_SOF - 0.06), FS.p(u, 0.16, 1.5), 280 * k, 44, blend=0.8)
# wall wash: amber uplights at the foot of every pilaster and along the rear wall, the usual way to warm a banquet hall
k = lv('wall_wash', 0.0); AMBER = (1.0, 0.76, 0.52) if ELEGANT else (1.0, 0.60, 0.27)
for y in (-0.6, GRID[1], GRID[2], GRID[3], GRID[4] + 0.6):
    for s in (-1, 1): spot('洗墙灯', (s * (HW - 0.50), y, 0.10), (s * (HW - 0.04), y, 3.3), 46 * k, 76, blend=1.0, rgb=AMBER, radius=0.12)
for x in (-4.4, 4.4): spot('洗墙灯', (x, -HALL_L + 0.50, 0.10), (x, -HALL_L + 0.04, 3.3), 46 * k, 76, blend=1.0, rgb=AMBER, radius=0.12)
# the fairy lights are too small to light anything in the render: one long soft light under the ceiling strip stands in for them
if lv('fairy') > 0:
    ld = bpy.data.lights.new('星光顶_柔光', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 1.5; ld.size_y = 19.0; ld.energy = 85 * lv('fairy'); ld.color = (1.0, 0.80, 0.52)
    ob = bpy.data.objects.new('星光顶_柔光', ld); ob.location = (0.0, -12.5, SKY_Z - 0.34); ob.visible_camera = False; C_WLIT.objects.link(ob)

# ----------------------------------------------------------------------------- hooks called by build_venue.py
def decor_cameras():
    def dof(cam, dist, f):
        cam.data.dof.use_dof = True; cam.data.dof.focus_distance = dist; cam.data.dof.aperture_fstop = f; return cam
    return [
        add_cam('wed_stage', (0.0, -14.6, 1.30), 0, 0.5, 23.0, (2400, 1440)),                                              # the reference's own viewpoint
        add_cam('wed_aisle', (0.0, AISLE_END + 0.9, 1.5), 0, 1.0, 22.0, (2400, 1440)),                                     # the bride's first view
        add_cam('wed_overview', (5.6, -25.6, 2.75), 0, 0, 22.0, (2400, 1440), look_at=(-2.0, -9.0, 0.3)),
        add_cam('wed_stage_side', (-4.27, -9.55, 1.7), 0, 0, 21.0, (2400, 1440), look_at=(0.9, -2.4, 1.2)),
        dof(add_cam('wed_tables', (-4.4, -13.9, 1.45) if LAYOUT == 'airy' else (-4.27, -12.85, 1.45), 0, 0, 24.0, (2400, 1440), look_at=(0.6, -2.0, 1.55)), 2.4, 2.8),
        dof(add_cam('wed_table_close', (-4.2, -6.3, 1.22) if LAYOUT == 'airy' else (-4.27, -6.25, 1.22), 0, 0, 38.0, (2400, 1440), look_at=(-3.3, -4.8, 0.98) if LAYOUT == 'airy' else (-2.95, -4.6, 0.98)), 2.05, 2.2),
        add_cam('wed_photo', FP.p(PW / 2, 6.9, 1.45), 0, 0, 32.0, (2400, 1440), look_at=FP.p(PW / 2, 0.0, 1.50)),         # square on, as in the reference
        add_cam('wed_photo_side', FP.p(-1.6, 5.4, 1.6), 0, 0, 24.0, (2400, 1440), look_at=FP.p(2.9, 0.3, 1.35)),
        dof(add_cam('wed_photo_close', FP.p(1.2, 2.9, 1.5), 0, 0, 45.0, (2400, 1440), look_at=FP.p(2.55, 0.5, PZ + 1.72)), 2.75, 2.8),
        add_cam('wed_signin', FS.p(SW / 2, 5.6, 1.35), 0, 0, 30.0, (2400, 1440), look_at=FS.p(SW / 2, 0.0, 1.22)),
        add_cam('wed_signin_side', FS.p(5.9, 3.6, 1.5), 0, 0, 28.0, (2400, 1440), look_at=FS.p(1.9, 0.9, 1.05)),
    ]

def decor_before_render(cam):
    hide = C_WED.hide_render
    for c in (C_FLW, C_WLIT): c.hide_render = hide
    for c in (C_SKY, C_GROUPS.get(SKY_INST)):
        if c: c.hide_render = hide or cam['kind'] == 'bird'
    C_HAZE.hide_render = hide or cam['kind'] != 'inside'
    C_PROTO.hide_render = True

def decor_before_export(web):
    """The haze and the lights never go into a GLB. The web model also leaves the flower heads out: the page draws them as
    instances from the list returned here (position, rotation, size per head, in glTF axes), using the prototype meshes."""
    for sock, v in RESTORE: sock.default_value = v           # the GLB carries the venue's lamps at full; the page dims them itself
    for c in (C_HAZE, C_WLIT) + ((C_FLW,) if web else (C_PROTO,)):
        try: scene.collection.children.unlink(c)
        except Exception as e: print('unlink:', e)
    if not web: return None
    out = {}; r = random.Random(11)
    for key, pos, nrm, size, spin, grp in INST:
        thin = key not in ('pearl', 'organza', 'lamp', 'pampas', 'bulb', 'crystal')
        if thin and r.random() > WEB_KEEP: continue
        q = Vector((0, 0, 1)).rotation_difference(nrm) @ Quaternion((0, 0, 1), spin)
        out.setdefault(key + '|' + grp, []).extend([pos.x, pos.z, -pos.y, q.x, q.z, -q.y, q.w, size * (1.18 if thin else 1.0)])
    return {k: base64.b64encode(struct.pack('<%df' % len(v), *v)).decode() for k, v in out.items()}
