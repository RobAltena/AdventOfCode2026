// Renders a day page's recording mode to video, with no screen recorder.
// A virtual clock (performance.now, Date.now, timers, requestAnimationFrame, CSS animations) moves exactly
// one frame per screenshot, so the clip is smooth and independent of machine speed. Ends 2.5 s after 'done'.
// Needs: the repo served over http (so the page loads Inputs/), headless Chrome with --remote-debugging-port,
// and ffmpeg on PATH. The output is a high-quality 1920px master; compress it into clips/ afterwards.
// usage: node tools/render.mjs <cdpPort> <pageUrl> <aspect 1:1|4:5|16:9> <recDur seconds> <out.mp4> [fps=30]
import { spawn } from 'node:child_process';

const [port, url, aspect, recDur, out, fpsArg] = process.argv.slice(2);
const FPS = Number(fpsArg || 30);
const DT = 1000 / FPS;
const TAIL_MS = 2500; // keep filming after the 'done' phase

// Injected before any page script: a virtual clock driving time, timers, rAF and CSS animations.
const CLOCK = `(() => {
  let now = 0;
  const realST = window.setTimeout.bind(window);
  const timers = new Map(); let nextId = 1;
  let rafs = []; let rafId = 1;
  performance.now = () => now;
  const epoch = Date.now(); Date.now = () => epoch + now;
  window.setTimeout = (fn, ms = 0, ...a) => { const id = nextId++; timers.set(id, { due: now + Math.max(0, +ms || 0), fn, a }); return id; };
  window.clearTimeout = (id) => timers.delete(id);
  window.setInterval = (fn, ms = 0, ...a) => { const id = nextId++; const iv = Math.max(1, +ms || 0); timers.set(id, { due: now + iv, fn, a, iv }); return id; };
  window.clearInterval = (id) => timers.delete(id);
  window.requestAnimationFrame = (fn) => { const id = rafId++; rafs.push({ id, fn }); return id; };
  window.cancelAnimationFrame = (id) => { rafs = rafs.filter((r) => r.id !== id); };
  const flush = () => new Promise((r) => realST(r, 0));
  const anims = new WeakMap();
  function syncAnims() {
    for (const a of document.getAnimations()) {
      if (!anims.has(a)) { anims.set(a, now); a.pause(); }
      a.currentTime = now - anims.get(a);
    }
  }
  window.__vt = {
    async advance(dt) {
      const target = now + dt;
      for (;;) {
        let best = null;
        for (const [id, t] of timers) if (t.due <= target && (!best || t.due < best[1].due)) best = [id, t];
        if (!best) break;
        const [id, t] = best;
        now = Math.max(now, t.due);
        if (t.iv) t.due += t.iv; else timers.delete(id);
        try { t.fn(...t.a); } catch (e) { console.error(e); }
        await flush();
      }
      now = target;
      const batch = rafs; rafs = [];
      for (const r of batch) { try { r.fn(now); } catch (e) { console.error(e); } }
      await flush();
      syncAnims();
      return now;
    },
  };
})();`;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const ws = new WebSocket(targets.find((t) => t.type === 'page').webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r, { once: true }));
let seq = 0; const pending = new Map();
ws.addEventListener('message', (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(new Error(JSON.stringify(m.error))) : p.res(m.result); }
  if (m.method === 'Runtime.exceptionThrown') console.error('page exception:', JSON.stringify(m.params.exceptionDetails).slice(0, 400));
});
const send = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params })); });
const evaluate = async (expression) => {
  const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 500));
  return r.result.value;
};

const [aw, ah] = aspect.split(':').map(Number);
const W = aw >= ah ? 1920 : Math.round((1920 * aw) / ah / 2) * 2;
const H = Math.round((W * ah) / aw / 2) * 2;
await send('Page.enable');
await send('Runtime.enable');
await send('Emulation.setDeviceMetricsOverride', { width: W + 24, height: H + 64, deviceScaleFactor: 1, mobile: false });
await send('Page.addScriptToEvaluateOnNewDocument', { source: CLOCK });
await send('Page.navigate', { url });

// Wait (in real time) for the input to load and the font to be ready.
for (let i = 0; ; i++) {
  if (i > 200) throw new Error('page did not load its input');
  const ok = await evaluate(`!!(window.AoC && !document.querySelector('#stage').hidden && document.fonts.status === 'loaded' && document.fonts.check('16px "Source Code Pro"'))`).catch(() => false);
  if (ok) break;
  await sleep(100);
}

await evaluate(`(() => {
  document.querySelector('#recAspect').value = ${JSON.stringify(aspect)};
  document.querySelector('#recDur').value = ${JSON.stringify(String(recDur))};
  document.querySelector('#recBtn').click();
})()`);
await evaluate('__vt.advance(' + DT + ')');
const rect = await evaluate(`(() => { const r = document.querySelector('#frame').getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; })()`);
console.log('frame', rect);
await evaluate(`document.dispatchEvent(new KeyboardEvent('keydown', { key: ' ', code: 'Space', bubbles: true }))`);

const ff = spawn('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-',
  '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
const ffDone = new Promise((r) => ff.on('close', r));

let frames = 0, doneAt = null;
const t0 = Date.now();
for (;;) {
  const shot = await send('Page.captureScreenshot', { format: 'png', clip: { ...rect, scale: 1 }, captureBeyondViewport: false });
  if (!ff.stdin.write(Buffer.from(shot.data, 'base64'))) await new Promise((r) => ff.stdin.once('drain', r));
  frames++;
  const vnow = await evaluate('__vt.advance(' + DT + ')');
  const phase = await evaluate('AoC.state.phase');
  if (phase === 'done' && doneAt === null) doneAt = vnow;
  if (doneAt !== null && vnow - doneAt >= TAIL_MS) break;
  if (frames > FPS * 120) throw new Error('no done phase after 120 s of video');
  if (frames % 150 === 0) console.log(`${frames} frames (${(frames / FPS).toFixed(1)} s video, phase ${phase}) in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
ff.stdin.end();
await ffDone;
console.log(`wrote ${out}: ${frames} frames, ${(frames / FPS).toFixed(2)} s, rendered in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
ws.close();
