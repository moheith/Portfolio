// video/V2/scripts/generate_photoreal_textures.js
// Generates ultra-sharp 2160x1080 TRYX Panorama L-curved AMOLED textures
// + pixel-accurate 2048x870 75% backlit mechanical keyboard keycap legend masks.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const SITE_DIR = path.resolve(__dirname, '..', 'site');
const OUT_DIR = path.resolve(__dirname, '..', 'blender', 'textures');
fs.mkdirSync(OUT_DIR, { recursive: true });

const antonB64 = fs.readFileSync(path.join(SITE_DIR, 'assets/fonts/anton-latin-400-normal.woff2')).toString('base64');
const interB64 = fs.readFileSync(path.join(SITE_DIR, 'assets/fonts/inter-latin-wght-normal.woff2')).toString('base64');
const fontCss = `
  @font-face { font-family: 'Anton'; src: url('data:font/woff2;base64,${antonB64}') format('woff2'); font-weight: 400; }
  @font-face { font-family: 'Inter'; src: url('data:font/woff2;base64,${interB64}') format('woff2'); font-weight: 100 900; }
`;

async function snap(page, outPath, w, h, html) {
  await page.setViewportSize({ width: w, height: h });
  await page.setContent(html, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts && document.fonts.ready);
  await page.waitForTimeout(150);
  await page.screenshot({ path: outPath, type: 'png' });
  console.log('Saved', path.basename(outPath));
}

