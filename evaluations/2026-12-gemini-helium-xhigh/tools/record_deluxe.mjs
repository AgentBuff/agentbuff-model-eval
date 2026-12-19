import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const BASE = '/Volumes/data2/x/model-test/google-ai-helium';
const FRAMES_ROOT = path.join(os.tmpdir(), 'helium-deluxe-frames');

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.nextId = 1; this.pending = new Map(); this.listeners = new Map();
    this.ready = new Promise((res, rej) => {
      this.ws.addEventListener('open', res, { once: true });
      this.ws.addEventListener('error', rej, { once: true });
    });
    this.ws.addEventListener('message', (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && this.pending.has(m.id)) {
        const { resolve, reject } = this.pending.get(m.id);
        this.pending.delete(m.id);
        if (m.error) reject(new Error(m.error.message || JSON.stringify(m.error))); else resolve(m.result);
      } else if (m.method && this.listeners.has(m.method)) {
        this.listeners.get(m.method).forEach((cb) => cb(m.params));
      }
    });
  }
  on(m, cb) { if (!this.listeners.has(m)) this.listeners.set(m, []); this.listeners.get(m).push(cb); }
  send(m, p = {}) {
    const id = this.nextId++;
    return new Promise((res, rej) => { this.pending.set(id, { resolve: res, reject: rej }); this.ws.send(JSON.stringify({ id, method: m, params: p })); });
  }
  close() { this.ws.close(); }
}

async function launchChrome(dir) {
  const proc = spawn(CHROME, [
    '--headless=new', '--disable-gpu-sandbox', '--no-first-run', '--no-default-browser-check',
    '--disable-dev-shm-usage', '--disable-background-networking', '--disable-extensions',
    '--allow-file-access-from-files', '--remote-debugging-port=0', `--user-data-dir=${dir}`, 'about:blank',
  ], { stdio: ['ignore', 'ignore', 'pipe'] });
  const wsUrl = await new Promise((resolve, reject) => {
    let e = ''; const tm = setTimeout(() => { proc.kill('SIGKILL'); reject(new Error(e)); }, 15000);
    proc.stderr.on('data', (c) => { e += c.toString(); const m = e.match(/DevTools listening on (ws:\/\/[^\s]+)/); if (m) { clearTimeout(tm); resolve(m[1]); } });
  });
  return { proc, wsUrl };
}

