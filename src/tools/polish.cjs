// Finish a ceremony-lighting render the way a photo would come out of the camera: glow round the bright parts
// (LED, candle flames, lit flowers), a little more contrast and warmth, darker corners. Plans and bird's-eye views are only converted.
// usage: node tools/polish.cjs <renders dir> <out dir> [name ...]      (default: every wed_* / view_* / bird_* / plan_*labeled png)
const path = require('path'), fs = require('fs');
const sharp = require(path.join(__dirname, 'node_modules', 'sharp'));
const [src, out, ...names] = process.argv.slice(2);
const list = names.length ? names : fs.readdirSync(src).filter(f => /^(wed_|view_|bird_|plan_floor_labeled).*\.png$/.test(f)).map(f => f.replace(/\.png$/, ''));
fs.mkdirSync(out, { recursive: true });
const CROP_TOP = { wed_stage: 0.09, wed_aisle: 0.08, view_hall_from_stage: 0.10 };     // share of the picture cut off the top: less ceiling
(async () => {
  for (const n of list) {
    const file = path.join(src, n + '.png');
    if (!fs.existsSync(file)) { console.log('missing', n); continue; }
    const { width: W, height: H } = await sharp(file).metadata();
    const flat = sharp(file).removeAlpha();
    if (/^(bird_|plan_)/.test(n) || /_bright$/.test(n)) { await flat.jpeg({ quality: 92 }).toFile(path.join(out, n + '.jpg')); console.log('converted', n); continue; }
    // glow from the brightest parts only (screen, lamps, flames, lit petals): a tight one and a wide soft one
    // The glow is scaled back where much of the picture is near white (a lit drape wall), or it would wash the picture out.
    const hot = await sharp(file).removeAlpha().linear(3.4, -3.4 * 228).png().toBuffer();
    const st = await sharp(hot).stats(), share = st.channels.slice(0, 3).reduce((a, c) => a + c.mean, 0) / 3 / 255;     // 0..1
    const k = Math.max(0.3, Math.min(1, 0.022 / Math.max(share, 1e-4)));
    const tight = await sharp(file).removeAlpha().linear(4.4, -4.4 * 234).blur(Math.max(2, W / 200)).linear(0.5 * k, 0).toBuffer();
    const wide = await sharp(hot).blur(Math.max(4, W / 36)).linear(0.36 * k, 0).toBuffer();
    // darker towards the top and the corners, as a photographer would grade it: the eye stays on the flowers, not the ceiling
    const shade = Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}"><defs>
      <radialGradient id="v" cx="50%" cy="56%" r="78%"><stop offset="0.5" stop-color="#fff"/><stop offset="1" stop-color="#aaa39b"/></radialGradient>
      <linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b4aca4"/><stop offset="0.42" stop-color="#fff"/></linearGradient></defs>
      <rect width="100%" height="100%" fill="url(#v)"/><rect width="100%" height="100%" fill="url(#t)" style="mix-blend-mode:multiply"/></svg>`);
    const top = Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}"><defs>
      <linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b9b1a8"/><stop offset="0.42" stop-color="#fff"/></linearGradient></defs><rect width="100%" height="100%" fill="url(#t)"/></svg>`);
    const glow = await flat.composite([{ input: tight, blend: 'screen' }, { input: wide, blend: 'screen' }]).png().toBuffer();
    const cut = CROP_TOP[n] ? Math.round(H * CROP_TOP[n]) : 0;
    let img = sharp(await sharp(glow).composite([{ input: shade, blend: 'multiply' }, { input: top, blend: 'multiply' }]).png().toBuffer());
    if (cut) img = img.extract({ left: 0, top: cut, width: W, height: H - cut });
    await img.modulate({ saturation: 0.95 }).linear(1.08, -9).jpeg({ quality: 92 }).toFile(path.join(out, n + '.jpg'));
    console.log('polished', n, 'bright share', share.toFixed(3), 'glow', k.toFixed(2));
  }
})();
