#!/usr/bin/env node
/* tools/build-site.js — Production bundler for GitHub Pages (_site/ ONLY).
   Keeps readable css/*.css and js/*.js source files untouched in the repo.
   Produces content-hashed _site/assets/dist/styles.<hash>.css and _site/assets/dist/app.<hash>.js
   (CSS minified cleanly via tokenizer; JS minified cleanly via terser with toplevel preserved)
   so repeat visitors download 2 immutable cached bundles instead of 27 unbundled files,
   while index.html stays network-first (zero stale-CSS-next-to-fresh-HTML mismatch). */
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

(async () => {
  let html = fs.readFileSync(indexPath, 'utf8');
  const distDir = path.join(siteDir, 'assets', 'dist');
  fs.mkdirSync(distDir, { recursive: true });

  // 1. Bundle & minify local CSS stylesheets in exact cascade order
  const cssRe = /<link\s+rel="stylesheet"\s+href="(css\/[^"]+\.css)">\r?\n?/gi;
  const cssFiles = [];
  html = html.replace(cssRe, (m, rel) => {
    cssFiles.push(rel);
    return cssFiles.length === 1 ? '__BUNDLE_CSS_SLOT__\n' : '';
  });
  if (cssFiles.length) {
    const rawCss = cssFiles.map((rel) => {
      let c = fs.readFileSync(path.join(siteDir, rel), 'utf8');
      // css/*.css sits 1 level deep; assets/dist/*.css sits 2 levels deep -> rewrite ../assets/ to ../
      c = c.replace(/\.\.\/assets\//g, '../');
      return `/* ${rel} */\n${c}`;
    }).join('\n');
    const minCss = minifyCss(rawCss);
    const cssName = `styles.${hash8(minCss)}.css`;
    fs.writeFileSync(path.join(distDir, cssName), minCss, 'utf8');
    html = html.replace('__BUNDLE_CSS_SLOT__', `<link rel="stylesheet" href="assets/dist/${cssName}">`);
    console.log(`[build-site] CSS: ${cssFiles.length} files -> assets/dist/${cssName} (${(Buffer.byteLength(rawCss) / 1024).toFixed(1)} KB -> ${(Buffer.byteLength(minCss) / 1024).toFixed(1)} KB)`);
  }

  // 2. Bundle & minify local deferred JS in exact execution order (preserving classic top-level lexical scope)
  const jsRe = /<script\s+src="((?:assets\/vendor|js)\/[^"]+\.js)"\s+defer><\/script>\r?\n?/gi;
  const jsFiles = [];
  html = html.replace(jsRe, (m, rel) => {
    jsFiles.push(rel);
    return jsFiles.length === 1 ? '__BUNDLE_JS_SLOT__\n' : '';
  });
  if (jsFiles.length) {
    const rawJs = jsFiles.map((rel) => {
      const src = fs.readFileSync(path.join(siteDir, rel), 'utf8');
      return `/* ${rel} */\n${src}\n;`;
    }).join('\n');

    let finalJs = rawJs;
    let terser = null;
    try { terser = require('terser'); } catch (e) {}
    if (terser) {
      const res = await terser.minify(rawJs, {
        ecma: 2020,
        compress: { passes: 1 },
        mangle: { toplevel: false },
        format: { comments: false }
      });
      if (!res || !res.code) throw new Error('[build-site] terser returned empty output');
      finalJs = res.code;
    } else if (process.env.CI || process.env.GITHUB_ACTIONS) {
      throw new Error('[build-site] terser is required in CI — run npm ci before build-site.js');
    } else {
      console.warn('[build-site] terser not found; emitting unminified JS bundle');
    }

    const jsName = `app.${hash8(finalJs)}.js`;
    fs.writeFileSync(path.join(distDir, jsName), finalJs, 'utf8');
    html = html.replace('__BUNDLE_JS_SLOT__', `<script src="assets/dist/${jsName}" defer></script>`);
    console.log(`[build-site] JS:  ${jsFiles.length} files -> assets/dist/${jsName} (${(Buffer.byteLength(rawJs) / 1024).toFixed(1)} KB -> ${(Buffer.byteLength(finalJs) / 1024).toFixed(1)} KB)`);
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
