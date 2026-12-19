import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const BASE = '/Volumes/data2/x/model-test/google-ai-helium';
const FRAMES_ROOT = path.join(os.tmpdir(), 'helium-video-frames');

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.nextId = 1;
    this.pending = new Map();
    this.listeners = new Map();
    this.ready = new Promise((resolve, reject) => {
      this.ws.addEventListener('open', resolve, { once: true });
      this.ws.addEventListener('error', reject, { once: true });
    });
    this.ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message || JSON.stringify(msg.error)));
        else resolve(msg.result);
      } else if (msg.method) {
        const cbs = this.listeners.get(msg.method);
        if (cbs) cbs.forEach((cb) => cb(msg.params));
      }
    });
  }
  on(method, cb) {
    if (!this.listeners.has(method)) this.listeners.set(method, []);
    this.listeners.get(method).push(cb);
  }
  send(method, params = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  close() { this.ws.close(); }
}

async function launchChrome(userDataDir) {
  const proc = spawn(
    CHROME,
    [
      '--headless=new',
      '--disable-gpu-sandbox',
      '--no-first-run',
      '--no-default-browser-check',
      '--disable-dev-shm-usage',
      '--disable-background-networking',
      '--disable-extensions',
      '--allow-file-access-from-files',
      '--remote-debugging-port=0',
      `--user-data-dir=${userDataDir}`,
      'about:blank',
    ],
    { stdio: ['ignore', 'ignore', 'pipe'] }
  );
  const wsUrl = await new Promise((resolve, reject) => {
    let stderr = '';
    const timer = setTimeout(() => { proc.kill('SIGKILL'); reject(new Error('Chrome WS timeout')); }, 15000);
    proc.stderr.on('data', (chunk) => {
      stderr += chunk.toString();
      const m = stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (m) { clearTimeout(timer); resolve(m[1]); }
    });
    proc.on('exit', (code) => { clearTimeout(timer); reject(new Error(`Chrome exited ${code}`)); });
  });
  return { proc, wsUrl };
}

async function waitForPageWS(browserWsUrl) {
  const u = new URL(browserWsUrl);
  const res = await fetch(`http://${u.host}/json/list`);
  const list = await res.json();
  return (list.find((t) => t.type === 'page') || list[0]).webSocketDebuggerUrl;
}

async function loadUrl(cdp, url, width, height) {
  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
  await cdp.send('Emulation.setDeviceMetricsOverride', {
    width, height, deviceScaleFactor: 1, mobile: false,
  });
  const loaded = new Promise((res) => {
    let done = false;
    const fin = () => { if (!done) { done = true; res(); } };
    cdp.on('Page.loadEventFired', fin);
    setTimeout(fin, 6000);
  });
  await cdp.send('Page.navigate', { url });
  await loaded;
  await new Promise((r) => setTimeout(r, 250));
}

async function evalJs(cdp, expression) {
  const ev = await cdp.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (ev.exceptionDetails) {
    throw new Error(`JS error: ${ev.exceptionDetails.text} ${ev.exceptionDetails.exception?.description || ''}`);
  }
  return ev.result?.value;
}

async function snapFrame(cdp, filePath) {
  // Use JPEG q=92 for speed and lossless-looking clarity? PNG is super crisp for flat vector/voxel graphics!
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(filePath, Buffer.from(data, 'base64'));
}

async function recordHexagon(cdp) {
  const outDir = path.join(FRAMES_ROOT, 'hexagon');
  fs.rmSync(outDir, { recursive: true, force: true });
  fs.mkdirSync(outDir, { recursive: true });
  await loadUrl(cdp, `file://${BASE}/suite_a_visual/spinning_hexagon.html`, 840, 760);
  // Reset cleanly so animation starts right from t=0!
  await evalJs(cdp, `document.getElementById('btn-reset').click(); window.__stepFrames(0);`);
  // 300 frames at 30 fps = 10 seconds real simulation time (step 2 x 1/60s frames each capture)
  const total = 300;
  for (let i = 0; i < total; i++) {
    if (i > 0) await evalJs(cdp, `window.__stepFrames(2);`);
    await snapFrame(cdp, path.join(outDir, `f_${String(i).padStart(4, '0')}.png`));
  }
  const tel = await evalJs(cdp, `window.__getTelemetry()`);
  console.log('Recorded hexagon:', total, 'frames, final telemetry:', JSON.stringify(tel));
}

