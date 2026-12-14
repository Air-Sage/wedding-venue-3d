// Blend a model render half-transparent over a photo, to check that the model lines up with it.
// usage: node tools/overlay.cjs <photo> <render> <out.jpg> [outWidth=1600] [opacity=0.5]
const path = require('path');
const sharp = require(path.join(__dirname, 'node_modules', 'sharp'));
const [photo, render, out, OW, OP] = process.argv.slice(2);
(async () => {
  const ow = +(OW || 1600);
  const meta = await sharp(photo).metadata();
  const oh = Math.round(ow * meta.height / meta.width);
  const top = await sharp(render).resize(ow, oh, { fit: 'fill' }).removeAlpha().ensureAlpha(+(OP || 0.5)).png().toBuffer();
  await sharp(photo).resize(ow, oh, { fit: 'fill' }).composite([{ input: top, left: 0, top: 0 }]).jpeg({ quality: 88 }).toFile(out);
  console.log('wrote', out);
})();
