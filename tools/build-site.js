#!/usr/bin/env node
/* tools/build-site.js — Production bundler & code-splitter for GitHub Pages (_site/ ONLY).
   Keeps readable css/*.css and js/*.js source files untouched in the repo.
   Produces:
   1. Inline critical above-the-fold CSS (<style>) so FCP/LCP have 0 render-blocking CSS requests.
   2. Content-hashed non-blocking below-the-fold CSS (rest.<hash>.css via media="print" swap) +
      pointer-gated hover.<hash>.css (skipped on touch mobile) + lazy swarm/terminal CSS chunks.
   3. Code-split content-hashed JS: lean core.<hash>.js (deferred) + 6 lazy feature chunks
      (swarm, lenis, terminal, gamepreview, gallery, sound) registered in <meta name="app-chunks">.
   4. Strict LF-normalized SHA-256 CSP script-src (zero 'unsafe-inline'). */
'use strict';
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const siteDir = path.resolve(process.argv[2] || '_site');
const indexPath = path.join(siteDir, 'index.html');
if (!fs.existsSync(indexPath)) {
  console.error('[build-site] missing:', indexPath);
  process.exit(1);
}

function minifyCss(css) {
  // Single-pass tokenizer: strips comments ONLY outside url()/strings so apostrophes in comments never swallow rules,
  // and preserves whitespace before ':' so descendant pseudo-selectors (e.g. ".nav :focus-visible") stay valid.
  const kept = [];
  const token = (s) => { const i = kept.push(s) - 1; return `\x00K${i}\x00`; };
  let out = css.replace(/\/\*[\s\S]*?\*\/|url\(\s*(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^)]*)\s*\)|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'/gi, (m) => {
    if (m.startsWith('/*')) return '';
    return token(m);
  });
  out = out
    .replace(/\s+/g, ' ')
    .replace(/\s*([{}:;,>~])\s*/g, (m, ch) => (ch === ':' ? (m[0] === ' ' ? ' :' : ':') : ch))
    .replace(/;}/g, '}')
    .trim();
  // Spaces around +/- inside calc() stay intact because +/- are untouched
  out = out.replace(/\x00K(\d+)\x00/g, (_, i) => kept[+i]);
  return out;
}

const hash8 = (str) => crypto.createHash('sha256').update(str).digest('hex').slice(0, 8);
const readSite = (rel) => fs.readFileSync(path.join(siteDir, rel), 'utf8');

async function minifyJs(rawJs, terser) {
  if (!terser) return rawJs;
  const res = await terser.minify(rawJs, {
    ecma: 2020,
    compress: { passes: 2 },
    mangle: { toplevel: false },
    format: { comments: false }
  });
  if (!res || !res.code) throw new Error('[build-site] terser returned empty output');
  return res.code;
}

function splitLayoutCss(layoutRaw) {
  const lines = layoutRaw.split(/\r?\n/);
  // Always split on exact selector/rule lines (never inside a multi-line /* ... */ comment banner).
  const idxWork = lines.findIndex((l) => l.startsWith('.work__bar'));
  const idxResp = lines.findIndex((l) => l.startsWith('@media (min-width: 1680px)'));
  const idxHard = lines.findIndex((l) => l.startsWith('#proof { content-visibility: auto;'));
  const idxProofReset = lines.findIndex((l, i) => i > idxHard && l.startsWith('.proof > *'));
  const idxAura = lines.findIndex((l) => l.startsWith('@keyframes heroAuraBreath'));
  const idxRef = lines.findIndex((l, i) => i > idxAura && l.startsWith('@media (max-width: 1280px)'));
  const idxNav1180 = lines.findIndex((l, i) => i > idxAura && l.startsWith('@media (max-width: 1180px)'));
  const idxNav1100 = lines.findIndex((l, i) => i > idxNav1180 && l.startsWith('@media (max-width: 1100px)'));

  if (idxWork < 0 || idxResp < 0 || idxHard < 0 || idxProofReset < 0 || idxAura < 0 || idxRef < 0 || idxNav1180 < 0 || idxNav1100 < 0) {
    throw new Error('[build-site] layout.css section markers changed; cannot safely split critical CSS');
  }

  // Also strip any trailing banner comment lines right before idxWork / idxHard / idxRef cleanly via full-string minifyCss.
  const criticalLayout = [
    lines.slice(0, idxWork).join('\n'),
    '.hero__role .line{display:block;position:relative;overflow:hidden;vertical-align:bottom}',
    lines.slice(idxResp, idxHard).join('\n'),
    lines.slice(idxHard, idxProofReset).join('\n'),
    lines.slice(idxAura, idxRef).join('\n'),
    lines.slice(idxNav1180, idxNav1100).join('\n')
  ].join('\n');

  // Keep .work__bar..end in exact original order inside rest.css so every below-the-fold responsive rule overrides base rules identically.
  const restLayout = lines.slice(idxWork).join('\n');
  return { criticalLayout, restLayout };
}

