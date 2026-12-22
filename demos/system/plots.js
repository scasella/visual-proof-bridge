/* Visual Proof Bridge: plotting for the three proof explorers (DeltaNet, momentum, bundle viewer).

   One 3D surface plot and a few 2D helpers, drawn on plain canvas with the design tokens:
     - the surface always fills its frame, whatever the camera angle
     - region edges are cut exactly along the zero line, never stair-stepped
     - labels look for free space instead of landing on the data
   Load after bridge.js. */
(() => {
  'use strict';
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;

  // ---------------------------------------------------------------- colour
  const TOKENS = ['bg', 'surface', 'surface-2', 'fg', 'muted', 'line', 'line-2', 'accent-ink', 'eye', 'eye-ink', 'math', 'math-ink',
    'ok', 'ok-ink', 'ok-bg', 'warn', 'warn-ink', 'warn-bg', 'bad', 'bad-ink', 'bad-bg', 'c1', 'c2', 'skip', 'teal', 'gold', 'gold-ink'];
  let pal = null;
  VPB.onTheme(() => { pal = null; });
  /** Current design tokens, plus `rgb` with the same colours as number triples. */
  function palette() {
    if (pal) return pal;
    pal = VPB.tokens(...TOKENS);
    pal.dark = VPB.isDark();
    pal.rgb = {};
    for (const k of TOKENS) pal.rgb[k] = hex(pal[k]);
    return pal;
  }
  function hex(s) {
    const h = s.replace('#', ''), f = h.length === 3 ? [...h].map(c => c + c).join('') : h;
    return [0, 2, 4].map(i => parseInt(f.slice(i, i + 2), 16));
  }
  const mix = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
  const css = (c, a = 1) => `rgba(${Math.round(c[0])},${Math.round(c[1])},${Math.round(c[2])},${a})`;

  // ---------------------------------------------------------------- regions and contours
  /**
   * Split a sampled field at zero. val(i, j) on an (nx+1) x (ny+1) lattice; X(i), Y(j) map fractional lattice
   * positions to pixels. Returns Path2D shapes for the positive region, the negative region and the line between them.
   */
  function regions(nx, ny, val, X, Y) {
    const pos = new Path2D(), neg = new Path2D(), edge = new Path2D();
    const add = (path, pts) => { if (pts.length > 2) { pts.forEach(([x, y], k) => path[k ? 'lineTo' : 'moveTo'](X(x), Y(y))); path.closePath(); } };
    for (let j = 0; j < ny; j++) {
      // whole positive or negative runs go in as one rectangle, which avoids hairline seams
      let i = 0;
      while (i < nx) {
        const s = corners(val, i, j);
        if (s.every(v => v > 0) || s.every(v => v <= 0)) {
          const on = s[0] > 0; let k = i + 1;
          while (k < nx && corners(val, k, j).every(v => (v > 0) === on)) k++;
          add(on ? pos : neg, [[i, j], [k, j], [k, j + 1], [i, j + 1]]);
          i = k; continue;
        }
        const c = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]], p = [], n = [], cuts = [];
        for (let e = 0; e < 4; e++) {
          const a = s[e], b = s[(e + 1) % 4], q = c[(e + 1) % 4];
          (a > 0 ? p : n).push(c[e]);
          if ((a > 0) !== (b > 0)) { const u = a / (a - b), r = [lerp(c[e][0], q[0], u), lerp(c[e][1], q[1], u)]; p.push(r); n.push(r); cuts.push(r); }
        }
        add(pos, p); add(neg, n);
        for (let k = 0; k + 1 < cuts.length; k += 2) { edge.moveTo(X(cuts[k][0]), Y(cuts[k][1])); edge.lineTo(X(cuts[k + 1][0]), Y(cuts[k + 1][1])); }
        i++;
      }
    }
    return { pos, neg, edge };
  }
  const corners = (val, i, j) => [val(i, j), val(i + 1, j), val(i + 1, j + 1), val(i, j + 1)];
  /** Fill a region and close the hairline seams between its cells. */
  function flood(ctx, path, color) { ctx.fillStyle = color; ctx.fill(path); ctx.strokeStyle = color; ctx.lineWidth = 1.4; ctx.stroke(path); }

  // ---------------------------------------------------------------- marks
  /** The probe looks the same everywhere: the slider handle, lifted onto the plot. */
  function handle(ctx, x, y, r = 7.5) {
    const P = palette();
    ctx.save(); ctx.setLineDash([]); ctx.globalAlpha = 1;
    ctx.beginPath(); ctx.arc(x, y, r + 2, 0, 7); ctx.fillStyle = P.surface; ctx.fill();
    ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = P.surface; ctx.fill(); ctx.lineWidth = 2.6; ctx.strokeStyle = P['accent-ink']; ctx.stroke();
    ctx.beginPath(); ctx.arc(x, y, r * .4, 0, 7); ctx.fillStyle = P['accent-ink']; ctx.fill();
    ctx.restore();
  }
  /** Measured results: a circle won, a square lost, so colour never has to carry it alone. */
  function mark(ctx, x, y, won, { r = 4.4, color, selected = false } = {}) {
    const P = palette(), s = selected ? r + 2 : r;
    ctx.save(); ctx.setLineDash([]); ctx.beginPath();
    if (won) ctx.arc(x, y, s, 0, 7); else ctx.rect(x - s * .9, y - s * .9, s * 1.8, s * 1.8);
    ctx.fillStyle = color || (won ? P.ok : P.bad); ctx.fill();
    ctx.lineWidth = 1.5; ctx.strokeStyle = P.surface; ctx.stroke();
    if (selected) { ctx.beginPath(); if (won) ctx.arc(x, y, s + 2.6, 0, 7); else ctx.rect(x - s - 2.2, y - s - 2.2, 2 * s + 4.4, 2 * s + 4.4); ctx.lineWidth = 2; ctx.strokeStyle = P.fg; ctx.stroke(); }
    ctx.restore();
  }
  function line(ctx, pts, color, width = 2, dash = null, alpha = 1) {
    if (pts.length < 2) return;
    ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineJoin = 'round'; ctx.lineCap = dash ? 'butt' : 'round';
    if (dash) ctx.setLineDash(dash);
    ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.stroke(); ctx.restore();
  }
  /** Text with a soft edge in the paper colour, so it stays readable over lines without needing a box. */
  function text(ctx, str, x, y, { px = 13, w = 600, align = 'left', color, halo = palette().surface, haloAlpha = .88 } = {}) {
    const tw = VPB.label(ctx, str, 0, 0, { px, w, dry: true });
    const lx = align === 'right' ? x - tw : align === 'center' ? x - tw / 2 : x;
    if (halo) {
      ctx.save(); ctx.globalAlpha = haloAlpha; ctx.fillStyle = halo; ctx.beginPath();
      ctx.roundRect(lx - 4, y - px * .98, tw + 8, px * 1.36, 3); ctx.fill(); ctx.restore();
    }
    VPB.label(ctx, str, lx, y, { px, w, color: color || palette().fg });
    return { x: lx - 4, y: y - px * .98, w: tw + 8, h: px * 1.36 };
  }

  // ---------------------------------------------------------------- label placement
  const hit = (a, b, pad = 3) => a.x < b.x + b.w + pad && a.x + a.w + pad > b.x && a.y < b.y + b.h + pad && a.y + a.h + pad > b.y;
  const DIRS = [[1, -1], [-1, -1], [1, 1], [-1, 1], [0, -1], [1, 0], [-1, 0], [0, 1]];
  /**
   * Place short labels beside their anchors without covering data, axes or each other.
   * items: [{ key, x, y, text, color }]; avoid.rects: [{x,y,w,h}], avoid.points: [[x,y], ...].
   * `memory` (any object kept by the caller) makes labels stay put while the reader drags.
   */
  function callouts(ctx, items, { w, h, rects = [], points = [], px = 13.5, memory = {}, pad = 8 }) {
    const placed = rects.slice();
    for (const it of items) {
      const tw = VPB.label(ctx, it.text, 0, 0, { px, w: 620, dry: true }) + 8, th = px * 1.4;
      let best = null;
      for (const d of [20, 34, 52, 76, 104]) for (let k = 0; k < DIRS.length; k++) {
        const [dx, dy] = DIRS[k], n = dx && dy ? .78 : 1;
        const cx = it.x + dx * d * n, cy = it.y + dy * d * n;
        const r = { x: dx > 0 ? cx : dx < 0 ? cx - tw : cx - tw / 2, y: dy > 0 ? cy : dy < 0 ? cy - th : cy - th / 2, w: tw, h: th };
        const ox = r.x, oy = r.y;
        r.x = clamp(r.x, pad, w - tw - pad); r.y = clamp(r.y, pad, h - th - pad);
        let cost = d * .5 + k * 1.2 + (Math.abs(ox - r.x) + Math.abs(oy - r.y)) * 1.6;
        for (const o of placed) if (hit(r, o)) cost += 400;
        for (const p of points) if (p[0] > r.x - 6 && p[0] < r.x + r.w + 6 && p[1] > r.y - 6 && p[1] < r.y + r.h + 6) cost += 60;
        for (const o of items) if (o !== it && o.x > r.x - 8 && o.x < r.x + r.w + 8 && o.y > r.y - 8 && o.y < r.y + r.h + 8) cost += 220;
        if (memory[it.key] === `${d}|${k}`) cost -= 26;
        if (!best || cost < best.cost) best = { cost, r, id: `${d}|${k}` };
      }
      if (best.cost > 380) continue; // no honest place for it
      memory[it.key] = best.id;
      const { r } = best, ex = clamp(it.x, r.x, r.x + r.w), ey = clamp(it.y, r.y, r.y + r.h), len = Math.hypot(ex - it.x, ey - it.y) || 1;
      const gap = (it.gap ?? 9) / len;
      if (gap < .8) line(ctx, [[lerp(it.x, ex, gap), lerp(it.y, ey, gap)], [ex, ey]], it.color, 1.4, null, .8);
      text(ctx, it.text, r.x + 4, r.y + px * .98, { px, w: 620, color: it.color });
      placed.push(r);
    }
    return placed;
  }
  /** Name a curve on the curve itself, at the spot with the most room. curves: [{ pts, text, color }] in pixels. */
  function nameCurves(ctx, curves, { box, rects = [], px = 13 }) {
    const placed = rects.slice(), all = curves.flatMap(c => c.pts);
    for (const c of curves) {
      if (!c.text) continue;
      const tw = VPB.label(ctx, c.text, 0, 0, { px, w: 620, dry: true }) + 8, th = px * 1.36;
      let best = null;
      for (let i = 0; i < c.pts.length; i += 3) for (const side of [-1, 1]) for (const al of [0, .5, 1]) {
        const [x, y] = c.pts[i], r = { x: x - tw * al, y: side < 0 ? y - th - 7 : y + 7, w: tw, h: th };
        if (r.x < box.x + 2 || r.x + r.w > box.x + box.w - 2 || r.y < box.y + 2 || r.y + r.h > box.y + box.h - 2) continue;
        let cost = 0, room = 60;
        for (const o of placed) if (hit(r, o, 5)) cost += 300;
        for (const p of all) {
          const ddx = Math.max(r.x - p[0], 0, p[0] - r.x - r.w), ddy = Math.max(r.y - p[1], 0, p[1] - r.y - r.h), dd = Math.hypot(ddx, ddy);
          if (dd < 3) cost += 26; else if (!c.pts.includes(p)) room = Math.min(room, dd);
        }
        cost -= room * .55;
        if (!best || cost < best.cost) best = { cost, r };
      }
      if (!best || best.cost > 60) continue;
      text(ctx, c.text, best.r.x + 4, best.r.y + px * .98, { px, w: 620, color: c.color });
      placed.push(best.r);
    }
    return placed;
  }
  /** Name a map region in its own clear space. inside(x, y) in pixels. */
  function nameRegion(ctx, str, inside, box, { color, px = 13.5, points = [], rects = [], lines = [], w = 620 }) {
    const tw = VPB.label(ctx, str, 0, 0, { px, w, dry: true }) + 10, th = px * 1.4;
    let best = null;
    for (let gy = 0; gy <= 14; gy++) for (let gx = 0; gx <= 14; gx++) {
      const r = { x: box.x + 6 + (box.w - tw - 12) * gx / 14, y: box.y + 5 + (box.h - th - 10) * gy / 14, w: tw, h: th };
      let ok = true;
      for (const fx of [-.06, .25, .5, .75, 1.06]) for (const fy of [-.35, .5, 1.35]) if (!inside(clamp(r.x + tw * fx, box.x + 1, box.x + box.w - 1), clamp(r.y + th * fy, box.y + 1, box.y + box.h - 1))) ok = false;
      if (!ok || rects.some(o => hit(r, o, 4))) continue;
      let near = 90;
      for (const p of points) near = Math.min(near, Math.hypot(Math.max(r.x - p[0], 0, p[0] - r.x - r.w), Math.max(r.y - p[1], 0, p[1] - r.y - r.h)));
      const score = Math.min(near, 26) * 2 - Math.abs(r.x + tw / 2 - box.x - box.w / 2) * .04 - (lines.some(o => hit(r, o, 4)) ? 60 : 0);
      if (near > 7 && (!best || score > best.score)) best = { score, r };
    }
    if (!best) return null;
    VPB.label(ctx, str, best.r.x + 5, best.r.y + px * .98, { px, w, color });
    return best.r;
  }

  // ---------------------------------------------------------------- 2D frame
  /**
   * Axes for a 2D panel. x and y are { lo, hi, ticks, title, fmt }. pad fixes where the plot area sits: with 40 or more
   * at the bottom the x title gets a line of its own, with less it shares the line of ticks and any it would cover give way.
   * Returns { X, Y, box }.
   */
  function frame(ctx, w, h, pad, x, y, { grid = true } = {}) {
    const P = palette(), box = { x: pad.l, y: pad.t, w: w - pad.l - pad.r, h: h - pad.t - pad.b };
    const X = v => box.x + ((v - x.lo) / (x.hi - x.lo)) * box.w, Y = v => box.y + (1 - (v - y.lo) / (y.hi - y.lo)) * box.h;
    const fx = x.fmt || fmtTick, fy = y.fmt || fmtTick;
    ctx.lineWidth = 1; ctx.strokeStyle = P.line;
    if (grid) for (const v of y.ticks) { const yy = Math.round(Y(v)) + .5; ctx.beginPath(); ctx.moveTo(box.x, yy); ctx.lineTo(box.x + box.w, yy); ctx.stroke(); }
    for (const v of y.ticks) VPB.label(ctx, fy(v), box.x - 8, clamp(Y(v) + 4.5, 12, h - 4), { px: 12.5, align: 'right', color: P.muted });
    const own = pad.b >= 40, tw = x.title ? VPB.label(ctx, x.title, 0, 0, { px: 12.5, dry: true }) : 0, mid = box.x + box.w * (x.titleAt ?? .5);
    for (const v of x.ticks) {
      const lx = X(v), s = fx(v), sw = VPB.label(ctx, s, 0, 0, { px: 12.5, dry: true });
      if (x.title && !own && Math.abs(lx - mid) < tw / 2 + sw / 2 + 8) continue;
      const align = lx - sw / 2 < box.x ? 'left' : lx + sw / 2 > w - 2 ? 'right' : 'center';
      VPB.label(ctx, s, align === 'left' ? Math.max(lx, box.x) : align === 'right' ? Math.min(lx, w - 2) : lx, h - pad.b + 19, { px: 12.5, align, color: P.muted });
    }
    if (x.title) VPB.label(ctx, x.title, mid, h - pad.b + (own ? 38 : 19), { px: 12.5, align: 'center', color: P.fg });
    if (y.title) { ctx.save(); ctx.translate(12, Y(between(y.ticks, (y.lo + y.hi) / 2))); ctx.rotate(-Math.PI / 2); VPB.label(ctx, y.title, 0, 0, { px: 12.5, align: 'center', color: P.fg }); ctx.restore(); }
    return { X, Y, box };
  }
  /** The gap between two ticks that is nearest to v, so a rotated title never sits on a number. */
  const between = (t, v) => t.slice(1).map((b, i) => (t[i] + b) / 2).reduce((a, b) => (Math.abs(b - v) <= Math.abs(a - v) ? b : a));
  const fmtTick = v => (Math.abs(v) < 1e-9 ? '0' : Number.isInteger(+v.toFixed(3)) ? String(Math.round(v)) : String(+v.toFixed(2)));
  /** Round tick values covering [lo, hi]. */
  function ticks(lo, hi, count = 4) {
    const raw = (hi - lo) / count, mag = 10 ** Math.floor(Math.log10(raw)), f = raw / mag, step = (f < 1.5 ? 1 : f < 3.5 ? 2 : f < 7.5 ? 5 : 10) * mag, out = [];
    for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + step * 1e-6; v += step) out.push(+v.toFixed(10));
    return out;
  }

  // ---------------------------------------------------------------- 3D surface plot
  const LIGHT = (() => { const v = [-.46, -.4, .79], n = Math.hypot(...v); return v.map(c => c / n); })();
  /**
   * axes: three of { lo, hi, ticks, title }. half: half-extent of the box along each axis.
   * The camera is { yaw, pitch, zoom } and belongs to the caller. render(draw) hands the caller a scene to fill.
   */
  function surface3d(canvas, { half = [1.62, 1.08, .7], inset = { l: 54, r: 58, t: 20, b: 50 } } = {}) {
    const memory = {}, half0 = half.slice();
    function render(view, axes, build) {
      const w = canvas.clientWidth, h = canvas.clientHeight;
      if (!w || !h) return null;
      const ctx = VPB.fit(canvas, w, h), P = palette();
      ctx.clearRect(0, 0, w, h);
      const small = w < 560, ins = small ? { l: 34, r: 30, t: 14, b: 48 } : inset;
      const cy = Math.cos(view.yaw), sy = Math.sin(view.yaw), cp = Math.cos(view.pitch), sp = Math.sin(view.pitch);
      // straight down, perspective would make tall parts lean over the map, so it fades out on the way up
      const steep = clamp((view.pitch - .95) / .4, 0, 1), D = 7.5 / (1 - .985 * steep * steep * (3 - 2 * steep));
      // a wide frame gets a wider box, a phone gets a squarer one, so neither leaves the plot floating
      half[0] = clamp(half0[0] * ((w - ins.l - ins.r) / (h - ins.t - ins.b)) / 1.95, 1.12, half0[0]);
      const raw = (x, y, z) => {
        const x1 = x * cy - y * sy, y1 = x * sy + y * cy, far = y1 * cp - z * sp, k = D / (D + far);
        return [x1 * k, -(y1 * sp + z * cp) * k, far];
      };
      // fit the box to the frame at this angle, then apply the reader's zoom about its centre
      let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
      for (const a of [-1, 1]) for (const b of [-1, 1]) for (const c of [-1, 1]) { const p = raw(a * half[0], b * half[1], c * half[2]); x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
      const aw = w - ins.l - ins.r, ah = h - ins.t - ins.b, S = Math.min(aw / (x1 - x0), ah / (y1 - y0)) * view.zoom;
      const ox = ins.l + aw / 2 - S * (x0 + x1) / 2, oy = ins.t + ah / 2 - S * (y0 + y1) / 2;
      const W = (v, i) => ((clamp(v, axes[i].lo, axes[i].hi) - axes[i].lo) / (axes[i].hi - axes[i].lo) * 2 - 1) * half[i];
      const world = (a, b, c) => [W(a, 0), W(b, 1), W(c, 2)];
      const pw = p => { const q = raw(p[0], p[1], p[2]); return { x: ox + S * q[0], y: oy + S * q[1], far: q[2] }; };
      const at = (a, b, c) => pw(world(a, b, c));

      // which faces are at the back, seen from here
      const backX = sy > 0 ? 1 : -1, backY = cy > 0 ? 1 : -1, flat = view.pitch > 1.2, edgeOn = view.pitch < .2;
      const seg = (a, b, color, width) => { const p = pw(a), q = pw(b); ctx.strokeStyle = color; ctx.lineWidth = width; ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y); ctx.stroke(); };
      const [hx, hy, hz] = half;
      if (!flat) {
        // two back walls, lightly tinted, with the height grid ruled across both
        for (const quad of [[[backX * hx, -hy, -hz], [backX * hx, hy, -hz], [backX * hx, hy, hz], [backX * hx, -hy, hz]], [[-hx, backY * hy, -hz], [hx, backY * hy, -hz], [hx, backY * hy, hz], [-hx, backY * hy, hz]]]) {
          ctx.beginPath(); quad.forEach((c, i) => { const p = pw(c); i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y); }); ctx.closePath();
          ctx.fillStyle = css(P.rgb['surface-2'], P.dark ? .55 : .6); ctx.fill();
        }
        for (const t of axes[2].ticks) { const z = W(t, 2); seg([backX * hx, -hy, z], [backX * hx, hy, z], P.line, 1); seg([-hx, backY * hy, z], [hx, backY * hy, z], P.line, 1); }
        seg([backX * hx, backY * hy, -hz], [backX * hx, backY * hy, hz], P['line-2'], 1);
      }
      for (const t of axes[0].ticks) seg([W(t, 0), -hy, -hz], [W(t, 0), hy, -hz], P.line, 1);
      for (const t of axes[1].ticks) seg([-hx, W(t, 1), -hz], [hx, W(t, 1), -hz], P.line, 1);
      ctx.lineCap = 'round';
      for (const s of [-1, 1]) { seg([-hx, s * hy, -hz], [hx, s * hy, -hz], P['line-2'], 1.2); seg([s * hx, -hy, -hz], [s * hx, hy, -hz], P['line-2'], 1.2); }

      // ---- scene
      const list = [], late = [], notes = [], solid = [];
      let faces = null;
      /** Is there surface nearer than `far` at this point of the screen? */
      const covered = (x, y, far) => {
        faces ??= list.filter(f => f.poly).map(({ poly }) => ({ poly, x0: Math.min(...poly.map(p => p.x)), x1: Math.max(...poly.map(p => p.x)), y0: Math.min(...poly.map(p => p.y)), y1: Math.max(...poly.map(p => p.y)) }));
        return faces.some(f => {
          if (x < f.x0 || x > f.x1 || y < f.y0 || y > f.y1) return false;
          const o = f.poly[0];
          for (let k = 1; k + 1 < f.poly.length; k++) {
            const a = f.poly[k], b = f.poly[k + 1], det = (a.x - o.x) * (b.y - o.y) - (b.x - o.x) * (a.y - o.y);
            if (Math.abs(det) < 1e-9) continue;
            const u = ((x - o.x) * (b.y - o.y) - (b.x - o.x) * (y - o.y)) / det, v = ((a.x - o.x) * (y - o.y) - (x - o.x) * (a.y - o.y)) / det;
            if (u >= 0 && v >= 0 && u + v <= 1) return o.far + u * (a.far - o.far) + v * (b.far - o.far) < far;
          }
          return false;
        });
      };
      const scene = {
        ctx, w, h, P, at, flat, small,
        /**
         * Solid surface over lattices xs, ys. sign(i, j) > 0 picks `pos`, otherwise `neg`, and the edge between them is cut
         * exactly. xs may also be one array per row, to line the lattice up with a crease. For more than two outcomes pass bands: [{ sign, color }], first match wins, with `neg` for what is left.
         * fold(i, j), if given, says how a cell creases: 1 along its rising diagonal, -1 along the falling one, 0 not at all.
         */
        sheet(xs, ys, z, { sign, pos, neg = pos, bands = sign ? [{ sign, color: pos }] : [], alpha = 1, mesh = 5, bias = 0, fold }) {
          const row = Array.isArray(xs[0]) ? xs : ys.map(() => xs), nx = row[0].length - 1, ny = ys.length - 1, V = [];
          for (let j = 0; j <= ny; j++) { const r = []; for (let i = 0; i <= nx; i++) { const p = world(row[j][i], ys[j], z(i, j)), q = pw(p); r.push({ w: p, x: q.x, y: q.y, far: q.far, s: bands.map(b => b.sign(i, j)) }); } V.push(r); }
          const face = c => {
            const d = (p, q) => [0, 1, 2].map(k => q.w[k] - p.w[k]), u = d(c[0], c[2]), v = d(c[1], c[3] || c[0]);
            const nX = u[1] * v[2] - u[2] * v[1], nY = u[2] * v[0] - u[0] * v[2], nZ = u[0] * v[1] - u[1] * v[0], nl = Math.hypot(nX, nY, nZ) || 1;
            const lit = clamp((nX * LIGHT[0] + nY * LIGHT[1] + nZ * LIGHT[2]) / nl, 0, 1), far = c.reduce((a, p) => a + p.far, 0) / c.length + bias;
            let rest = c;
            bands.forEach((band, k) => { const [a, b] = split(rest, k); if (a.length > 2) list.push({ far, poly: a, fill: shade(band.color, lit, alpha, P) }); rest = b; });
            if (rest.length > 2) list.push({ far, poly: rest, fill: shade(neg, lit, alpha, P) });
          };
          for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
            const c = [V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]], f = fold ? fold(i, j) : 0;
            if (!f) face(c); else for (const t of f > 0 ? [[0, 1, 2], [0, 2, 3]] : [[0, 1, 3], [1, 2, 3]]) face(t.map(k => c[k]));
          }
          if (mesh) {
            const ink = P.dark ? 'rgba(255,255,255,.17)' : 'rgba(9,20,26,.2)';
            for (let j = 0; j <= ny; j += mesh) for (let i = 0; i < nx; i++) list.push(segment(V[j][i], V[j][i + 1], ink, .8, bias - .012));
            for (let i = 0; i <= nx; i += mesh) for (let j = 0; j < ny; j++) list.push(segment(V[j][i], V[j + 1][i], ink, .8, bias - .012));
          }
          for (let j = 0; j <= ny; j += 2) for (let i = 0; i <= nx; i += 2) solid.push([V[j][i].x, V[j][i].y]);
        },
        /** See-through net over the same lattices. where(i, j), if given, is positive where the net exists; its edge is cut exactly. */
        net(xs, ys, z, { color, width = 1.2, alpha = .8, step = 3, stepY = step, bias = 0, where }) {
          const V = ys.map((y, j) => (Array.isArray(xs[0]) ? xs[j] : xs).map((x, i) => at(x, y, z(i, j)))), nx = V[0].length - 1, ny = ys.length - 1;
          const part = (a, b, t) => ({ x: lerp(a.x, b.x, t), y: lerp(a.y, b.y, t), far: lerp(a.far, b.far, t) });
          const put = (j0, i0, j1, i1) => {
            let a = V[j0][i0], b = V[j1][i1];
            if (where) { const u = where(i0, j0), v = where(i1, j1); if (u <= 0 && v <= 0) return; if (u <= 0) a = part(a, b, u / (u - v)); else if (v <= 0) b = part(a, b, u / (u - v)); }
            list.push(segment(a, b, color, width, bias, alpha));
          };
          for (let j = 0; j <= ny; j += stepY) for (let i = 0; i < nx; i++) put(j, i, j, i + 1);
          for (let i = 0; i <= nx; i += step) for (let j = 0; j < ny; j++) put(j, i, j + 1, i);
        },
        /** Curve through data points [a, b, c], hidden where the surface is in front of it. */
        curve(pts, { color, width = 2.4, alpha = 1, bias = -.03, dash }) {
          const q = pts.map(p => at(...p));
          for (let i = 0; i + 1 < q.length; i++) if (!dash || i % (dash[0] + dash[1]) < dash[0]) list.push(segment(q[i], q[i + 1], color, width, bias, alpha));
        },
        /**
         * Short pieces of line lying on the surface, each [[a, b, c], [a, b, c]]. A piece is drawn on top unless the surface
         * really is in front of its middle, so cells next to it can't nibble at the line and nothing shows through a thin fold.
         */
        trace(pieces, { color, width = 1.7, slack = .012 }) {
          late.push(() => {
            ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineCap = 'round'; ctx.setLineDash([]); ctx.beginPath();
            for (const [p, q] of pieces) {
              const a = at(...p), b = at(...q), x = (a.x + b.x) / 2, y = (a.y + b.y) / 2;
              if (!covered(x, y, (a.far + b.far) / 2 - slack)) { ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); }
            }
            ctx.stroke();
          });
        },
        /** Drawn after everything else, never hidden. fn receives the 2D context. */
        over(fn) { late.push(fn); },
        note(key, a, b, c, str, color, gap) { const p = at(a, b, c); notes.push({ key, x: p.x, y: p.y, text: str, color, gap }); },
        points: [], rects: []
      };
      build(scene);
      list.sort((a, b) => b.far - a.far);
      ctx.lineJoin = 'round';
      for (const it of list) {
        if (it.poly) {
          ctx.beginPath(); it.poly.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y))); ctx.closePath();
          ctx.fillStyle = it.fill; ctx.fill(); ctx.strokeStyle = it.fill; ctx.lineWidth = .7; ctx.stroke();
        } else { ctx.globalAlpha = it.alpha; ctx.strokeStyle = it.color; ctx.lineWidth = it.width; ctx.beginPath(); ctx.moveTo(it.a.x, it.a.y); ctx.lineTo(it.b.x, it.b.y); ctx.stroke(); ctx.globalAlpha = 1; }
      }
      for (const fn of late) fn(ctx);

      // ---- axis labels sit outside the box, pushed away from its centre
      const mid = pw([0, 0, -hz]), rects = scene.rects;
      const outward = (p, q) => { const dx = q.x - p.x, dy = q.y - p.y, n = Math.hypot(dx, dy) || 1; return [dx / n, dy / n]; };
      const put = (str, p, d, dist, o) => {
        const px = o.px || 12.5, tw = VPB.label(ctx, str, 0, 0, { px, w: o.w || 500, dry: true });
        let x = p.x + d[0] * (dist + tw * .5 * Math.abs(d[0])), y = p.y + d[1] * (dist + 5) + 4.5;
        const wide = x; x = clamp(x, tw / 2 + 3, w - tw / 2 - 3);
        // a long axis name that would be pushed back over the plot gives way to its symbol
        const sym = o.short && Math.abs(x - wide) > 8 && str.match(/\*[^*]+\*$/)?.[0]; if (sym && sym !== str) return put(sym, p, d, dist, o); y = clamp(y, 13, h - 6);
        const r = { x: x - tw / 2 - 2, y: y - px, w: tw + 4, h: px * 1.3 };
        if (rects.some(q => hit(r, q, 2))) return;
        VPB.label(ctx, str, x, y, { px, w: o.w || 500, align: 'center', color: o.color || P.muted });
        rects.push(r);
      };
      const axis = (i, fixed, dir) => {
        const p0 = pw(fixed(-half[i])), p1 = pw(fixed(half[i]));
        if (Math.hypot(p1.x - p0.x, p1.y - p0.y) < 70) return;
        const m = pw(fixed(0)), title = pw(dir(fixed(0))), d = outward(m, title);
        const wide = Math.max(...axes[i].ticks.map(t => VPB.label(ctx, fmtTick(t), 0, 0, { px: 12.5, dry: true })));
        put(axes[i].title, m, d, 24 + wide * Math.abs(d[0]) + (i === 2 ? 4 : 6), { px: small ? 13 : 14, w: 620, color: P.fg, short: true });
        for (const t of axes[i].ticks) { const p = pw(fixed(W(t, i))); put(fmtTick(t), p, d, 7, {}); }
      };
      if (!(edgeOn && Math.abs(cy) < .3)) axis(0, v => [v, -backY * hy, -hz], p => [p[0], p[1] * 1.3, edgeOn ? p[2] - .3 : p[2]]);
      if (!(edgeOn && Math.abs(sy) < .3)) axis(1, v => [-backX * hx, v, -hz], p => [p[0] * 1.3, p[1], edgeOn ? p[2] - .3 : p[2]]);
      if (!flat) {
        const a = pw([backX * hx, -backY * hy, 0]), b = pw([-backX * hx, backY * hy, 0]), left = a.x < b.x ? [backX * hx, -backY * hy] : [-backX * hx, backY * hy];
        for (const t of axes[2].ticks) put(fmtTick(t), pw([left[0], left[1], W(t, 2)]), [-1, 0], 8, {});
        const top = pw([left[0], left[1], hz]);
        put(axes[2].title, { x: top.x, y: top.y - 6 }, [0, -1], 10, { px: small ? 13 : 14, w: 620, color: P.fg });
        seg([left[0], left[1], -hz], [left[0], left[1], hz], P['line-2'], 1.2);
      }
      callouts(ctx, notes, { w, h, rects, points: scene.points, memory, px: small ? 13 : 14 });
      return { at, w, h, mid };
    }
    return { render };
  }
  /** Cut a polygon where its k-th value crosses zero: [positive part, rest]. */
  function split(poly, k) {
    const a = [], b = [];
    poly.forEach((p, e) => {
      const q = poly[(e + 1) % poly.length], u = p.s[k], v = q.s[k];
      (u > 0 ? a : b).push(p);
      if ((u > 0) !== (v > 0)) { const t = u / (u - v), r = { x: lerp(p.x, q.x, t), y: lerp(p.y, q.y, t), far: lerp(p.far, q.far, t), s: p.s.map((m, i) => lerp(m, q.s[i], t)) }; a.push(r); b.push(r); }
    });
    return [a, b];
  }
  const segment = (a, b, color, width, bias = 0, alpha = 1) => ({ a, b, color, width, alpha, far: (a.far + b.far) / 2 + bias });
  function shade(c, lit, alpha, P) {
    // light falls from the upper left; steep faces go deeper rather than greyer
    const k = clamp((lit - .32) / .6, 0, 1);
    return P.dark ? css(mix(mix(c, [6, 14, 20], .56), c, .12 + .62 * k), alpha) : css(mix(mix(c, [10, 22, 30], .2), [255, 255, 255], .05 + .38 * k), alpha);
  }

  // ---------------------------------------------------------------- camera control
  /** Drag, touch, wheel-with-modifier and arrow keys. A vertical swipe still scrolls the page. onTap(x, y) fires for a click without a drag. */
  function orbit(canvas, view, { draw, onTap, onGrab }) {
    let p = null;
    canvas.style.touchAction = 'pan-y'; canvas.style.cursor = 'grab'; canvas.tabIndex = 0;
    canvas.addEventListener('pointerdown', e => { p = { id: e.pointerId, touch: e.pointerType === 'touch', x: e.clientX, y: e.clientY, yaw: view.yaw, pitch: view.pitch, mode: 'wait' }; if (!p.touch) canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointermove', e => {
      if (!p || p.id !== e.pointerId || p.mode === 'scroll') return;
      const dx = e.clientX - p.x, dy = e.clientY - p.y;
      if (p.mode === 'wait') {
        if (Math.hypot(dx, dy) < (p.touch ? 8 : 5)) return;
        if (p.touch && Math.abs(dx) <= Math.abs(dy) * 1.15) { p.mode = 'scroll'; return; }
        p.mode = 'orbit'; canvas.style.cursor = 'grabbing'; onGrab && onGrab();
        try { canvas.setPointerCapture(e.pointerId); } catch { /* pointer already gone */ }
      }
      view.yaw = p.yaw - dx * .0085; if (!p.touch) view.pitch = clamp(p.pitch + dy * .0075, .02, Math.PI / 2);
      draw();
    });
    const end = tap => e => { if (!p || p.id !== e.pointerId) return; const was = p.mode; p = null; canvas.style.cursor = 'grab'; if (tap && was === 'wait' && onTap) { const r = canvas.getBoundingClientRect(); onTap(e.clientX - r.left, e.clientY - r.top); } };
    canvas.addEventListener('pointerup', end(true)); canvas.addEventListener('pointercancel', end(false));
    canvas.addEventListener('wheel', e => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); view.zoom = clamp(view.zoom * (e.deltaY > 0 ? .93 : 1.07), .7, 2.2); draw(); }, { passive: false });
    canvas.addEventListener('keydown', e => {
      const k = { ArrowLeft: ['yaw', .1], ArrowRight: ['yaw', -.1], ArrowUp: ['pitch', .08], ArrowDown: ['pitch', -.08], '+': ['zoom', .1], '=': ['zoom', .1], '-': ['zoom', -.1] }[e.key];
      if (!k) return;
      e.preventDefault(); onGrab && onGrab();
      view[k[0]] = k[0] === 'pitch' ? clamp(view.pitch + k[1], .02, Math.PI / 2) : k[0] === 'zoom' ? clamp(view.zoom + k[1], .7, 2.2) : view.yaw + k[1];
      draw();
    });
  }
  /** Glide the camera to a named view; instant when asked, or when the reader prefers reduced motion. */
  function flyer(view, draw) {
    let id = 0;
    const stop = () => { id++; };
    function fly(to, instant) {
      const mine = ++id;
      if (instant || VPB.reducedMotion()) { Object.assign(view, to); draw(); return; }
      const a = { ...view }, t0 = performance.now();
      const step = now => {
        if (mine !== id) return;
        const u = clamp((now - t0) / 380, 0, 1), e = 1 - (1 - u) ** 3;
        for (const k of ['yaw', 'pitch', 'zoom']) if (k in to) view[k] = lerp(a[k], to[k], e);
        draw(); if (u < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    }
    return { fly, stop };
  }
  /** Coalesce redraws: however many inputs arrive, paint once per frame. */
  function perFrame(fn) { let queued = false; return () => { if (queued) return; queued = true; requestAnimationFrame(() => { queued = false; fn(); }); }; }
  /** Drag along a 2D plot; vertical swipes still scroll. onMove(x, y, phase) in canvas pixels. */
  function scrub(canvas, onMove, { axis = 'both' } = {}) {
    let p = null;
    const pos = e => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    canvas.style.touchAction = 'pan-y'; canvas.style.cursor = axis === 'x' ? 'ew-resize' : 'crosshair';
    canvas.addEventListener('pointerdown', e => { p = { id: e.pointerId, touch: e.pointerType === 'touch', x: e.clientX, y: e.clientY, mode: 'wait' }; if (!p.touch) { canvas.setPointerCapture(e.pointerId); onMove(...pos(e), 'down'); } });
    canvas.addEventListener('pointermove', e => {
      if (!p || p.id !== e.pointerId || p.mode === 'scroll') return;
      const dx = e.clientX - p.x, dy = e.clientY - p.y, d = Math.hypot(dx, dy);
      if (p.mode === 'wait') { if (d < (p.touch ? 8 : 5)) return; if (p.touch && (axis !== 'x' || Math.abs(dx) <= Math.abs(dy) * 1.25)) { p.mode = 'scroll'; return; } p.mode = 'drag'; }
      onMove(...pos(e), 'move');
    });
    canvas.addEventListener('pointerup', e => { if (p && p.id === e.pointerId && p.touch && p.mode === 'wait') onMove(...pos(e), 'down'); p = null; });
    canvas.addEventListener('pointercancel', () => { p = null; });
  }

  window.Plots = { palette, regions, flood, handle, mark, line, text, callouts, nameCurves, nameRegion, frame, ticks, fmtTick, surface3d, orbit, flyer, perFrame, scrub, css, mix, clamp, lerp };
})();
