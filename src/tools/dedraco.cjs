// Turn the Draco-compressed GLB from the bake into a plain glTF binary that three.js reads without any decoder, then gzip it.
// Why: the hosted page should not ship third-party decoder binaries; the browser's own DecompressionStream undoes the gzip.
// Draco is decoded here, locally, with three.js's copy of the decoder (it never goes into the published files).
// Lightmap UVs (TEXCOORD_1, always 0..1) are stored as normalized 16-bit and normals as normalized 8-bit (KHR_mesh_quantization,
// which three's GLTFLoader reads natively); positions, texture UVs and the baked per-corner light stay 32-bit floats.
// usage (from tools/build_webgl.mjs): const { dedraco } = require('./dedraco.cjs'); const glb = await dedraco(buffer)
const fs = require('fs'), path = require('path');

let dracoPromise = null;
function draco() {
  if (!dracoPromise) {
    const file = path.join(__dirname, 'node_modules', 'three', 'examples', 'jsm', 'libs', 'draco', 'gltf', 'draco_decoder.js');
    const m = { exports: {} };
    new Function('module', 'exports', 'require', '__dirname', '__filename', fs.readFileSync(file, 'utf8'))(m, m.exports, require, path.dirname(file), file);
    dracoPromise = m.exports();
  }
  return dracoPromise;
}

const ARRAY = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const DT = { 5120: 'DT_INT8', 5121: 'DT_UINT8', 5122: 'DT_INT16', 5123: 'DT_UINT16', 5125: 'DT_UINT32', 5126: 'DT_FLOAT32' };
const COMPONENTS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };

