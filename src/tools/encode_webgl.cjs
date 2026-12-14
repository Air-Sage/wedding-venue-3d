// Lightmaps for the WebGL version: the PNGs the bake wrote (webgl/bake/png, sRGB-encoded irradiance x scale) -> WebP in
// webgl/site/model/lm. Lossy WebP at high quality keeps the smooth gradients and is about a tenth of the PNG.
// Also writes half-size copies (*_1k.webp) and marks scene.json so the page can use them on phones.
// usage: node tools/encode_webgl.cjs [quality=90]
const path = require('path'), fs = require('fs');
const sharp = require(path.join(__dirname, 'node_modules', 'sharp'));
const root = path.join(__dirname, '..'), src = path.join(root, 'webgl', 'bake', 'png'), out = path.join(root, 'webgl', 'site', 'model', 'lm');
const q = +(process.argv[2] || 90);
fs.mkdirSync(out, { recursive: true });
(async () => {
  let total = 0, total1k = 0;
  for (const f of fs.readdirSync(src).filter(f => f.endsWith('.png')).sort()) {
    const o = path.join(out, f.replace(/\.png$/, '.webp'));
    await sharp(path.join(src, f)).removeAlpha().webp({ quality: q, smartSubsample: true, effort: 5 }).toFile(o);
    const kb = fs.statSync(o).size / 1024; total += kb; console.log(f, '->', path.basename(o), kb.toFixed(0) + ' KB');
    // half-size copy for phones and small-memory devices (the page picks it): a quarter of the GPU memory
    const o1 = o.replace(/\.webp$/, '_1k.webp'), meta = await sharp(path.join(src, f)).metadata();
    await sharp(path.join(src, f)).removeAlpha().resize(Math.round(meta.width / 2), Math.round(meta.height / 2), { kernel: 'mitchell' })
      .webp({ quality: q, smartSubsample: true, effort: 5 }).toFile(o1);
    total1k += fs.statSync(o1).size / 1024;
  }
  console.log('total', (total / 1024).toFixed(1) + ' MB', '(half-size copies', (total1k / 1024).toFixed(1) + ' MB)');
  const sj = path.join(root, 'webgl', 'site', 'model', 'scene.json'), scene = JSON.parse(fs.readFileSync(sj, 'utf8'));
  scene.bake.lm1k = true; fs.writeFileSync(sj, JSON.stringify(scene));
})();
