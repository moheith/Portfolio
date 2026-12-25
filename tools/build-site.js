#!/usr/bin/env node
/* tools/build-site.js — Zero-dependency production bundler for GitHub Pages (_site/ ONLY).
   Keeps readable css/*.css and js/*.js source files untouched in the repo.
   Produces content-hashed _site/assets/dist/styles.<hash>.css and _site/assets/dist/app.<hash>.js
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

// 2. Bundle local deferred JS in exact execution order (preserving classic top-level lexical scope)
const jsRe = /<script\s+src="((?:assets\/vendor|js)\/[^"]+\.js)"\s+defer><\/script>\r?\n?/gi;
const jsFiles = [];
html = html.replace(jsRe, (m, rel) => {
  jsFiles.push(rel);
  return jsFiles.length === 1 ? '__BUNDLE_JS_SLOT__\n' : '';
});
if (jsFiles.length) {
  const bundledJs = jsFiles.map((rel) => {
    const src = fs.readFileSync(path.join(siteDir, rel), 'utf8');
    return `/* ${rel} */\n${src}\n;`;
  }).join('\n');
  const jsName = `app.${hash8(bundledJs)}.js`;
  fs.writeFileSync(path.join(distDir, jsName), bundledJs, 'utf8');
  html = html.replace('__BUNDLE_JS_SLOT__', `<script src="assets/dist/${jsName}" defer></script>`);
  console.log(`[build-site] JS:  ${jsFiles.length} files -> assets/dist/${jsName} (${(Buffer.byteLength(bundledJs) / 1024).toFixed(1)} KB)`);
}

fs.writeFileSync(indexPath, html, 'utf8');