async function recordVoxelCastle(cdp) {
  const outDir = path.join(FRAMES_ROOT, 'voxel');
  fs.rmSync(outDir, { recursive: true, force: true });
  fs.mkdirSync(outDir, { recursive: true });
  await loadUrl(cdp, `file://${BASE}/suite_b_voxel/voxel_castle.html`, 1280, 720);
  // Freeze background RAF by clearing requestAnimationFrame so deterministic stepping never double-draws!
  await evalJs(cdp, `window.requestAnimationFrame = () => 0; window.__setState({ rot: 0, lighting: 'day', z: 1.0, simTicks: 60 });`);
  // 360 frames at 30 fps = 12 seconds tour across Day / Sunset / Night and all 4 camera angles!
  const total = 360;
  for (let i = 0; i < total; i++) {
    let rot = 0, lighting = 'day', z = 1.0;
    if (i < 90) {
      rot = 0; lighting = 'day'; z = 0.98 + (i / 90) * 0.08;
    } else if (i < 180) {
      rot = 1; lighting = 'sunset'; z = 1.04 - ((i - 90) / 90) * 0.04;
    } else if (i < 270) {
      rot = 0; lighting = 'night'; z = 1.02 + ((i - 180) / 90) * 0.06;
    } else {
      rot = i < 315 ? 2 : 3; lighting = 'night'; z = 1.0;
    }
    await evalJs(cdp, `window.__setState({ rot: ${rot}, lighting: '${lighting}', z: ${z.toFixed(3)}, simTicks: 2 });`);
    await snapFrame(cdp, path.join(outDir, `f_${String(i).padStart(4, '0')}.png`));
  }
  console.log('Recorded voxel castle:', total, 'frames');
}

async function recordClock(cdp) {
  const outDir = path.join(FRAMES_ROOT, 'clock');
  fs.rmSync(outDir, { recursive: true, force: true });
  fs.mkdirSync(outDir, { recursive: true });
  // Install a virtual Date clock before page script executes so original untouched HTML sweeps smoothly around 10:10:27 -> 10:10:33!
  const { identifier } = await cdp.send('Page.addScriptToEvaluateOnNewDocument', {
    source: `
      const __OrigDate = Date;
      window.__vNowMs = new __OrigDate(2026, 11, 19, 10, 10, 27, 0).getTime();
      window.__rafCbs = [];
      window.requestAnimationFrame = (cb) => { window.__rafCbs.push(cb); return window.__rafCbs.length; };
      window.Date = class extends __OrigDate {
        constructor(...args) {
          if (args.length === 0) super(window.__vNowMs);
          else super(...args);
        }
        static now() { return window.__vNowMs; }
      };
      window.__advanceClock = (ms) => {
        window.__vNowMs += ms;
        const cbs = window.__rafCbs.splice(0);
        for (const cb of cbs) cb(window.__vNowMs);
      };
    `,
  });
  await loadUrl(cdp, `file://${BASE}/suite_a_visual/analog_clock.html`, 640, 640);
  // Click real live toggle button on untouched analog_clock.html!
  await evalJs(cdp, `document.getElementById('mode-btn').click();`);
  // 180 frames at 30 fps = 6 seconds sweeping from 10:10:27 to 10:10:33 (passes dead-on 10:10:30!)
  const total = 180;
  for (let i = 0; i < total; i++) {
    if (i > 0) await evalJs(cdp, `window.__advanceClock(33.3333);`);
    await snapFrame(cdp, path.join(outDir, `f_${String(i).padStart(4, '0')}.png`));
  }
  await cdp.send('Page.removeScriptToEvaluateOnNewDocument', { identifier });
  const st = await evalJs(cdp, `window.__clockState`);
  console.log('Recorded analog clock:', total, 'frames, final state:', JSON.stringify(st));
}

async function main() {
  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cdp-rec-'));
  const { proc, wsUrl } = await launchChrome(userDataDir);
  try {
    const pageWs = await waitForPageWS(wsUrl);
    const cdp = new CDPClient(pageWs);
    await cdp.ready;
    await recordHexagon(cdp);
    await recordVoxelCastle(cdp);
    await recordClock(cdp);
    cdp.close();
  } finally {
    proc.kill('SIGTERM');
    await new Promise((r) => setTimeout(r, 300));
    if (!proc.killed) proc.kill('SIGKILL');
    fs.rmSync(userDataDir, { recursive: true, force: true });
  }
  console.log('Frames saved under', FRAMES_ROOT);
}

main().catch((err) => { console.error(err); process.exit(1); });