(async () => {
  let html = fs.readFileSync(indexPath, 'utf8');
  const distDir = path.join(siteDir, 'assets', 'dist');
  fs.mkdirSync(distDir, { recursive: true });

  const chunks = {};

  // 1. Critical inline CSS + split non-blocking / media-gated / lazy CSS chunks
  const cssRe = /<link\s+rel="stylesheet"\s+href="(css\/[^"]+\.css)">\r?\n?/gi;
  const cssFiles = [];
  html = html.replace(cssRe, (m, rel) => {
    cssFiles.push(rel);
    return cssFiles.length === 1 ? '__BUNDLE_CSS_SLOT__\n' : '';
  });

  if (cssFiles.length) {
    const rewriteForInline = (c) => c.replace(/\.\.\/assets\//g, 'assets/');
    const rewriteForDist = (c) => c.replace(/\.\.\/assets\//g, '../');

    const { criticalLayout, restLayout } = splitLayoutCss(readSite('css/layout.css'));
    const swarmGate =
      'html.is-building [data-layer]:not(.is-built){visibility:hidden}' +
      'html.is-building [data-layer].is-built{visibility:visible}' +
      'html.is-building{--sw-speed:1;scrollbar-width:none;-ms-overflow-style:none}' +
      'html.is-building::-webkit-scrollbar{display:none}' +
      'html.is-building body{overflow-x:hidden;user-select:none;-webkit-user-select:none;overscroll-behavior:none}' +
      '#swarm-root,#sw-hud{display:none}';

    const criticalRaw = [
      readSite('css/fonts.css'),
      readSite('css/tokens.css'),
      readSite('css/base.css'),
      criticalLayout,
      swarmGate
    ].map(rewriteForInline).join('\n');
    const criticalMin = minifyCss(criticalRaw);

    const restRaw = [restLayout, readSite('css/components.css')].map(rewriteForDist).join('\n');
    const restMin = minifyCss(restRaw);
    for (const [label, css] of [['critical', criticalMin], ['rest', restMin]]) {
      if (css.includes('/*') || css.includes('*/')) {
        throw new Error(`[build-site] unclosed/orphaned CSS comment detected in ${label} bundle`);
      }
    }
    const restName = `rest.${hash8(restMin)}.css`;
    fs.writeFileSync(path.join(distDir, restName), restMin, 'utf8');

    const hoverMin = minifyCss(rewriteForDist(readSite('css/hover.css')));
    const hoverName = `hover.${hash8(hoverMin)}.css`;
    fs.writeFileSync(path.join(distDir, hoverName), hoverMin, 'utf8');
    chunks.hover = { css: `assets/dist/${hoverName}` };

    const swarmCssMin = minifyCss(rewriteForDist(readSite('css/swarm.css')));
    const swarmCssName = `swarm.${hash8(swarmCssMin)}.css`;
    fs.writeFileSync(path.join(distDir, swarmCssName), swarmCssMin, 'utf8');
    chunks.swarm = { css: `assets/dist/${swarmCssName}` };

    const termCssMin = minifyCss(rewriteForDist(readSite('css/terminal.css')));
    const termCssName = `terminal.${hash8(termCssMin)}.css`;
    fs.writeFileSync(path.join(distDir, termCssName), termCssMin, 'utf8');
    chunks.terminal = { css: `assets/dist/${termCssName}` };

    const cssMarkup = [
      `<style>${criticalMin}</style>`,
      `<link id="restCss" rel="stylesheet" href="assets/dist/${restName}" media="print">`,
      `<noscript><link rel="stylesheet" href="assets/dist/${restName}"><link rel="stylesheet" href="assets/dist/${hoverName}" media="(hover: hover) and (pointer: fine)"></noscript>`
    ].join('\n');

    html = html.replace('__BUNDLE_CSS_SLOT__', cssMarkup);
    console.log(
      `[build-site] CSS: inline critical ${(Buffer.byteLength(criticalMin) / 1024).toFixed(1)} KB | ` +
      `rest ${restName} ${(Buffer.byteLength(restMin) / 1024).toFixed(1)} KB | ` +
      `hover ${hoverName} ${(Buffer.byteLength(hoverMin) / 1024).toFixed(1)} KB | ` +
      `lazy swarm ${(Buffer.byteLength(swarmCssMin) / 1024).toFixed(1)} KB, terminal ${(Buffer.byteLength(termCssMin) / 1024).toFixed(1)} KB`
    );
  }

  // 2. Code-split & minify local deferred JS (lean core + 6 lazy feature chunks)
  const LAZY_MAP = {
    'assets/vendor/lenis.min.js': 'lenis',
    'js/swarm/swarm.js': 'swarm',
    'js/swarm/hud.js': 'swarm',
    'js/features/gallery.js': 'gallery',
    'js/features/gamepreview.js': 'gamepreview',
    'js/features/sound.js': 'sound',
    'js/features/terminal.js': 'terminal'
  };

  const jsRe = /<script\s+src="((?:assets\/vendor|js)\/[^"]+\.js)"\s+defer><\/script>\r?\n?/gi;
  const jsFiles = [];
  html = html.replace(jsRe, (m, rel) => {
    jsFiles.push(rel);
    return jsFiles.length === 1 ? '__BUNDLE_JS_SLOT__\n' : '';
  });

  if (jsFiles.length) {
    let terser = null;
    try { terser = require('terser'); } catch (e) {}
    if (!terser && (process.env.CI || process.env.GITHUB_ACTIONS)) {
      throw new Error('[build-site] terser is required in CI — run npm ci before build-site.js');
    }
    if (!terser) console.warn('[build-site] terser not found; emitting unminified JS bundles');

    const coreFiles = [];
    const lazyGroups = {};
    for (const rel of jsFiles) {
      const group = LAZY_MAP[rel];
      if (group) (lazyGroups[group] = lazyGroups[group] || []).push(rel);
      else coreFiles.push(rel);
    }

    const bundleFiles = async (prefix, files) => {
      const raw = files.map((rel) => `/* ${rel} */\n${readSite(rel)}\n;`).join('\n');
      const min = await minifyJs(raw, terser);
      const name = `${prefix}.${hash8(min)}.js`;
      fs.writeFileSync(path.join(distDir, name), min, 'utf8');
      return { name, rawKB: (Buffer.byteLength(raw) / 1024).toFixed(1), minKB: (Buffer.byteLength(min) / 1024).toFixed(1) };
    };

    const core = await bundleFiles('core', coreFiles);
    html = html.replace('__BUNDLE_JS_SLOT__', `<script src="assets/dist/${core.name}" defer></script>`);
    console.log(`[build-site] JS core: ${coreFiles.length} files -> assets/dist/${core.name} (${core.rawKB} KB -> ${core.minKB} KB)`);

    for (const [group, files] of Object.entries(lazyGroups)) {
      const res = await bundleFiles(group, files);
      chunks[group] = Object.assign(chunks[group] || {}, { js: `assets/dist/${res.name}` });
      console.log(`[build-site] JS lazy[${group}]: ${files.length} file(s) -> assets/dist/${res.name} (${res.rawKB} KB -> ${res.minKB} KB)`);
    }

    const chunkMeta = `<meta name="app-chunks" content='${JSON.stringify(chunks)}'>`;
    html = html.replace('</head>', `${chunkMeta}\n</head>`);
  }

  // 3. Tighten CSP script-src in built _site/index.html: replace 'unsafe-inline' with exact SHA-256 hash of inline boot script
  // HTML5 parser normalizes CRLF/CR -> LF before CSP hashing, so normalize here for Windows & Linux parity.
  const inlineRe = /<script>([\s\S]*?)<\/script>/gi;
  const hashes = [];
  let im;
  while ((im = inlineRe.exec(html)) !== null) {
    const normalized = im[1].replace(/\r\n?/g, '\n');
    hashes.push(`'sha256-${crypto.createHash('sha256').update(normalized, 'utf8').digest('base64')}'`);
  }
  if (hashes.length) {
    html = html.replace(
      /(script-src\s+'self')\s+'unsafe-inline'/i,
      `$1 ${hashes.join(' ')}`
    );
    console.log(`[build-site] CSP: script-src hardened with ${hashes.length} SHA-256 hash(es) (no 'unsafe-inline')`);
  }

  fs.writeFileSync(indexPath, html, 'utf8');
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
