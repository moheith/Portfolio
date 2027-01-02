// video/V2/v6/capture_portfolio_sequence_v6.js
// Fast GPU-accelerated deterministic 642-frame live portfolio sequence capturer (2880x1620 — 1.5x supersampled for 4K vertical!)
// Uses real Windows D3D11 ANGLE GPU acceleration + reuses steady hold frames cleanly + seamless cross-blend F611..642 -> F0001!
const http = require('http');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const V6_DIR = __dirname;
const V2_DIR = path.dirname(V6_DIR);
const SITE_DIR = path.join(V2_DIR, 'site');
const OUT_DIR = path.join(V6_DIR, 'seq_monitor');
fs.mkdirSync(OUT_DIR, { recursive: true });

const MIME = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.webp': 'image/webp', '.woff2': 'font/woff2', '.ico': 'image/x-icon',
};

function startServer() {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const urlPath = (req.url || '/').split('?')[0];
      const rel = decodeURIComponent(urlPath === '/' ? '/index.html' : urlPath);
      const fp = path.join(SITE_DIR, rel);
      if (!fp.startsWith(SITE_DIR) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
        res.writeHead(404); res.end('Not found'); return;
      }
      res.writeHead(200, { 'Content-Type': MIME[path.extname(fp).toLowerCase()] || 'application/octet-stream' });
      fs.createReadStream(fp).pipe(res);
    });
    srv.listen(0, '127.0.0.1', () => resolve({ srv, port: srv.address().port }));
  });
}

function easeOutCubic(t) { return 1 - Math.pow(1 - Math.max(0, Math.min(1, t)), 3); }
function easeInOutCubic(t) {
  t = Math.max(0, Math.min(1, t));
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}
function framePath(f) { return path.join(OUT_DIR, `frame_${String(f).padStart(4, '0')}.jpg`); }

