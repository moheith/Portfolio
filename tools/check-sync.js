#!/usr/bin/env node
/* tools/check-sync.js — Verifies:
   1. Local consistency between js/core/content.js, portfolio.json, index.html (JSON-LD),
      index.html.md, llms.txt, llms-full.txt, feed.xml, and sitemap.xml (all files/images exist).
   2. Live external stats for Mohieth across GitHub (repos + Yulya Studio commits),
      Hugging Face (models + downloads), and Ollama (models + pulls).

   Usage:
     node tools/check-sync.js            # local sync + live stats verification
     node tools/check-sync.js --offline  # local sync checks only (no network)
     node tools/check-sync.js --strict   # exit non-zero if live stats drifted from site snapshot
*/
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const args = new Set(process.argv.slice(2));
const OFFLINE = args.has('--offline');
const STRICT = args.has('--strict');

let localFails = 0;
let liveDrifts = 0;

const ok = (cond, label, detail = '') => {
  console.log(`${cond ? 'PASS' : 'FAIL'}  ${label}${detail ? ' — ' + detail : ''}`);
  if (!cond) localFails++;
};

const warn = (label, detail) => {
  console.log(`DRIFT ${label} — ${detail}`);
  liveDrifts++;
};

const read = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');

function parseNum(val) {
  const s = String(val || '').trim().toUpperCase().replace(/[,+]/g, '');
  const m = s.match(/^([\d.]+)\s*([KM])?$/);
  if (!m) return NaN;
  const n = parseFloat(m[1]);
  if (m[2] === 'K') return Math.round(n * 1000);
  if (m[2] === 'M') return Math.round(n * 1000000);
  return Math.round(n);
}

async function fetchText(url, headers = {}) {
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), 12000);
  try {
    const res = await fetch(url, {
      signal: ctrl.signal,
      headers: { 'User-Agent': 'moheith-portfolio-sync-checker/1.0', ...headers }
    });
    const text = await res.text();
    return { ok: res.ok, status: res.status, headers: res.headers, text };
  } finally {
    clearTimeout(t);
  }
}

async function checkLocal() {
  console.log('=== 1. LOCAL CONTENT, SEO & AI DISCOVERY SYNC ===');
  const CONTENT = require(path.join(ROOT, 'js', 'core', 'content.js'));
  const pj = JSON.parse(read('portfolio.json'));
  const html = read('index.html');
  const md = read('index.html.md');
  const llms = read('llms.txt');
  const llmsFull = read('llms-full.txt');
  const sitemap = read('sitemap.xml');
  const feed = read('feed.xml');

  // Project parity across js/core/content.js, portfolio.json, JSON-LD
  const slugs = CONTENT.projects.map(p => p.slug);
  const pjSlugs = pj.projects.map(p => p.slug);
  ok(JSON.stringify(slugs) === JSON.stringify(pjSlugs),
    'portfolio.json project slugs match js/core/content.js', `${slugs.length} projects`);

  const ldMatch = html.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/);
  let ld = null;
  try { ld = JSON.parse(ldMatch[1]); } catch (e) {}
  ok(!!ld && Array.isArray(ld['@graph']), 'index.html JSON-LD parses cleanly');
  if (ld) {
    const itemList = ld['@graph'].find(g => g['@type'] === 'ItemList');
    ok(itemList && itemList.itemListElement.length === slugs.length,
      'JSON-LD ItemList count matches js/core/content.js', `${itemList ? itemList.itemListElement.length : 0}/${slugs.length}`);
  }

  // Verify every project image referenced in js/core/content.js exists on disk
  const missingProjectImgs = [];
  for (const p of CONTENT.projects) {
    for (const rel of [p.img, p.preview, ...(p.shots || []).flatMap(s => [s.src, s.thumb])].filter(Boolean)) {
      if (!fs.existsSync(path.join(ROOT, rel))) missingProjectImgs.push(rel);
    }
  }
  ok(missingProjectImgs.length === 0, 'all project & gallery images exist on disk',
    missingProjectImgs.length ? missingProjectImgs.join(', ') : '0 missing');

  // Verify every <loc> and <image:loc> in sitemap.xml exists on disk
  const locs = [...sitemap.matchAll(/<(?:image:)?loc>(.*?)<\/(?:image:)?loc>/g)].map(m => m[1]);
  const missingSitemap = [];
  for (const u of locs) {
    const rel = u.replace(/^https:\/\/moheith\.tech\/?/, '') || 'index.html';
    if (!fs.existsSync(path.join(ROOT, rel))) missingSitemap.push(rel);
  }
  ok(missingSitemap.length === 0, `all ${locs.length} sitemap.xml URLs & images exist on disk`,
    missingSitemap.length ? missingSitemap.join(', ') : '0 missing');

  // Verify core discovery files exist and reference canonical domain + key projects
  const requiredFiles = [
    'robots.txt', 'sitemap.xml', 'index.html.md', 'llms.txt', 'llms-full.txt',
    'portfolio.json', 'feed.xml', 'ai.txt', 'humans.txt', '.well-known/security.txt',
    'assets/Mayura-CV.pdf', 'CNAME'
  ];
  const missingFiles = requiredFiles.filter(f => !fs.existsSync(path.join(ROOT, f)));
  ok(missingFiles.length === 0, 'all discovery, SEO, CV & CNAME files present',
    missingFiles.length ? missingFiles.join(', ') : `${requiredFiles.length}/${requiredFiles.length}`);

  // Verify major projects appear in index.html.md, llms.txt, llms-full.txt, feed.xml
  const flagship = ['YULYA', 'Yulya Studio', 'LEARNEXA 2.0', 'Yulya Models'];
  for (const [name, txt] of [['index.html.md', md], ['llms.txt', llms], ['llms-full.txt', llmsFull], ['feed.xml', feed]]) {
    const miss = flagship.filter(k => !txt.toLowerCase().includes(k.toLowerCase()));
    ok(miss.length === 0, `${name} includes all flagship projects`, miss.join(', '));
  }

  return { CONTENT, pj };
}

