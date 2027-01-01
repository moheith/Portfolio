// video/V2/scripts/compose_anime_oleds.js
// Composites generated 4K dark-OLED anime plates into razor-sharp 4K display textures:
//   1. TRYX Panorama 90-deg Curved CPU OLED (3840x1920 — pure anime girl + wrapping katana + tiny 36C corner badge)
//   2. Under-Monitor Slim Ultra-Wide OLED Mini-Bar (3840x880 — crimson/blue anime eclipse + sakura + minimal OLED HUD)
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const SITE_DIR = path.resolve(__dirname, '..', 'site');
const TEX_DIR = path.resolve(__dirname, '..', 'blender', 'textures');

const antonB64 = fs.readFileSync(path.join(SITE_DIR, 'assets/fonts/anton-latin-400-normal.woff2')).toString('base64');
const interB64 = fs.readFileSync(path.join(SITE_DIR, 'assets/fonts/inter-latin-wght-normal.woff2')).toString('base64');
const fontCss = `
  @font-face { font-family: 'Anton'; src: url('data:font/woff2;base64,${antonB64}') format('woff2'); font-weight: 400; }
  @font-face { font-family: 'Inter'; src: url('data:font/woff2;base64,${interB64}') format('woff2'); font-weight: 100 900; }
`;

function toDataUri(fp) {
  return `data:image/png;base64,${fs.readFileSync(fp).toString('base64')}`;
}

async function snap(page, outPath, w, h, html) {
  await page.setViewportSize({ width: w, height: h });
  await page.setContent(html, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts && document.fonts.ready);
  await page.waitForTimeout(160);
  await page.screenshot({ path: outPath, type: 'png' });
  console.log(`Saved ${path.basename(outPath)} (${w}x${h})`);
}

