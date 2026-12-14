// 香槟婚礼现场 · WebGL. The venue and the wedding set-up come from Blender (scripts/build_venue.py --wedding --layout=airy
// --palette=elegant --webgl); their lighting was baked there with Cycles into lightmaps, in two groups that light adds up:
//   room  = the hotel's own lights (chandeliers, coves, downlights, wall wash)
//   decor = the decorator's lights (flower spots, LED wall, candles, fairy lights, small glows)
// so the page can re-weight them (presets and sliders) and still show bounced light and soft shadows. There are no
// real-time lights: diffuse comes from the lightmaps, reflections from two baked panoramas (hall and foyer).
// Flower heads, pearls, crystals and fairy bulbs are instanced; each head carries the baked light found at its place.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';

const $ = (id) => document.getElementById(id);
const canvas = $('view');
// Blender: x = east, y = north, z = up. three: y is up and north is -z.
const B = (x, y, z) => new THREE.Vector3(x, z, -y);
const coarse = matchMedia('(pointer: coarse)').matches;

// ---------------------------------------------------------------- files: fetched next to the page, or embedded in the single-file version
const EMBED = window.WEBGL_EMBED || null;
function b64bytes(s) { const t = atob(s), a = new Uint8Array(t.length); for (let i = 0; i < t.length; i++) a[i] = t.charCodeAt(i); return a; }
// downloads run side by side; the loading bar follows the bytes received against the file sizes the build wrote into
// scene.json (dl.hint), else the size the server announced (a host that compresses sends none, or the compressed size)
const dl = { got: new Map(), size: new Map(), hint: {}, onChange: null };
function dlFraction() { let g = 0, s = 0; for (const [p, n] of dl.size) { s += n; g += Math.min(n, dl.got.get(p) || 0); } return s ? g / s : 0; }
async function fileBytes(p) {
  if (EMBED) { if (!EMBED.files[p]) throw new Error('missing ' + p); return b64bytes(EMBED.files[p]).buffer; }
  const r = await fetch('./' + p); if (!r.ok) throw new Error(p + ' ' + r.status);
  const len = dl.hint[p] || +r.headers.get('content-length') || 0;
  if (!len || !r.body || !r.body.getReader) return r.arrayBuffer();
  dl.size.set(p, len); const rd = r.body.getReader(), parts = []; let got = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); got += value.length; dl.got.set(p, got); dl.onChange?.(); }
  const out = new Uint8Array(got); let o = 0; for (const v of parts) { out.set(v, o); o += v.length; }
  return out.buffer;
}
async function fileJSON(p) { return JSON.parse(new TextDecoder().decode(await fileBytes(p))); }

// ---------------------------------------------------------------- renderer and post-processing
let renderer;
try { renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' }); }
catch (e) { fail('这台设备的浏览器没有开启 WebGL，请换用电脑上的 Chrome、Edge 或 Safari 打开'); throw e; }
canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); $('loading').hidden = false; fail('画面被系统回收了（内存不够或页面切到了后台）'); });
// pixels drawn: at most the screen's density (1.5 on phones) and about 4.5 million pixels in all
const pixelRatio = () => Math.min(window.devicePixelRatio || 1, coarse ? 1.5 : 2, Math.sqrt(4.5e6 / Math.max(1, (canvas.clientWidth || innerWidth) * (canvas.clientHeight || innerHeight))));
renderer.setPixelRatio(pixelRatio());
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NeutralToneMapping;      // keeps the hue of bright champagne (AgX and ACES bleached it towards white)
renderer.toneMappingExposure = 1.0;
const MAX_ANISO = Math.min(renderer.capabilities.getMaxAnisotropy(), coarse ? 4 : 8);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x2a231c);
const camera = new THREE.PerspectiveCamera(52, 1, 0.1, 400);

