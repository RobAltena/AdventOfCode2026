/* AoC 2026 day pages: shared runtime.
 *
 * A classic script (not a module) so pages still work when opened straight from disk.
 * It owns everything the days have in common: garland, snow, input loader, Play/Step/Finish/Reset,
 * speed slider, recording mode, the results count-up, the main loop and boot.
 * A page reads the shared state from AoC.state and hands its puzzle to AoC.start({...}).
 *
 * Page hooks (required unless marked optional):
 *   day                     day number; the input is fetched from ../Inputs/Day<day>.txt
 *   parse(text)             -> data; throw an Error with a readable message on bad input
 *   load(data, label)       solve and set up; the runtime then shows the stage, lays out and resets
 *   layout()                size canvases (also called on entering/leaving recording mode)
 *   reset()                 back to step 0
 *   started(), finished()   whether any / all steps have been taken
 *   step(now, sp)           take one step; sp is the current speed in steps per second
 *   skip(now)               jump straight to the end of the steps
 *   frame(now, dt)          render DOM and canvases, every animation frame
 *   speed(v)                slider value 0..100 -> [steps per second, label]
 *   recSpeed(now)           steps per second while a recording plays
 *   results()               -> [part1, part2], each { terms: [html], sep, tail?, value: BigInt or string }
 *                           (a string such as '31,49' counts up every number in it)
 *   doneText                line shown once both parts are solved
 *   showMs                  pause between the last step and the results
 *   tail()                  optional: ms the last step keeps animating (default 0)
 *   stepSpeed               optional: speed passed to step() by the Step button (default 1)
 *   playTick(sp)            optional: called every frame while playing, before any steps
 *   recStart(recDur)        optional: plan a recording of recDur seconds
 *   recDelay                optional: ms between pressing Space and the first step (default 1000)
 *   onFinish()              optional: the last step has been taken
 *   onResults()             optional: the results are about to be shown
 *   resultTiming            optional: { pre, per, count, post } in ms
 */
