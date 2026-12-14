// Make the 1600 px copies of the finished renders that tools/gen_fx.sh sends to Codex.
// The photo area and the sign-in set are taken from the renders WITHOUT lettering (build with --notext).   usage: node tools/fx_in.cjs
const path = require('path'), fs = require('fs');
const sharp = require(path.join(__dirname, 'node_modules', 'sharp'));
const root = path.join(__dirname, '..'), src = path.join(root, 'renders_wedding', 'final'), out = path.join(root, 'fx', 'in');
const VIEWS = { wed_stage: 'wed_stage', wed_aisle: 'wed_aisle', wed_tables: 'wed_tables', wed_table_close: 'wed_table_close', wed_overview: 'wed_overview',
  wed_photo: 'wed_photo_notext', wed_signin: 'wed_signin_notext' };
(async () => {
  fs.mkdirSync(out, { recursive: true });
  for (const [n, from] of Object.entries(VIEWS)) {
    const f = path.join(src, from + '.jpg');
    if (!fs.existsSync(f)) { console.log('missing', from); continue; }
    await sharp(f).resize(1600).jpeg({ quality: 90 }).toFile(path.join(out, n + '.jpg')); console.log('wrote fx/in/' + n + '.jpg');
  }
})();
