// Capture a Grafana dashboard screenshot using headless Chrome + CDP (Node 24 built-in WebSocket).
// Usage: node shot_grafana.mjs <session-cookie> <out.png> [url] [width] [height] [waitMs]
import { spawn } from 'node:child_process';
import fs from 'node:fs';

const cookie = process.argv[2];
const out = process.argv[3];
const url = process.argv[4] || 'http://127.0.0.1:3000/d/grp3-security/grp3-iot-security-centre?orgId=1&from=now-1h&to=now&kiosk';
const W = parseInt(process.argv[5] || '1600', 10);
const H = parseInt(process.argv[6] || '1000', 10);
const waitMs = parseInt(process.argv[7] || '9000', 10);
const port = 9333;
const chromePath = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const profile = 'C:\\Users\\nikni\\lab_esp32\\final_report\\chrome-profile-' + Date.now();

const sleep = (ms) => new Promise(r => setTimeout(r, ms));

const chrome = spawn(chromePath, [
  '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
  '--no-default-browser-check', '--disable-extensions',
  `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
  `--window-size=${W},${H}`, 'about:blank'
], { stdio: 'ignore' });

let ws;
try {
  // wait for devtools
  let ok = false;
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/version`);
      if (r.ok) { ok = true; break; }
    } catch {}
    await sleep(250);
  }
  if (!ok) throw new Error('Chrome devtools not ready');

  // create a new page target
  const t = await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' });
  const target = await t.json();

  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  let id = 0;
  const pending = new Map();
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      const { resolve, reject } = pending.get(m.id);
      pending.delete(m.id);
      if (m.error) reject(new Error(JSON.stringify(m.error))); else resolve(m.result);
    }
  };
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const mid = ++id;
    pending.set(mid, { resolve, reject });
    ws.send(JSON.stringify({ id: mid, method, params }));
  });

  await send('Page.enable');
  await send('Network.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await send('Network.setCookie', { name: 'grafana_session', value: cookie, domain: '127.0.0.1', path: '/', httpOnly: true });
  await send('Page.navigate', { url });
  await sleep(waitMs);
  const shot = await send('Page.captureScreenshot', { format: 'png', fromSurface: true });
  fs.writeFileSync(out, Buffer.from(shot.data, 'base64'));
  console.log('saved', out, fs.statSync(out).size);
} catch (e) {
  console.error('ERR', e.message);
  process.exitCode = 1;
} finally {
  try { ws && ws.close(); } catch {}
  try { chrome.kill(); } catch {}
  await sleep(500);
  try { fs.rmSync(profile, { recursive: true, force: true }); } catch {}
}