(() => {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const ASPECTS = { '1:1': [1, 1], '4:5': [4, 5], '16:9': [16, 9] };

  // Shared state; pages read it, only the runtime writes it.
  const state = {
    phase: 'idle',     // idle | stream | show | results | done
    playing: false,
    rec: false,        // recording mode
    showStart: 0,      // when the 'show' phase began
    gen: 0,            // bumped by every reset, so stale async work can tell it is stale
    speed: 1,          // steps per second chosen with the slider
  };

  // ---------------- garland ----------------
  const garlandColors = ['#ff4d4d', '#33dd66', '#ffd84d', '#4da6ff'];
  function buildGarland() {
    const garland = $('#garland');
    const fr = $('#frame');
    const w = fr.clientWidth || innerWidth;
    const fs = parseFloat(getComputedStyle(fr).fontSize) || 15;
    const cnt = Math.max(10, Math.round(w / (fs * 2.8)));
    if (garland.childElementCount === cnt) return;
    garland.innerHTML = '';
    for (let i = 0; i < cnt; i++) {
      const b = document.createElement('i');
      b.style.setProperty('--c', garlandColors[i % 4]);
      b.style.setProperty('--d', `${(i * 0.37) % 1.6}s`);
      garland.appendChild(b);
    }
  }

  function start(page) {
    const showMs = page.showMs;
    const tail = () => (page.tail ? page.tail() : 0);
    const timing = { pre: 300, per: 200, count: 1100, post: 350, ...page.resultTiming };
    let loaded = false, acc = 0;
    let recAspect = '1:1', recDur = 20, recStarting = false, hintState = null;

    // ---------------- input loading ----------------
    function showLoader(canCancel) {
      $('#loader').hidden = false;
      $('#cancelLoad').hidden = !canCancel;
      $('#err').textContent = '';
    }
    function setData(data, label) {
      page.load(data, label);
      loaded = true;
      $('#loader').hidden = true;
      $('#stage').hidden = false;
      buildGarland();
      page.layout();
      reset();
    }
    function tryLoad(text, label) {
      try { setData(page.parse(text), label); } catch (e) { $('#err').textContent = e.message; }
    }
    function readFile(f) {
      if (!f) return;
      f.text().then((t) => tryLoad(t, f.name), () => { $('#err').textContent = 'Could not read that file.'; });
    }
    $('#file').addEventListener('change', (e) => readFile(e.target.files[0]));
    $('#usePaste').addEventListener('click', () => tryLoad($('#paste').value, 'pasted input'));
    $('#cancelLoad').addEventListener('click', () => { $('#loader').hidden = true; });
    $('#change').addEventListener('click', () => { state.playing = false; syncButtons(); showLoader(true); $('#loader').scrollIntoView({ block: 'nearest' }); });
    const drop = $('#drop');
    ['dragenter', 'dragover'].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.add('over'); }));
    ['dragleave', 'drop'].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.remove('over'); }));
    drop.addEventListener('drop', (e) => readFile(e.dataTransfer.files[0]));

    // ---------------- stepping ----------------
    function finishStream(now) {
      state.playing = false;
      if (page.onFinish) page.onFinish();
      state.phase = 'show';
      state.showStart = now;
      syncButtons();
    }

    function reset() {
      state.gen++;
      acc = 0;
      state.playing = false;
      recStarting = false;
      state.phase = 'stream';
      page.reset();
      $('#results').hidden = !state.rec;
      for (const id of ['#part1', '#part2']) {
        const el = $(id);
        el.classList.remove('solved');
        el.querySelector('.factors').innerHTML = '';
        el.querySelector('.answer code').textContent = '?';
      }
      $('#done').textContent = '';
      syncButtons();
    }

    // ---------------- controls ----------------
    const playBtn = $('#play'), stepBtn = $('#step'), skipBtn = $('#skip');
    function syncButtons() {
      const streaming = state.phase === 'stream';
      playBtn.disabled = !streaming;
      stepBtn.disabled = !streaming || state.playing;
      skipBtn.disabled = state.phase === 'results' || state.phase === 'done';
      playBtn.textContent = state.playing ? '❚❚ Pause' : (loaded && page.started() && streaming ? '▶ Resume' : '▶ Play');
    }
    function togglePlay() {
      if (state.phase !== 'stream') return;
      state.playing = !state.playing;
      acc = 0;
      syncButtons();
    }
    playBtn.addEventListener('click', togglePlay);
    stepBtn.addEventListener('click', () => {
      if (state.phase !== 'stream' || page.finished()) return;
      page.step(performance.now(), page.stepSpeed || 1);
      if (page.finished()) finishStream(performance.now() + tail());
      syncButtons();
    });
    skipBtn.addEventListener('click', () => {
      const now = performance.now();
      if (state.phase === 'stream') {
        page.skip(now);
        finishStream(now);
      } else if (state.phase === 'show') {
        state.showStart = now - showMs;
      }
    });
    $('#reset').addEventListener('click', reset);

    const speedIn = $('#speed'), speedOut = $('#speedOut');
    function readSpeed() {
      const [sp, label] = page.speed(Number(speedIn.value));
      state.speed = sp;
      speedOut.textContent = label;
    }
    speedIn.addEventListener('input', readSpeed);
    readSpeed();

    // ---------------- recording mode ----------------
    const hintEl = $('#recHint');
    function setHint(s) {
      hintState = s;
      if (!state.rec || !s) { hintEl.hidden = true; return; }
      const fr = $('#frame');
      const fw = fr.offsetWidth, fh = fr.offsetHeight;
      if (s === 'ready') {
        const small = Math.min(fw, fh) < 1000 ? ' · <b>bigger window or fullscreen = sharper video</b>' : '';
        hintEl.innerHTML = `Frame ${fw}×${fh}px. Start your recorder on exactly this area (Snipping Tool: <kbd>Win</kbd>+<kbd>Shift</kbd>+<kbd>R</kbd>), then press <kbd>Space</kbd>`
          + `<br><kbd>F</kbd> fullscreen · <kbd>Esc</kbd> exit${small}`;
      } else if (s === 'done') {
        hintEl.innerHTML = 'Finished. Stop your recorder. <kbd>R</kbd> replay · <kbd>Esc</kbd> exit';
      }
      hintEl.hidden = false;
    }

    function fitFrame() {
      const fr = $('#frame');
      if (!state.rec) { fr.removeAttribute('style'); return; }
      const [aw, ah] = ASPECTS[recAspect];
      const topPad = 52, availW = innerWidth - 24, availH = innerHeight - topPad - 12;
      let fw = Math.min(availW, (availH * aw) / ah);
      let fh = (fw * ah) / aw;
      fw = Math.floor(fw / 2) * 2;
      fh = Math.floor(fh / 2) * 2;
      fr.style.left = `${Math.round((innerWidth - fw) / 2)}px`;
      fr.style.top = `${Math.round(topPad + (availH - fh) / 2)}px`;
      fr.style.width = `${fw}px`;
      fr.style.height = `${fh}px`;
      fr.style.setProperty('--fs', `${((Math.min(fw, fh) / 1080) * 22).toFixed(2)}px`);
      document.body.classList.toggle('wide', aw > ah);
      document.body.classList.toggle('tall', aw < ah);
    }

    function enterRec() {
      if (!loaded) return;
      state.rec = true;
      recAspect = $('#recAspect').value;
      recDur = Number($('#recDur').value);
      if (document.activeElement) document.activeElement.blur();
      document.body.classList.add('rec');
      reset();
      fitFrame();
      page.layout();
      setHint('ready');
    }

    function exitRec() {
      state.rec = false;
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      document.body.classList.remove('rec', 'wide', 'tall');
      fitFrame();
      setHint(null);
      reset();
      page.layout();
    }

    function startRecRun() {
      recStarting = true;
      setHint(null);
      if (page.recStart) page.recStart(recDur);
      const g = state.gen;
      setTimeout(() => {
        if (state.rec && g === state.gen) { state.playing = true; acc = 0; syncButtons(); }
      }, page.recDelay ?? 1000);
    }

    function toggleFullscreen() {
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      else document.documentElement.requestFullscreen().catch(() => {});
    }

    $('#recBtn').addEventListener('click', enterRec);

    document.addEventListener('keydown', (e) => {
      if (/^(TEXTAREA|INPUT|SELECT)$/.test(e.target.tagName)) return;
      if (state.rec) {
        if (e.key === 'Escape') { exitRec(); return; }
        if (e.key === 'f' || e.key === 'F') { toggleFullscreen(); return; }
        if (e.key === 'r' || e.key === 'R') { reset(); setHint('ready'); return; }
        if (e.code === 'Space') {
          e.preventDefault();
          if (state.phase === 'stream' && !page.started() && !state.playing) { if (!recStarting) startRecRun(); }
          else togglePlay();
        }
        return;
      }
      if (e.code !== 'Space' || e.target.tagName === 'BUTTON') return;
      e.preventDefault();
      togglePlay();
    });

    // ---------------- snow ----------------
    const sc = $('#snow'), sx = sc.getContext('2d');
    let flakes = [];
    function sizeSnow() {
      sc.width = innerWidth * dpr; sc.height = innerHeight * dpr;
      sc.style.width = `${innerWidth}px`; sc.style.height = `${innerHeight}px`;
      const cnt = reduceMotion ? 0 : Math.round(innerWidth / 16);
      flakes = Array.from({ length: cnt }, () => ({
        x: Math.random() * innerWidth, y: Math.random() * innerHeight,
        r: 0.6 + Math.random() * 1.8, v: 12 + Math.random() * 30, p: Math.random() * 6.28,
      }));
    }
    addEventListener('resize', () => {
      sizeSnow();
      if (state.rec) { fitFrame(); setHint(hintState); }
    });
    sizeSnow();
    function drawSnow(dt) {
      if (!flakes.length) return;
      sx.setTransform(dpr, 0, 0, dpr, 0, 0);
      sx.clearRect(0, 0, innerWidth, innerHeight);
      sx.fillStyle = 'rgba(255,255,255,0.55)';
      for (const f of flakes) {
        f.y += f.v * dt;
        f.x += Math.sin(f.y / 45 + f.p) * 0.35;
        if (f.y > innerHeight + 4) { f.y = -4; f.x = Math.random() * innerWidth; }
        sx.beginPath();
        sx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        sx.fill();
      }
    }

    // ---------------- results ----------------
    // Each part: its terms pop in one by one, then the answer counts up and the star appears.
    // Every await is followed by a generation check, so a reset cancels a run that is in flight.
    async function runResults() {
      const g = state.gen;
      const live = () => g === state.gen;
      const sleep = (ms) => new Promise((r) => setTimeout(r, reduceMotion ? 0 : ms));
      syncButtons();
      if (page.onResults) page.onResults();
      $('#results').hidden = false;
      if (!state.rec) $('#results').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'nearest' });
      const parts = page.results();
      for (let i = 0; i < parts.length; i++) {
        const part = parts[i];
        const box = $(`#part${i + 1}`), fEl = box.querySelector('.factors'), aEl = box.querySelector('.answer code');
        await sleep(timing.pre);
        for (let k = 0; k < part.terms.length; k++) {
          if (!live()) return;
          fEl.insertAdjacentHTML('beforeend', `${k ? `<span class="x">${part.sep}</span>` : ''}<span class="f">${part.terms[k]}</span>`);
          await sleep(timing.per);
        }
        if (!live()) return;
        if (part.tail) fEl.insertAdjacentHTML('beforeend', part.tail);
        const exact = part.value.toString();
        const dur = reduceMotion ? 1 : timing.count;
        const t0 = performance.now();
        await new Promise((res) => {
          const tick = (now) => {
            if (!live()) return res();
            const p = Math.min(1, (now - t0) / dur);
            const e = 1 - Math.pow(1 - p, 3);
            aEl.textContent = p < 1 ? exact.replace(/\d+/g, (d) => String(Math.floor(Number(d) * e))) : exact;
            if (p < 1) requestAnimationFrame(tick); else res();
          };
          requestAnimationFrame(tick);
        });
        if (!live()) return;
        box.classList.add('solved');
        await sleep(timing.post);
      }
      if (!live()) return;
      state.phase = 'done';
      $('#done').textContent = page.doneText;
      syncButtons();
      if (state.rec) setTimeout(() => { if (state.rec && live()) setHint('done'); }, 3000);
    }

    // ---------------- main loop ----------------
    let last = performance.now();
    function frame(now) {
      const dt = Math.min(0.1, (now - last) / 1000);
      last = now;
      if (state.phase === 'stream' && state.playing) {
        const sp = state.rec ? page.recSpeed(now) : state.speed;
        if (page.playTick) page.playTick(sp);
        acc += sp * dt;
        let k = Math.floor(acc);
        acc -= k;
        while (k-- > 0 && !page.finished()) page.step(now, sp);
        if (page.finished()) finishStream(now + tail());
      }
      if (state.phase === 'show' && now - state.showStart >= showMs) {
        state.phase = 'results';
        runResults();
      }
      page.frame(now, dt);
      drawSnow(dt);
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);

    // ---------------- boot ----------------
    (async () => {
      const file = `Day${page.day}.txt`;
      try {
        const r = await fetch(`../Inputs/${file}`, { cache: 'no-store' });
        if (!r.ok) throw new Error('not found');
        setData(page.parse(await r.text()), `Inputs/${file}`);
      } catch {
        showLoader(false);
      }
    })();
  }

  window.AoC = { $, reduceMotion, dpr, state, start, buildGarland };
})();
