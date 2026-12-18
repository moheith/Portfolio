#!/usr/bin/env node
/* tools/fetch-live-stats.js — Fetches live public stats for Mohieth from GitHub,
   Hugging Face, and Ollama, and writes them to assets/live-stats.json (or a custom path).
   Gracefully keeps prior values if any upstream service is unreachable. */
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const OUT = process.argv[2] ? path.resolve(process.argv[2]) : path.join(ROOT, 'assets', 'live-stats.json');
const FALLBACK = path.join(ROOT, 'assets', 'live-stats.json');

function parseNum(val) {
  const s = String(val || '').trim().toUpperCase().replace(/[,+]/g, '');
  const m = s.match(/^([\d.]+)\s*([KMB])?$/);
  if (!m) return NaN;
  const n = parseFloat(m[1]);
  if (m[2] === 'K') return Math.round(n * 1000);
  if (m[2] === 'M') return Math.round(n * 1000000);
  if (m[2] === 'B') return Math.round(n * 1000000000);
  return Math.round(n);
}

async function fetchText(url, headers = {}) {
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), 12000);
  try {
    const res = await fetch(url, {
      signal: ctrl.signal,
      headers: { 'User-Agent': 'moheith-portfolio-live-stats/1.0', ...headers }
    });
    return { ok: res.ok, status: res.status, headers: res.headers, text: await res.text() };
  } finally {
    clearTimeout(t);
  }
}

(async () => {
  let prev = {
    githubRepos: 16,
    studioCommits: 125,
    hfModels: 8,
    hfDownloads30d: 2417,
    hfDownloadsAllTime: 15188,
    ollamaPulls: 817
  };
  for (const p of [OUT, FALLBACK]) {
    try {
      if (fs.existsSync(p)) { prev = { ...prev, ...JSON.parse(fs.readFileSync(p, 'utf8')) }; break; }
    } catch (e) {}
  }

  const next = { ...prev, updatedAt: new Date().toISOString() };
  const ghHeaders = { Accept: 'application/vnd.github+json' };
  if (process.env.GITHUB_TOKEN) ghHeaders.Authorization = `Bearer ${process.env.GITHUB_TOKEN}`;

  try {
    const r = await fetchText('https://api.github.com/users/moheith', ghHeaders);
    if (r.ok) {
      const u = JSON.parse(r.text);
      if (typeof u.public_repos === 'number') next.githubRepos = u.public_repos;
    }
  } catch (e) { console.warn('[live-stats] GitHub user failed:', e.message); }

  try {
    const r = await fetchText('https://api.github.com/repos/moheith/Studio/commits?per_page=1', ghHeaders);
    if (r.ok) {
      const link = r.headers.get('link') || '';
      const m = link.match(/[?&]page=(\d+)>;\s*rel="last"/);
      const commits = m ? parseInt(m[1], 10) : JSON.parse(r.text).length;
      if (Number.isFinite(commits) && commits > 0) next.studioCommits = commits;
    }
  } catch (e) { console.warn('[live-stats] Studio commits failed:', e.message); }

  try {
    const r = await fetchText('https://huggingface.co/api/models?author=moheith&expand[]=downloads&expand[]=downloadsAllTime&expand[]=likes');
    if (r.ok) {
      const models = JSON.parse(r.text);
      if (Array.isArray(models) && models.length > 0) {
        next.hfModels = models.length;
        next.hfDownloads30d = models.reduce((s, m) => s + (m.downloads || 0), 0);
        next.hfDownloadsAllTime = models.reduce((s, m) => s + (m.downloadsAllTime || m.downloads || 0), 0);
      }
    }
  } catch (e) { console.warn('[live-stats] Hugging Face failed:', e.message); }

  try {
    const r = await fetchText('https://ollama.com/moheith', { Accept: 'text/html' });
    if (r.ok) {
      const pulls = [
        ...[...r.text.matchAll(/<span[^>]*>\s*([\d.,]+[KMB]?)\s*<\/span>\s*<span[^>]*>(?:&nbsp;|\s)*Pulls<\/span>/gi)].map(m => m[1]),
        ...[...r.text.matchAll(/x-test-pull-count[^>]*>\s*([^<\s]+)\s*</gi)].map(m => m[1])
      ];
      const total = pulls.reduce((s, v) => s + (parseNum(v) || 0), 0);
      if (total > 0) next.ollamaPulls = total;
    }
  } catch (e) { console.warn('[live-stats] Ollama failed:', e.message); }

  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  fs.writeFileSync(OUT, JSON.stringify(next, null, 2) + '\n', 'utf8');
  console.log('Wrote live stats ->', OUT, JSON.stringify(next));
})();
