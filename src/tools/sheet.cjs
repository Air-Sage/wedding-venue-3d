// Lay pictures out as a labelled contact sheet.
// usage: node tools/sheet.cjs <out.jpg> <cols> <tileWidth> <tileHeight> <label=path> [label=path ...]
const path = require('path');
const sharp = require(path.join(__dirname, 'node_modules', 'sharp'));
const [out, COLS, TW, TH, ...items] = process.argv.slice(2);
const cols = +COLS, tw = +TW, th = +TH, LB = 34, GAP = 10;
(async () => {
  const rows = Math.ceil(items.length / cols);
  const W = cols * tw + (cols + 1) * GAP, H = rows * (th + LB) + (rows + 1) * GAP;
  const comp = [];
  let svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">`;
  for (let i = 0; i < items.length; i++) {
    const eq = items[i].indexOf('=');
    const label = items[i].slice(0, eq), file = items[i].slice(eq + 1);
    const x = GAP + (i % cols) * (tw + GAP), y = GAP + Math.floor(i / cols) * (th + LB + GAP);
    comp.push({ input: await sharp(file).resize(tw, th, { fit: 'contain', background: '#1c1c1f' }).toBuffer(), left: x, top: y + LB });
    svg += `<text x="${x + 4}" y="${y + 24}" font-size="22" font-family="PingFang SC, Helvetica" fill="#f2f2f2">${label}</text>`;
  }
  svg += '</svg>';
  comp.push({ input: Buffer.from(svg), left: 0, top: 0 });
  await sharp({ create: { width: W, height: H, channels: 3, background: '#1c1c1f' } }).composite(comp).jpeg({ quality: 88 }).toFile(out);
  console.log('wrote', out);
})();
