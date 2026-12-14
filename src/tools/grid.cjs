// Cut a region out of a picture, enlarge it and draw a labelled pixel grid over it (labels are
// coordinates in the ORIGINAL picture), so feature positions can be read off for measuring.
// usage: node tools/grid.cjs <src> <x> <y> <w> <h> <out> [outWidth=1800] [step=50]
const path = require('path');
const sharp = require(path.join(__dirname, 'node_modules', 'sharp'));
const [src, X, Y, W, H, out, OW, STEP] = process.argv.slice(2);
const x0 = +X, y0 = +Y, w = +W, h = +H, ow = +(OW || 1800), step = +(STEP || 50);
const k = ow / w, oh = Math.round(h * k);
let svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${ow}" height="${oh}">`;
for (let gx = Math.ceil(x0 / step) * step; gx < x0 + w; gx += step) {
  const px = (gx - x0) * k, major = gx % (step * 2) === 0;
  svg += `<line x1="${px}" y1="0" x2="${px}" y2="${oh}" stroke="${major ? '#00ffff' : '#ffff00'}" stroke-opacity="${major ? 0.75 : 0.4}" stroke-width="1"/>`;
  if (major) svg += `<text x="${px + 3}" y="14" font-size="14" font-family="Helvetica" fill="#00ffff" stroke="#000" stroke-width="0.6">${gx}</text><text x="${px + 3}" y="${oh - 5}" font-size="14" font-family="Helvetica" fill="#00ffff" stroke="#000" stroke-width="0.6">${gx}</text>`;
}
for (let gy = Math.ceil(y0 / step) * step; gy < y0 + h; gy += step) {
  const py = (gy - y0) * k, major = gy % (step * 2) === 0;
  svg += `<line x1="0" y1="${py}" x2="${ow}" y2="${py}" stroke="${major ? '#ff40ff' : '#ffff00'}" stroke-opacity="${major ? 0.75 : 0.4}" stroke-width="1"/>`;
  if (major) svg += `<text x="3" y="${py - 3}" font-size="14" font-family="Helvetica" fill="#ff40ff" stroke="#000" stroke-width="0.6">${gy}</text><text x="${ow - 40}" y="${py - 3}" font-size="14" font-family="Helvetica" fill="#ff40ff" stroke="#000" stroke-width="0.6">${gy}</text>`;
}
svg += '</svg>';
sharp(src).extract({ left: x0, top: y0, width: w, height: h }).resize({ width: ow, height: oh, fit: 'fill' })
  .composite([{ input: Buffer.from(svg), left: 0, top: 0 }]).jpeg({ quality: 90 }).toFile(out)
  .then(() => console.log('wrote', out));
