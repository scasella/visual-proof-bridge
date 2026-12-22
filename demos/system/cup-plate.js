/* The cup plate: one planned lift, exposed many times on a single strip, with a divider between what it looks like
   and what the forces say. Grip changes the forces and nothing else, so the picture never gives the trick away.
   Load after bridge.js, cup-physics.js and motion-plate.js. */
window.CupPlate = (() => {
  'use strict';
  const { pose, forces, LAST, R, CRACK } = window.CupPhysics;
  const TAU = Math.PI * 2, LIFT = .85, LAND = 2.25, MID = 1.55;
  // half the cup's outline, bottom to rim: [radius, height above its centre], as the 3D demo turns it
  const WALL = [[.032, -.07], [.0365, -.066], [.0402, -.054], [.042, -.038], [.042, .066], [.0405, .07]];

  function cupPath(S) {
    const p = new Path2D();
    WALL.forEach(([r, y], i) => p[i ? 'lineTo' : 'moveTo'](r * S, -y * S));
    [...WALL].reverse().forEach(([r, y]) => p.lineTo(-r * S, -y * S));
    p.closePath(); return p;
  }
  /** Where the hand is, relative to the cup's centre, in metres. */
  function hand(s) {
    const dx = s.cup[0], dy = s.cup[1];
    return { gap: s.rPad[0] - dx, y: s.rPad[1] - dy, wrist: [s.wrist[0] - dx, s.wrist[1] - dy], elbow: [s.elbow[0] - dx, s.elbow[1] - dy] };
  }
  function limb(ctx, a, b, ra, rb) {
    const th = Math.atan2(b[1] - a[1], b[0] - a[0]);
    ctx.beginPath(); ctx.arc(a[0], a[1], ra, th + Math.PI / 2, th + Math.PI * 1.5); ctx.arc(b[0], b[1], rb, th - Math.PI / 2, th + Math.PI / 2); ctx.closePath();
  }
  /** Every part of arm and hand as closed shapes, far to near. The origin is the cup's centre. */
  function handParts(h, S, draw) {
    const box = (x0, y0, x1, y1, r) => () => { /* metres, y up */ draw.ctx.beginPath(); draw.ctx.roundRect(Math.min(x0, x1) * S, -Math.max(y0, y1) * S, Math.abs(x1 - x0) * S, Math.abs(y1 - y0) * S, r * S); };
    const w = [h.wrist[0] * S, -h.wrist[1] * S], e = [h.elbow[0] * S, -h.elbow[1] * S];
    draw.part(() => limb(draw.ctx, w, e, .021 * S, .029 * S), 'arm');
    draw.part(() => { draw.ctx.beginPath(); draw.ctx.arc(e[0], e[1], .037 * S, 0, TAU); }, 'arm');
    draw.part(box(-.02, h.y + .098, .02, h.y + .136, .006), 'arm');
    draw.part(() => { draw.ctx.beginPath(); draw.ctx.arc(w[0], w[1], .027 * S, 0, TAU); }, 'arm');
    for (const k of [-1, 1]) {
      draw.part(box(k * (h.gap + .008), h.y - .02, k * (h.gap + .02), h.y + .1, .004), 'arm');
      draw.part(box(k * h.gap, h.y - .021, k * (h.gap + .009), h.y + .021, .003), 'pad');
    }
    draw.part(box(-(h.gap + .026), h.y + .088, h.gap + .026, h.y + .11, .007), 'arm');
  }

  function plate({ canvas, divider }) {
    const { fit, tokens, isDark, label } = window.VPB, { arrow } = window.MotionPlate;
    let W = 0, H = 0, S = 1, ground = 0, stretch = 1, T = null, grip = .6, eye = null, math = null, cup = null;
    const TRACE = 44;
    const X = x => W / 2 + x * S * stretch, Y = y => ground - y * S;
    const frames = () => { // evenly spaced in time, close enough that the arc reads as one movement
      const dt = Math.max(.052, Math.min(.2, 1.42 * 2 * R / (stretch * .56))), out = [], n = Math.floor((LAND - .02 - MID) / dt);
      for (let i = -n; i <= n; i++) out.push(MID + i * dt);
      return out;
    };
    /** How far past a limit the forces are: friction asked for against friction there is, squeeze against what cracks it. */
    const past = (f, t) => cracked() ? (t > LIFT ? .16 : 0) : f.s.cup[1] > .0703 && f.used > 1 ? f.used - 1 : 0; // a cracked cup stays cracked
    const cracked = () => forces(LIFT, grip).squeeze > CRACK;

    function at(ctx, s, fn) { ctx.save(); ctx.translate(X(s.cup[0]), Y(s.cup[1])); fn(hand(s)); ctx.restore(); }
    function silhouette(ctx, s, ink) {
      at(ctx, s, h => { ctx.fillStyle = ink; handParts(h, S, { ctx, part: p => { p(); ctx.fill(); } }); ctx.fill(cup); });
    }
    const crack = ctx => { ctx.beginPath(); [[-.006, .07], [.004, .045], [-.011, .024], [.007, 0], [-.004, -.021], [.009, -.043]].forEach(([x, y], i) => ctx[i ? 'lineTo' : 'moveTo'](x * S, -y * S)); };
    function lines(ctx, s, ink, width) {
      at(ctx, s, h => {
        ctx.strokeStyle = ink; ctx.lineWidth = width; ctx.lineJoin = 'round';
        const w = [h.wrist[0] * S, -h.wrist[1] * S], e = [h.elbow[0] * S, -h.elbow[1] * S], top = -(h.y + .099) * S, side = (h.gap + .014) * S;
        ctx.beginPath(); ctx.moveTo(...e); ctx.lineTo(...w); ctx.lineTo(0, top); ctx.moveTo(-side, -(h.y - .018) * S); ctx.lineTo(-side, top); ctx.lineTo(side, top); ctx.lineTo(side, -(h.y - .018) * S); ctx.stroke();
        for (const k of [-1, 1]) { ctx.beginPath(); ctx.rect(k > 0 ? h.gap * S : -(h.gap + .009) * S, -(h.y + .021) * S, .009 * S, .042 * S); ctx.stroke(); }
        ctx.stroke(cup);
      });
    }
    /** The share of the cup that friction really carries is filled; the share that nothing carries is hatched red. */
    function load(ctx, f, strength = 1) {
      const held = f.demand > 1e-9 ? Math.min(1, f.given / f.demand) : 1, y = (.07 - .14 * held) * S;
      at(ctx, f.s, () => {
        ctx.save(); ctx.clip(cup); ctx.globalAlpha = .2 * strength; ctx.fillStyle = T.math; ctx.fillRect(-.05 * S, y, .1 * S, .15 * S);
        if (held < .995) {
          ctx.globalAlpha = .2 * strength; ctx.fillStyle = T.bad; ctx.fillRect(-.05 * S, -.08 * S, .1 * S, y + .08 * S);
          ctx.globalAlpha = strength; ctx.strokeStyle = T.bad; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.rect(-.05 * S, -.08 * S, .1 * S, y + .08 * S); ctx.clip();
          ctx.beginPath(); for (let x = -.13 * S; x < .06 * S; x += 5) { ctx.moveTo(x, y); ctx.lineTo(x + .07 * S, -.08 * S); } ctx.stroke();
        }
        ctx.restore();
        if (cracked() && f.s.cup[1] > .07) { ctx.strokeStyle = T.bad; ctx.globalAlpha = strength; ctx.lineWidth = 2.2; ctx.lineJoin = 'miter'; crack(ctx); ctx.stroke(); }
      });
    }

    function render() {
      T = tokens('bg', 'fg', 'muted', 'line', 'line-2', 'eye', 'math', 'math-ink', 'bad', 'bad-ink', 'ok');
      cup = cupPath(S);
      const dark = isDark(), layer = () => { const c = document.createElement('canvas'); return [c, fit(c, W, H)]; }, shots = frames();
      const [ec, ectx] = layer(), [one, octx] = layer(), [mc, mctx] = layer();
      ectx.globalCompositeOperation = dark ? 'screen' : 'multiply';
      for (const t of shots) { // one exposure at a time, so each stays a single flat silhouette
        octx.clearRect(0, 0, W, H); silhouette(octx, pose(t).state, T.eye);
        ectx.globalAlpha = dark ? .32 : .28; ectx.drawImage(one, 0, 0, W, H);
      }
      for (const t of shots) { mctx.globalAlpha = .46; lines(mctx, pose(t).state, T.math, 1); }
      mctx.globalAlpha = 1;
      const wrong = shots.filter(t => { const f = forces(t, grip); return f.used > 1 || cracked(); });
      for (const t of wrong) load(mctx, forces(t, grip), .5);
      // below the table: how far past the limit the forces are, at the place the cup was
      const base = ground + 5, depth = v => base + Math.min(1, v / .26) * (TRACE - 10);
      mctx.beginPath(); mctx.moveTo(X(-.22) - 6, base);
      for (let t = .7; t <= 2.4; t += .004) mctx.lineTo(X(pose(t).state.cup[0]) + (t < .85 ? (t - .85) * 40 : t > LAND ? (t - LAND) * 40 : 0), depth(past(forces(t, grip), t)));
      mctx.lineTo(X(.22) + 6, base); mctx.closePath(); mctx.fillStyle = T.bad; mctx.globalAlpha = .9; mctx.fill(); mctx.globalAlpha = 1;
      mctx.strokeStyle = wrong.length ? T.bad : T.ok; mctx.lineWidth = 2; mctx.beginPath(); mctx.moveTo(0, base); mctx.lineTo(W, base); mctx.stroke();
      eye = ec; math = mc;
    }

    function live(ctx, t, side, a, b) {
      if (b - a < 1) return;
      const f = forces(t, grip), s = f.s;
      ctx.save(); ctx.beginPath(); ctx.rect(a, 0, b - a, H); ctx.clip();
      if (side === 'eye') {
        at(ctx, s, h => {
          const body = p => { p(); ctx.strokeStyle = T.bg; ctx.lineWidth = Math.max(2, .0045 * S); ctx.lineJoin = 'round'; ctx.stroke(); };
          ctx.strokeStyle = T.bg; ctx.lineWidth = Math.max(2, .0045 * S); ctx.stroke(cup); ctx.fillStyle = T.eye; ctx.fill(cup);
          ctx.save(); ctx.clip(cup); ctx.fillStyle = T.fg; ctx.fillRect(-.05 * S, .034 * S, .1 * S, .05 * S); ctx.fillRect(-.05 * S, .026 * S, .1 * S, Math.max(1.5, .0035 * S)); ctx.restore();
          handParts(h, S, { ctx, part: (p, kind) => { body(p); ctx.fillStyle = T.fg; ctx.fill(); } });
        });
      } else {
        ctx.save(); ctx.globalAlpha = .84; silhouette(ctx, s, T.bg); ctx.restore();
        load(ctx, f); lines(ctx, s, T.fg, Math.max(1.8, .0026 * S));
        const cx = X(s.cup[0]), cy = Y(s.cup[1]), py = Y(s.rPad[1]), side0 = (s.rPad[0] - s.cup[0] + .022) * S;
        const N = .0105 * S, hot = f.squeeze > CRACK, slip = f.used > 1 && s.cup[1] > .0703;
        if (f.squeeze > .2) for (const k of [-1, 1]) arrow(ctx, cx + k * (side0 + 4 + f.squeeze * N), py, cx + k * (side0 + 2), py, hot ? T.bad : T.math, 3.4);
        if (slip) { ctx.save(); ctx.setLineDash([5, 3]); arrow(ctx, cx, cy - .078 * S, cx, cy - .078 * S - .062 * S, T.bad, 3.6); ctx.restore(); }
      }
      ctx.restore();
    }
    function draw(t) {
      if (!eye) return;
      const ctx = canvas.getContext('2d'), g = divider() * W;
      ctx.clearRect(0, 0, W, H);
      for (const [cv, a, b] of [[eye, 0, g], [math, g, W]]) if (b - a > .5) { ctx.save(); ctx.beginPath(); ctx.rect(a, 0, b - a, H); ctx.clip(); ctx.drawImage(cv, 0, 0, W, H); ctx.restore(); }
      ctx.fillStyle = T.fg; ctx.fillRect(0, ground + 1, g, 1.5); ctx.globalAlpha = .45; ctx.fillRect(g, ground + 1, W - g, 1); ctx.globalAlpha = 1;
      live(ctx, t, 'eye', 0, g); live(ctx, t, 'math', g, W);
    }
    function resize() {
      const r = canvas.getBoundingClientRect(); if (!r.width) return;
      W = r.width; H = r.height;
      S = Math.min((H - TRACE - 12) / .452, W / .62); ground = H - TRACE;
      stretch = Math.max(1, Math.min(3.3, (W / 2 - .115 * S) / (.22 * S)));
      fit(canvas, W, H); render();
    }
    return { resize, draw, recolor: render, setGrip(g) { grip = g; if (W) render(); }, get grip() { return grip; }, get stretch() { return stretch; } };
  }
  /** Out and back: the lift is planned to be the same forwards and backwards, forces included. */
  const swing = t => { const u = t % (2 * LAST); return u > LAST ? 2 * LAST - u : u; };
  return { plate, swing };
})();
