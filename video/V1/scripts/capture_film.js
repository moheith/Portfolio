/* capture_film.js — Captures HUD-free, 2x HiDPI crisp footage straight from video/site/ (branch `video`). */
'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');
const { chromium } = require('playwright');

const SITE = path.resolve(__dirname, '..', 'site');
const OUT = path.resolve(__dirname, '..', 'remotion', 'public', 'media');
const TMP = 'C:/Users/adith/.gemini/antigravity/brain/c3e26a18-d5aa-44fc-891c-6b6f738392a1/scratch/reel/film_seq';
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const MIME = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp',
  '.jpg': 'image/jpeg', '.woff2': 'font/woff2', '.pdf': 'application/pdf', '.ico': 'image/x-icon', '.webmanifest': 'application/manifest+json',
};

fs.mkdirSync(OUT, { recursive: true });
fs.mkdirSync(TMP, { recursive: true });

const CLOCK = `(() => {
  const rr = window.requestAnimationFrame.bind(window), rc = window.cancelAnimationFrame.bind(window), rn = performance.now.bind(performance);
  let vm = false, vn = 0, nid = 1; const q = new Map();
  window.__enableVirtualClock = () => { vm = true; vn = rn(); };
  window.__stepFrame = (dt) => { vn += dt; const b = [...q.entries()]; q.clear(); for (const [,cb] of b) try { cb(vn); } catch(e){} };
  performance.now = () => vm ? vn : rn();
  window.requestAnimationFrame = cb => { if (!vm) return rr(cb); const id = nid++; q.set(id, cb); return id; };
  window.cancelAnimationFrame = id => { if (vm) q.delete(id); else rc(id); };
})();`;

function startSrv() {
  const s = http.createServer((req, res) => {
    const u = decodeURIComponent((req.url || '/').split('?')[0]);
    const f = path.join(SITE, u === '/' ? 'index.html' : u);
    if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); res.end('404'); return; }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' });
    fs.createReadStream(f).pipe(res);
  });
  return new Promise(r => s.listen(0, '127.0.0.1', () => r(s)));
}

function encode(seqDir, outMp4, fps = 60, crf = 12) {
  const r = spawnSync('ffmpeg', [
    '-y', '-framerate', String(fps), '-i', path.join(seqDir, 'f_%04d.jpg'),
    '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', String(crf),
    '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
    '-movflags', '+faststart', outMp4,
  ], { stdio: 'pipe' });
  if (r.status !== 0) throw new Error(r.stderr.toString());
  console.log('[ffmpeg] OK', path.basename(outMp4), (fs.statSync(outMp4).size / 1024 / 1024).toFixed(2) + ' MB');
}

