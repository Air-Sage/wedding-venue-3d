// Cut a region out of a picture and scale it, for close inspection.
// usage: node tools/crop.cjs <src> <x> <y> <w> <h> <out> [outWidth]
const path = require('path');
const sharp = require(path.join(__dirname, 'node_modules', 'sharp'));
const [src, x, y, w, h, out, ow] = process.argv.slice(2);
sharp(src).extract({ left: +x, top: +y, width: +w, height: +h })
  .resize({ width: +(ow || 1600) }).jpeg({ quality: 90 }).toFile(out)
  .then(() => console.log('wrote', out));