async function checkLive({ CONTENT, pj }) {
  console.log('\n=== 2. LIVE STATS VERIFICATION (GitHub · Hugging Face · Ollama) ===');
  const hlVal = (exactUrl) => {
    const row = CONTENT.highlights.find(h => (h[4] || '').replace(/\/$/, '') === exactUrl.replace(/\/$/, ''));
    return row ? row[2] : null;
  };
  const siteRepos = parseNum(hlVal('https://github.com/moheith'));
  const siteCommits = parseNum(hlVal('https://github.com/moheith/Studio'));
  const siteHfModels = parseNum(hlVal('https://huggingface.co/moheith'));
  const siteOllamaPulls = parseNum(hlVal('https://ollama.com/moheith'));

  // 2A. GitHub public repos
  try {
    const r = await fetchText('https://api.github.com/users/moheith', { Accept: 'application/vnd.github+json' });
    if (r.ok) {
      const u = JSON.parse(r.text);
      const liveRepos = u.public_repos;
      if (liveRepos === siteRepos) {
        console.log(`SYNC  GitHub public repos: site=${siteRepos}, live=${liveRepos} (followers=${u.followers})`);
      } else {
        warn('GitHub public repos', `site=${siteRepos} (content.js/portfolio.json=${pj.profile.stats.githubPublicRepos}), live=${liveRepos}`);
      }
    } else {
      console.log(`SKIP  GitHub user API returned HTTP ${r.status}`);
    }
  } catch (e) {
    console.log(`SKIP  GitHub user API unreachable (${e.message})`);
  }

  // 2B. GitHub Yulya Studio total commits via Link: rel="last"
  try {
    const r = await fetchText('https://api.github.com/repos/moheith/Studio/commits?per_page=1', { Accept: 'application/vnd.github+json' });
    if (r.ok) {
      const link = r.headers.get('link') || '';
      const m = link.match(/[?&]page=(\d+)>;\s*rel="last"/);
      const liveCommits = m ? parseInt(m[1], 10) : JSON.parse(r.text).length;
      if (liveCommits === siteCommits) {
        console.log(`SYNC  Yulya Studio commits: site=${siteCommits}, live=${liveCommits}`);
      } else {
        warn('Yulya Studio commits', `site=${siteCommits}, live=${liveCommits}`);
      }
    } else {
      console.log(`SKIP  GitHub Studio commits API returned HTTP ${r.status}`);
    }
  } catch (e) {
    console.log(`SKIP  GitHub Studio commits API unreachable (${e.message})`);
  }

  // 2C. Hugging Face models + 30d & all-time downloads
  try {
    const r = await fetchText('https://huggingface.co/api/models?author=moheith&expand[]=downloads&expand[]=downloadsAllTime&expand[]=likes');
    if (r.ok) {
      const models = JSON.parse(r.text);
      const liveCount = models.length;
      const dl30 = models.reduce((s, m) => s + (m.downloads || 0), 0);
      const dlAll = models.reduce((s, m) => s + (m.downloadsAllTime || m.downloads || 0), 0);
      const likes = models.reduce((s, m) => s + (m.likes || 0), 0);
      if (liveCount === siteHfModels) {
        console.log(`SYNC  Hugging Face models: site=${siteHfModels}, live=${liveCount} | 30d downloads=${dl30.toLocaleString()}, all-time downloads=${dlAll.toLocaleString()}, likes=${likes}`);
      } else {
        warn('Hugging Face models', `site=${siteHfModels}, live=${liveCount} | 30d downloads=${dl30.toLocaleString()}, all-time downloads=${dlAll.toLocaleString()}`);
      }
      for (const m of models) {
        console.log(`      - ${m.id}: 30d=${(m.downloads || 0).toLocaleString()}, allTime=${m.downloadsAllTime != null ? m.downloadsAllTime.toLocaleString() : 'n/a'}, likes=${m.likes || 0}`);
      }
    } else {
      console.log(`SKIP  Hugging Face API returned HTTP ${r.status}`);
    }
  } catch (e) {
    console.log(`SKIP  Hugging Face API unreachable (${e.message})`);
  }

  // 2D. Ollama profile pulls
  try {
    const r = await fetchText('https://ollama.com/moheith', { Accept: 'text/html' });
    if (r.ok) {
      const pullMatches = [
        ...[...r.text.matchAll(/<span[^>]*>\s*([\d.,]+[KMB]?)\s*<\/span>\s*<span[^>]*>(?:&nbsp;|\s)*Pulls<\/span>/gi)].map(m => m[1]),
        ...[...r.text.matchAll(/x-test-pull-count[^>]*>\s*([^<\s]+)\s*</gi)].map(m => m[1])
      ];
      const modelMatches = [...r.text.matchAll(/href="\/moheith\/([^"/?#]+)"/gi)].map(m => m[1]);
      const uniqueModels = [...new Set(modelMatches)];
      const totalPulls = pullMatches.reduce((s, v) => s + (parseNum(v) || 0), 0);
      if (pullMatches.length > 0) {
        if (totalPulls === siteOllamaPulls) {
          console.log(`SYNC  Ollama pulls: site=${siteOllamaPulls}+, live=${totalPulls.toLocaleString()} across ${pullMatches.length} model(s) [${uniqueModels.join(', ')}]`);
        } else {
          warn('Ollama pulls', `site=${siteOllamaPulls}+, live=${totalPulls.toLocaleString()} across ${pullMatches.length} model(s) [${uniqueModels.join(', ')}]`);
        }
      } else {
        console.log(`INFO  Ollama profile HTTP 200 (models found: ${uniqueModels.join(', ') || 'none parsed'})`);
      }
    } else {
      console.log(`SKIP  Ollama profile returned HTTP ${r.status}`);
    }
  } catch (e) {
    console.log(`SKIP  Ollama profile unreachable (${e.message})`);
  }
}

(async () => {
  const data = await checkLocal();
  if (!OFFLINE) await checkLive(data);
  console.log(`\nSummary: localFails=${localFails}, liveDrifts=${liveDrifts}`);
  const exitBad = localFails > 0 || (STRICT && liveDrifts > 0);
  process.exit(exitBad ? 1 : 0);
})();
