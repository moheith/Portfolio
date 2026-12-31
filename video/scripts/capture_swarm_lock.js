const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');
const { chromium } = require('playwright');
const SITE = 'c:/Users/adith/OneDrive/Desktop/mayur/protfolio/video/site';
const OUT = 'c:/Users/adith/OneDrive/Desktop/mayur/protfolio/video/remotion/public/media';
const TMP = 'C:/Users/adith/.gemini/antigravity/brain/c3e26a18-d5aa-44fc-891c-6b6f738392a1/scratch/reel/film_seq/swarm_lock';
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const MIME = { '.html':'text/html; charset=utf-8', '.css':'text/css; charset=utf-8', '.js':'application/javascript; charset=utf-8', '.json':'application/json; charset=utf-8', '.svg':'image/svg+xml', '.png':'image/png', '.webp':'image/webp', '.jpg':'image/jpeg', '.woff2':'font/woff2', '.pdf':'application/pdf', '.ico':'image/x-icon', '.webmanifest':'application/manifest+json' };
const CLOCK = `(() => {
  const rr = window.requestAnimationFrame.bind(window), rc = window.cancelAnimationFrame.bind(window), rn = performance.now.bind(performance);
  let vm = false, vn = 0, nid = 1; const q = new Map();
  window.__enableVirtualClock = () => { vm = true; vn = rn(); };
  window.__stepFrame = (dt) => { vn += dt; const b = [...q.entries()]; q.clear(); for (const [,cb] of b) try { cb(vn); } catch(e){} };
  performance.now = () => vm ? vn : rn();
  window.requestAnimationFrame = cb => { if (!vm) return rr(cb); const id = nid++; q.set(id, cb); return id; };
  window.cancelAnimationFrame = id => { if (vm) q.delete(id); else rc(id); };
})();`;
fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
const srv = http.createServer((req, res) => {
  const u = decodeURIComponent((req.url || '/').split('?')[0]);
  const f = path.join(SITE, u === '/' ? 'index.html' : u);
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); res.end('404'); return; }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
});
(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const base = 'http://127.0.0.1:' + srv.address().port;
  const browser = await chromium.launch({ executablePath: CHROME, headless: true, args: ['--use-gl=angle', '--use-angle=d3d11', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 810 }, deviceScaleFactor: 1.5 });
  const p = await ctx.newPage();
  await p.addInitScript(CLOCK);
  // heroLock + swarmSpeed=1.0 -> full crisp 5s (300f @ 60fps) building ALL of nav + hero with ZERO scroll jump!
  await p.goto(base + '/?swarmForce=1&swarmSpeed=1.0&heroLock=1', { waitUntil: 'networkidle' });
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(240);
  await p.evaluate(() => window.__enableVirtualClock());
  for (let i = 0; i < 300; i++) {
    await p.evaluate(() => window.__stepFrame(16.6667));
    await p.screenshot({ path: path.join(TMP, 'f_' + String(i).padStart(4, '0') + '.jpg'), type: 'jpeg', quality: 94 });
    if (i % 75 === 0) console.log('swarm_lock', i);
  }
  await ctx.close(); await browser.close(); srv.close();
  const outMp4 = path.join(OUT, 'clip_swarm_hero.mp4');
  const r = spawnSync('ffmpeg', ['-y', '-framerate', '60', '-i', path.join(TMP, 'f_%04d.jpg'), '-vf', 'scale=1920:1080', '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', outMp4], { stdio: 'pipe' });
  if (r.status !== 0) throw new Error(r.stderr.toString());
  console.log('[swarm_lock] OK', outMp4, (fs.statSync(outMp4).size/1024/1024).toFixed(2)+' MB');
})();