const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: coarse ? 2 : 4 });
const composer = new EffectComposer(renderer, target);
// The composer cloned the target for its second buffer, which the scene and the bloom draw into (two swaps a frame keep it so).
// The first only receives the output pass: it needs neither multisampling nor depth.
target.samples = 0; target.depthBuffer = false;
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.45, 0.55, 1.6);
composer.addPass(bloom);
composer.addPass(new OutputPass());
// display-space finish: a little less saturation in the oranges, shadows eased towards a neutral warm taupe (warm darks read as
// muddy brown), a soft S-curve, gentle vignette
const GradeShader = {
  uniforms: { tDiffuse: { value: null }, sat: { value: 0.9 }, contrast: { value: 1.04 }, vignette: { value: 0.22 }, lift: { value: new THREE.Vector3(0.018, 0.016, 0.013) } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float sat, contrast, vignette; uniform vec3 lift; varying vec2 vUv;
    void main(){
      vec4 c = texture2D(tDiffuse, vUv);
      float l = dot(c.rgb, vec3(0.2126, 0.7152, 0.0722));
      c.rgb = mix(vec3(l), c.rgb, sat);
      float sh = 1.0 - smoothstep(0.06, 0.38, l);
      c.rgb = mix(c.rgb, vec3(l) * vec3(1.03, 1.0, 0.95), sh * 0.45);
      c.rgb = (c.rgb - 0.5) * contrast + 0.5;
      c.rgb += lift * (1.0 - l);
      vec2 d = vUv - 0.5; c.rgb *= 1.0 - vignette * smoothstep(0.25, 0.85, dot(d, d) * 2.2);
      gl_FragColor = vec4(clamp(c.rgb, 0.0, 1.0), c.a);
    }`,
};
const grade = new ShaderPass(GradeShader);
composer.addPass(grade);

let dirty = true;
const invalidate = () => { dirty = true; };
function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (!w || !h) return;
  const pr = pixelRatio(); renderer.setPixelRatio(pr); composer.setPixelRatio(pr);   // a composer given its own target otherwise sizes its passes at dpr x dpr
  renderer.setSize(w, h, false); composer.setSize(w, h);
  camera.aspect = w / h;
  // portrait phones: widen the vertical field so a view still shows about 40 degrees across (52 degrees tall showed only 25)
  camera.fov = camera.aspect < 1 ? Math.min(78, 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(26)) * 0.9 / camera.aspect) * 180 / Math.PI) : 52;
  camera.updateProjectionMatrix(); invalidate();
}
matchMedia(`(resolution: ${window.devicePixelRatio || 1}dppx)`).addEventListener?.('change', resize);
new ResizeObserver(resize).observe(canvas); resize();

// ---------------------------------------------------------------- lighting: two baked groups + the glowing things, mixed live
let DATA = null;                                     // scene.json
const atlasUniforms = {};                            // atlas id -> { room, decor } vec3 uniforms (weight x tint x decode factor)
const instUniforms = { room: { value: new THREE.Vector3(1, 1, 1) }, decor: { value: new THREE.Vector3(1, 1, 1) } };
const vbUniforms = { room: { value: new THREE.Vector3(1, 1, 1) }, decor: { value: new THREE.Vector3(1, 1, 1) } };      // parts baked per face corner
const glows = [];                                    // { m, base: Color, group, name }
const fairies = [];
const lampEmis = { value: new THREE.Vector3() };     // the petal lamps' own glow
let lampBase = new THREE.Color(1, 0.84, 0.62);
let st = {}, preset = '';
// The darker moods come from dimming, not from a shift towards amber (that turned the champagne orange-brown); their grade
// takes a little saturation out as well.
const PRESETS = {
  soft:     { label: '柔光香槟', note: '烘焙时的灯光：场灯留两成多、偏暖白，追光和烛光柔和，整体明亮通透', room: 1.0, decor: 1.0, spark: 1.0, warm: 0, expo: 0, bloom: 1.0, sat: 0.9 },
  dinner:   { label: '晚宴氛围', note: '场灯调暗一半，花艺追光和烛光、星光稍强：用餐和敬酒时', room: 0.45, decor: 1.1, spark: 1.25, warm: -0.05, expo: 0.1, bloom: 1.15, sat: 0.84 },
  ceremony: { label: '仪式追光', note: '场灯几乎全关，只留追光、烛光和星光：新人入场、交换戒指时', room: 0.18, decor: 1.2, spark: 1.35, warm: -0.05, expo: 0.12, bloom: 1.3, sat: 0.8 },
  bright:   { label: '全场亮灯', note: '酒店灯全开，追光只留一点：看布局和动线用', room: 2.6, decor: 0.3, spark: 0.6, warm: 0, expo: -0.4, bloom: 0.6, sat: 0.9 },
};
// colour of a lamp after the camera's white balance (same curve as the Blender script), and the tint that moves a group
// baked at kelvin k0 to look like kelvin k
function kelvin(k) { const w = Math.min(1.25, Math.max(0, (5000 - k) / 2300)); return [1, 0.97 - 0.23 * w, 0.93 - 0.46 * w]; }
function retint(k0, k) { const a = kelvin(k0), b = kelvin(k); return [b[0] / a[0], b[1] / a[1], b[2] / a[2]]; }

function applyLight() {
  if (!DATA) return;
  const bk = DATA.bake, F = bk.toThree;
  const tr = retint(bk.kelvin.room, bk.kelvin.room - st.warm * 900), td = retint(bk.kelvin.decor, bk.kelvin.decor - st.warm * 900);
  for (const id in atlasUniforms) {
    const a = bk.atlases[id], u = atlasUniforms[id];
    u.room.value.set(tr[0], tr[1], tr[2]).multiplyScalar(st.room * F / a.scale.room);
    u.decor.value.set(td[0], td[1], td[2]).multiplyScalar(st.decor * F / a.scale.decor);
  }
  instUniforms.room.value.set(tr[0], tr[1], tr[2]).multiplyScalar(st.room * F / bk.inst.scale.room);
  vbUniforms.room.value.set(tr[0], tr[1], tr[2]).multiplyScalar(st.room * F);
  vbUniforms.decor.value.set(td[0], td[1], td[2]).multiplyScalar(st.decor * F);
  instUniforms.decor.value.set(td[0], td[1], td[2]).multiplyScalar(st.decor * F / bk.inst.scale.decor);
  for (const g of glows) {
    let w = g.group === 'room' ? Math.min(st.room, 1.3) : g.group === 'spark' ? st.spark : g.group === 'decor' ? st.decor : 1;
    if (g.name === '吊灯_水晶') w = THREE.MathUtils.clamp(st.room, 0.45, 1.25);        // never a grey slab when dimmed, never clipped white
    else if (g.name === '水晶吊坠') w = 0.65 * Math.min(st.spark, 1.2);
    else if (g.name === '蜡烛') w = 0.6 + 0.4 * st.spark;                                // the wax never goes dark
    const t = g.group === 'room' ? tr : g.group === 'fixed' ? [1, 1, 1] : td;
    g.m.color.setRGB(g.base.r * t[0], g.base.g * t[1], g.base.b * t[2]).multiplyScalar(w);
  }
  lampEmis.value.set(lampBase.r * td[0], lampBase.g * td[1], lampBase.b * td[2]).multiplyScalar(0.42 * st.spark);
  for (const f of fairies) {
    f.material.color.setRGB(3.2 * td[0], 2.6 * td[1], 1.8 * td[2]).multiplyScalar(Math.min(1.6, Math.max(0.25, st.spark)));
    f.material.opacity = 1; f.material.size = 0.075 + 0.015 * Math.min(2, st.spark); f.visible = st.spark > 0.02;
  }
  renderer.toneMappingExposure = Math.pow(2, st.expo);
  bloom.strength = 0.42 * st.bloom;
  grade.uniforms.sat.value = st.sat ?? 0.9;
  invalidate();
}

// ---------------------------------------------------------------- materials
// Baked surfaces: diffuse light = the two lightmaps mixed (the panorama adds no diffuse light, or it would be counted twice);
// reflections = the panorama of the room they stand in, dimmed where the baked light is low (no shiny corners in the dark).
// lights_fragment_maps: diffuse light from the two lightmaps; the panorama's light still feeds the reflections and their
// multi-scatter term, scaled by specOcc. lights_fragment_end: the diffuse that RE_IndirectSpecular adds from the panorama is
// thrown away again, so diffuse light is counted once (it is already in the lightmaps).
const LM_MAPS = /* glsl */`
float specOcc = 1.0;
#if defined( RE_IndirectDiffuse )
  #ifdef USE_LIGHTMAP
    vec3 lmIrr = texture2D( lightMap, vLightMapUv ).rgb * lmRoom + texture2D( lmDecor, vLightMapUv ).rgb * lmDecorW;
    irradiance += lmIrr;
    specOcc = clamp( dot( lmIrr, vec3( 0.2126, 0.7152, 0.0722 ) ) * envRefInv, 0.12, 1.6 );
  #endif
  #if defined( USE_ENVMAP ) && defined( STANDARD ) && defined( ENVMAP_TYPE_CUBE_UV )
    iblIrradiance += getIBLIrradiance( geometryNormal ) * specOcc;
  #endif
#endif
#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
  radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * specOcc;
  #ifdef USE_CLEARCOAT
    clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness ) * specOcc;
  #endif
#endif
`;
const VB_MAPS = LM_MAPS.replace('#ifdef USE_LIGHTMAP\n    vec3 lmIrr = texture2D( lightMap, vLightMapUv ).rgb * lmRoom + texture2D( lmDecor, vLightMapUv ).rgb * lmDecorW;', '#if 1\n    vec3 lmIrr = vVbIrr;');
const LM_END = /* glsl */`
#if defined( RE_IndirectDiffuse )
  RE_IndirectDiffuse( irradiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
#if defined( RE_IndirectSpecular )
  vec3 keptIndirectDiffuse = reflectedLight.indirectDiffuse;
  RE_IndirectSpecular( radiance, iblIrradiance, clearcoatRadiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
  reflectedLight.indirectDiffuse = keptIndirectDiffuse;
#endif
`;
// Per-material corrections on top of the Blender materials, for this renderer:
//   gold (metal 1 in the model) would take no baked light at all and show only the blurred panorama: partly metal instead,
//   so the baked light reads through as champagne gold with the reflection on top;
//   the cloth sheen tinted champagne (a white sheen veiled the cloth ivory); the tea mirror as soft smoked bronze (the
//   panorama is taken at one point, so a true mirror showed smears); the hotel's white ceiling paint eased to champagne.
function tuneSurface(m) {
  const n = m.name || '';
  if (m.metalness > 0.5) { m.metalness = 0.6; m.envMapIntensity = 1.5; }
  if (m.sheenColor && /^(桌布|背板|口布|喜糖盒)/.test(n)) m.sheenColor.setRGB(0.85, 0.68, 0.42);
  if (n === '茶色镜面') { m.color.setRGB(0.50, 0.40, 0.29); m.metalness = 0.5; m.roughness = 0.16; m.envMapIntensity = 0.8; }
  if (n === '天花_白色乳胶漆') m.color.setRGB(0.86, 0.78, 0.64);
  if (n === '转盘玻璃') { m.color.setHex(0x16120d); m.metalness = 0; m.roughness = 0.04; }
  if (n === '地毯_蓝底云纹') m.color.multiplyScalar(1.35);
  return m;
}
function bakedMaterial(src, atlas, roomTex, decorTex, env) {
  const m = tuneSurface(src.clone());
  m.lightMap = roomTex; m.lightMapIntensity = 1;
  m.envMap = env; m.envMapIntensity = 1;
  m.emissive?.set(0); m.emissiveMap = null;
  const U = atlasUniforms[atlas];
  m.onBeforeCompile = (sh) => {
    sh.uniforms.lmDecor = { value: decorTex }; sh.uniforms.lmRoom = U.room; sh.uniforms.lmDecorW = U.decor;
    sh.uniforms.envRefInv = { value: 1 / DATA.bake.envRef };
    sh.fragmentShader = 'uniform sampler2D lmDecor;\nuniform vec3 lmRoom;\nuniform vec3 lmDecorW;\nuniform float envRefInv;\n' +
      sh.fragmentShader.replace('#include <lights_fragment_maps>', LM_MAPS).replace('#include <lights_fragment_end>', LM_END);
  };
  m.customProgramCacheKey = () => 'baked';
  return m;
}
// Small dense parts (chairs, place settings, pipes, frames): the same, with the light baked per face corner (_lmr, _lmd)
function vertexBakedMaterial(src, env) {
  const m = tuneSurface(src.clone());
  m.envMap = env; m.envMapIntensity = 1; m.emissive?.set(0); m.emissiveMap = null;
  m.onBeforeCompile = (sh) => {
    sh.uniforms.vbRoom = vbUniforms.room; sh.uniforms.vbDecor = vbUniforms.decor; sh.uniforms.envRefInv = { value: 1 / DATA.bake.envRef };
    sh.vertexShader = 'attribute vec4 _lmr;\nattribute vec4 _lmd;\nuniform vec3 vbRoom;\nuniform vec3 vbDecor;\nvarying vec3 vVbIrr;\n' +
      sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n  vVbIrr = _lmr.rgb * vbRoom + _lmd.rgb * vbDecor;');
    sh.fragmentShader = 'varying vec3 vVbIrr;\nuniform float envRefInv;\n' +
      sh.fragmentShader.replace('#include <lights_fragment_maps>', VB_MAPS).replace('#include <lights_fragment_end>', LM_END);
  };
  m.customProgramCacheKey = () => 'vbaked';
  return m;
}
// Instanced flower heads (and pearls, gold leaves): colour x the baked light found at each head (two groups), shaded by the
// petal's facing (up-facing petals take more of the light; without it layered petals merged into flat discs). The 1.1 stands
// in for the petals' translucency. Gilded parts (metal in the model) take a deeper gold: as plain colour they read cream-white.
// The petal lamps add their own glow on top, capped so they never clip to a flat colour.
function instancedMaterial(src, protoName) {
  const col = src.color ? src.color.clone() : new THREE.Color(1, 1, 1);
  if ((src.metalness ?? 0) > 0.3) col.multiply(new THREE.Color(0.80, 0.62, 0.36));
  const lamp = protoName === 'lamp';
  if (lamp && src.emissive) lampBase = src.emissive.clone().multiplyScalar(src.emissiveIntensity ?? 1).multiplyScalar(1.6);
  const m = new THREE.MeshBasicMaterial({ color: col, vertexColors: !!src.vertexColors, side: THREE.DoubleSide });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.iRoomW = instUniforms.room; sh.uniforms.iDecorW = instUniforms.decor; sh.uniforms.iEmis = lampEmis;
    sh.vertexShader = 'attribute vec3 iRoom;\nattribute vec3 iDecor;\nvarying vec3 vInstIrr;\nvarying float vShade;\nvarying float vR;\nuniform vec3 iRoomW;\nuniform vec3 iDecorW;\n' +
      sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
  vInstIrr = pow( iRoom, vec3( 2.2 ) ) * iRoomW + pow( iDecor, vec3( 2.2 ) ) * iDecorW;
  vInstIrr = max( vInstIrr, 0.04 * ( iRoomW + iDecorW ) );
  vec3 wn = normalize( mat3( modelMatrix ) * mat3( instanceMatrix ) * normal );
  vShade = 0.62 + 0.42 * clamp( 0.5 + 0.5 * wn.y, 0.0, 1.0 );
  vR = length( position.xz );`);
    // petal lamp (petals reach radius 1 in the prototype): lit paper capped by brightness, not per channel (that bleached it
    // to cream), darker towards the petal tips, and a warm glow from the centre
    sh.fragmentShader = 'varying vec3 vInstIrr;\nvarying float vShade;\nvarying float vR;\nuniform vec3 iEmis;\n' +
      sh.fragmentShader.replace('#include <aomap_fragment>', '#include <aomap_fragment>\n  reflectedLight.indirectDiffuse *= vInstIrr * RECIPROCAL_PI * vShade * 1.1;' +
        (lamp ? `
  { vec3 c = reflectedLight.indirectDiffuse; float lum = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) );
    float edge = smoothstep( 0.2, 1.0, vR );
    c *= min( 1.0, 0.3 / max( lum, 1e-4 ) ) * ( 1.0 - 0.4 * edge );
    reflectedLight.indirectDiffuse = c + iEmis * diffuseColor.rgb * ( 1.0 - edge ) * 1.8; }` : ''));
  };
  m.customProgramCacheKey = () => lamp ? 'inst-lamp' : 'inst';
  return m;
}
// Things that glow: drawn unlit in their own colour, which the presets scale (values above 1 feed the bloom)
const GLOW = { '吊灯_灯体': 'room', '吊灯_水晶': 'room', '吊灯_琥珀灯芯': 'room', '灯槽_暖光': 'room', '筒灯': 'room', '出口指示': 'fixed', '窗外日光': 'fixed',
  'LED画面': 'fixed', '烛火': 'spark', '蜡烛': 'spark', '花瓣灯': 'spark', '星光灯串': 'spark', '水晶吊坠': 'spark', '留影区_金字': 'decor' };
