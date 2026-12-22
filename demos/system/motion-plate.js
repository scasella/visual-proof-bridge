/* Motion plates: draws walkers as ink figures, from the same poses and Newtonian audit the demos verify.

   figure()   the Eye plate: a solid silhouette, what the walk looks like
   skeleton() the Math plate: joints and segments, what the solver sees
   plate()    a full chronophotograph (after Marey, 1880s): many exposures of two walks on one strip,
              with a divider the reader drags between the two plates */
window.MotionPlate = (() => {
  'use strict';
  const { sampleCycle } = window.WalkerEngines;
  const PERIOD = 2.0; // s per full stride
  const TAU = Math.PI * 2;

  /** Side view, walking left to right: world z -> screen x, world y -> up. */
  const sideView = (x0, ground, s) => p => [x0 + p[2] * s, ground - p[1] * s];

  function capsule(ctx, a, b, ra, rb) {
    const th = Math.atan2(b[1] - a[1], b[0] - a[0]);
    ctx.beginPath();
    ctx.arc(a[0], a[1], ra, th + Math.PI / 2, th + Math.PI * 1.5);
    ctx.arc(b[0], b[1], rb, th - Math.PI / 2, th + Math.PI / 2);
    ctx.closePath();
  }

  /** Solid figure. `near`/`far` are inks; `halo` (paper colour) separates overlapping limbs, or null for a flat union. */
  function figure(ctx, pose, view, s, { near, far = near, halo = null, face = null }) {
    const P = k => view(pose[k]);
    const off = (p, y, z) => [p[0] + z * s, p[1] - y * s];
    const part = (a, b, ra, rb, ink) => {
      capsule(ctx, a, b, ra * s, rb * s);
      if (halo) { ctx.strokeStyle = halo; ctx.lineWidth = Math.max(1.4, .024 * s); ctx.stroke(); }
      ctx.fillStyle = ink; ctx.fill();
    };
    const leg = (k, ink) => {
      const a = P(k + 'Ankle'), t = P(k + 'Toe');
      part(off(a, -.036, -.036), off(t, .034, -.012), .043, .032, ink);
      part(P(k + 'Knee'), a, .062, .04, ink);
      part(P(k + 'Hip'), P(k + 'Knee'), .086, .062, ink);
    };
    const arm = (k, ink) => {
      part(P(k + 'Elbow'), P(k + 'Hand'), .047, .036, ink);
      part(P(k + 'Shoulder'), P(k + 'Elbow'), .06, .046, ink);
    };
    arm('r', far); leg('r', far);
    const c = P('chest'), h = P('head');
    part(c, h, .05, .05, near);
    part(P('pelvis'), off(c, -.015, -.004), .1, .142, near);
    ctx.save();
    ctx.translate(h[0], h[1]);
    ctx.beginPath(); ctx.ellipse(0, 0, .117 * s, .137 * s, 0, 0, TAU);
    if (halo) { ctx.strokeStyle = halo; ctx.lineWidth = Math.max(1.4, .024 * s); ctx.stroke(); }
    ctx.fillStyle = near; ctx.fill();
    if (face) { ctx.fillStyle = face; ctx.beginPath(); ctx.roundRect(.03 * s, -.034 * s, .092 * s, .046 * s, .02 * s); ctx.fill(); }
    ctx.restore();
    leg('l', near); arm('l', near);
  }

  const BONES = [['pelvis', 'chest'], ['chest', 'head'], ['lHip', 'rHip'], ['lShoulder', 'rShoulder'],
    ['lHip', 'lKnee'], ['lKnee', 'lAnkle'], ['lAnkle', 'lToe'], ['lShoulder', 'lElbow'], ['lElbow', 'lHand'],
    ['rHip', 'rKnee'], ['rKnee', 'rAnkle'], ['rAnkle', 'rToe'], ['rShoulder', 'rElbow'], ['rElbow', 'rHand']];
  function skeleton(ctx, pose, view, s, { ink, width = 1, joints = 0, masses = false }) {
    ctx.strokeStyle = ink; ctx.lineWidth = width; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.beginPath();
    for (const [a, b] of BONES) { const p = view(pose[a]), q = view(pose[b]); ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]); }
    ctx.stroke();
    const h = view(pose.head);
    ctx.beginPath(); ctx.ellipse(h[0], h[1], .1 * s, .122 * s, 0, 0, TAU); ctx.stroke();
    if (joints) {
      ctx.fillStyle = ink; ctx.beginPath();
      for (const k in pose) { if (k === 'head' || k === 'pelvis' || k === 'chest') continue; const p = view(pose[k]); ctx.moveTo(p[0] + joints, p[1]); ctx.arc(p[0], p[1], joints, 0, TAU); }
      ctx.fill();
    }
    if (masses) {
      // Each of the 13 segments as a disc whose area is its share of body mass.
      ctx.save(); ctx.fillStyle = ink; ctx.globalAlpha *= .2; ctx.beginPath();
      for (const [a, b, f, m] of window.WalkerEngines.NEWTON_SEGS) {
        const p = view(pose[a].map((v, i) => v + (pose[b][i] - v) * f)), r = Math.sqrt(m) * .24 * s;
        ctx.moveTo(p[0] + r, p[1]); ctx.arc(p[0], p[1], r, 0, TAU);
      }
      ctx.fill(); ctx.restore();
    }
  }

  function arrow(ctx, x0, y0, x1, y1, ink, w = 2.4) {
    const th = Math.atan2(y1 - y0, x1 - x0), len = Math.hypot(x1 - x0, y1 - y0), hd = Math.min(9, len * .55);
    ctx.save(); ctx.strokeStyle = ctx.fillStyle = ink; ctx.lineWidth = w; ctx.lineCap = 'butt';
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1 - hd * .8 * Math.cos(th), y1 - hd * .8 * Math.sin(th)); ctx.stroke();
    ctx.translate(x1, y1); ctx.rotate(th); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-hd, -hd * .52); ctx.lineTo(-hd, hd * .52); ctx.fill();
    ctx.restore();
  }

  /** Pose at any time, with the audit's ground truth interpolated and carried forward stride by stride. */
  function groundAt(phys, t) {
    const N = phys.N, k = Math.floor(t / PERIOD), u = (t / PERIOD - k) * N, i = Math.floor(u) % N, f = u - Math.floor(u);
    const near = phys.ground[Math.round(u) % N], dzNear = (k + (Math.round(u) >= N ? 1 : 0)) * phys.strideZ;
    const g = phys.ground[i], h = phys.ground[(i + 1) % N], dz = k * phys.strideZ, wrap = i + 1 >= N ? phys.strideZ : 0;
    const mix = (a, b) => a + (b - a) * f;
    return {
      com: [mix(g.com[0], h.com[0]), mix(g.com[1], h.com[1]), mix(g.com[2], h.com[2] + wrap) + dz],
      zmp: [mix(g.zmp[0], h.zmp[0]), 0, mix(g.zmp[1], h.zmp[1] + wrap) + dz], push: near.push,
      soles: near.boxes.map(b => [b[0], b[1], b[2] + dzNear, b[3] + dzNear]),
      comY: mix(g.com[1], h.com[1]), comZ: mix(g.com[2], h.com[2] + wrap) + dz,
      zmpZ: mix(g.zmp[1], h.zmp[1] + wrap) + dz, pushZ: near.push[1],
      boxes: near.boxes.map(b => [b[2] + dzNear, b[3] + dzNear]),
      off: sampleCycle(phys.zmpCm, t), sky: sampleCycle(phys.skyArr, t),
    };
  }

  // ------------------------------------------------------------------------------------------ the full plate
  const LIMIT_CM = 2.5;
  /** opts: { canvas, lanes: [{ pose(t), phys }], divider: () => 0..1, onLayout({laneH, groundY[], ...}) } */
  function plate({ canvas, lanes, divider }) {
    const { fit, tokens, label, isDark } = window.VPB;
    let W = 0, H = 0, S = 1, laneH = 0, T = null, layers = [], develop = 1;
    const EXPOSURES = 5; // per stride; odd, so left and right steps fall between each other
    const HEAD = 34, TRACE = 40;

    const geom = i => {
      const top = i * laneH, ground = top + laneH - TRACE - 8;
      return { top, ground, view: sideView(0, ground, S) };
    };

    function render() {
      T = tokens('bg', 'fg', 'muted', 'line', 'line-2', 'eye', 'math', 'math-ink', 'bad', 'ok');
      const dark = isDark();
      layers = lanes.map((ln, i) => {
        const g = geom(i), out = {};
        const mk = () => { const c = document.createElement('canvas'); return [c, fit(c, W, laneH)]; };
        const stride = ln.phys.strideZ, strides = Math.ceil(W / S / stride) + 2;
        const localGround = g.ground - g.top;

        // Eye plate: every exposure is one silhouette in warm ink; overlaps build up exactly as they would on glass.
        const [eye, ec] = mk();
        const sw = Math.ceil(1.9 * S), sh = Math.ceil(2.05 * S), sprites = [];
        for (let e = 0; e < EXPOSURES; e++) {
          const c = document.createElement('canvas'), sx = fit(c, sw, sh), t = (e / EXPOSURES) * PERIOD, p = ln.pose(t);
          figure(sx, p, sideView(sw / 2 - p.pelvis[2] * S, sh - .06 * S, S), S, { near: T.eye });
          sprites.push([c, p.pelvis[2]]);
        }
        ec.globalCompositeOperation = dark ? 'screen' : 'multiply';
        for (let k = -1; k < strides; k++) for (let e = 0; e < EXPOSURES; e++) {
          const [c, z] = sprites[e];
          ec.globalAlpha = dark ? .3 : .27;
          ec.drawImage(c, (z + k * stride) * S - sw / 2, localGround - sh + .06 * S, sw, sh);
        }

        // Math plate: the same exposures as line work, plus the path of the centre of mass.
        const [math, mc] = mk();
        const view = sideView(0, localGround, S);
        mc.globalAlpha = dark ? .5 : .5;
        for (let k = -1; k < strides; k++) for (let e = 0; e < EXPOSURES; e++) {
          const t = k * PERIOD + (e / EXPOSURES) * PERIOD;
          skeleton(mc, ln.pose(t), view, S, { ink: T.math, width: 1 });
        }
        mc.globalAlpha = 1;
        // Force trace: how far the balance point sits off the sole, on the same ground the figure walks.
        const cmpx = (TRACE - 8) / 16, base = laneH - TRACE + 2;
        const tEnd = (strides + 1) * PERIOD, zAt = t => groundAt(ln.phys, t).comZ;
        mc.beginPath(); mc.moveTo(-S, base);
        const pts = [];
        for (let t = -PERIOD; t <= tEnd; t += PERIOD / 96) pts.push([zAt(t) * S, sampleCycle(ln.phys.zmpCm, t)]);
        for (const [x, cm] of pts) mc.lineTo(x, base + cm * cmpx);
        mc.lineTo(W + S, base); mc.closePath();
        mc.fillStyle = T.bad; mc.globalAlpha = dark ? .85 : .9; mc.fill(); mc.globalAlpha = 1;
        const caught = ln.phys.maxZmpCm > LIMIT_CM;
        mc.strokeStyle = caught ? T.bad : T.ok; mc.lineWidth = 2;
        mc.beginPath(); mc.moveTo(0, base); mc.lineTo(W, base); mc.stroke();

        out.eye = eye; out.math = math;
        return out;
      });
    }

    function live(ctx, ln, g, t, x0, plateSide, clipL, clipR) {
      if (clipR - clipL < 1) return;
      const view = sideView(x0, g.ground, S), pose = ln.pose(t);
      ctx.save();
      ctx.beginPath(); ctx.rect(clipL, g.top, clipR - clipL, laneH); ctx.clip();
      if (plateSide === 'eye') {
        figure(ctx, pose, view, S, { near: T.fg, far: `color-mix(in srgb, ${T.fg} 56%, ${T.bg})`, halo: T.bg, face: T.eye });
      } else {
        const gr = groundAt(ln.phys, t), caught = gr.off > LIMIT_CM, X = z => x0 + z * S;
        // knock the ghost lines back behind the live figure
        ctx.save(); ctx.globalAlpha = .82; figure(ctx, pose, view, S, { near: T.bg }); ctx.restore();
        skeleton(ctx, pose, view, S, { ink: T.fg, width: Math.max(1.8, S * .017), joints: Math.max(2, S * .02), masses: true });
        const cx = X(gr.comZ), cy = g.ground - gr.comY * S, ink = caught ? T.bad : T.ok;
        for (const [a, b] of gr.boxes) { ctx.fillStyle = T.fg; ctx.fillRect(X(a), g.ground - 1, (b - a) * S, 4); }
        ctx.strokeStyle = ink; ctx.lineWidth = 1.6; ctx.setLineDash([3, 3]);
        ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(X(gr.zmpZ), g.ground + 1); ctx.stroke(); ctx.setLineDash([]);
        ctx.fillStyle = T.bg; ctx.strokeStyle = ink; ctx.lineWidth = 2.2;
        ctx.beginPath(); ctx.arc(cx, cy, 4.2, 0, TAU); ctx.fill(); ctx.stroke();
        // registration target at the balance point
        const zx = X(gr.zmpZ), zy = g.ground + 1;
        ctx.beginPath(); ctx.arc(zx, zy, 4.6, 0, TAU); ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(zx - 8.5, zy); ctx.lineTo(zx + 8.5, zy); ctx.moveTo(zx, zy - 8.5); ctx.lineTo(zx, zy + 8.5); ctx.lineWidth = 1.4; ctx.stroke();
        if (caught) {
          const L = Math.max(16, gr.sky * S * .33), dir = Math.sign(gr.pushZ) || 1, y = cy;
          arrow(ctx, cx - dir * (L + 10), y, cx - dir * 9, y, T.bad, 3.2);
        }
      }
      ctx.restore();
    }

    function draw(t) {
      const ctx = canvas.getContext('2d'), gx = divider() * W;
      ctx.clearRect(0, 0, W, H);
      lanes.forEach((ln, i) => {
        const g = geom(i), L = layers[i]; if (!L) return;
        const paint = (cv, a, b) => {
          if (b - a < .5) return;
          ctx.save(); ctx.beginPath(); ctx.rect(a, g.top, b - a, laneH); ctx.clip();
          ctx.globalAlpha = develop; ctx.drawImage(cv, 0, g.top, W, laneH); ctx.restore();
        };
        paint(L.eye, 0, gx); paint(L.math, gx, W);
        ctx.fillStyle = T.fg; ctx.fillRect(0, g.ground + 2, gx, 1.5);
        ctx.globalAlpha = .45; ctx.fillRect(gx, g.ground + 2, W - gx, 1); ctx.globalAlpha = 1;
        // Live figures, a whole number of strides apart so every one shares the same phase.
        const gapS = Math.max(1, Math.round(W / S / ln.phys.strideZ / 2)), gap = gapS * ln.phys.strideZ * S;
        const z0 = ln.pose(t).pelvis[2] * S, first = -Math.floor(z0 / gap) - 1, n = Math.ceil(W / gap) + 2;
        for (let k = first; k <= first + n; k++) {
          const x0 = k * gap, at = x0 + z0;
          if (at < -S || at > W + S) continue;
          live(ctx, ln, g, t, x0, 'eye', 0, gx); live(ctx, ln, g, t, x0, 'math', gx, W);
        }
      });
    }

    function resize() {
      const r = canvas.getBoundingClientRect();
      if (!r.width) return;
      W = r.width; H = r.height; laneH = H / lanes.length; S = (laneH - HEAD - TRACE - 8) / 1.88;
      fit(canvas, W, H); render();
    }
    return { resize, draw, recolor: render, setDevelop: v => { develop = v; }, get scale() { return S; } };
  }

  return { figure, skeleton, sideView, groundAt, arrow, plate, PERIOD };
})();
