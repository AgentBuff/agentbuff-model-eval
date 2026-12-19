import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const BASE = '/Volumes/data2/x/model-test/google-ai-helium';
const OUT = path.join(BASE, 'deluxe', 'screenshots');
fs.mkdirSync(OUT, { recursive: true });

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.nextId = 1;
    this.pending = new Map();
    this.listeners = new Map();
    this.ready = new Promise((res, rej) => {
      this.ws.addEventListener('open', res, { once: true });
      this.ws.addEventListener('error', rej, { once: true });
    });
    this.ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message || JSON.stringify(msg.error)));
        else resolve(msg.result);
      } else if (msg.method && this.listeners.has(msg.method)) {
        this.listeners.get(msg.method).forEach((cb) => cb(msg.params));
      }
    });
  }
  on(m, cb) { if (!this.listeners.has(m)) this.listeners.set(m, []); this.listeners.get(m).push(cb); }
  send(m, p = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method: m, params: p }));
    });
  }
  close() { this.ws.close(); }
}

async function launchChrome(userDataDir) {
  const proc = spawn(CHROME, [
    '--headless=new', '--disable-gpu-sandbox', '--no-first-run', '--no-default-browser-check',
    '--disable-dev-shm-usage', '--disable-background-networking', '--disable-extensions',
    '--allow-file-access-from-files', '--remote-debugging-port=0', `--user-data-dir=${userDataDir}`, 'about:blank',
  ], { stdio: ['ignore', 'ignore', 'pipe'] });
  const wsUrl = await new Promise((resolve, reject) => {
    let err = '';
    const t = setTimeout(() => { proc.kill('SIGKILL'); reject(new Error(err || 'timeout')); }, 15000);
    proc.stderr.on('data', (c) => { err += c.toString(); const m = err.match(/DevTools listening on (ws:\/\/[^\s]+)/); if (m) { clearTimeout(t); resolve(m[1]); } });
  });
  return { proc, wsUrl };
}

async function main() {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'cdp-dlx-'));
  const { proc, wsUrl } = await launchChrome(tmp);
  const report = [];
  try {
    const list = await (await fetch(`http://${new URL(wsUrl).host}/json/list`)).json();
    const cdp = new CDPClient((list.find((x) => x.type === 'page') || list[0]).webSocketDebuggerUrl);
    await cdp.ready;
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 2, mobile: false });

    const errors = [];
    cdp.on('Runtime.consoleAPICalled', (p) => { if (p.type === 'error') errors.push((p.args || []).map((a) => a.value ?? a.description).join(' ')); });
    cdp.on('Runtime.exceptionThrown', (p) => errors.push(p.exceptionDetails.text + ' ' + (p.exceptionDetails.exception?.description || '')));

    const load = async (file) => {
      const p = new Promise((r) => { let d = false; const f = () => { if (!d) { d = true; r(); } }; cdp.on('Page.loadEventFired', f); setTimeout(f, 6000); });
      await cdp.send('Page.navigate', { url: `file://${BASE}/deluxe/${file}` });
      await p;
      await new Promise((r) => setTimeout(r, 250));
      // Freeze ambient RAF so our deterministic screenshots never flicker
      await cdp.send('Runtime.evaluate', { expression: `window.requestAnimationFrame = () => 0;` });
    };
    const ev = async (expr) => (await cdp.send('Runtime.evaluate', { expression: expr, returnByValue: true })).result?.value;
    const snap = async (name) => {
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
      const out = path.join(OUT, name);
      fs.writeFileSync(out, Buffer.from(data, 'base64'));
      console.log('saved', name);
    };

    // 01 Pelican Coastal Deluxe
    await load('01_pelican_coastal.html');
    await ev(`window.__deluxeAction({ theme: 'sunset', ik: false, speed: 1.0 }); window.__advance(25);`);
    await snap('01_pelican_sunset.png');
    await ev(`window.__deluxeAction({ theme: 'night', ik: true, feed: true }); window.__advance(18);`);
    report.push({ app: '01_pelican_ik_night', val: await ev(`window.__advance(1)`) });
    await snap('01_pelican_night_ik_feed.png');
    await ev(`window.__deluxeAction({ theme: 'noon', ik: false, speed: 2.0 }); window.__advance(25);`);
    await snap('01_pelican_noon.png');

    // 02 Swiss Horology Clock Deluxe
    await load('02_swiss_clock.html');
    await ev(`window.__deluxeAction({ live: false, lume: false, caseback: false }); window.__advance(10);`);
    await snap('02_clock_front.png');
    await ev(`window.__deluxeAction({ lume: true, caseback: false, chrono: true }); window.__advance(95);`);
    report.push({ app: '02_clock_lume', val: await ev(`window.__advance(1)`) });
    await snap('02_clock_lume.png');
    await ev(`window.__deluxeAction({ lume: false, caseback: true }); window.__advance(15);`);
    await snap('02_clock_caseback.png');

    // 03 Multi-Ball Hexagon Lab Deluxe
    await load('03_spinning_hexagon_lab.html');
    const r3 = await ev(`window.__advance(120);`);
    report.push({ app: '03_hex_6sides', val: r3 });
    await snap('03_hex_lab_6sides.png');
    await ev(`window.__deluxeAction({ sides: 8, preset: 'spin' }); window.__advance(150);`);
    report.push({ app: '03_hex_8sides_spin', val: await ev(`window.__advance(1)`) });
    await snap('03_hex_lab_8sides_spin.png');

    // 04 Floating Voxel Castle World Deluxe
    await load('04_voxel_castle_world.html');
    report.push({ app: '04_voxel_day', val: await ev(`window.__deluxeAction({ rot: 0, mode: 'day', weather: 'clear', zoom: 0.90 }); window.__advance(55);`) });
    await snap('04_voxel_day_se.png');
    await ev(`window.__deluxeAction({ rot: 1, mode: 'sunset', weather: 'clear', zoom: 0.92 }); window.__advance(40);`);
    await snap('04_voxel_sunset_sw.png');
    await ev(`window.__deluxeAction({ rot: 0, mode: 'night', weather: 'snow', zoom: 0.94 }); window.__advance(55);`);
    await snap('04_voxel_night_snow.png');

    console.log('ERRORS:', errors.length, errors);
    console.log('TELEMETRY:', JSON.stringify(report, null, 2));
    cdp.close();
  } finally {
    proc.kill('SIGTERM');
    await new Promise((r) => setTimeout(r, 300));
    fs.rmSync(tmp, { recursive: true, force: true });
  }
}

main().catch((e) => { console.error(e); process.exit(1); });