// crystal: added on top of what is behind it, brightest on facets that face the eye and at grazing edges, so it glints instead
// of reading as an opaque cream plate (and fades out rather than turning grey when its group is dimmed)
function crystalGlint(m) {
  m.onBeforeCompile = (sh) => {
    sh.vertexShader = 'varying vec3 vVP;\n' + sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n  vVP = -mvPosition.xyz;');
    sh.fragmentShader = 'varying vec3 vVP;\n' + sh.fragmentShader.replace('#include <opaque_fragment>', `
  vec3 fn = normalize( cross( dFdx( vVP ), dFdy( vVP ) ) );
  float fv = abs( dot( fn, normalize( vVP ) ) );
  outgoingLight *= 0.25 + 1.3 * pow( 1.0 - fv, 2.0 ) + 1.2 * pow( fv, 30.0 );
  #include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'crystal';
}
function glowMaterial(src, group) {
  const name = src.name || '';
  let e = src.emissive ? src.emissive.clone().multiplyScalar(src.emissiveIntensity ?? 1) : new THREE.Color(1, 1, 1);
  const opts = { map: src.emissiveMap || src.map || null, transparent: src.transparent, opacity: src.opacity, side: src.side };
  if (name === '蜡烛') e = src.color.clone().multiplyScalar(0.62).add(e);                       // the wax in its own colour, lit by its flame
  if (name === '吊灯_琥珀灯芯') e.lerp(new THREE.Color(1, 0.9, 0.75), 0.5).multiplyScalar(0.45);  // a soft ivory-tan drum, not a peach disc
  if (/水晶/.test(name)) {
    e = new THREE.Color(1, 0.9, 0.75).multiplyScalar(0.55 * Math.min(1.4, Math.max(0.6, e.r, e.g, e.b)));
    Object.assign(opts, { transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false });
  }
  if (name === 'LED画面') Object.assign(opts, { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });   // sits on the black screen
  const m = new THREE.MeshBasicMaterial({ color: e.clone(), ...opts });
  if (/水晶/.test(name)) crystalGlint(m);
  glows.push({ m, base: e, group, name });
  return m;
}

// ---------------------------------------------------------------- venue numbers (from scene.json)
let V = null;
function readSummary(s) {
  const w = s.wedding;
  V = { hw: s.hall.width_m / 2, len: s.hall.length_m, stage: s.hall.stage_m, doors: s.hall.door_y, fx: s.foyer.x, fy: s.foyer.y,
    tstage: w.t_stage_m, tH: w.t_stage_h, photo: w.photo_area_m, photoY: w.photo_y, signY: w.sign_in.y, aisleEnd: w.aisle_end_y,
    tables: w.table_list, seats: w.tables.seats };
  $('f-hall').textContent = `${s.hall.width_m} × ${s.hall.length_m} m`;
  $('f-tables').textContent = `${V.tables.length} 桌 · ${V.tables.length * V.seats} 位`;
  $('f-t').textContent = `${V.tstage[0]} × ${V.tstage[1]} m`;
  $('f-p').textContent = `${V.photo[0]} × ${V.photo[1]} m`;
}

// ---------------------------------------------------------------- layers of the model
const layers = {};
const CEILING = ['宴会厅_天花', '宴会厅_灯具', '前厅_天花', '前厅_灯具'];
const SKY = '婚礼布置_吊顶灯饰';
const doorLeaves = [];
const show = { ceiling: true, tags: !matchMedia('(max-width: 760px)').matches, doors: true };
$('t-tags').checked = show.tags;
function setLayer(names, on) { for (const n of names) for (const o of layers[n] || []) if (o.visible !== on) { o.visible = on; invalidate(); } }

// ---------------------------------------------------------------- viewpoints
const eye = 1.6;
function views() {
  const L = V.len, cx = (V.fx[0] + V.fx[1]) / 2, far = camera.aspect < 0.8 ? 1.15 : 1;   // portrait: the wider field already shows more
  return {
    bird:   { pos: B(7.2, -L / 2 - 20 * far, 29 * far), look: B(3.0, -L / 2 - 0.5, 0), mode: 'orbit' },
    aisle:  { pos: B(0, V.aisleEnd + 0.9, 1.5), look: B(0, 0, 1.75), mode: 'walk' },
    tstage: { pos: B(0, -(V.stage[1] + V.tstage[1] + 2.6), 1.35), look: B(0, 0, 1.5), mode: 'walk' },
    stage:  { pos: B(2.6, -(V.stage[1] - 0.4), eye + V.stage[2]), look: B(-1.0, -L + 2, 1.3), mode: 'walk' },
    tables: { pos: B(-4.4, -13.9, eye), look: B(1.2, -1.5, 1.5), mode: 'walk' },
    photo:  { pos: B(V.fx[1] - 6.9, V.photoY, 1.5), look: B(V.fx[1], V.photoY, 1.55), mode: 'walk' },
    signin: { pos: B(V.fx[0] + 5.6, V.signY, 1.4), look: B(V.fx[0], V.signY, 1.25), mode: 'walk' },
    foyer:  { pos: B(cx, V.fy[1] + 1, eye), look: B(cx, 0, 1.5), mode: 'walk' },
  };
}

// ---------------------------------------------------------------- orbit or walk
const orbit = new OrbitControls(camera, canvas);
orbit.enableDamping = true; orbit.dampingFactor = 0.08; orbit.minDistance = 1.5; orbit.maxDistance = 140; orbit.maxPolarAngle = Math.PI * 0.495;
orbit.addEventListener('change', invalidate);
let mode = 'orbit', yaw = 0, pitch = 0, eyeH = eye;
const keys = new Set(), stick = { x: 0, y: 0 };
const euler = new THREE.Euler(0, 0, 0, 'YXZ');
function setMode(m) {
  if (m === mode) return;
  mode = m;
  if (m === 'walk') {
    euler.setFromQuaternion(camera.quaternion); yaw = euler.y; pitch = THREE.MathUtils.clamp(euler.x, -1.2, 1.2);
    orbit.enabled = false;
    const p = nearestWalkable(camera.position.x, camera.position.z);
    camera.position.set(p[0], floorAt(p[0], p[1]) + eyeH, p[1]);
  } else {
    const d = new THREE.Vector3(); camera.getWorldDirection(d);
    orbit.target.copy(camera.position).addScaledVector(d, 7); orbit.target.y = Math.max(0.5, orbit.target.y);
    orbit.enabled = true; orbit.update();
  }
  $('m-orbit').setAttribute('aria-checked', m === 'orbit'); $('m-walk').setAttribute('aria-checked', m === 'walk');
  $('stick').hidden = !(m === 'walk' && coarse);
  $('hint').textContent = m === 'orbit' ? (coarse ? '单指旋转 · 双指缩放和平移' : '拖动旋转 · 滚轮缩放 · 右键平移')
    : (coarse ? '拖动画面转头 · 左下摇杆行走' : '拖动转头 · W A S D 或方向键行走 · Shift 加速');
  flashHint();
  invalidate();
}
let hintTimer = 0;
function flashHint() { const h = $('hint').parentElement; h.classList.add('flash'); clearTimeout(hintTimer); hintTimer = setTimeout(() => h.classList.remove('flash'), 4000); }
$('m-orbit').addEventListener('click', () => { setMode('orbit'); markView(null); });
$('m-walk').addEventListener('click', () => { eyeH = eye; setMode('walk'); markView(null); });

// where one can stand (page coordinates x, z): the hall, the foyer with its wider lobby, the lift lobby, the four hall doors
function rects() {
  const m = 0.35, r = [
    [-V.hw + m, 0 + m, V.hw - m, V.len - m],
    [V.fx[0] + m, -V.fy[0] + m, V.fx[1] - m, -V.fy[1]],
    [V.fx[0] + m, -V.fy[1], V.fx[2] - m, -V.fy[2] - m],
    [11.25, -7.7, 14.15, -V.fy[0] + m],
  ];
  if (show.doors) for (const y of V.doors) r.push([V.hw - m - 0.05, -y - 0.7, V.fx[0] + m + 0.05, -y + 0.7]);
  return r;
}
const inRect = (r, x, z) => x >= r[0] && x <= r[2] && z >= r[1] && z <= r[3];
function walkable(x, z) {
  if (!rects().some(r => inRect(r, x, z))) return false;
  if (Math.abs(x) < V.hw) for (const [tx, ty] of V.tables) { const dx = x - tx, dz = z + ty; if (dx * dx + dz * dz < 1.38 * 1.38) return false; }
  return true;
}
function nearestWalkable(x, z) {
  if (walkable(x, z)) return [x, z];
  let best = null, bd = 1e9;
  for (const r of rects()) {
    const px = Math.min(Math.max(x, r[0]), r[2]), pz = Math.min(Math.max(z, r[1]), r[3]), d = (px - x) ** 2 + (pz - z) ** 2;
    if (d < bd && walkable(px, pz)) { bd = d; best = [px, pz]; }
  }
  return best || [0, V.len - 2.5];
}
function floorAt(x, z) {
  if (Math.abs(x) <= V.stage[0] / 2 && z >= 0 && z <= V.stage[1]) return V.stage[2];
  if (Math.abs(x) <= V.tstage[0] / 2 && z > V.stage[1] && z <= V.stage[1] + V.tstage[1]) return z < V.stage[1] + 0.32 ? (V.stage[2] + V.tH) / 2 : V.tH;
  return 0;
}
addEventListener('keydown', (e) => { if (e.target.tagName === 'INPUT') return; keys.add(e.code); if (mode === 'walk' && /^(Arrow|Key[WASD]|Space)/.test(e.code)) e.preventDefault(); });
addEventListener('keyup', (e) => keys.delete(e.code));
addEventListener('blur', () => keys.clear());
let drag = null;
canvas.addEventListener('pointerdown', (e) => { canvas.classList.add('dragging'); if (mode === 'walk') { drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; canvas.setPointerCapture(e.pointerId); } markView(null); });
canvas.addEventListener('pointermove', (e) => {
  if (mode !== 'walk' || !drag || drag.id !== e.pointerId) return;
  const k = 0.0042; yaw -= (e.clientX - drag.x) * k; pitch = THREE.MathUtils.clamp(pitch - (e.clientY - drag.y) * k, -1.2, 1.2);
  drag.x = e.clientX; drag.y = e.clientY; invalidate();
});
const endDrag = (e) => { canvas.classList.remove('dragging'); if (drag && drag.id === e.pointerId) drag = null; };
canvas.addEventListener('pointerup', endDrag); canvas.addEventListener('pointercancel', endDrag);
canvas.addEventListener('wheel', () => markView(null), { passive: true });
const stickEl = $('stick'), knob = stickEl.querySelector('i');
function stickMove(e) {
  const b = stickEl.getBoundingClientRect(), r = b.width / 2;
  let x = (e.clientX - b.left - r) / r, y = (e.clientY - b.top - r) / r; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; }
  stick.x = x; stick.y = y; knob.style.transform = `translate(${x * r * 0.55}px, ${y * r * 0.55}px)`;
}
stickEl.addEventListener('pointerdown', (e) => { stickEl.setPointerCapture(e.pointerId); stickMove(e); });
stickEl.addEventListener('pointermove', (e) => { if (stickEl.hasPointerCapture(e.pointerId)) stickMove(e); });
const stickEnd = () => { stick.x = stick.y = 0; knob.style.transform = ''; };
stickEl.addEventListener('pointerup', stickEnd); stickEl.addEventListener('pointercancel', stickEnd);
function walkStep(dt) {
  const f = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0) - stick.y;
  const s = (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0) + stick.x;
  const moving = Math.abs(f) > 0.02 || Math.abs(s) > 0.02;
  if (moving) {
    const sp = (keys.has('ShiftLeft') || keys.has('ShiftRight') ? 6.5 : 3.0) * dt, l = Math.max(1, Math.hypot(f, s));
    const dx = (-Math.sin(yaw) * f + Math.cos(yaw) * s) / l * sp, dz = (-Math.cos(yaw) * f - Math.sin(yaw) * s) / l * sp;
    const p = camera.position;
    if (walkable(p.x + dx, p.z + dz)) { p.x += dx; p.z += dz; }
    else if (walkable(p.x + dx, p.z)) p.x += dx;
    else if (walkable(p.x, p.z + dz)) p.z += dz;
  }
  const ty = floorAt(camera.position.x, camera.position.z) + eyeH, dy = ty - camera.position.y;
  if (Math.abs(dy) > 0.002) { camera.position.y += dy * Math.min(1, dt * 9); dirty = true; }
  camera.quaternion.setFromEuler(euler.set(pitch, yaw, 0, 'YXZ'));
  if (moving) dirty = true;
}
let fly = null;
const tmpCam = new THREE.PerspectiveCamera();
function flyTo(name) {
  const v = views()[name]; if (!v) return;
  tmpCam.position.copy(v.pos); tmpCam.lookAt(v.look);
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  orbit.enabled = false;
  fly = { p0: camera.position.clone(), q0: camera.quaternion.clone(), p1: tmpCam.position.clone(), q1: tmpCam.quaternion.clone(), t: 0, dur: still ? 0.001 : 1.1, v };
  markView(name);
  try { history.replaceState(null, '', '#' + name); } catch (e) { /* a sandboxed frame may refuse */ }
}
function jumpTo(name) { flyTo(name); if (fly) fly.dur = 0.001; }
function flyStep(dt) {
  fly.t = Math.min(1, fly.t + dt / fly.dur);
  const k = fly.t * fly.t * (3 - 2 * fly.t);
  camera.position.lerpVectors(fly.p0, fly.p1, k); camera.quaternion.slerpQuaternions(fly.q0, fly.q1, k); dirty = true;
  if (fly.t >= 1) {
    const v = fly.v; fly = null;
    if (v.mode === 'walk') { eyeH = THREE.MathUtils.clamp(v.pos.y - floorAt(v.pos.x, v.pos.z), 1.2, 1.8); mode = 'orbit'; setMode('walk'); }
    else { mode = 'walk'; setMode('orbit'); orbit.target.copy(v.look); orbit.update(); }
  }
}
function markView(name) {
  const row = $('views');
  for (const b of row.children) {
    b.setAttribute('aria-pressed', b.dataset.view === name);
    if (b.dataset.view === name && row.scrollWidth > row.clientWidth) row.scrollTo({ left: b.offsetLeft - (row.clientWidth - b.offsetWidth) / 2, behavior: 'smooth' });
  }
}
$('views').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) flyTo(b.dataset.view); });

// ---------------------------------------------------------------- size tags
const tags = [];
function addTag(text, p, zone) {
  const el = document.createElement('div'); el.className = 'tag'; el.textContent = text; el.hidden = true;
  $('labels').appendChild(el); tags.push({ el, p, zone });
}
function buildTags() {
  const cx = (V.fx[0] + V.fx[1]) / 2;
  addTag(`宴会厅 ${V.hw * 2} × ${V.len} m`, B(-4.6, -V.len + 4.5, 2.7), 'hall');
  addTag(`T台 ${V.tstage[0]} × ${V.tstage[1]} m`, B(0, -V.stage[1] - V.tstage[1] / 2, 0.75), 'hall');
  addTag(`留影区 ${V.photo[0]} × ${V.photo[1]} m`, B(V.fx[1] - 1.2, V.photoY, 3.4), 'foyer');
  addTag(`前厅走廊 宽 ${V.fx[1] - V.fx[0]} m`, B(cx, -27, 2.5), 'foyer');
  const east = V.tables.filter(t => t[0] > 0).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  const tt = east[Math.floor(east.length / 4)] || [5, -12];
  addTag(`圆桌 ${V.tables.length} 桌 · ${V.tables.length * V.seats} 位`, B(tt[0], tt[1], 1.9), 'hall');
  addTag(`舞台 ${V.stage[0]} × ${V.stage[1]} m`, B(-3.1, -1.0, 1.1), 'hall');
  const led = DATA.summary.hall.led_m || [8, 2.9];
  addTag(`LED 屏 ${led[0]} × ${led[1]} m`, B(2.6, -0.2, 3.5), 'hall');
  addTag('花门', B(0, V.aisleEnd - 0.3, 3.3), 'hall');
  addTag('签到区', B(V.fx[0] + 0.9, V.signY, 2.55), 'foyer');
  for (const t of tags) { t.el.hidden = false; t.w = t.el.offsetWidth + 8; t.h = t.el.offsetHeight + 14; t.el.hidden = true; }
}
const proj = new THREE.Vector3();
function placeTags() {
  const w = canvas.clientWidth, h = canvas.clientHeight, c = camera.position, above = c.y > 4.6;
  const placed = [...document.querySelectorAll('.top > .card, #views')].filter(e => e.offsetParent).map(e => { const r = e.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height }; });
  const zone = Math.abs(c.x) < V.hw && c.z > 0 && c.z < V.len ? 'hall' : (c.x > V.hw ? 'foyer' : 'out');
  for (const t of tags) {
    let on = show.tags && (above || zone === t.zone), x = 0, y = 0;
    if (on) { proj.copy(t.p).project(camera); on = proj.z < 1 && proj.z > -1 && Math.abs(proj.x) < 1.05 && Math.abs(proj.y) < 1.05; }
    if (on && t.p.distanceTo(c) < 1.2) on = false;
    if (on) {
      x = (proj.x + 1) / 2 * w; y = (1 - proj.y) / 2 * h - 10;
      x = Math.min(Math.max(x, t.w / 2 + 6), w - t.w / 2 - 6);
      on = !placed.some(b => Math.abs(b.x - x) < (b.w + t.w) / 2 && Math.abs(b.y - y) < (b.h + t.h) / 2);
    }
    t.el.hidden = !on;
    if (on) { placed.push({ x, y, w: t.w, h: t.h }); t.el.style.transform = `translate(-50%, -100%) translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`; }
  }
}

// ---------------------------------------------------------------- the lighting panel
const SLIDERS = {
  room:  { get: () => st.room * 100, set: (v) => { st.room = v / 100; }, text: (v) => v + '%' },
  decor: { get: () => st.decor * 100, set: (v) => { st.decor = v / 100; }, text: (v) => v + '%' },
  spark: { get: () => st.spark * 100, set: (v) => { st.spark = v / 100; }, text: (v) => v + '%' },
  warm:  { get: () => st.warm * 100, set: (v) => { st.warm = v / 100; }, text: (v) => (v > 0 ? '暖 ' : v < 0 ? '冷 ' : '') + Math.abs(v) },
  expo:  { get: () => st.expo, set: (v) => { st.expo = v; }, text: (v) => (v > 0 ? '+' : '') + (+v).toFixed(2) },
  bloom: { get: () => st.bloom * 100, set: (v) => { st.bloom = v / 100; }, text: (v) => v + '%' },
};
function syncPanel(changed) {
  for (const k in SLIDERS) { const el = $('l-' + k); el.value = Math.round(SLIDERS[k].get() * 100) / 100; $('o-' + k).textContent = SLIDERS[k].text(+el.value); }
  for (const b of $('l-presets').children) b.setAttribute('aria-checked', b.dataset.preset === preset);
  $('l-note').textContent = PRESETS[preset].note;
  $('l-reset').disabled = !changed;
}
function setPreset(name) { preset = name; st = { ...PRESETS[name] }; applyLight(); syncPanel(false); }
for (const k in PRESETS) {
  const b = document.createElement('button'); b.type = 'button'; b.setAttribute('role', 'radio'); b.dataset.preset = k; b.textContent = PRESETS[k].label; b.title = PRESETS[k].note;
  $('l-presets').appendChild(b);
}
$('l-presets').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) setPreset(b.dataset.preset); });
for (const k in SLIDERS) $('l-' + k).addEventListener('input', (e) => { SLIDERS[k].set(+e.target.value); $('o-' + k).textContent = SLIDERS[k].text(+e.target.value); $('l-reset').disabled = false; applyLight(); });
$('l-reset').addEventListener('click', () => setPreset(preset));
$('l-more').addEventListener('click', () => { const open = $('l-fine').hidden; $('l-fine').hidden = !open; $('l-more').setAttribute('aria-expanded', open); $('l-more').textContent = open ? '收起' : '细调'; });
$('c-open').addEventListener('click', () => { const c = $('controls'), open = c.classList.toggle('folded') === false; $('c-open').setAttribute('aria-expanded', open); });
$('t-ceil').addEventListener('change', (e) => { show.ceiling = e.target.checked; invalidate(); });
$('t-tags').addEventListener('change', (e) => { show.tags = e.target.checked; invalidate(); });
$('t-door').addEventListener('change', (e) => {
  show.doors = e.target.checked; for (const o of doorLeaves) o.visible = !show.doors;
  if (mode === 'walk' && !walkable(camera.position.x, camera.position.z)) { const p = nearestWalkable(camera.position.x, camera.position.z); camera.position.x = p[0]; camera.position.z = p[1]; }
  invalidate();
});
setPreset('soft');

// ---------------------------------------------------------------- load
function progress(f, text) { $('load-bar').style.width = Math.round(f * 100) + '%'; if (text) $('load-text').textContent = text; }
function fail(msg) { $('loading').hidden = false; $('loading').classList.add('err'); $('load-text').textContent = '没有载入成功：' + msg; }
$('load-retry').addEventListener('click', () => location.reload());
// lightmaps: 2048 px, or the 1024 px copies on phones and small-memory devices (a quarter of the memory; the soft light hardly changes)
const smallMaps = coarse || (navigator.deviceMemory || 8) <= 4;
async function texture(p, srgb = true) {
  const path = smallMaps && DATA.bake.lm1k ? p.replace(/\.webp$/, '_1k.webp') : p;
  const blob = new Blob([await fileBytes(path)], { type: path.endsWith('.webp') ? 'image/webp' : 'image/png' });
  const bmp = await createImageBitmap(blob, { imageOrientation: 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
  const t = new THREE.Texture(bmp); t.needsUpdate = true;
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.flipY = false; t.channel = 1;
  t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4;
  return t;
}
// panoramas: .hdr (single-file version), or RGBE packed into a PNG (hosted page), unpacked on the GPU into a half-float target
async function panorama(p) {
  if (p.endsWith('.hdr')) {
    const d = new HDRLoader().setDataType(THREE.HalfFloatType).parse(await fileBytes(p));
    const hdr = new THREE.DataTexture(d.data, d.width, d.height, THREE.RGBAFormat, d.type);
    Object.assign(hdr, { colorSpace: THREE.LinearSRGBColorSpace, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, flipY: true, needsUpdate: true });
    hdr.mapping = THREE.EquirectangularReflectionMapping;
    return hdr;
  }
  const bmp = await createImageBitmap(new Blob([await fileBytes(p)], { type: 'image/png' }), { imageOrientation: 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
  const src = new THREE.Texture(bmp);
  Object.assign(src, { flipY: false, premultiplyAlpha: false, colorSpace: THREE.NoColorSpace, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false, needsUpdate: true });
  const rt = new THREE.WebGLRenderTarget(bmp.width, bmp.height, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
  const mat = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { t: { value: src } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    // value = (byte + 0.5) / 256 * 2^(exponent - 128); the picture's first row is the top, a texture's v = 1
    fragmentShader: 'uniform sampler2D t; varying vec2 vUv; void main(){ vec4 c = texture2D(t, vec2(vUv.x, 1.0 - vUv.y)); float e = floor(c.a * 255.0 + 0.5);' +
      ' gl_FragColor = e < 1.0 ? vec4(0.0, 0.0, 0.0, 1.0) : vec4((floor(c.rgb * 255.0 + 0.5) + 0.5) * exp2(e - 136.0), 1.0); }' });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat), sc = new THREE.Scene(); sc.add(quad);
  const prev = renderer.getRenderTarget(); renderer.setRenderTarget(rt); renderer.render(sc, new THREE.Camera()); renderer.setRenderTarget(prev);
  src.dispose(); mat.dispose(); quad.geometry.dispose(); bmp.close?.();
  rt.texture.mapping = THREE.EquirectangularReflectionMapping; rt.texture.colorSpace = THREE.LinearSRGBColorSpace;
  return rt;
}
async function start() {
  DATA = EMBED ? EMBED.scene : await fileJSON('model/scene.json');
  readSummary(DATA.summary);
  const bk = DATA.bake; dl.hint = bk.sizes || {};
  progress(0.04, '正在载入灯光、反射环境和场地模型…');
  dl.onChange = () => progress(0.04 + 0.8 * dlFraction());
  // the model: a Draco GLB (single-file version, decoder embedded) or, on the hosted page, a plain GLB gzipped inside JSON,
  // unpacked by the browser itself (no third-party decoder)
  const loader = new GLTFLoader(); let draco = null;
  // the model's own textures: through <img> (blob: images are allowed on the artifact host) instead of three's default
  // fetch(blob:) + createImageBitmap, which a page policy without blob: in connect-src would block
  loader.register((parser) => { parser.textureLoader = new THREE.TextureLoader(parser.options.manager); return { name: 'img_textures' }; });
  if (!(bk.model || '').endsWith('.json')) {
    draco = new DRACOLoader();
    if (EMBED) draco._loadLibrary = (url, type) => Promise.resolve(type === 'arraybuffer' ? b64bytes(EMBED.dracoWasm).buffer : EMBED.dracoWrapper);
    else draco.setDecoderPath('./draco/');
    loader.setDRACOLoader(draco);
  }
  const unpack = async (buf) => {
    if (!(bk.model || '').endsWith('.json')) return buf;
    const j = JSON.parse(new TextDecoder().decode(buf));
    if (j.glb) return b64bytes(j.glb).buffer;
    return new Response(new Blob([b64bytes(j.gz)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  };
  const ids = Object.keys(bk.atlases);
  const [lmPairs, hdrs, gltf] = await Promise.all([
    Promise.all(ids.map(async (id) => [id, { room: await texture(bk.atlases[id].room), decor: await texture(bk.atlases[id].decor) }])),
    Promise.all(Object.entries(bk.env).map(async ([z, p]) => [z, await panorama(p)])),
    fileBytes(bk.model || 'model/venue.wasm').then(unpack).then((buf) => new Promise((res, rej) => loader.parse(buf, '', res, rej))),
  ]);
  dl.onChange = null; draco?.dispose();
  const lm = Object.fromEntries(lmPairs);
  for (const id of ids) atlasUniforms[id] = { room: { value: new THREE.Vector3() }, decor: { value: new THREE.Vector3() } };
  const env = {}, pm = new THREE.PMREMGenerator(renderer);
  for (const [z, hdr] of hdrs) { env[z] = pm.fromEquirectangular(hdr.isRenderTarget ? hdr.texture : hdr).texture; hdr.dispose(); }
  pm.dispose();
  progress(0.88, '正在摆放花艺…');
  const protos = {}, cache = new Map();
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const ud = { ...(o.parent?.userData || {}), ...o.userData };
    const layer = ud.layer || '其他';
    (layers[layer] = layers[layer] || []).push(o);
    if (ud.proto) { (protos[ud.proto] = protos[ud.proto] || []).push(o); o.visible = false; return; }
    if (/^宴会厅_门扇|^宴会厅_门拉手/.test(o.name)) doorLeaves.push(o);
    const src = o.material, name = src?.name || '';
    const zone = ud.zone || 'hall';
    for (const k of ['map', 'normalMap', 'roughnessMap']) if (src?.[k]) src[k].anisotropy = MAX_ANISO;    // floors and cloth at grazing angles
    let key, make;
    if (GLOW[name]) { key = 'glow|' + name; make = () => glowMaterial(src, GLOW[name]); }
    else if (o.geometry.attributes._lmr) { key = 'vb|' + src.uuid + '|' + zone; make = () => vertexBakedMaterial(src, env[zone] || env.hall); }
    else if (ud.lm && lm[ud.lm]) { key = 'lm|' + src.uuid + '|' + ud.lm + '|' + zone; make = () => bakedMaterial(src, ud.lm, lm[ud.lm].room, lm[ud.lm].decor, env[zone] || env.hall); }
    else if (name === '玻璃') { key = 'glass|' + zone; make = () => { const m = src.clone(); m.envMap = env[zone] || env.hall; m.color.setScalar(0.02); m.transparent = true; m.opacity = 0.1; m.depthWrite = false; return m; }; }   // reflections only: no grey veil over the candles
    else { key = 'plain|' + src.uuid + '|' + zone; make = () => { const m = tuneSurface(src.clone()); m.envMap = env[zone] || env.hall; return m; }; }
    if (!cache.has(key)) cache.set(key, make());
    o.material = cache.get(key);
  });
  setLayer(['比例参考', '花艺_原型'], false);
  // instanced heads: per prototype part and per patch of floor (hall or foyer, 6 m bands along the hall) one InstancedMesh, so
  // whatever is out of view is skipped; the baked light of each head rides along as two per-instance attributes
  const instMats = new Map();
  for (const k in DATA.instances) {
    const [protoName, group] = k.split('|'), d = DATA.instances[k];
    const M = new Float32Array(b64bytes(d.m).buffer), Lb = b64bytes(d.l), n = M.length / 8;
    const lay = group === '吊顶灯饰_实例' ? SKY : '婚礼布置_花艺';
    if (protoName === 'bulb') {
      const pos = new Float32Array(n * 3); for (let i = 0; i < n; i++) pos.set([M[i * 8], M[i * 8 + 1], M[i * 8 + 2]], i * 3);
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      const cv = document.createElement('canvas'); cv.width = cv.height = 64; const cx = cv.getContext('2d'), gr = cx.createRadialGradient(32, 32, 0, 32, 32, 32);
      gr.addColorStop(0, 'rgba(255,250,235,1)'); gr.addColorStop(0.2, 'rgba(255,232,190,0.95)'); gr.addColorStop(0.5, 'rgba(255,205,140,0.25)'); gr.addColorStop(1, 'rgba(255,190,120,0)');
      cx.fillStyle = gr; cx.fillRect(0, 0, 64, 64);
      const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
      const pm = new THREE.PointsMaterial({ map: tex, size: 0.09, sizeAttenuation: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: true });
      const f = new THREE.Points(g, pm); f.name = 'fairy ' + k; gltf.scene.add(f); (layers[lay] = layers[lay] || []).push(f); fairies.push(f);
      continue;
    }
    const parts = protos[protoName]; if (!parts) continue;
    const buckets = new Map();
    for (let i = 0; i < n; i++) {
      const x = M[i * 8], z = M[i * 8 + 2], b = (x > V.hw ? 'f' : 'h') + Math.floor(z / 6);
      if (!buckets.has(b)) buckets.set(b, []); buckets.get(b).push(i);
    }
    const m4 = new THREE.Matrix4(), p = new THREE.Vector3(), q = new THREE.Quaternion(), sc = new THREE.Vector3();
    for (const idx of buckets.values()) {
      const c = idx.length, iR = new Uint8Array(c * 3), iD = new Uint8Array(c * 3);
      idx.forEach((i, j) => { iR.set(Lb.subarray(i * 6, i * 6 + 3), j * 3); iD.set(Lb.subarray(i * 6 + 3, i * 6 + 6), j * 3); });
      const aR = new THREE.InstancedBufferAttribute(iR, 3, true), aD = new THREE.InstancedBufferAttribute(iD, 3, true);
      for (const part of parts) {
        const geo = new THREE.BufferGeometry(); geo.index = part.geometry.index;          // shares the prototype's vertices
        for (const a in part.geometry.attributes) geo.setAttribute(a, part.geometry.attributes[a]);
        geo.setAttribute('iRoom', aR); geo.setAttribute('iDecor', aD);
        const mk = protoName + '|' + part.material.uuid;
        if (!instMats.has(mk)) instMats.set(mk, protoName === 'crystal' ? glowMaterialFor(part.material) : instancedMaterial(part.material, protoName));
        const im = new THREE.InstancedMesh(geo, instMats.get(mk), c);
        idx.forEach((i, j) => { const o = i * 8; p.set(M[o], M[o + 1], M[o + 2]); q.set(M[o + 3], M[o + 4], M[o + 5], M[o + 6]); sc.setScalar(M[o + 7]); im.setMatrixAt(j, m4.compose(p, q, sc)); });
        im.instanceMatrix.needsUpdate = true; im.computeBoundingSphere(); im.name = 'heads ' + k; im.frustumCulled = true;
        gltf.scene.add(im); (layers[lay] = layers[lay] || []).push(im);
      }
    }
  }
  scene.add(gltf.scene);
  for (const o of doorLeaves) o.visible = !show.doors;
  buildTags();
  applyLight();
  const h0 = decodeURIComponent(location.hash.slice(1));
  jumpTo(views()[h0] ? h0 : 'bird');
  addEventListener('hashchange', () => { const h = decodeURIComponent(location.hash.slice(1)); if (views()[h]) flyTo(h); });
  progress(1);
  $('loading').hidden = true; invalidate();
  if (EMBED) { EMBED.files = null; EMBED.dracoWasm = null; }      // the single-file version: let the embedded copies go
  DATA.instances = null;
  window.__wedding = { camera, scene, renderer, layers, flyTo, jumpTo, setMode, setPreset, views, applyLight, get light() { return st; }, set light(v) { Object.assign(st, v); applyLight(); }, composer, bloom, grade, get mode() { return mode; } };
}
const crystalMats = new Map();
function glowMaterialFor(src) {
  if (!crystalMats.has(src.uuid)) crystalMats.set(src.uuid, glowMaterial(src, 'spark'));
  return crystalMats.get(src.uuid);
}
start().catch((e) => { console.error(e); fail(e && e.message ? e.message : '网络或文件问题'); });

// ---------------------------------------------------------------- frame loop: draws only when something changed
let last = performance.now();
function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  if (V) {
    if (fly) flyStep(dt);
    else if (mode === 'walk') walkStep(dt);
    else orbit.update();
    const below = camera.position.y < 4.6;
    setLayer(CEILING, show.ceiling && below);
    setLayer([SKY], below);
    if (dirty) { dirty = false; composer.render(); placeTags(); }
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
