// video/V2/scripts/capture_monitor_textures.js
// Captures real high-res 1920x1080 showcase states of the V2 portfolio copy
// + generates bespoke AIO Curved LCD and Slim Mini-Bar Display textures using real site fonts.
const http = require('http');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const SITE_DIR = path.resolve(__dirname, '..', 'site');
const OUT_DIR = path.resolve(__dirname, '..', 'blender', 'textures');
fs.mkdirSync(OUT_DIR, { recursive: true });

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.woff2': 'font/woff2',
  '.ico': 'image/x-icon',
  '.webmanifest': 'application/manifest+json',
  '.pdf': 'application/pdf',
};

function startServer() {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const urlPath = (req.url || '/').split('?')[0];
      let rel = decodeURIComponent(urlPath === '/' ? '/index.html' : urlPath);
      const fp = path.join(SITE_DIR, rel);
      if (!fp.startsWith(SITE_DIR) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
        res.writeHead(404); res.end('Not found'); return;
      }
      const ext = path.extname(fp).toLowerCase();
      res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
      fs.createReadStream(fp).pipe(res);
    });
    srv.listen(0, '127.0.0.1', () => resolve({ srv, port: srv.address().port }));
  });
}

async function renderBespokeDisplay(page, outPath, w, h, html) {
  await page.setViewportSize({ width: w, height: h });
  await page.setContent(html, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts && document.fonts.ready);
  await page.waitForTimeout(150);
  await page.screenshot({ path: outPath, type: 'png' });
}

(async () => {
  const { srv, port } = await startServer();
  const base = `http://127.0.0.1:${port}`;
  const browser = await chromium.launch({
    executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader'],
  });
  try {
    // True 4K UHD (3840x2160) retina capture via deviceScaleFactor: 2!
    // Keeps exact 1920x1080 desktop portfolio layout fit to the curved 16:9 OLED with razor-sharp 4K crispness!
    const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 2 });
    const page = await ctx.newPage();

    // 1. Live Swarm Mid-Build (Hero locked at top via setTour(false) so auto-tour never scrolls past Hero!)
    await page.goto(`${base}/?videoMode=1&swarmForce=1&swarmSpeed=1.6`, { waitUntil: 'networkidle' });
    await page.evaluate(() => {
      if (window.Swarm && window.Swarm.setTour) window.Swarm.setTour(false);
    });
    await page.waitForTimeout(2400);
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(150);
    await page.screenshot({ path: path.join(OUT_DIR, 'mon_hero_build.png') });
    console.log('Saved mon_hero_build.png');

    // 2. Hero Active Build — wait deterministically until BOTH giant PORTFOLIO & Mayur's portrait (.hero__photo)
    //    are fully built and unobstructed, while colorful AI swarm cursors are actively finishing / QA-boxing the Hero!
    await page.waitForFunction(() => {
      const photo = document.querySelector('.hero__photo');
      const giant = document.querySelector('#giant');
      return photo && giant && photo.classList.contains('is-built') && giant.classList.contains('is-built');
    }, { timeout: 15000 });
    await page.waitForTimeout(550);
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(100);
    await page.screenshot({ path: path.join(OUT_DIR, 'mon_hero_active.png') });
    console.log('Saved mon_hero_active.png');

    // 3. Selected Work mid-build / populated
    const page2 = await ctx.newPage();
    await page2.goto(`${base}/?videoMode=1&swarm=off`, { waitUntil: 'networkidle' });
    await page2.waitForTimeout(900);
    // Hero clean completed
    await page2.evaluate(() => window.scrollTo(0, 0));
    await page2.waitForTimeout(400);
    await page2.screenshot({ path: path.join(OUT_DIR, 'mon_hero_final.png') });
    console.log('Saved mon_hero_final.png');

    // Selected Work section
    await page2.evaluate(() => {
      const el = document.querySelector('#work');
      if (el) el.scrollIntoView({ behavior: 'instant', block: 'start' });
      window.scrollBy(0, -24);
    });
    await page2.waitForTimeout(600);
    await page2.screenshot({ path: path.join(OUT_DIR, 'mon_work.png') });
    console.log('Saved mon_work.png');

    // Proof of Work section
    await page2.evaluate(() => {
      const el = document.querySelector('#proof');
      if (el) el.scrollIntoView({ behavior: 'instant', block: 'center' });
      if (window.Hero && window.Hero.laurel) window.Hero.laurel();
    });
    await page2.waitForTimeout(700);
    await page2.screenshot({ path: path.join(OUT_DIR, 'mon_proof.png') });
    console.log('Saved mon_proof.png');

    // From Sketch to Shipped (#compare live 3D game engine) — CRIMSON
    await page2.evaluate(() => {
      const el = document.querySelector('#raw');
      if (el) el.scrollIntoView({ behavior: 'instant', block: 'center' });
      if (window.Compare && window.Compare.set) window.Compare.set(46);
    });
    await page2.waitForTimeout(900);
    await page2.screenshot({ path: path.join(OUT_DIR, 'mon_compare_crimson.png') });
    console.log('Saved mon_compare_crimson.png');

    // From Sketch to Shipped (#compare) — ELECTRIC BLUE (Drop 1B flip!)
    await page2.evaluate(() => {
      if (window.__setV2Accent) window.__setV2Accent('blue');
      if (window.Compare && window.Compare.set) window.Compare.set(58);
    });
    await page2.waitForTimeout(700);
    await page2.screenshot({ path: path.join(OUT_DIR, 'mon_compare_blue.png') });
    console.log('Saved mon_compare_blue.png');

    // Hero in Electric Blue too (optional angle test)
    await page2.evaluate(() => window.scrollTo(0, 0));
    await page2.waitForTimeout(400);
    await page2.screenshot({ path: path.join(OUT_DIR, 'mon_hero_blue.png') });
    console.log('Saved mon_hero_blue.png');
    // Note: 4K anime AIO OLED & Mini-Bar OLED textures are generated separately by compose_anime_oleds.js.
  } finally {
    await browser.close();
    srv.close();
  }
})();
