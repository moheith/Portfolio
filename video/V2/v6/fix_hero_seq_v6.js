// video/V2/v6/fix_hero_seq_v6.js
// Re-captures ONLY Frames 1..128 (Hero live swarm build + Wireframe reveal active Hero) with scroll hard-locked at Y=0
// so Swarm NEVER scrolls away from Hero and 0/642 frames are black or off-section!
const http = require('http');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const V6_DIR = __dirname;
const V2_DIR = path.dirname(V6_DIR);
const SITE_DIR = path.join(V2_DIR, 'site');
const OUT_DIR = path.join(V6_DIR, 'seq_monitor');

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
    const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1.5 });
    const page = await ctx.newPage();

    // HARD-LOCK scroll to Y=0 BEFORE any script loads so Swarm auto-tour NEVER scrolls off Hero!
    await page.addInitScript(() => {
      window.scrollTo = () => {};
      window.scroll = () => {};
      window.scrollBy = () => {};
      Element.prototype.scrollIntoView = () => {};
    });

    await page.goto(`${base}/?videoMode=1&swarmForce=1&swarmSpeed=0.85`, { waitUntil: 'networkidle' });
    await page.evaluate(() => {
      document.documentElement.style.overflow = 'hidden';
      document.body.style.overflow = 'hidden';
      if (window.Swarm && window.Swarm.setTour) window.Swarm.setTour(false);
    });

    // Wait until BOTH giant PORTFOLIO & Mayur's portrait are unobstructed & sharp!
    await page.waitForFunction(() => {
      const photo = document.querySelector('.hero__photo');
      const giant = document.querySelector('#giant');
      return photo && giant && photo.classList.contains('is-built') && giant.classList.contains('is-built');
    }, { timeout: 20000 });
    await page.waitForTimeout(380);

    console.log('Re-capturing locked Hero Frames 1..128 @ 2880x1620...');
    for (let f = 1; f <= 128; f++) {
      await page.screenshot({ path: framePath(f), type: 'jpeg', quality: 94 });
      // Wait 1 tiny frame tick so AI cursors & Figma selection boxes dance smoothly!
      await page.waitForTimeout(18);
      if (f % 32 === 0) console.log(`  Locked Hero frame ${f}/128 (${((Date.now() - tStart) / 1000).toFixed(1)}s)`);
    }
  } finally {
    await browser.close();
    srv.close();
  }
})();
