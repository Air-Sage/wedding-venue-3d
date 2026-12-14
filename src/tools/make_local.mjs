// Build the two stand-alone forms of the web version from web/index.html.
//   node tools/make_local.mjs            -> 婚礼场地漫游_本地版.html : ONE file, opens by double-click, works offline
//                                           (three.js bundled in, model + Draco decoder embedded as base64)
//   node tools/make_local.mjs --pages D  -> D/ : the multi-file site for a web server (GitHub Pages), index.html as a full document
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(here, '..'), web = path.join(root, 'web');
const src = fs.readFileSync(path.join(web, 'index.html'), 'utf8');
// same skeleton the page gets when published, so it behaves the same everywhere
const HEAD = '<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n' +
  '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n' +
  '<style>:root{color-scheme:light;padding:env(safe-area-inset-top,0px) 0 env(safe-area-inset-bottom,0px)}' +
  'body{margin:0;font:14px system-ui,sans-serif}img{max-width:100%}[hidden]{display:none!important}</style>\n';

// index.html = head matter (title, meta, link, style), then the markup, then one module script
const styleEnd = src.indexOf('</style>') + '</style>'.length;
const scriptOpen = src.lastIndexOf('<script type="module">'), scriptClose = src.lastIndexOf('</script>');
const headPart = src.slice(0, styleEnd), markup = src.slice(styleEnd, scriptOpen), code = src.slice(scriptOpen + '<script type="module">'.length, scriptClose);

const pagesAt = process.argv.indexOf('--pages');
if (pagesAt > 0) {
  const out = path.resolve(process.argv[pagesAt + 1]);
  for (const d of ['lib', 'draco', 'model']) fs.cpSync(path.join(web, d), path.join(out, d), { recursive: true });
  fs.writeFileSync(path.join(out, 'index.html'), HEAD + headPart + '\n</head>\n<body>\n' + markup + '<script type="module">' + code + '</script>\n</body>\n</html>\n');
  fs.writeFileSync(path.join(out, '.nojekyll'), '');
  console.log('wrote site to', out);
} else {
  const require = createRequire(import.meta.url);
  const esbuild = require(path.join(here, 'node_modules', 'esbuild'));
  const entry = path.join(web, '_entry.mjs');
  fs.writeFileSync(entry, code);
  let bundle;
  try {
    // not minified on purpose: DRACOLoader turns one of its functions into worker source with toString()
    bundle = esbuild.buildSync({ entryPoints: [entry], bundle: true, format: 'iife', write: false, target: 'es2020', legalComments: 'none' }).outputFiles[0].text;
  } finally { fs.rmSync(entry, { force: true }); }
  const b64 = (f) => fs.readFileSync(path.join(web, f)).toString('base64');
  const safe = (s) => s.replace(/<\/(script)/gi, '<\\/$1').replace(/<!--/g, '<\\!--');     // must not end the inline script early
  const embed = { summary: JSON.parse(fs.readFileSync(path.join(web, 'model', 'summary.json'), 'utf8')),
    glb: b64('model/venue_glb.wasm'), dracoWasm: b64('draco/draco_decoder.wasm'),
    dracoWrapper: fs.readFileSync(path.join(web, 'draco', 'draco_wasm_wrapper.js'), 'utf8') };
  const html = HEAD + headPart + '\n</head>\n<body>\n' + markup +
    '<script>window.VENUE_EMBED = ' + safe(JSON.stringify(embed)) + ';</script>\n' +
    '<script>' + safe(bundle) + '</script>\n</body>\n</html>\n';
  const out = path.join(root, '婚礼场地漫游_本地版.html');
  fs.writeFileSync(out, html);
  console.log('wrote', out, (html.length / 1048576).toFixed(1) + ' MB');
}
