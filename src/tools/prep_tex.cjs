// Prepare the Codex textures for the model.
//  - tone variants: the stone came out more yellow and contrasty than on site
//  - a seamless carpet tile: mirrored repeats gave butterfly patterns, plain repeats showed the cut edges
// usage: node tools/prep_tex.cjs      (reads and writes textures/)
const path = require('path');
const fs = require('fs');
const sharp = require(path.join(__dirname, 'node_modules', 'sharp'));
const dir = path.join(__dirname, '..', 'textures');
const tones = [
  // source, output, saturation, brightness, contrast (1 = unchanged; <1 flattens the veining towards mid tone)
  ['marble_wall.png', 'marble_wall_soft.png', 0.62, 1.08, 0.60],     // hall walls and pilasters: pale cream, faint grain
  ['marble_floor.png', 'marble_floor_light.png', 0.55, 1.10, 0.8],   // foyer walls: lighter than the floor
];
// Make an image repeat without a visible edge: cut a band off the right and bottom and cross-fade it over the
// opposite edge. The result is smaller by that band (FADE of the size), so one tile covers that much less floor.
const FADE = 0.16;
async function seamless(src, out) {
  const { data, info } = await sharp(path.join(dir, src)).removeAlpha().raw().toBuffer({ resolveWithObject: true });
  const W = info.width, H = info.height, C = info.channels, fw = Math.round(W * FADE), fh = Math.round(H * FADE);
  const ease = (t) => t * t * (3 - 2 * t);
  // pass 1: horizontal
  const W2 = W - fw, a = Buffer.alloc(W2 * H * C);
  for (let y = 0; y < H; y++) for (let x = 0; x < W2; x++) for (let c = 0; c < C; c++) {
    const p = data[(y * W + x) * C + c];
    a[(y * W2 + x) * C + c] = x < fw ? Math.round(p * ease(x / fw) + data[(y * W + x + W2) * C + c] * (1 - ease(x / fw))) : p;
  }
  // pass 2: vertical
  const H2 = H - fh, b = Buffer.alloc(W2 * H2 * C);
  for (let y = 0; y < H2; y++) for (let x = 0; x < W2; x++) for (let c = 0; c < C; c++) {
    const p = a[(y * W2 + x) * C + c];
    b[(y * W2 + x) * C + c] = y < fh ? Math.round(p * ease(y / fh) + a[((y + H2) * W2 + x) * C + c] * (1 - ease(y / fh))) : p;
  }
  await sharp(b, { raw: { width: W2, height: H2, channels: C } }).png().toFile(path.join(dir, out));
  console.log('wrote', out, W2 + 'x' + H2);
}
(async () => {
  for (const [src, out, sat, bri, con] of tones) {
    // linear(a, b): out = a * in + b; keep the mid tone (about 200) where it is while reducing contrast
    await sharp(path.join(dir, src)).modulate({ saturation: sat, brightness: bri }).linear(con, 200 * (1 - con)).png().toFile(path.join(dir, out));
    console.log('wrote', out);
  }
  await seamless('carpet.png', 'carpet_seamless.png');
  // wedding version (champagne gold + red): red aisle carpet and gold jacquard cloth as repeating tiles; the jacquard is pushed
  // from pale beige towards champagne gold
  if (fs.existsSync(path.join(dir, 'carpet_red.png'))) {                       // lifted from dark wine to a livelier red
    await seamless('carpet_red.png', 'carpet_tmp.png');
    await sharp(path.join(dir, 'carpet_tmp.png')).modulate({ brightness: 1.5, saturation: 1.15 }).png().toFile(path.join(dir, 'carpet_red_seamless.png'));
    // the same damask in champagne gold, for the champagne scheme's aisle and stage carpet
    // (two passes: sharp applies recomb before modulate whatever the order of the calls)
    const grey = await sharp(path.join(dir, 'carpet_tmp.png')).modulate({ saturation: 0 }).linear(2.2, 100).png().toBuffer();
    await sharp(grey).recomb([[1.06, 0, 0], [0, 0.89, 0], [0, 0, 0.63]]).png().toFile(path.join(dir, 'carpet_gold_seamless.png'));
    await sharp(grey).recomb([[1.02, 0, 0], [0, 0.90, 0], [0, 0, 0.72]]).png().toFile(path.join(dir, 'carpet_champagne_seamless.png'));
    fs.unlinkSync(path.join(dir, 'carpet_tmp.png')); console.log('wrote carpet_red_seamless.png (lifted)');
  }
  if (fs.existsSync(path.join(dir, 'jacquard_gold.png'))) {
    await seamless('jacquard_gold.png', 'jacquard_tmp.png');
    await sharp(path.join(dir, 'jacquard_tmp.png')).recomb([[1.0, 0, 0], [0, 0.93, 0], [0, 0, 0.80]]).modulate({ saturation: 0.9, brightness: 1.0 }).png().toFile(path.join(dir, 'jacquard_gold_seamless.png'));
    // elegant champagne (WebGL version): lighter beige champagne, less yellow
    const jgrey = await sharp(path.join(dir, 'jacquard_tmp.png')).modulate({ saturation: 0 }).linear(0.6, 59).png().toBuffer();     // softer damask: grey mottling read as stains
    await sharp(jgrey).recomb([[0.98, 0, 0], [0, 0.80, 0], [0, 0, 0.58]]).png().toFile(path.join(dir, 'jacquard_champagne_seamless.png'));
    fs.unlinkSync(path.join(dir, 'jacquard_tmp.png')); console.log('wrote jacquard_gold_seamless.png (toned), jacquard_champagne_seamless.png');
  }
  // LED wall picture for the wedding version: the screen is 8 x 2.9 m, so only a wide band of the image is used.
  // The other colour schemes reuse the same picture, tinted.
  if (fs.existsSync(path.join(dir, 'led_green.png'))) {
    const band = { left: 0, top: 220, width: 1536, height: 557 };
    await sharp(path.join(dir, 'led_green.png')).extract(band).png().toFile(path.join(dir, 'led_green_band.png'));
    await sharp(path.join(dir, 'led_green.png')).extract(band).tint({ r: 236, g: 200, b: 150 }).modulate({ brightness: 1.05 }).png().toFile(path.join(dir, 'led_champagne_band.png'));
    // red scheme: the flower shapes in gold on a deep red ground (dark parts of the picture become the gold lines)
    const lines = await sharp(path.join(dir, 'led_green.png')).extract(band).greyscale().negate().linear(1.9, -25).toColourspace('srgb').tint({ r: 240, g: 185, b: 80 }).png().toBuffer();
    await sharp({ create: { width: band.width, height: band.height, channels: 3, background: '#7d0d0d' } })
      .composite([{ input: lines, blend: 'screen' }]).png().toFile(path.join(dir, 'led_red_band.png'));
    console.log('wrote led_green_band.png, led_champagne_band.png, led_red_band.png');
  }
  // LED picture of the wedding version: middle band of a Codex background + the welcome title from the planner's reference.
  //   led_wedding_band.png      champagne scheme: the silk background deepened from ivory to champagne gold, bronze lettering
  //   led_wedding_band_red.png  red-and-gold alternative: red silk, gold lettering, a double-happiness character above it
  async function ledBand(src, out, red) {
    if (!fs.existsSync(path.join(dir, src))) return;
    const meta = await sharp(path.join(dir, src)).metadata();
    const bandH = Math.round(meta.width * 2.9 / 8.0), top = Math.round((meta.height - bandH) / 2);
    const W = 2400, H = 870;
    const ink = red ? ['#fff0c4', '#f0c66a', '#5a0808', '#f3d48a', '#f6dfa6'] : ['#6e4718', '#3f2609', '#ffe9bd', '#6a4416', '#5a3a12'];     // title top, title bottom, halo, lines, small caps
    const xi = red ? `<g font-family="Songti SC, STSong, Kaiti SC" font-weight="900" text-anchor="middle">
        <circle cx="1200" cy="150" r="86" fill="none" stroke="${ink[3]}" stroke-width="3" opacity="0.9"/><circle cx="1200" cy="150" r="96" fill="none" stroke="${ink[3]}" stroke-width="1.5" opacity="0.6"/>
        <text x="1200" y="198" font-size="132" fill="url(#g)">囍</text></g>` : '';
    const dy = red ? 60 : 0;                                    // the title moves down a little to make room for the character
    const title = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">
      <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${ink[0]}"/><stop offset="1" stop-color="${ink[1]}"/></linearGradient>
      <filter id="b" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="14"/></filter></defs>
      ${xi}
      <g font-family="Kaiti SC, STKaiti, Songti SC" font-weight="700" font-size="150" text-anchor="middle" letter-spacing="12">
        <g fill="${ink[2]}" opacity="0.9" filter="url(#b)"><text x="1085" y="${372 + dy}">欢迎大家来到</text><text x="1330" y="${556 + dy}">我们的婚礼</text></g>
        <g fill="url(#g)"><text x="1085" y="${372 + dy}">欢迎大家来到</text><text x="1330" y="${556 + dy}">我们的婚礼</text></g>
      </g>
      <g fill="none" stroke="${ink[3]}" stroke-width="3" stroke-linecap="round" opacity="0.85">
        <path d="M 1010 ${640 + dy} L 1150 ${640 + dy} M 1250 ${640 + dy} L 1390 ${640 + dy}"/></g>
      <circle cx="1200" cy="${640 + dy}" r="5" fill="${ink[3]}"/>
      <text x="1200" y="${712 + dy}" font-family="Didot, Baskerville" font-size="40" letter-spacing="15" text-anchor="middle" fill="${ink[4]}">WELCOME TO OUR WEDDING</text></svg>`;
    let img = sharp(path.join(dir, src)).extract({ left: 0, top, width: meta.width, height: bandH }).resize(W, H, { fit: "fill" });
    if (!red && src === 'led_champagne.png') img = sharp(await img.recomb([[0.97, 0, 0], [0, 0.80, 0], [0, 0, 0.53]]).modulate({ brightness: 0.93, saturation: 1.1 }).linear(1.12, -22).png().toBuffer());   // ivory -> champagne gold, a little more contrast in the folds
    await img.composite([{ input: Buffer.from(title) }]).png().toFile(path.join(dir, out));
    console.log("wrote", out, "from", src);
  }
  await ledBand(fs.existsSync(path.join(dir, 'led_gold.png')) ? 'led_gold.png' : 'led_champagne.png', 'led_wedding_band.png', false);
  await ledBand('led_redgold.png', 'led_wedding_band_red.png', true);
  // elegant champagne (WebGL version): the gold band softened towards beige champagne
  if (fs.existsSync(path.join(dir, 'led_wedding_band.png'))) {
    const lg = await sharp(path.join(dir, 'led_wedding_band.png')).modulate({ saturation: 0.72, brightness: 1.03 }).png().toBuffer();
    await sharp(lg).recomb([[1.0, 0, 0], [0, 0.97, 0], [0, 0, 0.93]]).png().toFile(path.join(dir, 'led_wedding_band_elegant.png'));
    console.log('wrote led_wedding_band_elegant.png');
  }
})();
