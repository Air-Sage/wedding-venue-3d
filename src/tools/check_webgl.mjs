// Open the WebGL version in headless Chrome (real time, GPU), wait for the model, then screenshot a list of viewpoints.
// usage: node tools/check_webgl.mjs <url or file> <out dir> [views=bird,aisle,tstage,stage,tables,photo,signin,foyer] [preset=soft] [WxH=1600x900] [ui=0|1] [suffix]
// Prints load info and console errors; writes <out dir>/<view>.png. Needs the Bash sandbox off (Chrome).
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [target, outDir, viewArg = 'bird,aisle,tstage,stage,tables,photo,signin,foyer', preset = 'soft', size = '1600x900', ui = '0', suffix = ''] = process.argv.slice(2);
const [W, H] = size.split('x').map(Number);
const url = /^(https?|file):/.test(target) ? target : pathToFileURL(path.resolve(target)).href;
fs.mkdirSync(outDir, { recursive: true });
const chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const port = 9300 + Math.floor(Math.random() * 500);
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'webgl-check-'));
const proc = spawn(chrome, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${dir}`, '--no-first-run', `--window-size=${W},${H}`,
  '--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=metal', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const done = (code) => { try { proc.kill('SIGKILL'); } catch (e) {} try { fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch (e) {} process.exit(code); };
try {
  let tab = null;
  for (let i = 0; i < 40 && !tab; i++) { await sleep(250); try { tab = await (await fetch(`http://127.0.0.1:${port}/json/new?${encodeURIComponent(url)}`, { method: 'PUT' })).json(); } catch (e) {} }
  if (!tab) throw new Error('Chrome did not start');
  const ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0; const waiting = new Map(), problems = [];
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id && waiting.has(d.id)) { waiting.get(d.id)(d.result || d.error); waiting.delete(d.id); }
    if (d.method === 'Runtime.exceptionThrown') problems.push('exception: ' + (d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text));
    if (d.method === 'Runtime.consoleAPICalled' && /error|warn/.test(d.params.type)) problems.push(d.params.type + ': ' + d.params.args.map(a => a.value ?? a.description).join(' ').slice(0, 300));
    if (d.method === 'Log.entryAdded' && d.params.entry.level === 'error') problems.push('log: ' + d.params.entry.text + ' ' + (d.params.entry.url || ''));
  };
  const send = (method, params = {}) => new Promise(res => { const n = ++id; waiting.set(n, res); ws.send(JSON.stringify({ id: n, method, params })); });
  const evaluate = async (expression) => (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result?.value;
  await send('Runtime.enable'); await send('Log.enable'); await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: W < 700 ? 2 : 1, mobile: W < 700 });
  if (W < 700) await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  const t0 = Date.now();
  await evaluate('window.__stale = 1');                 // the old page must not answer for the reloaded one
  await send('Page.reload');
  let up = false;
  for (let i = 0; i < 240 && !up; i++) { await sleep(500); up = await evaluate("!window.__stale && !!window.__wedding && document.getElementById('loading').hidden"); }
  const info = await evaluate(`JSON.stringify({ loaded: !!window.__wedding, seconds: ${'(' + 0 + ')'}, err: document.getElementById('load-text')?.textContent,
    gl: (() => { const g = window.__wedding?.renderer.getContext(); const e = g && g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : ''; })(),
    calls: window.__wedding ? (window.__wedding.renderer.info.render.calls) : 0,
    tris: window.__wedding ? window.__wedding.renderer.info.render.triangles : 0 })`);
  console.log('load', ((Date.now() - t0) / 1000).toFixed(1) + 's', info);
  if (up) {
    await evaluate(`window.__wedding.setPreset(${JSON.stringify(preset)}); ${ui === '1' ? '' : "document.querySelector('.top').style.display = 'none'; document.querySelector('.views').style.display = 'none'; document.querySelector('.hint').style.display = 'none'; document.getElementById('labels').style.display = 'none';"} true`);
    for (const v of viewArg.split(',')) {
      await evaluate(`window.__wedding.jumpTo(${JSON.stringify(v)}); new Promise(r => setTimeout(r, 900))`);
      const png = await send('Page.captureScreenshot', { format: 'png' });
      if (png.data) fs.writeFileSync(path.join(outDir, v + suffix + '.png'), Buffer.from(png.data, 'base64'));
      console.log('shot', v);
    }
  }
  for (const p of [...new Set(problems)].slice(0, 12)) console.log(p);
  done(up ? 0 : 1);
} catch (e) { console.log('check failed:', e.message); done(2); }
