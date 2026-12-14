// Open a page in headless Chrome, wait in real time until the venue model is up, report and take a screenshot.
// (Chrome's --virtual-time-budget does not wait for the Draco worker, so the page is driven over the debugging port.)
// usage: node tools/check_page.mjs <url or file path> <screenshot.png> [view=aisle]
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [target, shot, view = 'aisle'] = process.argv.slice(2);
const url = /^(https?|file):/.test(target) ? target : pathToFileURL(path.resolve(target)).href;
const chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const port = 9300 + Math.floor(Math.random() * 500);
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'venue-check-'));
const proc = spawn(chrome, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${dir}`, '--no-first-run', '--window-size=1280,800', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const done = (code) => {
  try { proc.kill('SIGKILL'); } catch (e) {}
  try { fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch (e) {}     // Chrome may still be writing its profile
  process.exit(code);
};

try {
  let tab = null;
  for (let i = 0; i < 40 && !tab; i++) {
    await sleep(250);
    try { tab = await (await fetch(`http://127.0.0.1:${port}/json/new?${encodeURIComponent(url)}`, { method: 'PUT' })).json(); } catch (e) {}
  }
  if (!tab) throw new Error('Chrome did not start');
  const ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0; const waiting = new Map(), problems = [];
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id && waiting.has(d.id)) { waiting.get(d.id)(d.result || d.error); waiting.delete(d.id); }
    if (d.method === 'Runtime.exceptionThrown') problems.push('exception: ' + (d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text));
    if (d.method === 'Log.entryAdded' && d.params.entry.level === 'error') problems.push('log: ' + d.params.entry.text + ' ' + (d.params.entry.url || ''));
  };
  const send = (method, params = {}) => new Promise(res => { const n = ++id; waiting.set(n, res); ws.send(JSON.stringify({ id: n, method, params })); });
  const evaluate = async (expression) => (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result?.value;
  await send('Runtime.enable'); await send('Log.enable'); await send('Page.enable');
  await send('Page.reload');
  let up = false;
  for (let i = 0; i < 120 && !up; i++) { await sleep(500); up = await evaluate('!!window.__venue'); }
  const info = await evaluate(`JSON.stringify({ protocol: location.protocol, loaded: !!window.__venue, embedded: !!window.VENUE_EMBED,
    loadingHidden: document.getElementById('loading')?.hidden, loadText: document.getElementById('load-text')?.textContent,
    meshes: window.__venue ? Object.values(window.__venue.layers).reduce((n, a) => n + a.length, 0) : 0,
    textures: window.__venue ? (() => { const s = new Set(); window.__venue.scene.traverse(o => { if (o.isMesh && o.material.map && o.material.map.image && o.material.map.image.width) s.add(o.material.map); }); return s.size; })() : 0 })`);
  console.log(info);
  if (up) {
    await evaluate(`window.__venue.flyTo(${JSON.stringify(view)}); new Promise(r => setTimeout(r, 1800))`);
    const png = await send('Page.captureScreenshot', { format: 'png' });
    if (shot && png.data) { fs.writeFileSync(shot, Buffer.from(png.data, 'base64')); console.log('screenshot', shot); }
  }
  for (const p of problems.slice(0, 8)) console.log(p);
  done(up ? 0 : 1);
} catch (e) { console.log('check failed:', e.message); done(2); }
