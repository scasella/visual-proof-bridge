/* Visual Proof Bridge: shared page chrome, theme, and small canvas helpers.
   Load in <head> without defer so the theme is resolved before first paint. */
(() => {
  'use strict';
  const root = document.documentElement;
  const KEY = 'visual-proof-bridge-theme';
  const media = window.matchMedia('(prefers-color-scheme: dark)');

  // ---------------------------------------------------------------- theme
  function savedTheme() {
    try { const t = localStorage.getItem(KEY); return t === 'light' || t === 'dark' ? t : null; } catch { return null; }
  }
  const setTheme = t => root.setAttribute('data-theme', t);
  setTheme(savedTheme() || (media.matches ? 'dark' : 'light'));
  media.addEventListener('change', () => { if (!savedTheme()) setTheme(media.matches ? 'dark' : 'light'); });

  const isDark = () => root.getAttribute('data-theme') === 'dark';
  function toggleTheme() {
    const next = isDark() ? 'light' : 'dark';
    setTheme(next);
    try { localStorage.setItem(KEY, next); } catch { /* private mode: theme still applies for this visit */ }
  }
  /** Run cb after any theme change, however it was triggered. */
  function onTheme(cb) {
    new MutationObserver(cb).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
  }
  /** Read design tokens for canvas drawing, so plots and page always share one palette. */
  function tokens(...names) {
    const cs = getComputedStyle(root), out = {};
    for (const n of names) out[n] = cs.getPropertyValue('--' + n).trim();
    return out;
  }

  // ---------------------------------------------------------------- page chrome
  const MARK = `<svg viewBox="0 0 24 26" aria-hidden="true">
    <g class="plate plate-eye"><circle cx="12" cy="9.5" r="8.5" fill="var(--eye)"/></g>
    <g class="plate plate-math"><circle cx="12" cy="16.5" r="8.5" fill="var(--math)"/></g>
    <path d="M4.25 13a8.5 8.5 0 0 1 15.5 0a8.5 8.5 0 0 1-15.5 0Z" fill="var(--fg)"/>
    <circle cx="12" cy="13" r="2.1" fill="var(--bg)"/></svg>`;

  // everyday demos first, then the two proofs meant for people who work on models
  const PAGES = [
    ['grasp', 'robot_grasp.html', 'Cup'],
    ['walkers', 'walker_compare.html', 'Four robots'],
    ['viewer', 'bundle_viewer.html', 'Bundle viewer'],
    ['momentum', 'stale_momentum_rig.html', 'Momentum proof'],
    ['deltanet', 'witness_rig.html', 'Memory proof']
  ];

  /** On GitHub Pages, <owner>.github.io/<repo>/ tells us where the source lives (so forks link to themselves). */
  function repoUrl() {
    const m = location.hostname.match(/^([a-z0-9-]+)\.github\.io$/i);
    const repo = location.pathname.split('/')[1];
    return m && repo ? `https://github.com/${m[1]}/${repo}` : null;
  }

  function masthead(current) {
    const link = ([id, href, label]) => `<a href="${href}"${id === current ? ' aria-current="page"' : ''}>${label}</a>`;
    const el = document.createElement('header');
    el.className = 'mast';
    el.innerHTML = `<div class="mast-in">
      <a class="brand" href="index.html"${current === 'home' ? ' aria-current="page"' : ''}>${MARK}<span>Visual Proof Bridge</span></a>
      <nav aria-label="Demos">${PAGES.map(link).join('')}</nav>
      <details class="mast-menu"><summary>Demos<span class="chev" aria-hidden="true"></span></summary>
        <ul>${PAGES.map(p => `<li>${link(p)}</li>`).join('')}</ul></details>
      <button id="btn-theme" type="button" class="icon-only" aria-label="Switch between light and dark theme" title="Light / dark">
        <svg viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="7.2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M9 1.8a7.2 7.2 0 0 1 0 14.4Z" fill="currentColor"/></svg>
      </button></div>`;
    document.currentScript.replaceWith(el);
    el.querySelector('#btn-theme').addEventListener('click', toggleTheme);
    const menu = el.querySelector('.mast-menu');
    document.addEventListener('click', e => { if (menu.open && !menu.contains(e.target)) menu.open = false; });
    menu.addEventListener('keydown', e => { if (e.key === 'Escape') { menu.open = false; menu.querySelector('summary').focus(); } });
  }

  function footer() {
    const src = repoUrl();
    const el = document.createElement('footer');
    el.className = 'foot';
    el.innerHTML = `<div class="foot-in"><span>Runs entirely in your browser. Nothing you load is uploaded.</span>
      <ul>${src ? `<li><a href="${src}">Source on GitHub</a></li><li><a href="${src}/tree/main/prompts">Prompts</a></li><li><a href="${src}/tree/main/verify">Verification scripts</a></li>` : ''}
      <li><a href="index.html">All demos</a></li></ul></div>`;
    document.currentScript.replaceWith(el);
    // links into the source go to GitHub's rendered pages when the site is served from there
    if (src) for (const a of document.querySelectorAll('a[data-repo]')) a.href = a.dataset.repo ? `${src}/tree/main/${a.dataset.repo}` : src;
  }

  // ---------------------------------------------------------------- controls
  /** Paint the filled part of every range track (WebKit has no ::range-progress). */
  function syncRanges(scope = document) {
    for (const r of scope.querySelectorAll('input[type="range"]')) {
      const lo = +r.min || 0, hi = +r.max || 100;
      r.style.setProperty('--p', `${(100 * (r.value - lo)) / (hi - lo)}%`);
    }
  }
  document.addEventListener('input', e => { if (e.target.type === 'range') syncRanges(e.target.parentNode); });
  document.addEventListener('DOMContentLoaded', () => syncRanges());

  /** A divider someone drags across a strip, clicks to, or moves with the arrow keys. Call step(now) once a frame while it glides. */
  function divider(stage, handle, { value = .5, left, right, onMove }) {
    const clamp01 = v => Math.max(0, Math.min(1, v));
    let g = value, glide = null;
    const self = {
      touched: false,
      get value() { return g; },
      place() {
        handle.style.left = `${g * 100}%`;
        const pct = Math.round(g * 100);
        handle.setAttribute('aria-valuenow', pct);
        handle.setAttribute('aria-valuetext', pct > 96 ? `Showing ${left}` : pct < 4 ? `Showing ${right}` : `${pct}% ${left}, ${100 - pct}% ${right}`);
      },
      set(v) { g = clamp01(v); self.place(); onMove(g); },
      glideTo(to, ms) {
        const a = g, t0 = performance.now();
        glide = now => { const u = clamp01((now - t0) / ms); g = a + (to - a) * (u < .5 ? 4 * u ** 3 : 1 - (-2 * u + 2) ** 3 / 2); self.place(); if (u >= 1) glide = null; };
      },
      stop() { glide = null; },
      step(now) { if (glide) glide(now); }
    };
    const at = e => { const r = stage.getBoundingClientRect(); return (e.clientX - r.left) / r.width; };
    let dragging = false;
    handle.addEventListener('pointerdown', e => { self.touched = dragging = true; glide = null; handle.setPointerCapture(e.pointerId); e.preventDefault(); handle.focus({ preventScroll: true }); });
    handle.addEventListener('pointermove', e => { if (dragging) self.set(at(e)); });
    for (const ev of ['pointerup', 'pointercancel']) handle.addEventListener(ev, () => { dragging = false; });
    handle.addEventListener('keydown', e => {
      const d = e.shiftKey ? .15 : .04;
      const to = { ArrowLeft: g - d, ArrowDown: g - d, ArrowRight: g + d, ArrowUp: g + d, Home: 0, End: 1 }[e.key];
      if (to === undefined) return;
      e.preventDefault(); self.touched = true; glide = null; self.set(to);
    });
    stage.addEventListener('click', e => { if (handle.contains(e.target)) return; self.touched = true; if (VPB.reducedMotion()) self.set(at(e)); else self.glideTo(at(e), 420); });
    return self;
  }

  /** Copy text and confirm on the button itself. */
  async function copy(btn, text, field) {
    const label = btn.dataset.label || (btn.dataset.label = btn.innerHTML);
    let ok = true;
    try { await navigator.clipboard.writeText(text); }
    catch {
      if (field) { field.focus(); field.select(); ok = document.execCommand && document.execCommand('copy'); } else ok = false;
    }
    btn.textContent = ok ? 'Copied ✓' : 'Press Ctrl/⌘+C';
    clearTimeout(btn._t);
    btn._t = setTimeout(() => { btn.innerHTML = label; }, 1700);
  }

  // ---------------------------------------------------------------- canvas
  const DPR = () => Math.min(window.devicePixelRatio || 1, 2.5);
  /** Size a canvas to its CSS box at device resolution; returns a context in CSS pixels. */
  function fit(cv, w, h) {
    const d = DPR(), W = Math.round(w * d), H = Math.round(h * d);
    if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
    const ctx = cv.getContext('2d');
    ctx.setTransform(d, 0, 0, d, 0, 0);
    return ctx;
  }
  const FONT = {
    sans: (px, w = 500) => `${w} ${px}px "Bridge Sans", Arial, sans-serif`,
    math: (px, w = 400) => `${w} ${px}px "Bridge Math", "Times New Roman", serif`
  };
  /** Draw a label where Greek/variable runs between *asterisks* are set in the math face. Returns its width. */
  function label(ctx, str, x, y, { px = 13, w = 500, align = 'left', color, dry = false } = {}) {
    const runs = String(str).split('*').map((s, i) => [s, i % 2 === 1]).filter(r => r[0]);
    let total = 0;
    ctx.save();
    for (const r of runs) { ctx.font = r[1] ? FONT.math(px * 1.14, w > 560 ? 600 : 400) : FONT.sans(px, w); r[2] = ctx.measureText(r[0]).width; total += r[2]; }
    if (!dry) {
      let cx = align === 'right' ? x - total : align === 'center' ? x - total / 2 : x;
      ctx.textAlign = 'left';
      if (color) ctx.fillStyle = color;
      for (const [s, isMath, rw] of runs) { ctx.font = isMath ? FONT.math(px * 1.14, w > 560 ? 600 : 400) : FONT.sans(px, w); ctx.fillText(s, cx, y); cx += rw; }
    }
    ctx.restore();
    return total;
  }
  /** Canvas text needs the embedded fonts parsed first. */
  const fontsReady = Promise.all(['500 13px "Bridge Sans"', '640 13px "Bridge Sans"', '400 14px "Bridge Math"', '500 12px "Bridge Mono"']
    .map(f => document.fonts.load(f, 'Aβμ≤'))).catch(() => {});

  window.VPB = { isDark, toggleTheme, onTheme, tokens, masthead, footer, repoUrl, syncRanges, divider, copy, fit, label, FONT, fontsReady,
    reducedMotion: () => window.matchMedia('(prefers-reduced-motion: reduce)').matches };
})();