(async () => {
  const srv = await startSrv();
  const base = 'http://127.0.0.1:' + srv.address().port;
  console.log('[film] serving', SITE, 'at', base);
  const browser = await chromium.launch({
    executablePath: CHROME, headless: true,
    args: ['--use-gl=angle', '--use-angle=d3d11', '--enable-webgl', '--ignore-gpu-blocklist'],
  });

  // 1. Crisp 2x HiDPI hero themes + proof + poster + individual project closeups
  const ctx1 = await browser.newContext({ viewport: { width: 1440, height: 810 }, deviceScaleFactor: 2 });
  const p1 = await ctx1.newPage();
  await p1.goto(base + '/?swarm=off', { waitUntil: 'networkidle' });
  await p1.evaluate(() => { document.fonts.ready; const c = document.getElementById('cursor'); if (c) c.style.opacity = '0'; });
  await p1.waitForTimeout(600);
  for (const acc of ['crimson', 'blue', 'violet', 'amber']) {
    await p1.evaluate(a => document.documentElement.setAttribute('data-accent', a), acc);
    await p1.waitForTimeout(200);
    await p1.screenshot({ path: path.join(OUT, `hero_${acc}.png`) });
    console.log('  still hero_' + acc + '.png');
  }
  await p1.evaluate(() => document.documentElement.setAttribute('data-accent', 'crimson'));
  await p1.evaluate(() => document.getElementById('proof').scrollIntoView({ behavior: 'instant', block: 'center' }));
  await p1.waitForTimeout(500);
  await p1.screenshot({ path: path.join(OUT, 'proof_section.png') });
  await p1.evaluate(() => document.getElementById('poster').scrollIntoView({ behavior: 'instant', block: 'center' }));
  await p1.waitForTimeout(450);
  const pb = await p1.locator('#poster').boundingBox();
  await p1.screenshot({ path: path.join(OUT, 'poster_card.png'), clip: { x: Math.max(0, pb.x - 16), y: Math.max(0, pb.y - 16), width: pb.width + 32, height: pb.height + 32 } });
  // Copy high-res individual showcase gallery artwork for beat-synced montage!
  await ctx1.close();

  // 2. HUD-FREE 60fps Hero-Pinned Swarm Build (240 frames = 4.00s @ 60fps -> Blender OLED + Dive!)
  const sDir = path.join(TMP, 'swarm_hudfree');
  fs.rmSync(sDir, { recursive: true, force: true }); fs.mkdirSync(sDir, { recursive: true });
  const ctx2 = await browser.newContext({ viewport: { width: 1440, height: 810 }, deviceScaleFactor: 1 });
  const p2 = await ctx2.newPage();
  await p2.addInitScript(CLOCK);
  await p2.goto(base + '/?swarmForce=1&swarmSpeed=1.05', { waitUntil: 'networkidle' });
  await p2.evaluate(() => document.fonts.ready);
  await p2.waitForTimeout(220);
  await p2.evaluate(() => window.__enableVirtualClock());
  for (let i = 0; i < 240; i++) {
    await p2.evaluate(() => { window.__stepFrame(16.6667); if (window.scrollY > 0) window.scrollTo(0, 0); });
    await p2.screenshot({ path: path.join(sDir, `f_${String(i).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 94 });
  }
  await ctx2.close();
  encode(sDir, path.join(OUT, 'clip_swarm_hero.mp4'), 60, 12);

  // 3. Crisp 60fps #compare Dual-Canvas Synthwave Shooter Sweep (240 frames = 4.00s!)
  const cDir = path.join(TMP, 'compare');
  fs.rmSync(cDir, { recursive: true, force: true }); fs.mkdirSync(cDir, { recursive: true });
  const ctx3 = await browser.newContext({ viewport: { width: 1440, height: 810 }, deviceScaleFactor: 1.5 });
  const p3 = await ctx3.newPage();
  await p3.addInitScript(CLOCK);
  await p3.goto(base + '/?swarm=off', { waitUntil: 'networkidle' });
  await p3.addStyleTag({ content: '#nav { display: none !important; }' });
  await p3.evaluate(() => { const c = document.getElementById('cursor'); if (c) c.style.opacity = '0'; document.getElementById('raw').scrollIntoView({ behavior: 'instant', block: 'center' }); });
  await p3.waitForTimeout(500);
  const cb = await p3.locator('#compare').boundingBox();
  await p3.evaluate(() => window.__enableVirtualClock());
  const eIO = x => x === 0 ? 0 : x === 1 ? 1 : x < 0.5 ? Math.pow(2, 20 * x - 10) / 2 : (2 - Math.pow(2, -20 * x + 10)) / 2;
  for (let i = 0; i < 240; i++) {
    let pct;
    if (i < 34) pct = 88 - (i / 34) * 8;
    else if (i < 98) pct = 80 - eIO((i - 34) / 64) * 74; // rips wide open right around beat!
    else if (i < 168) pct = 6; // full glowing synthwave battle!
    else pct = 6 + eIO((i - 168) / 56) * 42; // settles to iconic 48% split!
    await p3.evaluate(({ p }) => {
      if (window.Compare && window.Compare.set) window.Compare.set(p);
      else document.getElementById('compare').style.setProperty('--pos', p + '%');
      window.__stepFrame(16.6667);
    }, { p: pct });
    await p3.screenshot({ path: path.join(cDir, `f_${String(i).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 94, clip: { x: Math.max(0, cb.x - 4), y: Math.max(0, cb.y - 4), width: cb.width + 8, height: cb.height + 8 } });
  }
  await ctx3.close();
  encode(cDir, path.join(OUT, 'clip_compare.mp4'), 60, 12);

  // 4. Crisp 60fps Work Cards Smooth Horizontal Glide (240 frames = 4.00s!)
  const wDir = path.join(TMP, 'work');
  fs.rmSync(wDir, { recursive: true, force: true }); fs.mkdirSync(wDir, { recursive: true });
  const ctx4 = await browser.newContext({ viewport: { width: 1440, height: 810 }, deviceScaleFactor: 1.5 });
  const p4 = await ctx4.newPage();
  await p4.goto(base + '/?swarm=off', { waitUntil: 'networkidle' });
  await p4.evaluate(() => { const c = document.getElementById('cursor'); if (c) c.style.opacity = '0'; document.getElementById('work').scrollIntoView({ behavior: 'instant', block: 'center' }); });
  await p4.waitForTimeout(450);
  const maxS = await p4.evaluate(() => { const s = document.getElementById('slider'); return s ? Math.max(0, s.scrollWidth - s.clientWidth) : 1000; });
  const eC = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  for (let i = 0; i < 240; i++) {
    const sx = Math.min(maxS * 0.50, maxS) * eC(Math.min(1, (i / 239) * 1.04));
    await p4.evaluate(x => { const s = document.getElementById('slider'); if (s) s.scrollLeft = x; }, sx);
    await p4.screenshot({ path: path.join(wDir, `f_${String(i).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 94 });
  }
  await ctx4.close();
  encode(wDir, path.join(OUT, 'clip_work.mp4'), 60, 12);

  // 5. Copy favorite project preview WebPs (converted to PNG) for crisp beat-locked flash montage!
  for (const [slug, fn] of [
    ['yulya', 'live.webp'],
    ['yulya-studio', 'editor.webp'],
    ['yulya-models', 'preview.webp'],
    ['mascot-website', 'preview.webp'],
    ['desktop-ai-companion', 'mascot.webp'],
    ['graphic-design', 'preview.webp'],
  ]) {
    const src = path.join(SITE, 'assets', 'img', 'work', slug, fn);
    if (fs.existsSync(src)) {
      const dst = path.join(OUT, `proj_${slug}.png`);
      spawnSync('ffmpeg', ['-y', '-i', src, dst], { stdio: 'ignore' });
      console.log('  converted proj_' + slug + '.png');
    }
  }

  await browser.close();
  srv.close();
  console.log('[film] ALL VIDEO/SITE CAPTURES DONE!');
})();