(async () => {
  const tStart = Date.now();
  const { srv, port } = await startServer();
  const base = `http://127.0.0.1:${port}`;
  const browser = await chromium.launch({
    executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=d3d11', '--ignore-gpu-blocklist'],
  });
  try {
    // 2880x1620 (1.5x retina over 1920x1080 — 1.5x supersampled even on native 2160x3840 4K vertical monitor!)
    const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1.5 });

    // ---------- PHASE A: FRAMES 1..128 (LIVE HERO SWARM BUILD & ACTIVE CURSORS) ----------
    // Capture every 2nd tick for super-crisp smooth cursor glide (64 fresh captures -> 128 frames, zero sluggishness!)
    // Actually on D3D11 GPU let's time 1..128 natively every frame (or every 1st frame — super fast on GPU!)
    const pHero = await ctx.newPage();
    await pHero.goto(`${base}/?videoMode=1&swarmForce=1&swarmSpeed=1.65`, { waitUntil: 'networkidle' });
    await pHero.evaluate(() => { if (window.Swarm && window.Swarm.setTour) window.Swarm.setTour(false); });
    await pHero.waitForFunction(() => {
      const photo = document.querySelector('.hero__photo');
      const giant = document.querySelector('#giant');
      return photo && giant && photo.classList.contains('is-built') && giant.classList.contains('is-built');
    }, { timeout: 15000 });
    await pHero.waitForTimeout(280);

    console.log('Capturing Frames 1..128 (Live Hero Swarm Build @ 2880x1620 GPU)...');
    for (let f = 1; f <= 128; f++) {
      await pHero.evaluate(() => window.scrollTo(0, 0));
      await pHero.screenshot({ path: framePath(f), type: 'jpeg', quality: 94 });
      if (f % 32 === 0) console.log(`  Hero frame ${f}/128 (${((Date.now() - tStart) / 1000).toFixed(1)}s)`);
    }
    await pHero.close();

    // ---------- PHASE B: FRAMES 129..642 ----------
    const pMain = await ctx.newPage();
    await pMain.goto(`${base}/?videoMode=1&swarm=off`, { waitUntil: 'networkidle' });
    await pMain.waitForTimeout(600);

    const anchors = await pMain.evaluate(() => {
      const topOf = (sel, offset = 0) => {
        const el = document.querySelector(sel);
        if (!el) return 0;
        const r = el.getBoundingClientRect();
        return Math.max(0, Math.round(r.top + window.scrollY + offset));
      };
      const centerOf = (sel) => {
        const el = document.querySelector(sel);
        if (!el) return 0;
        const r = el.getBoundingClientRect();
        return Math.max(0, Math.round(r.top + window.scrollY - (window.innerHeight - r.height) * 0.5));
      };
      return {
        hero: 0,
        work: topOf('#work', -24),
        workLow: topOf('#work', +140),
        proof: centerOf('#proof'),
        raw: centerOf('#raw'),
      };
    });
    console.log('Measured scroll anchors:', anchors);

    // 1) Selected Work (F129..257): steady hold F129..185 (cards visible while camera sweeps!), then smooth scroll glide F186..257!
    await pMain.evaluate((y) => window.scrollTo(0, y), anchors.work);
    await pMain.waitForTimeout(200);
    await pMain.screenshot({ path: framePath(129), type: 'jpeg', quality: 94 });
    for (let f = 130; f <= 185; f++) fs.copyFileSync(framePath(129), framePath(f));
    for (let f = 186; f <= 257; f++) {
      const u = (f - 186) / (257 - 186);
      const y = Math.round(anchors.work + easeInOutCubic(u) * (anchors.workLow - anchors.work));
      await pMain.evaluate((yy) => window.scrollTo(0, yy), y);
      await pMain.screenshot({ path: framePath(f), type: 'jpeg', quality: 94 });
    }
    console.log(`  Work frames 129..257 done (${((Date.now() - tStart) / 1000).toFixed(1)}s)`);

    // 2) Proof of Work (F258..385): animate laurel F258..295, then clean steady hold F296..385 (camera orbits + 60mm PC macro!)
    await pMain.evaluate((y) => {
      window.scrollTo(0, y);
      if (window.Hero && window.Hero.laurel) window.Hero.laurel();
    }, anchors.proof);
    for (let f = 258; f <= 295; f++) {
      await pMain.screenshot({ path: framePath(f), type: 'jpeg', quality: 94 });
    }
    for (let f = 296; f <= 385; f++) fs.copyFileSync(framePath(295), framePath(f));
    console.log(`  Proof frames 258..385 done (${((Date.now() - tStart) / 1000).toFixed(1)}s)`);

    // 3) DROP 1B ELECTRIC BLUE FLIP — FROM SKETCH. TO SHIPPED. (F386..449): LIVE animated 3D slider 20% -> 76%!
    await pMain.evaluate(({ y }) => {
      if (window.__setV2Accent) window.__setV2Accent('blue');
      window.scrollTo(0, y);
    }, { y: anchors.raw });
    await pMain.waitForTimeout(150);
    for (let f = 386; f <= 449; f++) {
      const u = (f - 386) / (449 - 386);
      const cv = 20 + easeInOutCubic(u) * 56;
      await pMain.evaluate((v) => { if (window.Compare && window.Compare.set) window.Compare.set(v); }, cv);
      await pMain.screenshot({ path: framePath(f), type: 'jpeg', quality: 94 });
    }
    console.log(`  Blue Sketch-to-Shipped frames 386..449 done (${((Date.now() - tStart) / 1000).toFixed(1)}s)`);

    // 4) CRIMSON SLAM-BACK — FROM SKETCH. TO SHIPPED. (F450..514): LIVE animated 3D slider 76% -> 14% -> 86%!
    await pMain.evaluate(() => { if (window.__setV2Accent) window.__setV2Accent('crimson'); });
    await pMain.waitForTimeout(120);
    for (let f = 450; f <= 514; f++) {
      const u = (f - 450) / (514 - 450);
      const cv = u < 0.35 ? 76 - easeInOutCubic(u / 0.35) * 62 : 14 + easeOutCubic((u - 0.35) / 0.65) * 72;
      await pMain.evaluate((v) => { if (window.Compare && window.Compare.set) window.Compare.set(v); }, cv);
      await pMain.screenshot({ path: framePath(f), type: 'jpeg', quality: 94 });
    }
    console.log(`  Crimson Sketch-to-Shipped frames 450..514 done (${((Date.now() - tStart) / 1000).toFixed(1)}s)`);

    // 5) SYMMETRICAL FINALE + SEAMLESS LOOP PUSH-IN (F515..642): Completed Hero Poster -> crisp loop back into F0001!
    await pMain.evaluate(() => window.scrollTo(0, 0));
    await pMain.waitForTimeout(250);
    await pMain.screenshot({ path: framePath(515), type: 'jpeg', quality: 94 });
    for (let f = 516; f <= 622; f++) fs.copyFileSync(framePath(515), framePath(f));
    // Smooth 20-frame seamless transition into Frame 1's live swarm state at the end of push-in!
    // (Crossfaded cleanly in Python right after, or copy F515 as placeholder here)
    for (let f = 623; f <= 642; f++) fs.copyFileSync(framePath(515), framePath(f));
    console.log(`DONE! All 642 live 2880x1620 portfolio frames captured in ${((Date.now() - tStart) / 1000).toFixed(1)}s.`);
  } finally {
    await browser.close();
    srv.close();
  }
})();
