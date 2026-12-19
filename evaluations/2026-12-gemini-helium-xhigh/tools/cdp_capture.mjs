import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    if (k.startsWith('--')) {
      const key = k.slice(2);
      const next = argv[i + 1];
      if (!next || next.startsWith('--')) {
        args[key] = true;
      } else {
        args[key] = next;
        i++;
      }
    }
  }
  return args;
}

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.nextId = 1;
    this.pending = new Map();
    this.events = [];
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
  close() {
    this.ws.close();
  }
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
    const timer = setTimeout(() => {
      proc.kill('SIGKILL');
      reject(new Error(`Timed out waiting for Chrome DevTools WS URL. stderr: ${stderr}`));
    }, 15000);
    proc.stderr.on('data', (chunk) => {
      stderr += chunk.toString();
      const m = stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (m) {
        clearTimeout(timer);
        resolve(m[1]);
      }
    });
    proc.on('exit', (code) => {
      clearTimeout(timer);
      reject(new Error(`Chrome exited early with code ${code}. stderr: ${stderr}`));
    });
  });

  return { proc, wsUrl };
}

async function waitForPageWS(browserWsUrl) {
  const u = new URL(browserWsUrl);
  const res = await fetch(`http://${u.host}/json/list`);
  const list = await res.json();
  const page = list.find((t) => t.type === 'page') || list[0];
  if (!page) throw new Error('No page target found');
  return page.webSocketDebuggerUrl;
}

async function runJob(cdp, job) {
  const width = job.width || 1280;
  const height = job.height || 800;
  const scale = job.scale || 2;
  const waitMs = job.wait ?? 600;
  const errors = [];
  const consoleLogs = [];

  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
  await cdp.send('Emulation.setDeviceMetricsOverride', {
    width,
    height,
    deviceScaleFactor: scale,
    mobile: !!job.mobile,
  });

  const onConsole = (p) => {
    const text = (p.args || []).map((a) => a.value ?? a.description ?? '').join(' ');
    if (p.type === 'error') errors.push(`console.error: ${text}`);
    consoleLogs.push({ type: p.type, text });
  };
  const onExc = (p) => {
    const detail = p.exceptionDetails;
    errors.push(`exception: ${detail.text} ${detail.exception?.description || ''}`.trim());
  };

  cdp.on('Runtime.consoleAPICalled', onConsole);
  cdp.on('Runtime.exceptionThrown', onExc);

  const loadPromise = new Promise((resolve) => {
    let done = false;
    const finish = () => {
      if (!done) {
        done = true;
        resolve();
      }
    };
    cdp.on('Page.loadEventFired', finish);
    setTimeout(finish, 8000);
  });

  await cdp.send('Page.navigate', { url: job.url });
  await loadPromise;
  if (waitMs > 0) await new Promise((r) => setTimeout(r, waitMs));

  const results = [];
  const steps = job.steps || [{ out: job.out, script: job.script, wait: 0, fullPage: job.fullPage }];

  for (const step of steps) {
    let evalValue = null;
    if (step.script) {
      const ev = await cdp.send('Runtime.evaluate', {
        expression: step.script,
        awaitPromise: true,
        returnByValue: true,
      });
      if (ev.exceptionDetails) {
        errors.push(`eval exception: ${ev.exceptionDetails.text} ${ev.exceptionDetails.exception?.description || ''}`);
      } else {
        evalValue = ev.result?.value ?? null;
      }
    }
    if (step.wait) await new Promise((r) => setTimeout(r, step.wait));

    let shotMeta = null;
    if (step.out) {
      const dir = path.dirname(step.out);
      fs.mkdirSync(dir, { recursive: true });
      const params = { format: 'png' };
      if (step.fullPage) {
        const metrics = await cdp.send('Page.getLayoutMetrics');
        const contentSize = metrics.cssContentSize || metrics.contentSize;
        params.clip = {
          x: 0,
          y: 0,
          width: Math.ceil(contentSize.width),
          height: Math.ceil(contentSize.height),
          scale: 1,
        };
        params.captureBeyondViewport = true;
      }
      const { data } = await cdp.send('Page.captureScreenshot', params);
      const buf = Buffer.from(data, 'base64');
      fs.writeFileSync(step.out, buf);
      shotMeta = { out: step.out, bytes: buf.length };
    }
    results.push({ label: step.label || step.out, shot: shotMeta, evalValue });
  }

  return { url: job.url, width, height, scale, errors, consoleLogsCount: consoleLogs.length, results };
}

async function main() {
  const args = parseArgs(process.argv);
  let jobs;
  if (args.spec) {
    jobs = JSON.parse(fs.readFileSync(args.spec, 'utf8'));
    if (!Array.isArray(jobs)) jobs = [jobs];
  } else if (args.url) {
    jobs = [
      {
        url: args.url,
        out: args.out,
        width: args.width ? Number(args.width) : 1280,
        height: args.height ? Number(args.height) : 800,
        scale: args.scale ? Number(args.scale) : 2,
        wait: args.wait ? Number(args.wait) : 600,
        script: args.script,
        fullPage: !!args['full-page'],
        mobile: !!args.mobile,
      },
    ];
  } else {
    console.error('Usage: node cdp_capture.mjs --spec jobs.json  OR  --url <url> --out <file.png>');
    process.exit(1);
  }

  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cdp-helium-'));
  const { proc, wsUrl } = await launchChrome(userDataDir);
  const reports = [];
  try {
    const pageWs = await waitForPageWS(wsUrl);
    const cdp = new CDPClient(pageWs);
    await cdp.ready;
    for (const job of jobs) {
      const rep = await runJob(cdp, job);
      reports.push(rep);
    }
    cdp.close();
  } finally {
    proc.kill('SIGTERM');
    await new Promise((r) => setTimeout(r, 300));
    if (!proc.killed) proc.kill('SIGKILL');
    fs.rmSync(userDataDir, { recursive: true, force: true });
  }

  const output = JSON.stringify(reports, null, 2);
  if (args.report) {
    fs.mkdirSync(path.dirname(args.report), { recursive: true });
    fs.writeFileSync(args.report, output);
  }
  console.log(output);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
