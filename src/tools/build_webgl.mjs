// Build the WebGL version (webgl/) from webgl/src and the baked model in webgl/site/model.
//   node tools/build_webgl.mjs            -> webgl/site/index.html + app.js (artifact format: the host adds the document skeleton)
//                                           and 婚礼现场_WebGL版_本地版.html : ONE file, opens by double-click, works offline
//   node tools/build_webgl.mjs --pages D  -> D/ : the same site as full documents, for a plain web server (GitHub Pages)
// The bake (Blender) writes webgl/site/model/: venue.wasm (a GLB; the page host refuses .glb), scene.json, lm/*.webp, env/*.hdr.
// For the hosted page this script adds copies in formats the host can review for sharing: the model as base64 inside
// model/venue.json, the panoramas as RGBE packed into lossless PNG (model/env/*.png, decoded on the GPU by the page).
// The single-file version keeps the raw GLB and .hdr (no double encoding).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(here, '..'), wg = path.join(root, 'webgl'), site = path.join(wg, 'site');
const require = createRequire(import.meta.url);
const esbuild = require(path.join(here, 'node_modules', 'esbuild'));

const page = fs.readFileSync(path.join(wg, 'src', 'page.html'), 'utf8');
const [headPart, markup] = page.split('<!--MARKUP-->');
const HEAD = '<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n' +
  '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n' +
  '<style>:root{color-scheme:light;padding:env(safe-area-inset-top,0px) 0 env(safe-area-inset-bottom,0px)}' +
  'body{margin:0;font:14px system-ui,sans-serif}img{max-width:100%}[hidden]{display:none!important}</style>\n';

// one classic script with three.js inside; whitespace and syntax minified only: names are kept, because DRACOLoader builds
// its worker from a function's toString()
const bundle = esbuild.buildSync({ entryPoints: [path.join(wg, 'src', 'main.js')], bundle: true, format: 'iife', write: false, target: 'es2020',
  minifyWhitespace: true, minifySyntax: true, legalComments: 'none', nodePaths: [path.join(here, 'node_modules')] }).outputFiles[0].text;
fs.mkdirSync(site, { recursive: true });
fs.writeFileSync(path.join(site, 'app.js'), bundle);
fs.cpSync(path.join(root, 'web', 'draco'), path.join(site, 'draco'), { recursive: true });
// a complete document (doctype, charset, viewport): the artifact host serves the page as given
fs.writeFileSync(path.join(site, 'index.html'), HEAD + headPart.trim() + '\n</head>\n<body>\n' + markup.trim() + '\n<script src="./app.js"></script>\n</body>\n</html>\n');
console.log('wrote webgl/site/index.html + app.js', (bundle.length / 1048576).toFixed(2) + ' MB');