(async () => {
  const browser = await chromium.launch({
    executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader'],
  });
  try {
    const page = await browser.newPage();

    // 1. TRYX Panorama 360 90-deg Curved AMOLED display (2160x1080)
    // Left 65% wraps onto front showcase face; Right 35% wraps cleanly around the 90-deg curved right side!
    for (const [mode, primary, bright, deep] of [
      ['crimson', '#ff2420', '#ff8070', 'rgba(210,18,16,0.42)'],
      ['blue', '#1c86ff', '#8ad2ff', 'rgba(20,120,255,0.44)'],
    ]) {
      const html = `<!doctype html><html><head><style>${fontCss}
        *{box-sizing:border-box;margin:0;padding:0}
        body{width:2160px;height:1080px;background:#030407;color:#fff;font-family:'Inter',sans-serif;overflow:hidden;position:relative;display:flex}
        .bg{position:absolute;inset:0;background:
          radial-gradient(ellipse 950px 700px at 36% 52%, ${deep}, transparent 68%),
          radial-gradient(ellipse 750px 600px at 82% 48%, ${deep}, transparent 70%),
          linear-gradient(135deg, #04050a 0%, #090a12 50%, #030407 100%);}
        .grid{position:absolute;inset:0;background-image:
          linear-gradient(rgba(255,255,255,0.035) 1.5px, transparent 1.5px),
          linear-gradient(90deg, rgba(255,255,255,0.035) 1.5px, transparent 1.5px);
          background-size:64px 64px;mask-image:radial-gradient(circle at 50% 50%, #000 35%, transparent 92%);}
        /* Flowing anamorphic light ribbons crossing the 90-deg glass bend! */
        .ribbon{position:absolute;left:-10%;right:-10%;height:3px;background:linear-gradient(90deg, transparent, ${primary} 25%, ${bright} 55%, ${primary} 80%, transparent);box-shadow:0 0 28px 6px ${primary};opacity:0.85}
        .r1{top:16%;transform:rotate(-2deg)}
        .r2{bottom:15%;transform:rotate(1.5deg);opacity:0.65}
        .main{position:relative;z-index:2;width:65%;height:100%;display:flex;flex-direction:column;justify-content:center;padding:0 110px}
        .kicker{font-size:32px;font-weight:700;letter-spacing:0.32em;color:${bright};margin-bottom:24px;display:flex;align-items:center;gap:18px}
        .dot{width:18px;height:18px;border-radius:50%;background:${primary};box-shadow:0 0 24px ${primary}}
        .brand{font-family:'Anton',sans-serif;font-size:250px;line-height:0.9;letter-spacing:0.04em;color:#ffffff;text-shadow:0 0 54px ${primary}}
        .sub{margin-top:26px;font-size:40px;font-weight:700;letter-spacing:0.26em;color:rgba(240,244,255,0.88)}
        .side{position:relative;z-index:2;width:35%;height:100%;border-left:2px solid rgba(255,255,255,0.08);display:flex;flex-direction:column;justify-content:center;align-items:center;gap:42px;padding:60px}
        .gauge{width:340px;height:340px;border-radius:50%;border:10px solid rgba(255,255,255,0.08);border-top-color:${primary};border-right-color:${bright};box-shadow:0 0 42px ${deep}, inset 0 0 42px ${deep};display:flex;flex-direction:column;align-items:center;justify-content:center}
        .temp{font-family:'Anton',sans-serif;font-size:122px;line-height:0.95;color:#fff;text-shadow:0 0 28px ${primary}}
        .lbl{font-size:24px;font-weight:700;letter-spacing:0.24em;color:${bright};margin-top:10px}
        .meta{font-size:28px;font-weight:700;letter-spacing:0.2em;color:rgba(230,235,245,0.78);text-align:center;line-height:1.6}
      </style></head><body>
        <div class="bg"></div><div class="grid"></div>
        <div class="ribbon r1"></div><div class="ribbon r2"></div>
        <div class="main">
          <div class="kicker"><span class="dot"></span>SWARM ENGINE // LIVE</div>
          <div class="brand">MOHIETH</div>
          <div class="sub">MOHEITH.TECH · 30 AGENTS</div>
        </div>
        <div class="side">
          <div class="gauge">
            <div class="temp">36°C</div>
            <div class="lbl">AIO CORE</div>
          </div>
          <div class="meta">112 BPM · SYNC<br>GPU 42°C · 60 FPS</div>
        </div>
      </body></html>`;
      await snap(page, path.join(OUT_DIR, `aio_panorama_${mode}.png`), 2160, 1080, html);
    }

    // 2. Crisp 75% Keyboard Keycap Legend Map (aligned 1:1 to exact keyboard X/Y extents!)
    // Matches build_pc_scene.py: kw=0.326m, kd=0.138m, u=0.01905m, x_start=-kw/2+0.013, y_start=-kd/2+0.018
    const kw = 0.326, kd = 0.138, u = 0.01905;
    const W = 2048, H = Math.round(W * (kd / kw)); // 2048 x 867
    const pxPerM = W / kw;
    const rows = [
      // r_i=5 (top row in +Y -> top of image y=0!)
      [5, [['ESC',1,1],['F1',1,0],['F2',1,0],['F3',1,0],['F4',1,0],['F5',1,0],['F6',1,0],['F7',1,0],['F8',1,0],['F9',1,0],['F10',1,0],['F11',1,0],['F12',1,0],['DEL',1,0]]],
      [4, [['~',1,0],['1',1,0],['2',1,0],['3',1,0],['4',1,0],['5',1,0],['6',1,0],['7',1,0],['8',1,0],['9',1,0],['0',1,0],['-',1,0],['=',1,0],['BKSP',2,1],['HOME',1,0]]],
      [3, [['TAB',1.5,0],['Q',1,0],['W',1,0],['E',1,0],['R',1,0],['T',1,0],['Y',1,0],['U',1,0],['I',1,0],['O',1,0],['P',1,0],['[',1,0],[']',1,0],['\\',1.5,0],['PGUP',1,0]]],
      [2, [['CAPS',1.75,0],['A',1,0],['S',1,0],['D',1,0],['F',1,0],['G',1,0],['H',1,0],['J',1,0],['K',1,0],['L',1,0],[';',1,0],["'",1,0],['ENTER',2.25,1],['PGDN',1,0]]],
      [1, [['SHIFT',2.25,0],['Z',1,0],['X',1,0],['C',1,0],['V',1,0],['B',1,0],['N',1,0],['M',1,0],[',',1,0],['.',1,0],['/',1,0],['SHIFT',1.75,0],['▲',1,1],['END',1,0]]],
      [0, [['CTRL',1.25,0],['WIN',1.25,0],['ALT',1.25,0],['—',6.25,0],['ALT',1,0],['FN',1,0],['CTRL',1,0],['◀',1,1],['▼',1,1],['▶',1,1]]],
    ];
    let keyDivs = '';
    const xStartM = -kw * 0.5 + 0.013;
    const yStartM = -kd * 0.5 + 0.018;
    for (const [r_i, keys] of rows) {
      let cxM = xStartM;
      const cyM = yStartM + r_i * u;
      for (const [label, wu, acc] of keys) {
        const kxM = cxM + wu * u * 0.5;
        const leftPx = (kxM + kw * 0.5) * pxPerM;
        // UV v=1 is +Y (top of PNG), v=0 is -Y (bottom of PNG)
        const topPx = (kd * 0.5 - cyM) * pxPerM;
        const boxW = (wu * u - 0.004) * pxPerM;
        const boxH = (u - 0.004) * pxPerM;
        const fs = label.length > 2 ? 22 : 30;
        keyDivs += `<div class="k ${acc ? 'acc' : ''}" style="left:${leftPx - boxW/2}px;top:${topPx - boxH/2}px;width:${boxW}px;height:${boxH}px;font-size:${fs}px">${label}</div>`;
        cxM += wu * u;
      }
    }
    const kbMaskHtml = `<!doctype html><html><head><style>${fontCss}
      *{box-sizing:border-box;margin:0;padding:0}
      body{width:${W}px;height:${H}px;background:#000;position:relative;overflow:hidden;font-family:'Inter',sans-serif}
      .k{position:absolute;display:flex;align-items:center;justify-content:center;color:#ffffff;font-weight:700;letter-spacing:0.04em;text-shadow:0 0 8px rgba(255,255,255,0.65)}
      .k.acc{color:#ffffff}
    </style></head><body>${keyDivs}</body></html>`;
    await snap(page, path.join(OUT_DIR, 'kb_legends_mask.png'), W, H, kbMaskHtml);
  } finally {
    await browser.close();
  }
})();