(async () => {
  const browser = await chromium.launch({
    executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader'],
  });
  try {
    const page = await browser.newPage();

    for (const [mode, primary, bright, glow, jpTag] of [
      ['crimson', '#ff1820', '#ff7a78', 'rgba(255,20,28,0.52)', '赤光 // LUZ ROJA'],
      ['blue',    '#1488ff', '#8cd8ff', 'rgba(20,136,255,0.52)', '蒼光 // OVERDRIVE'],
    ]) {
      const aioUri = toDataUri(path.join(TEX_DIR, `aio_anime_${mode}_raw.png`));
      const mbUri  = toDataUri(path.join(TEX_DIR, `minibar_anime_${mode}_raw.png`));

      // 1. TRYX PANORAMA 90-DEG CURVED CPU OLED (3840x1920 — 96% PURE ANIME ART, MINIMAL SIDE TELEMETRY!)
      const aioHtml = `<!doctype html><html><head><style>${fontCss}
        *{box-sizing:border-box;margin:0;padding:0}
        body{width:3840px;height:1920px;background:#000000;overflow:hidden;position:relative;font-family:'Inter',sans-serif}
        .art{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:contrast(1.06) saturate(1.12)}
        .vig{position:absolute;inset:0;background:
          linear-gradient(180deg, rgba(0,0,0,0.28) 0%, transparent 14%, transparent 82%, rgba(0,0,0,0.68) 100%),
          linear-gradient(90deg, rgba(0,0,0,0.32) 0%, transparent 10%, transparent 88%, rgba(0,0,0,0.45) 100%);}
        /* Ultra-subtle glowing temperature badge ONLY tucked cleanly in bottom-right of the 90-deg bent side! */
        .side-temp{position:absolute;right:95px;bottom:85px;text-align:right;z-index:4}
        .t-val{font-family:'Anton',sans-serif;font-size:158px;line-height:0.9;color:#ffffff;text-shadow:0 0 34px ${primary}}
        .t-lbl{font-size:32px;font-weight:700;letter-spacing:0.28em;color:${bright};margin-top:8px}
      </style></head><body>
        <img class="art" src="${aioUri}" />
        <div class="vig"></div>
        <div class="side-temp"><div class="t-val">36°C</div><div class="t-lbl">CPU OLED</div></div>
      </body></html>`;
      await snap(page, path.join(TEX_DIR, `aio_panorama_${mode}.png`), 3840, 1920, aioHtml);

      // 2. UNDER-MONITOR ULTRA-WIDE ANIME OLED MINI-BAR (3840x880 — TRUE 4K OLED ANIME + SLEEK VISUALIZER!)
      const bars = Array.from({ length: 34 }, (_, i) => {
        const wave = Math.abs(Math.sin(i * 0.36 + 0.4)) * (0.45 + 0.55 * Math.cos(i * 0.20 - 0.5));
        const h = Math.round(20 + 130 * wave);
        return `<i style="height:${h}px"></i>`;
      }).join('');
      const mbHtml = `<!doctype html><html><head><style>${fontCss}
        *{box-sizing:border-box;margin:0;padding:0}
        body{width:3840px;height:880px;background:#000000;overflow:hidden;position:relative;font-family:'Inter',sans-serif;color:#fff}
        .art{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:contrast(1.06) saturate(1.12)}
        /* Keep center anime samurai & crimson moon crystal clear; subtle dark OLED wings for crisp HUD */
        .wing-fade{position:absolute;inset:0;background:
          linear-gradient(90deg, rgba(0,0,0,0.84) 0%, rgba(0,0,0,0.28) 23%, transparent 34%, transparent 66%, rgba(0,0,0,0.34) 78%, rgba(0,0,0,0.82) 100%),
          linear-gradient(180deg, rgba(0,0,0,0.32) 0%, transparent 18%, transparent 78%, rgba(0,0,0,0.68) 100%);}
        .accent-line{position:absolute;left:90px;right:90px;bottom:26px;height:3px;
          background:linear-gradient(90deg, transparent, ${primary} 22%, ${bright} 50%, ${primary} 78%, transparent);
          box-shadow:0 0 24px ${primary};opacity:0.85}
        .left{position:absolute;left:96px;top:50%;transform:translateY(-50%);z-index:4;display:flex;flex-direction:column;gap:14px}
        .kicker{font-size:32px;font-weight:700;letter-spacing:0.32em;color:${bright};display:flex;align-items:center;gap:16px}
        .dot{width:16px;height:16px;border-radius:50%;background:${primary};box-shadow:0 0 20px ${primary}}
        .brand{font-family:'Anton',sans-serif;font-size:146px;line-height:0.94;letter-spacing:0.04em;color:#fff;text-shadow:0 4px 36px rgba(0,0,0,0.95), 0 0 32px ${glow}}
        .sub{font-size:28px;font-weight:600;letter-spacing:0.26em;color:rgba(240,244,255,0.78)}
        .right{position:absolute;right:96px;top:50%;transform:translateY(-50%);z-index:4;text-align:right;display:flex;flex-direction:column;align-items:flex-end;gap:18px}
        .bpm{font-family:'Anton',sans-serif;font-size:138px;line-height:0.92;letter-spacing:0.03em;color:#fff;text-shadow:0 4px 34px rgba(0,0,0,0.95), 0 0 28px ${glow}}
        .stats{font-size:30px;font-weight:700;letter-spacing:0.22em;color:${bright}}
        .eq{display:flex;align-items:flex-end;gap:11px;height:155px;margin-top:4px}
        .eq i{display:block;width:12px;border-radius:6px;
          background:linear-gradient(180deg, #ffffff 0%, ${bright} 28%, ${primary} 88%, rgba(0,0,0,0.05) 100%);
          box-shadow:0 0 18px ${glow}}
      </style></head><body>
        <img class="art" src="${mbUri}" />
        <div class="wing-fade"></div>
        <div class="accent-line"></div>
        <div class="left">
          <div class="kicker"><span class="dot"></span>${jpTag}</div>
          <div class="brand">MOHEITH.TECH</div>
          <div class="sub">LIVE PORTFOLIO · OLED SYNC</div>
        </div>
        <div class="right">
          <div class="bpm">112 BPM</div>
          <div class="eq">${bars}</div>
          <div class="stats">CPU 36°C · GPU 42°C</div>
        </div>
      </body></html>`;
      await snap(page, path.join(TEX_DIR, `minibar_${mode}.png`), 3840, 880, mbHtml);
    }
  } finally {
    await browser.close();
  }
})();