async function main() {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'cdp-dlxrec-'));
  const { proc, wsUrl } = await launchChrome(tmp);
  try {
    const list = await (await fetch(`http://${new URL(wsUrl).host}/json/list`)).json();
    const cdp = new CDPClient((list.find((x) => x.type === 'page') || list[0]).webSocketDebuggerUrl);
    await cdp.ready;
    await cdp.send('Page.enable'); await cdp.send('Runtime.enable');
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });

    const load = async (file) => {
      const p = new Promise((r) => { let d = false; const f = () => { if (!d) { d = true; r(); } }; cdp.on('Page.loadEventFired', f); setTimeout(f, 6000); });
      await cdp.send('Page.navigate', { url: `file://${BASE}/deluxe/${file}` });
      await p; await new Promise((r) => setTimeout(r, 250));
      await cdp.send('Runtime.evaluate', { expression: `window.requestAnimationFrame = () => 0;` });
    };
    const ev = async (expr) => (await cdp.send('Runtime.evaluate', { expression: expr, returnByValue: true })).result?.value;
    const snap = async (dir, i) => {
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(path.join(dir, `f_${String(i).padStart(4, '0')}.png`), Buffer.from(data, 'base64'));
    };

    const mkDir = (name) => {
      const d = path.join(FRAMES_ROOT, name);
      fs.rmSync(d, { recursive: true, force: true });
      fs.mkdirSync(d, { recursive: true });
      return d;
    };

    // 1. Pelican Coastal Deluxe (360 frames = 12s @ 30fps)
    {
      const d = mkDir('pelican');
      await load('01_pelican_coastal.html');
      await ev(`window.__deluxeAction({ theme: 'sunset', ik: false, speed: 1.0 }); window.__advance(5);`);
      for (let i = 0; i < 360; i++) {
        if (i === 90) await ev(`window.__deluxeAction({ theme: 'night', ik: true, speed: 1.0 });`);
        if (i === 120) await ev(`window.__deluxeAction({ feed: true });`);
        if (i === 210) await ev(`window.__deluxeAction({ bell: true });`);
        if (i === 255) await ev(`window.__deluxeAction({ theme: 'noon', ik: false, speed: 2.0 });`);
        await ev(`window.__advance(1, 1/30);`);
        await snap(d, i);
      }
      console.log('Recorded deluxe pelican: 360 frames');
    }

    // 2. Swiss Horology Clock Deluxe (300 frames = 10s @ 30fps)
    {
      const d = mkDir('clock');
      await load('02_swiss_clock.html');
      const baseMs = new Date(2026, 11, 19, 10, 10, 28, 0).getTime();
      await ev(`window.__deluxeAction({ live: false, lume: false, caseback: false, chrono: false });`);
      for (let i = 0; i < 300; i++) {
        if (i === 60) await ev(`window.__deluxeAction({ live: true, virtualTimeMs: ${baseMs}, chrono: true });`);
        if (i === 135) await ev(`window.__deluxeAction({ lume: true });`);
        if (i === 215) await ev(`window.__deluxeAction({ lume: false, caseback: true });`);
        await ev(`window.__advance(1, 1/30);`);
        await snap(d, i);
      }
      console.log('Recorded deluxe clock: 300 frames');
    }

    // 3. Multi-Ball Hexagon Lab Deluxe (360 frames = 12s @ 30fps)
    {
      const d = mkDir('hexlab');
      await load('03_spinning_hexagon_lab.html');
      await ev(`window.__deluxeAction({ sides: 6, preset: 'std' });`);
      for (let i = 0; i < 360; i++) {
        if (i === 95) await ev(`window.__deluxeAction({ addBall: true });`);
        if (i === 160) await ev(`window.__deluxeAction({ sides: 8, preset: 'spin' });`);
        if (i === 270) await ev(`window.__deluxeAction({ preset: 'zerog' });`);
        await ev(`window.__advance(2);`);
        await snap(d, i);
      }
      console.log('Recorded deluxe hexlab: 360 frames');
    }

    // 4. Floating Voxel Castle World Deluxe (360 frames = 12s @ 30fps)
    {
      const d = mkDir('voxel');
      await load('04_voxel_castle_world.html');
      await ev(`window.__deluxeAction({ rot: 0, mode: 'day', weather: 'clear', zoom: 0.90 }); window.__advance(40);`);
      for (let i = 0; i < 360; i++) {
        if (i === 75) await ev(`window.__deluxeAction({ rot: 1, mode: 'sunset', weather: 'clear', zoom: 0.92 });`);
        if (i === 155) await ev(`window.__deluxeAction({ rot: 0, mode: 'night', weather: 'snow', zoom: 0.94 });`);
        if (i === 245) await ev(`window.__deluxeAction({ rot: 2, mode: 'night', weather: 'rain', zoom: 0.92 });`);
        if (i === 305) await ev(`window.__deluxeAction({ rot: 3, mode: 'dawn', weather: 'clear', zoom: 0.90 });`);
        await ev(`window.__advance(2);`);
        await snap(d, i);
      }
      console.log('Recorded deluxe voxel: 360 frames');
    }

    cdp.close();
  } finally {
    proc.kill('SIGTERM');
    await new Promise((r) => setTimeout(r, 300));
    fs.rmSync(tmp, { recursive: true, force: true });
  }
  console.log('All deluxe frames saved at', FRAMES_ROOT);
}

main().catch((e) => { console.error(e); process.exit(1); });