function readGLB(buf) {
  const jsonLen = buf.readUInt32LE(12), json = JSON.parse(buf.slice(20, 20 + jsonLen).toString('utf8'));
  const binStart = 20 + jsonLen, binLen = buf.readUInt32LE(binStart);
  return { json, bin: buf.slice(binStart + 8, binStart + 8 + binLen) };
}
function writeGLB(json, bin) {
  const pad = (b, c) => Buffer.concat([b, Buffer.alloc((4 - (b.length % 4)) % 4, c)]);
  const j = pad(Buffer.from(JSON.stringify(json), 'utf8'), 0x20), b = pad(bin, 0);
  const head = Buffer.alloc(12); head.writeUInt32LE(0x46546c67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(12 + 8 + j.length + 8 + b.length, 8);
  const ch = (len, type) => { const c = Buffer.alloc(8); c.writeUInt32LE(len, 0); c.writeUInt32LE(type, 4); return c; };
  return Buffer.concat([head, ch(j.length, 0x4e4f534a), j, ch(b.length, 0x004e4942), b]);
}

async function dedraco(glb) {
  const D = await draco();
  const { json, bin } = readGLB(glb);
  const parts = []; let offset = 0;
  const views = [];
  function addView(bytes, stride, target) {
    const pad = (4 - (offset % 4)) % 4; if (pad) { parts.push(Buffer.alloc(pad)); offset += pad; }
    const v = { buffer: 0, byteOffset: offset, byteLength: bytes.length };
    if (stride) v.byteStride = stride; if (target) v.target = target;
    parts.push(bytes); offset += bytes.length; views.push(v); return views.length - 1;
  }
  // keep the views that are not Draco data (images): copy their bytes over
  const dracoViews = new Set();
  for (const m of json.meshes) for (const p of m.primitives) { const e = p.extensions?.KHR_draco_mesh_compression; if (e) dracoViews.add(e.bufferView); }
  const remap = new Map();
  json.bufferViews.forEach((v, i) => {
    if (dracoViews.has(i)) return;
    const s = v.byteOffset || 0; remap.set(i, addView(Buffer.from(bin.slice(s, s + v.byteLength)), v.byteStride, v.target));
  });
  for (const im of json.images || []) if (im.bufferView !== undefined) im.bufferView = remap.get(im.bufferView);
  for (const a of json.accessors) if (a.bufferView !== undefined && remap.has(a.bufferView)) a.bufferView = remap.get(a.bufferView);

  const decoder = new D.Decoder(); let quantized = 0, prims = 0;
  for (const m of json.meshes) for (const p of m.primitives) {
    const e = p.extensions?.KHR_draco_mesh_compression; if (!e) continue;
    const v = json.bufferViews[e.bufferView], s = v.byteOffset || 0;
    const arr = new Int8Array(bin.buffer, bin.byteOffset + s, v.byteLength);
    const mesh = new D.Mesh(); const st = decoder.DecodeArrayToMesh(arr, arr.byteLength, mesh);
    if (!st.ok() || mesh.ptr === 0) throw new Error('draco decode failed: ' + st.error_msg());
    // indices: 16-bit when they fit
    const nIdx = mesh.num_faces() * 3, ptrI = D._malloc(nIdx * 4); decoder.GetTrianglesUInt32Array(mesh, nIdx * 4, ptrI);
    const idx = new Uint32Array(D.HEAPF32.buffer, ptrI, nIdx).slice(); D._free(ptrI);
    let max = 0; for (const x of idx) if (x > max) max = x;
    const ia = json.accessors[p.indices], small = max < 65535;
    const iBytes = Buffer.from((small ? Uint16Array.from(idx) : idx).buffer);
    Object.assign(ia, { bufferView: addView(iBytes, 0, 34963), byteOffset: 0, componentType: small ? 5123 : 5125, count: nIdx });
    for (const [name, uid] of Object.entries(e.attributes)) {
      const acc = json.accessors[p.attributes[name]], A = ARRAY[acc.componentType], att = decoder.GetAttributeByUniqueId(mesh, uid);
      const nc = att.num_components(), np = mesh.num_points(), nv = np * nc, bytes = nv * A.BYTES_PER_ELEMENT;
      const ptr = D._malloc(bytes); decoder.GetAttributeDataArrayForAllPoints(mesh, att, D[DT[acc.componentType]], bytes, ptr);
      const data = new A(D.HEAPF32.buffer, ptr, nv).slice(); D._free(ptr);
      if (np !== acc.count || nc !== COMPONENTS[acc.type]) throw new Error('attribute size mismatch ' + name);
      if (name === 'TEXCOORD_1' && acc.componentType === 5126) {             // lightmap UVs: 0..1 -> normalized uint16
        const q = new Uint16Array(nv); for (let i = 0; i < nv; i++) q[i] = Math.round(Math.min(1, Math.max(0, data[i])) * 65535);
        Object.assign(acc, { bufferView: addView(Buffer.from(q.buffer), 0, 34962), byteOffset: 0, componentType: 5123, normalized: true });
        delete acc.min; delete acc.max; quantized++;
      } else if (name === 'NORMAL' && acc.componentType === 5126) {          // normals -> normalized int8, padded to 4 bytes
        const q = new Int8Array(np * 4);
        for (let i = 0; i < np; i++) for (let k = 0; k < 3; k++) q[i * 4 + k] = Math.round(Math.min(1, Math.max(-1, data[i * 3 + k])) * 127);
        Object.assign(acc, { bufferView: addView(Buffer.from(q.buffer), 4, 34962), byteOffset: 0, componentType: 5120, normalized: true });
        delete acc.min; delete acc.max; quantized++;
      } else {
        Object.assign(acc, { bufferView: addView(Buffer.from(data.buffer), 0, 34962), byteOffset: 0 });
      }
    }
    D.destroy(mesh); delete p.extensions.KHR_draco_mesh_compression;
    if (!Object.keys(p.extensions).length) delete p.extensions;
    prims++;
  }
  D.destroy(decoder);
  json.bufferViews = views;
  json.buffers = [{ byteLength: offset }];
  const drop = (l) => (l || []).filter(x => x !== 'KHR_draco_mesh_compression');
  json.extensionsUsed = [...new Set([...drop(json.extensionsUsed), 'KHR_mesh_quantization'])];
  json.extensionsRequired = [...new Set([...drop(json.extensionsRequired), 'KHR_mesh_quantization'])];
  return { glb: writeGLB(json, Buffer.concat(parts)), prims, quantized };
}
module.exports = { dedraco };
