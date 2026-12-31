/* js/gamepreview.js — the live "game preview" viewport inside the Sketch → Shipped slider.
   ONE simulation (a neon-synthwave space shooter: an auto-piloted ship strafing between crystals) is drawn twice:
   the "shipped" canvas with lighting, glow and a sun; the "blueprint" canvas as pure wireframe with bounding boxes + dimension labels.
   Optimized: offscreen-baked static sky/sun/mountains/scanlines/vignette, zero real-time ctx.shadowBlur (fast multi-pass neon glow),
   in-place pooled simulation arrays, lazy initialization near viewport, and synchronized sizing across both canvases. */
(() => {
  'use strict';
  const cvs = [...document.querySelectorAll('canvas.gp')];
  if (!cvs.length) return;
  const TAU = Math.PI * 2, mono = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

  /* ---------- static scenery ---------- */
  const stars = Array.from({ length: 64 }, () => ({ x: rnd(), y: rnd() * 0.5, r: 0.4 + rnd() * 1.1, p: rnd() * TAU, s: 0.6 + rnd() * 1.6 }));
  const ridge = (n, amp, phase) => Array.from({ length: n + 1 }, (_, i) => {
    const x = i / n, d = Math.abs(x - 0.5) * 2;
    const h = (Math.sin(i * 1.7 + phase) * 0.5 + 0.5) * 0.55 + (Math.sin(i * 4.1 + phase * 2) * 0.5 + 0.5) * 0.45;
    return { x, h: Math.pow(d, 1.35) * amp * (0.35 + h) };
  });
  const ridgeA = ridge(26, 0.30, 1.3), ridgeB = ridge(34, 0.19, 4.2);

  /* ---------- meshes (x right, y up, z forward) ---------- */
  const V = { nose: [0, 0, 1.25], top: [0, 0.34, -0.45], bot: [0, -0.2, -0.45], l: [-1.15, -0.02, -0.75], r: [1.15, -0.02, -0.75], fin: [0, 0.8, -0.85], fb: [0, 0.18, -0.85] };
  const SHIP = [[V.nose, V.top, V.l], [V.nose, V.r, V.top], [V.nose, V.l, V.bot], [V.nose, V.bot, V.r], [V.top, V.l, V.bot], [V.top, V.bot, V.r], [V.top, V.fin, V.fb]];
  const OCT = [[0, 1, 0], [0, -1, 0], [1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1]];
  const OCT_F = [[0, 2, 4], [0, 4, 3], [0, 3, 5], [0, 5, 2], [1, 4, 2], [1, 3, 4], [1, 5, 3], [1, 2, 5]];
  const CRYSTAL_HUE = [172, 292, 36];
  const CRYSTAL_GLOW = ['rgba(45,255,227,.22)', 'rgba(225,85,255,.22)', 'rgba(255,176,55,.22)'];
  const CRYSTAL_EDGE = ['hsla(172,100%,72%,.92)', 'hsla(292,100%,72%,.92)', 'hsla(36,100%,72%,.92)'];
  const SHIP_GLOW = 'rgba(0,224,255,.24)';
  const SHIP_EDGE = 'hsla(188,100%,78%,.95)';

  /* ---------- simulation (in-place compaction: zero per-frame filter allocations) ---------- */
  const S = { t: 0, scroll: 0, x: 0, vx: 0, roll: 0, enemies: [], bolts: [], parts: [], score: 4820, combo: 7, cool: 0, spawn: 0, shield: 0.82 };
  const items = [];
  function spawn() { S.enemies.push({ x: (rnd() - 0.5) * 5.4, z: 30, rot: rnd() * TAU, spin: 1 + rnd() * 2, hue: Math.floor(rnd() * 3), dead: false }); }
  for (let i = 0; i < 6; i++) { spawn(); S.enemies[i].z = 8 + i * 4; }
  function compact(arr, keep) {
    let w = 0;
    for (let i = 0; i < arr.length; i++) if (keep(arr[i])) arr[w++] = arr[i];
    arr.length = w;
  }
  function step(dt) {
    S.t += dt; S.scroll = (S.scroll + dt * 7) % 2;
    S.spawn -= dt; if (S.spawn <= 0) { spawn(); S.spawn = 0.8 + rnd() * 0.7; }
    let tgt = null;
    for (let i = 0; i < S.enemies.length; i++) {
      const e = S.enemies[i];
      e.z -= dt * 6; e.rot += dt * e.spin;
      if (e.z > 7 && (!tgt || e.z < tgt.z)) tgt = e;
    }
    compact(S.enemies, (e) => e.z > 2.2);
    const want = tgt ? clamp(tgt.x, -2.6, 2.6) : Math.sin(S.t * 0.7) * 2;
    const ax = (want - S.x) * 9 - S.vx * 4.5; S.vx += ax * dt; S.x += S.vx * dt;
    S.roll = lerp(S.roll, clamp(-S.vx * 0.16, -0.7, 0.7), clamp(dt * 8, 0, 1));
    S.cool -= dt;
    if (tgt && Math.abs(tgt.x - S.x) < 0.35 && S.cool <= 0) {
      S.bolts.push({ x: S.x - 0.55, z: 4.6, dead: false }, { x: S.x + 0.55, z: 4.6, dead: false });
      S.cool = 0.28;
    }
    for (let i = 0; i < S.bolts.length; i++) {
      const b = S.bolts[i];
      b.z += dt * 46;
      for (let j = 0; j < S.enemies.length; j++) {
        const e = S.enemies[j];
        if (!e.dead && !b.dead && b.z >= e.z - 0.4 && Math.abs(b.x - e.x) < 0.7) {
          e.dead = true; b.dead = true; S.score += 100; S.combo++;
          for (let k = 0; k < 14; k++) S.parts.push({ x: e.x, y: 0.9, z: e.z, vx: (rnd() - 0.5) * 5, vy: (rnd() - 0.2) * 4, vz: (rnd() - 0.5) * 5, l: 1, hue: e.hue });
          break;
        }
      }
    }
    compact(S.enemies, (e) => !e.dead);
    compact(S.bolts, (b) => !b.dead && b.z < 40);
    for (let i = 0; i < S.parts.length; i++) {
      const p = S.parts[i];
      p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt - dt * 6; p.vy -= dt * 5; p.l -= dt * 1.6;
    }
    compact(S.parts, (p) => p.l > 0 && p.z > 1.6);
  }

  /* ---------- projection ---------- */
  function skyAt(t) {
    const stops = [[0, [5, 3, 18]], [0.55, [30, 8, 62]], [0.85, [120, 20, 108]], [1, [255, 77, 141]]];
    for (let i = 1; i < stops.length; i++) if (t <= stops[i][0]) {
      const [a, ca] = stops[i - 1], [b, cb] = stops[i], u = (t - a) / (b - a);
      return `rgb(${Math.round(lerp(ca[0], cb[0], u))},${Math.round(lerp(ca[1], cb[1], u))},${Math.round(lerp(ca[2], cb[2], u))})`;
    }
    return 'rgb(255,77,141)';
  }
  function rotateInto(out, vx, vy, vz, cr, sr, cy, sy, cp, sp) {
    const x1 = vx * cr - vy * sr, y1 = vx * sr + vy * cr;
    const x2 = x1 * cy + vz * sy, z2 = -x1 * sy + vz * cy;
    out[0] = x2; out[1] = y1 * cp - z2 * sp; out[2] = y1 * sp + z2 * cp;
  }
  const shade = (nx, ny, nz, hue) => {
    const l = clamp(ny * 0.55 - nz * 0.25 + nx * 0.2 + 0.5, 0, 1);
    return `hsl(${hue} ${Math.round(70 + l * 25)}% ${Math.round(14 + l * 52)}%)`;
  };
  const makeOff = (w, h) => {
    const c = document.createElement('canvas'); c.width = w; c.height = h; return c;
  };

  /* ---------- offscreen static caches (rebuilt only on resize) ---------- */
  const caches = new WeakMap();
  function buildCache(W, H, mode) {
    const wire = mode === 'wire', k = W / 520, hy = H * 0.5, cx = W * 0.5, f = W * 0.64;
    const bg = makeOff(W, H), bctx = bg.getContext('2d');

    if (wire) {
      bctx.fillStyle = '#030814';
      bctx.fillRect(0, 0, W, H);
    } else {
      const sg = bctx.createLinearGradient(0, 0, 0, hy);
      sg.addColorStop(0, '#05030f'); sg.addColorStop(0.55, '#1a0638'); sg.addColorStop(0.88, '#78146a'); sg.addColorStop(1, '#ff4d8d');
      bctx.fillStyle = sg; bctx.fillRect(0, 0, W, hy);
      bctx.fillStyle = '#07040f'; bctx.fillRect(0, hy, W, H - hy);
      const gg = bctx.createLinearGradient(0, hy, 0, H);
      gg.addColorStop(0, 'rgba(255,77,141,.30)'); gg.addColorStop(0.25, 'rgba(60,10,90,.25)'); gg.addColorStop(1, 'rgba(5,3,15,0)');
      bctx.fillStyle = gg; bctx.fillRect(0, hy, W, H - hy);
    }

    // sun
    const sr = H * 0.23, sy = hy - sr * 0.28;
    if (wire) {
      bctx.strokeStyle = 'rgba(56,189,248,.8)'; bctx.lineWidth = 1.2 * k;
      for (const m of [1, 0.78, 0.56, 0.34]) { bctx.beginPath(); bctx.arc(cx, sy, sr * m, 0, TAU); bctx.stroke(); }
      bctx.setLineDash([4 * k, 4 * k]);
      bctx.beginPath(); bctx.moveTo(cx - sr * 1.25, sy); bctx.lineTo(cx + sr * 1.25, sy); bctx.moveTo(cx, sy - sr * 1.25); bctx.lineTo(cx, sy + sr * 1.1); bctx.stroke();
      bctx.setLineDash([]);
    } else {
      const glow = bctx.createRadialGradient(cx, sy, sr * 0.6, cx, sy, sr * 2.1);
      glow.addColorStop(0, 'rgba(255,90,160,.45)'); glow.addColorStop(1, 'rgba(255,90,160,0)');
      bctx.fillStyle = glow; bctx.fillRect(0, 0, W, hy + 4);
      bctx.save(); bctx.beginPath(); bctx.arc(cx, sy, sr, 0, TAU); bctx.clip();
      const g = bctx.createLinearGradient(0, sy - sr, 0, sy + sr);
      g.addColorStop(0, '#ffe45e'); g.addColorStop(0.5, '#ff7a45'); g.addColorStop(1, '#ff2d95');
      bctx.fillStyle = g; bctx.fillRect(cx - sr, sy - sr, sr * 2, sr * 2);
      for (let i = 0; i < 7; i++) {
        const yy = sy + sr * (0.05 + i * 0.14), th = sr * (0.015 + i * 0.012);
        bctx.fillStyle = skyAt(clamp(yy / hy, 0, 1)); bctx.fillRect(cx - sr, yy, sr * 2, th);
      }
      bctx.restore();
    }

    // mountains (multi-pass soft neon edge instead of shadowBlur)
    for (const [r, col, line, glowCol, alpha] of [
      [ridgeB, '#1b0a3d', '#b04cff', 'rgba(176,76,255,.22)', 0.55],
      [ridgeA, '#10061f', '#ff3df0', 'rgba(255,61,240,.24)', 0.9]
    ]) {
      bctx.beginPath(); bctx.moveTo(0, hy);
      for (let i = 0; i < r.length; i++) bctx.lineTo(r[i].x * W, hy - r[i].h * H);
      bctx.lineTo(W, hy); bctx.closePath();
      if (!wire) { bctx.fillStyle = col; bctx.fill(); }
      if (!wire) {
        bctx.strokeStyle = glowCol; bctx.lineWidth = 4.6 * k; bctx.stroke();
      }
      bctx.strokeStyle = wire ? 'rgba(56,189,248,.75)' : line;
      bctx.globalAlpha = wire ? 1 : alpha; bctx.lineWidth = (wire ? 1 : 1.4) * k; bctx.stroke();
      bctx.globalAlpha = 1;
      if (wire) {
        bctx.strokeStyle = 'rgba(56,189,248,.22)'; bctx.beginPath();
        for (let i = 1; i < r.length - 1; i += 2) {
          bctx.moveTo(r[i].x * W, hy - r[i].h * H); bctx.lineTo(r[i - 1].x * W, hy);
          bctx.moveTo(r[i].x * W, hy - r[i].h * H); bctx.lineTo(r[i + 1].x * W, hy);
        }
        bctx.stroke();
      }
    }

    // vertical perspective grid lines (static — baked once!)
    const P = (x, y, z) => [cx + (x * f) / z, hy + ((1.25 - y) * f) / z];
    if (!wire) {
      bctx.strokeStyle = 'rgba(255,61,240,.18)'; bctx.lineWidth = 3.2 * k;
      bctx.beginPath();
      for (let x = -24; x <= 24; x += 2) {
        const [x1, y1] = P(x, 0, 1.5), [x2, y2] = P(x, 0, 60);
        bctx.moveTo(x1, y1); bctx.lineTo(x2, y2);
      }
      bctx.stroke();
    }
    bctx.strokeStyle = wire ? 'rgba(56,189,248,.5)' : 'rgba(255,61,240,.62)';
    bctx.lineWidth = (wire ? 1 : 1.2) * k;
    bctx.beginPath();
    for (let x = -24; x <= 24; x += 2) {
      const [x1, y1] = P(x, 0, 1.5), [x2, y2] = P(x, 0, 60);
      bctx.moveTo(x1, y1); bctx.lineTo(x2, y2);
    }
    bctx.stroke();
    // horizon line
    bctx.strokeStyle = wire ? 'rgba(56,189,248,.9)' : 'rgba(255,255,255,.85)';
    bctx.lineWidth = 1.2 * k; bctx.beginPath(); bctx.moveTo(0, hy); bctx.lineTo(W, hy); bctx.stroke();

    // overlay: scanlines + vignette + static shield bar track / HUD labels
    let ov = null;
    if (!wire) {
      ov = makeOff(W, H);
      const octx = ov.getContext('2d');
      octx.fillStyle = 'rgba(0,0,0,.08)';
      const stepY = Math.max(2, 3 * k);
      for (let y = 0; y < H; y += stepY) octx.fillRect(0, y, W, 1);
      const v = octx.createRadialGradient(W / 2, H * 0.55, H * 0.35, W / 2, H * 0.55, H * 0.95);
      v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.55)');
      octx.fillStyle = v; octx.fillRect(0, 0, W, H);
    }

    const shieldGrad = bctx.createLinearGradient(W - 94 * k, 0, W - 14 * k, 0);
    shieldGrad.addColorStop(0, '#00f0ff'); shieldGrad.addColorStop(1, '#a855f7');

    // pre-rendered radial glow sprites for bolts/engines
    let engSprite = null;
    if (!wire) {
      engSprite = makeOff(64, 64);
      const ec = engSprite.getContext('2d');
      const eg = ec.createRadialGradient(32, 32, 0, 32, 32, 32);
      eg.addColorStop(0, 'rgba(255,255,255,.95)'); eg.addColorStop(0.25, 'rgba(0,240,255,.8)'); eg.addColorStop(1, 'rgba(0,240,255,0)');
      ec.fillStyle = eg; ec.fillRect(0, 0, 64, 64);
    }

    const cache = { W, H, bg, ov, shieldGrad, engSprite, k, hy, cx, f };
    return cache;
  }

  /* reusable scratch vectors for mesh projection */
  const rv = [0, 0, 0];
  const facePool = [];
  for (let i = 0; i < 8; i++) facePool.push({ ax: 0, ay: 0, bx: 0, by: 0, cx: 0, cy: 0, nx: 0, ny: 0, nz: 0, cz: 0 });
  const projVerts = [];
  for (let i = 0; i < 6; i++) projVerts.push({ wx: 0, wy: 0, wz: 0, sx: 0, sy: 0 });

  function draw(cv, mode) {
    const W = cv.width, H = cv.height;
    if (W < 2 || H < 2) return;
    let c = caches.get(cv);
    if (!c || c.W !== W || c.H !== H) { c = buildCache(W, H, mode); caches.set(cv, c); }
    const ctx = cv.getContext('2d');
    const { bg, ov, shieldGrad, engSprite, k, hy, cx, f } = c;
    const wire = mode === 'wire';
    const px = (x, z) => cx + (x * f) / z;
    const py = (y, z) => hy + ((1.25 - y) * f) / z;

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.drawImage(bg, 0, 0);

    /* twinkling stars */
    ctx.lineWidth = 1;
    for (let i = 0; i < stars.length; i++) {
      const s = stars[i];
      const a = 0.35 + 0.65 * Math.abs(Math.sin(S.t * s.s + s.p)), x = s.x * W, y = s.y * H;
      if (wire) {
        ctx.strokeStyle = `rgba(56,189,248,${(a * 0.55).toFixed(2)})`;
        ctx.beginPath(); ctx.moveTo(x - 3 * k, y); ctx.lineTo(x + 3 * k, y); ctx.moveTo(x, y - 3 * k); ctx.lineTo(x, y + 3 * k); ctx.stroke();
      } else {
        ctx.fillStyle = `rgba(255,255,255,${a.toFixed(2)})`;
        ctx.fillRect(x - s.r * k * 0.6, y - s.r * k * 0.6, s.r * k * 1.4, s.r * k * 1.4);
      }
    }

    /* moving horizontal ground grid lines (zero shadowBlur) */
    ctx.lineWidth = (wire ? 1 : 1.2) * k;
    for (let z = 1.6 - S.scroll; z < 46; z += 2) {
      if (z < 1.5) continue;
      const y = py(0, z); if (y > H) continue;
      const a = clamp(1 - z / 46, 0, 1);
      if (!wire && a > 0.25) {
        ctx.strokeStyle = `rgba(255,61,240,${(a * 0.16).toFixed(2)})`;
        ctx.lineWidth = 3.2 * k;
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
        ctx.lineWidth = 1.2 * k;
      }
      ctx.strokeStyle = wire ? `rgba(56,189,248,${(0.15 + a * 0.5).toFixed(2)})` : `rgba(255,61,240,${(0.1 + a * 0.75).toFixed(2)})`;
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
    }

    /* reusable draw list (far → near) */
    items.length = 0;
    for (let i = 0; i < S.enemies.length; i++) items.push({ z: S.enemies[i].z, t: 1, o: S.enemies[i] });
    for (let i = 0; i < S.bolts.length; i++) items.push({ z: S.bolts[i].z, t: 2, o: S.bolts[i] });
    for (let i = 0; i < S.parts.length; i++) items.push({ z: S.parts[i].z, t: 3, o: S.parts[i] });
    items.push({ z: 4.2, t: 0, o: null });
    items.sort((a, b) => b.z - a.z);

    function bbox(x0, y0, x1, y1, label) {
      const m = 5 * k, l = 7 * k;
      ctx.strokeStyle = 'rgba(125,211,252,.9)'; ctx.lineWidth = 1 * k;
      ctx.beginPath();
      ctx.moveTo(x0 - m + l, y0 - m); ctx.lineTo(x0 - m, y0 - m); ctx.lineTo(x0 - m, y0 - m + l);
      ctx.moveTo(x1 + m - l, y0 - m); ctx.lineTo(x1 + m, y0 - m); ctx.lineTo(x1 + m, y0 - m + l);
      ctx.moveTo(x0 - m + l, y1 + m); ctx.lineTo(x0 - m, y1 + m); ctx.lineTo(x0 - m, y1 + m - l);
      ctx.moveTo(x1 + m - l, y1 + m); ctx.lineTo(x1 + m, y1 + m); ctx.lineTo(x1 + m, y1 + m - l);
      ctx.stroke();
      ctx.fillStyle = '#7dd3fc'; ctx.font = `${7 * k}px ${mono}`; ctx.fillText(label, x0 - m, y0 - m - 3 * k);
    }

    function drawMesh(faces, verts, tx, ty, tz, sc, roll, yaw, pitch, hueIdx, isShip) {
      const cr = Math.cos(roll), sr = Math.sin(roll), cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
      const count = faces.length;
      if (!isShip) {
        for (let i = 0; i < verts.length; i++) {
          const v = verts[i], p = projVerts[i];
          rotateInto(rv, v[0] * sc, v[1] * sc, v[2] * sc, cr, sr, cy, sy, cp, sp);
          p.wx = rv[0]; p.wy = rv[1]; p.wz = rv[2];
          p.sx = px(tx + rv[0], tz + rv[2]); p.sy = py(ty + rv[1], tz + rv[2]);
        }
      }
      let minx = 1e9, miny = 1e9, maxx = -1e9, maxy = -1e9;
      for (let i = 0; i < count; i++) {
        const fc = faces[i], fp = facePool[i];
        let awx, awy, awz, bwx, bwy, bwz, cwx, cwy, cwz;
        if (isShip) {
          rotateInto(rv, fc[0][0] * sc, fc[0][1] * sc, fc[0][2] * sc, cr, sr, cy, sy, cp, sp);
          awx = rv[0]; awy = rv[1]; awz = rv[2]; fp.ax = px(tx + awx, tz + awz); fp.ay = py(ty + awy, tz + awz);
          rotateInto(rv, fc[1][0] * sc, fc[1][1] * sc, fc[1][2] * sc, cr, sr, cy, sy, cp, sp);
          bwx = rv[0]; bwy = rv[1]; bwz = rv[2]; fp.bx = px(tx + bwx, tz + bwz); fp.by = py(ty + bwy, tz + bwz);
          rotateInto(rv, fc[2][0] * sc, fc[2][1] * sc, fc[2][2] * sc, cr, sr, cy, sy, cp, sp);
          cwx = rv[0]; cwy = rv[1]; cwz = rv[2]; fp.cx = px(tx + cwx, tz + cwz); fp.cy = py(ty + cwy, tz + cwz);
        } else {
          const a = projVerts[fc[0]], b = projVerts[fc[1]], cc = projVerts[fc[2]];
          awx = a.wx; awy = a.wy; awz = a.wz; fp.ax = a.sx; fp.ay = a.sy;
          bwx = b.wx; bwy = b.wy; bwz = b.wz; fp.bx = b.sx; fp.by = b.sy;
          cwx = cc.wx; cwy = cc.wy; cwz = cc.wz; fp.cx = cc.sx; fp.cy = cc.sy;
        }
        const ux = bwx - awx, uy = bwy - awy, uz = bwz - awz;
        const vx = cwx - awx, vy = cwy - awy, vz = cwz - awz;
        const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
        const m = Math.hypot(nx, ny, nz) || 1;
        fp.nx = nx / m; fp.ny = ny / m; fp.nz = nz / m;
        fp.cz = (awz + bwz + cwz) * 0.333333;
        if (fp.ax < minx) minx = fp.ax; if (fp.ax > maxx) maxx = fp.ax;
        if (fp.bx < minx) minx = fp.bx; if (fp.bx > maxx) maxx = fp.bx;
        if (fp.cx < minx) minx = fp.cx; if (fp.cx > maxx) maxx = fp.cx;
        if (fp.ay < miny) miny = fp.ay; if (fp.ay > maxy) maxy = fp.ay;
        if (fp.by < miny) miny = fp.by; if (fp.by > maxy) maxy = fp.by;
        if (fp.cy < miny) miny = fp.cy; if (fp.cy > maxy) maxy = fp.cy;
      }
      // simple insertion sort on first `count` items of facePool
      for (let i = 1; i < count; i++) {
        const key = facePool[i]; let j = i - 1;
        while (j >= 0 && facePool[j].cz < key.cz) { facePool[j + 1] = facePool[j]; j--; }
        facePool[j + 1] = key;
      }
      const hue = isShip ? 188 : CRYSTAL_HUE[hueIdx];
      const glow = isShip ? SHIP_GLOW : CRYSTAL_GLOW[hueIdx];
      const edge = isShip ? SHIP_EDGE : CRYSTAL_EDGE[hueIdx];
      for (let i = 0; i < count; i++) {
        const t = facePool[i];
        ctx.beginPath(); ctx.moveTo(t.ax, t.ay); ctx.lineTo(t.bx, t.by); ctx.lineTo(t.cx, t.cy); ctx.closePath();
        if (wire) { ctx.strokeStyle = '#7dd3fc'; ctx.lineWidth = 1.2 * k; ctx.stroke(); }
        else {
          ctx.fillStyle = shade(t.nx, t.ny, t.nz, hue); ctx.fill();
          ctx.strokeStyle = glow; ctx.lineWidth = 2.8 * k; ctx.stroke();
          ctx.strokeStyle = edge; ctx.lineWidth = 0.9 * k; ctx.stroke();
        }
      }
      return [minx, miny, maxx, maxy];
    }

    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      if (it.t === 1) {
        const e = it.o;
        const bb = drawMesh(OCT_F, OCT, e.x, 0.95, e.z, 0.55, e.rot * 0.4, e.rot, 0.35, e.hue, false);
        if (wire && e.z < 24) bbox(bb[0], bb[1], bb[2], bb[3], 'CRYSTAL_' + String((Math.floor(e.rot * 10) % 90) + 10));
      } else if (it.t === 2) {
        const b = it.o, x1 = px(b.x, b.z), y1 = py(0.7, b.z), x2 = px(b.x, b.z + 1.8), y2 = py(0.7, b.z + 1.8);
        ctx.lineCap = 'round';
        if (wire) {
          ctx.strokeStyle = '#7dd3fc'; ctx.lineWidth = 1.4 * k; ctx.setLineDash([3 * k, 3 * k]);
          ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); ctx.setLineDash([]);
        } else {
          ctx.strokeStyle = 'rgba(0,240,255,.30)'; ctx.lineWidth = 6.2 * k;
          ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
          ctx.strokeStyle = '#fff'; ctx.lineWidth = 2.2 * k;
          ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
        }
      } else if (it.t === 3) {
        const p = it.o, x = px(p.x, p.z), y = py(p.y, p.z), r = Math.max(0.5, (1.6 * k * 6) / p.z);
        if (wire) {
          ctx.strokeStyle = `rgba(125,211,252,${p.l.toFixed(2)})`; ctx.lineWidth = 1 * k;
          ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.stroke();
        } else {
          const h = CRYSTAL_HUE[p.hue];
          ctx.fillStyle = `hsla(${h},100%,65%,${(p.l * 0.32).toFixed(2)})`;
          ctx.beginPath(); ctx.arc(x, y, r * 2.2, 0, TAU); ctx.fill();
          ctx.fillStyle = `hsla(${h},100%,${Math.round(55 + p.l * 25)}%,${p.l.toFixed(2)})`;
          ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
        }
      } else {
        const sx = S.x, bob = Math.sin(S.t * 2.4) * 0.05, yaw = -S.vx * 0.05;
        const gx = px(sx, 4.2), gy = py(0, 4.2);
        if (!wire) {
          ctx.fillStyle = 'rgba(0,0,0,.4)'; ctx.beginPath(); ctx.ellipse(gx, gy, 62 * k, 9 * k, 0, 0, TAU); ctx.fill();
          if (engSprite) {
            const cr = Math.cos(S.roll), sr = Math.sin(S.roll), cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(-0.18), sp = Math.sin(-0.18);
            for (const ex of [-0.38, 0.38]) {
              rotateInto(rv, ex * 0.8, 0.05, -0.76, cr, sr, cy, sy, cp, sp);
              const fx = px(sx + rv[0], 4.2 + rv[2]), fy = py(0.62 + bob + rv[1], 4.2 + rv[2]);
              const rad = (9 + Math.sin(S.t * 40 + ex * 9) * 3) * k * 2.2;
              ctx.drawImage(engSprite, fx - rad, fy - rad, rad * 2, rad * 2);
            }
          }
        } else {
          ctx.strokeStyle = 'rgba(125,211,252,.45)'; ctx.setLineDash([3 * k, 3 * k]);
          ctx.beginPath(); ctx.ellipse(gx, gy, 62 * k, 9 * k, 0, 0, TAU); ctx.stroke(); ctx.setLineDash([]);
        }
        const bb = drawMesh(SHIP, null, sx, 0.62 + bob, 4.2, 0.8, S.roll, yaw, -0.18, 0, true);
        if (wire) {
          bbox(bb[0], bb[1], bb[2], bb[3], 'SHIP_01');
          ctx.fillStyle = '#38bdf8'; ctx.font = `${7 * k}px ${mono}`;
          ctx.fillText(`x:${sx.toFixed(2)}  y:0.62  z:4.20`, bb[0] - 5 * k, bb[3] + 15 * k);
        }
      }
    }

    /* HUD */
    ctx.textBaseline = 'alphabetic';
    if (wire) {
      ctx.fillStyle = '#38bdf8'; ctx.font = `700 ${8 * k}px ${mono}`;
      ctx.fillText('SCORE  ▒▒▒▒▒▒', 10 * k, 16 * k); ctx.fillText('COMBO  ▒▒', 10 * k, 28 * k);
      ctx.strokeStyle = '#38bdf8'; ctx.lineWidth = 1 * k; ctx.strokeRect(W - 94 * k, 10 * k, 80 * k, 7 * k);
      ctx.setLineDash([2 * k, 2 * k]); ctx.strokeRect(10 * k, H - 22 * k, W - 20 * k, 0.1); ctx.setLineDash([]);
    } else {
      ctx.font = `800 ${9 * k}px ${mono}`;
      ctx.fillStyle = '#fff'; ctx.fillText('SCORE ' + String(S.score).padStart(6, '0'), 10 * k, 16 * k);
      ctx.fillStyle = '#ffe45e'; ctx.fillText('COMBO ×' + S.combo, 10 * k, 28 * k);
      ctx.fillStyle = 'rgba(255,255,255,.14)'; ctx.fillRect(W - 94 * k, 10 * k, 80 * k, 7 * k);
      ctx.fillStyle = shieldGrad; ctx.fillRect(W - 94 * k, 10 * k, 80 * k * S.shield, 7 * k);
      ctx.fillStyle = 'rgba(255,255,255,.75)'; ctx.font = `700 ${6.5 * k}px ${mono}`; ctx.fillText('SHIELD', W - 94 * k, 26 * k);
    }

    if (ov) ctx.drawImage(ov, 0, 0);
  }

  /* ---------- sizing + lazy viewport-gated loop ---------- */
  const maxDpr = () => Math.min(window.devicePixelRatio || 1, 1.5);
  function size() {
    const d = maxDpr();
    for (const cv of cvs) {
      const r = cv.getBoundingClientRect();
      const w = Math.max(2, Math.round(r.width * d)), h = Math.max(2, Math.round(r.height * d));
      if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    }
  }
  const still = () => document.documentElement.getAttribute('data-motion') === 'off' || (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
  let run = false, last = 0, raf = 0, visible = false, everNear = false, staticDrawn = false;
  function frame(now) {
    if (!run) return;
    const rawDt = (now - last) / 1000;
    const dt = clamp(rawDt, 0, 0.05); last = now;
    step(dt);
    for (let i = 0; i < cvs.length; i++) draw(cvs[i], cvs[i].dataset.mode);
    raf = requestAnimationFrame(frame);
  }
  function update() {
    if (!everNear) return;
    const want = visible && !document.hidden && !still();
    if (want && !run) { run = true; staticDrawn = true; last = performance.now(); size(); raf = requestAnimationFrame(frame); }
    else if (!want && run) { run = false; cancelAnimationFrame(raf); raf = 0; }
    if (!want && visible) {
      size();
      if (!staticDrawn) { staticDrawn = true; for (let i = 0; i < 90; i++) step(1 / 30); }
      for (let i = 0; i < cvs.length; i++) draw(cvs[i], cvs[i].dataset.mode);
    }
  }
  if ('ResizeObserver' in window) {
    const ro = new ResizeObserver(() => {
      if (!everNear) return;
      size();
      if (!run) for (let i = 0; i < cvs.length; i++) draw(cvs[i], cvs[i].dataset.mode);
    });
    const observed = new Set();
    for (const cv of cvs) {
      const p = cv.parentElement;
      if (p && !observed.has(p)) { observed.add(p); ro.observe(p); }
    }
  }
  const target = document.getElementById('compare') || cvs[0];
  if ('IntersectionObserver' in window) {
    new IntersectionObserver((en) => {
      const near = en.some((x) => x.isIntersecting);
      if (near && !everNear) { everNear = true; size(); }
      visible = near;
      update();
    }, { rootMargin: '250px 0px', threshold: 0.01 }).observe(target);
  } else { everNear = true; visible = true; update(); }
  document.addEventListener('visibilitychange', update);
  window.addEventListener('portfolio:motion', update);
})();
