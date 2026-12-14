// Prepare the reference photos for Codex: shrink to 1600 px and black out the big screen in hall_a
// (it shows a family's baby photos, which the room model does not need).
// usage: node tools/prep.cjs <path to sharp module>
const path = require('path');
const sharp = require(process.argv[2]);
const root = path.join(__dirname, '..');
const jobs = [
  // name, list of [x, y, w, h] boxes to black out (in source pixels)
  ['hall_a', [[618, 715, 632, 235], [1950, 705, 50, 270]]],
  ['hall_b', []],
  ['hall_c', []],
  ['foyer_a', []],
  ['foyer_b', []],
];
(async () => {
  for (const [name, boxes] of jobs) {
    const src = path.join(root, 'photos', name + '.jpg');
    let img = sharp(src);
    if (boxes.length) {
      const comps = [];
      for (const [x, y, w, h] of boxes) {
        const buf = await sharp({ create: { width: w, height: h, channels: 3, background: '#0b0b0d' } }).png().toBuffer();
        comps.push({ input: buf, left: x, top: y });
      }
      img = sharp(await img.composite(comps).jpeg({ quality: 95 }).toBuffer());
    }
    const out = path.join(root, 'in', name + '.jpg');
    await img.resize({ width: 1600, height: 1600, fit: 'inside' }).jpeg({ quality: 88 }).toFile(out);
    console.log('wrote', out);
  }
})();