// every file the page loads, relative to the site root (for the single-file version and for a check of the publish list)
const sceneRaw = JSON.parse(fs.readFileSync(path.join(site, 'model', 'scene.json'), 'utf8'));
const bake0 = sceneRaw.bake;
bake0.envSrc = bake0.envSrc || bake0.env;                         // the panoramas as the bake wrote them (.hdr)
// the model without Draco (tools/dedraco.cjs), gzipped (the page unpacks it with the browser's DecompressionStream), as base64
const { dedraco } = require(path.join(here, 'dedraco.cjs'));
const plain = await dedraco(fs.readFileSync(path.join(site, 'model', 'venue.wasm')));
const gz = require('node:zlib').gzipSync(plain.glb, { level: 9 });
fs.writeFileSync(path.join(site, 'model', 'venue.json'), JSON.stringify({ gz: gz.toString('base64') }));
console.log('model without Draco:', plain.prims, 'primitives,', (plain.glb.length / 1048576).toFixed(1), 'MB, gzipped', (gz.length / 1048576).toFixed(1), 'MB');
const sharp = require(path.join(here, 'node_modules', 'sharp'));
const { HDRLoader } = await import(path.join(here, 'node_modules', 'three', 'examples', 'jsm', 'loaders', 'HDRLoader.js'));
const THREE = await import(path.join(here, 'node_modules', 'three', 'build', 'three.module.js'));
const envPng = {};
for (const [z, p] of Object.entries(bake0.envSrc)) {
  const buf = fs.readFileSync(path.join(site, p)), d = new HDRLoader().setDataType(THREE.FloatType).parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.length));
  const px = Buffer.alloc(d.width * d.height * 4);
  for (let i = 0; i < d.width * d.height; i++) {
    const r = d.data[i * 4], g = d.data[i * 4 + 1], b = d.data[i * 4 + 2], v = Math.max(r, g, b);
    if (!(v > 1e-32)) continue;
    const e = Math.ceil(Math.log2(v) + 1e-9), k = 256 / Math.pow(2, e);    // v = m * 2^e with m in [0.5, 1)
    px[i * 4] = Math.min(255, Math.floor(r * k)); px[i * 4 + 1] = Math.min(255, Math.floor(g * k)); px[i * 4 + 2] = Math.min(255, Math.floor(b * k)); px[i * 4 + 3] = e + 128;
  }
  envPng[z] = p.replace(/\.hdr$/, '.png');
  await sharp(px, { raw: { width: d.width, height: d.height, channels: 4 } }).png({ compressionLevel: 9 }).toFile(path.join(site, envPng[z]));
}
const scene = { ...sceneRaw, bake: { ...bake0, env: envPng, model: 'model/venue.json' } };
const lmFiles = Object.values(scene.bake.atlases).flatMap(a => [a.room, a.decor]);
const files = ['model/venue.json', ...lmFiles, ...(scene.bake.lm1k ? lmFiles.map(f => f.replace(/\.webp$/, '_1k.webp')) : []), ...Object.values(scene.bake.env)];
for (const f of files) if (!fs.existsSync(path.join(site, f))) throw new Error('missing ' + f);
// file sizes for the loading bar: a host that compresses JSON sends no usable Content-Length
scene.bake.sizes = Object.fromEntries(files.map(f => [f, fs.statSync(path.join(site, f)).size]));
fs.writeFileSync(path.join(site, 'model', 'scene.json'), JSON.stringify(scene));
console.log('wrote model/venue.json and', Object.values(envPng).join(', '));
fs.writeFileSync(path.join(site, 'files.json'), JSON.stringify(['index.html', 'app.js', 'model/scene.json', ...files], null, 1));     // the hosted page needs no Draco decoder

const safe = (s) => s.replace(/<\/(script)/gi, '<\\/$1').replace(/<!--/g, '<\\!--');
const pagesAt = process.argv.indexOf('--pages');
if (pagesAt > 0) {
  const out = path.resolve(process.argv[pagesAt + 1]);
  fs.mkdirSync(out, { recursive: true });
  for (const d of ['draco', 'model']) fs.cpSync(path.join(site, d), path.join(out, d), { recursive: true });
  fs.copyFileSync(path.join(site, 'app.js'), path.join(out, 'app.js'));
  fs.writeFileSync(path.join(out, 'index.html'), HEAD + headPart + '\n</head>\n<body>\n' + markup + '<script src="./app.js"></script>\n</body>\n</html>\n');
  fs.writeFileSync(path.join(out, '.nojekyll'), '');
  console.log('wrote site to', out);
} else {
  const eScene = { ...scene, bake: { ...scene.bake, env: bake0.envSrc, model: 'model/venue.wasm', lm1k: false, sizes: undefined } };
  const eFiles = ['model/venue.wasm', ...lmFiles, ...Object.values(bake0.envSrc)];
  const embed = { scene: eScene, files: Object.fromEntries(eFiles.map(f => [f, fs.readFileSync(path.join(site, f)).toString('base64')])),
    dracoWasm: fs.readFileSync(path.join(site, 'draco', 'draco_decoder.wasm')).toString('base64'),
    dracoWrapper: fs.readFileSync(path.join(site, 'draco', 'draco_wasm_wrapper.js'), 'utf8') };
  const html = HEAD + headPart + '\n</head>\n<body>\n' + markup +
    '<script>window.WEBGL_EMBED = ' + safe(JSON.stringify(embed)) + ';</script>\n<script>' + safe(bundle) + '</script>\n</body>\n</html>\n';
  const out = path.join(root, '婚礼现场_WebGL版_本地版.html');
  fs.writeFileSync(out, html);
  console.log('wrote', path.basename(out), (html.length / 1048576).toFixed(1) + ' MB');
}
