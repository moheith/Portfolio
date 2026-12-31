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
    const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
    const page = await ctx.newPage();

    // 1. Live Swarm Mid-Build (Hero with neon cursors + wireframes + typing!)
    await page.goto(`${base}/?videoMode=1&swarmForce=1&swarmSpeed=1.6`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(3200);
    await page.screenshot({ path: path.join(OUT_DIR, 'mon_hero_build.png') });
    console.log('Saved mon_hero_build.png');

    // 2. Hero completed + active cursors still alive
    await page.waitForTimeout(3500);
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

    // 4. Bespoke Curved AIO LCD Screen (1024x512) & Slim Desk Mini-Bar Screen (1536x352)
    const antonB64 = fs.readFileSync(path.join(SITE_DIR, 'assets/fonts/anton-latin-400-normal.woff2')).toString('base64');
    const interB64 = fs.readFileSync(path.join(SITE_DIR, 'assets/fonts/inter-latin-wght-normal.woff2')).toString('base64');
    const fontCss = `
      @font-face { font-family: 'Anton'; src: url('data:font/woff2;base64,${antonB64}') format('woff2'); font-weight: 400; }
      @font-face { font-family: 'Inter'; src: url('data:font/woff2;base64,${interB64}') format('woff2'); font-weight: 100 900; }
    `;
    const uiPage = await ctx.newPage();

    for (const [mode, primary, soft, bgGlow] of [
      ['crimson', '#ff3b30', '#ff6b57', 'rgba(255,40,35,0.34)'],
      ['blue', '#3b82ff', '#7cc4ff', 'rgba(40,140,255,0.36)'],
    ]) {
      const aioHtml = `<!doctype html><html><head><style>${fontCss}
        *{box-sizing:border-box;margin:0;padding:0}
        body{width:1024px;height:512px;background:#050508;color:#f5f5f7;font-family:'Inter',sans-serif;overflow:hidden;position:relative;display:flex;align-items:center;justify-content:center}
        .bg{position:absolute;inset:0;background:radial-gradient(circle at 50% 48%, ${bgGlow}, rgba(5,5,8,0.96) 66%);}
        .grid{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,0.04) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,0.04) 1px,transparent 1px);background-size:32px 32px;}
        .ring{position:absolute;width:430px;height:430px;border-radius:50%;border:4px solid ${primary};box-shadow:0 0 46px ${primary}, inset 0 0 46px ${bgGlow};opacity:0.9}
        .ring2{position:absolute;width:384px;height:384px;border-radius:50%;border:1.5px dashed ${soft};opacity:0.55}
        .core{position:relative;z-index:2;text-align:center}
        .tag{font-size:17px;font-weight:700;letter-spacing:0.28em;color:${soft};margin-bottom:10px}
        .brand{font-family:'Anton',sans-serif;font-size:112px;letter-spacing:0.05em;line-height:0.95;color:#fff;text-shadow:0 0 30px ${primary}}
        .sub{margin-top:12px;font-size:20px;font-weight:700;letter-spacing:0.24em;color:#f0f0f6}
        .stats{margin-top:20px;display:flex;gap:24px;justify-content:center;font-size:15px;font-weight:700;letter-spacing:0.14em;color:${soft}}
        .dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:${primary};box-shadow:0 0 12px ${primary};margin-right:8px}
      </style></head><body>
        <div class="bg"></div><div class="grid"></div><div class="ring"></div><div class="ring2"></div>
        <div class="core">
          <div class="tag"><span class="dot"></span>SWARM ENGINE // LIVE</div>
          <div class="brand">MOHIETH</div>
          <div class="sub">MOHEITH.TECH</div>
          <div class="stats"><span>30 AGENTS</span><span>•</span><span>38°C AIO</span><span>•</span><span>112 BPM</span></div>
        </div>
      </body></html>`;
      await renderBespokeDisplay(uiPage, path.join(OUT_DIR, `aio_lcd_${mode}.png`), 1024, 512, aioHtml);

      const bars = Array.from({ length: 24 }, (_, i) => {
        const h = Math.round(22 + 94 * Math.abs(Math.sin(i * 0.48 + 0.6)) * (0.45 + 0.55 * Math.cos(i * 0.24)));
        return `<i style="height:${h}px"></i>`;
      }).join('');
      const barHtml = `<!doctype html><html><head><style>${fontCss}
        *{box-sizing:border-box;margin:0;padding:0}
        body{width:1536px;height:352px;background:#05060a;color:#f5f5f7;font-family:'Inter',sans-serif;overflow:hidden;position:relative;display:flex;align-items:center;justify-content:space-between;padding:0 60px}
        .bg{position:absolute;inset:0;background:linear-gradient(90deg, ${bgGlow}, rgba(5,6,10,0.96) 36%, rgba(5,6,10,0.96) 64%, ${bgGlow});}
        .border{position:absolute;inset:12px;border:2px solid ${primary};border-radius:16px;opacity:0.5}
        .left,.right{position:relative;z-index:2;flex-shrink:0}
        .lbl{font-size:19px;font-weight:700;letter-spacing:0.26em;color:${soft};margin-bottom:8px}
        .url{font-family:'Anton',sans-serif;font-size:88px;letter-spacing:0.04em;line-height:0.96;text-shadow:0 0 26px ${primary}}
        .eq{position:relative;z-index:2;display:flex;align-items:flex-end;gap:10px;height:140px;padding:10px 16px}
        .eq i{display:block;width:11px;border-radius:5px;background:linear-gradient(180deg, #fff 0%, ${soft} 25%, ${primary} 100%);box-shadow:0 0 14px ${primary}}
        .right{text-align:right}
        .big{font-family:'Anton',sans-serif;font-size:82px;letter-spacing:0.03em;line-height:0.96;color:#fff;text-shadow:0 0 20px ${primary}}
        .meta{font-size:19px;font-weight:700;letter-spacing:0.22em;color:${soft};margin-top:8px}
      </style></head><body>
        <div class="bg"></div><div class="border"></div>
        <div class="left"><div class="lbl">● LIVE PORTFOLIO BUILD</div><div class="url">MOHEITH.TECH</div></div>
        <div class="eq">${bars}</div>
        <div class="right"><div class="big">112 BPM</div><div class="meta">LUZ ROJA // BLR</div></div>
      </body></html>`;
      await renderBespokeDisplay(uiPage, path.join(OUT_DIR, `minibar_${mode}.png`), 1536, 352, barHtml);
      console.log(`Saved aio_lcd_${mode}.png & minibar_${mode}.png`);
    }
  } finally {
    await browser.close();
    srv.close();
  }
})();
