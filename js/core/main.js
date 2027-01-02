/* js/main.js — boot order + CSP-safe lazy chunk loader + swarm integration. Every module call is guarded, so a missing/failed module can never leave the page invisible. */
(() => {
  'use strict';
  const html = document.documentElement;
  const q = new URLSearchParams(location.search);
  const call = (obj, fn, ...args) => { try { const o = window[obj]; if (o && typeof o[fn] === 'function') return o[fn](...args); } catch (e) { console.error(`[${obj}.${fn}]`, e); } };
  const small = () => matchMedia('(max-width: 640px)').matches;

  /* CSP-safe lazy chunk loader reading content-hashed assets from <meta name="app-chunks">.
     In raw unbuilt source mode (no meta tag), all files are already loaded and load() resolves immediately. */
  const AppLoader = (() => {
    let map = {};
    try {
      const m = document.querySelector('meta[name="app-chunks"]');
      if (m && m.content) map = JSON.parse(m.content);
    } catch (e) {}
    const cache = Object.create(null);
    const loadCss = (href) => new Promise((res) => {
      if (document.querySelector(`link[href="${href}"]`)) { res(); return; }
      const l = document.createElement('link');
      l.rel = 'stylesheet';
      l.href = href;
      l.onload = l.onerror = () => res();
      document.head.appendChild(l);
    });
    const loadJs = (src) => new Promise((res) => {
      const s = document.createElement('script');
      s.src = src;
      s.async = false;
      s.onload = s.onerror = () => res();
      document.head.appendChild(s);
    });
    return {
      has: (name) => !!map[name],
      load: (name) => {
        if (!map[name]) return Promise.resolve();
        if (cache[name]) return cache[name];
        const cfg = map[name];
        const tasks = [];
        if (cfg.css) tasks.push(loadCss(cfg.css));
        if (cfg.js) tasks.push(loadJs(cfg.js));
        cache[name] = Promise.all(tasks).then(() => {});
        return cache[name];
      }
    };
  })();
  window.AppLoader = AppLoader;

  /* deep links (#proof, #work/yulya, ?work=yulya, ?section=about …), AI/search crawlers, and headless browsers skip the intro so visitors and AIs land straight on full content; ?swarm=off also skips; ?swarmForce or ?swarmSpeed forces it */
  const forceSwarm = () => (q.has('swarmForce') || q.has('swarmSpeed')) && q.get('swarm') !== 'off';
  const isBotOrAI = () => !forceSwarm() && (
    window.__isBotOrAI === true ||
    html.getAttribute('data-bot') === 'true' ||
    navigator.webdriver === true ||
    /bot|crawl|spider|slurp|mediapartners|adsbot|lighthouse|pagespeed|chrome-lighthouse|gtmetrix|pingdom|headless|phantomjs|puppeteer|playwright|selenium|webdriver|gptbot|chatgpt|oai-searchbot|oai-adsbot|claudebot|claude-user|claude-searchbot|claude-web|anthropic|perplexity|google-extended|googleother|google-cloudvertexbot|google-inspectiontool|google-agent|gemini|applebot|amazonbot|novaact|meta-external|meta-webindexer|facebookexternalhit|facebookbot|twitterbot|linkedinbot|discordbot|whatsapp|telegrambot|slackbot|pinterestbot|redditbot|bytespider|tiktokspider|cohere|diffbot|ccbot|youbot|duckassist|duckduckbot|mistralai|deepseek|firecrawl|jina|exabot|ai2bot|petalbot|yandex|baidu|bingpreview|bingbot|sogou|seznam|yeti|qwantify|ia_archiver|archive\.org|kagibot|phindbot|timpibot|semrush|ahrefs|mj12bot|dotbot|rogerbot|scrapy|apify|browserbase|stagehand|operator|comet|curl|wget|python-requests|httpx|node-fetch|undici|go-http-client/i.test(navigator.userAgent || '')
  );
  const skipIntro = () => isBotOrAI() || html.getAttribute('data-motion') === 'off' || q.get('swarm') === 'off' ||
    (!!location.hash && !['#', '#home'].includes(location.hash) && !q.has('swarmForce')) ||
    q.has('work') || q.has('project') || q.has('section');
  let introHow = null;
  let swarmWired = false;

  /* runs exactly once when the intro is finished ('live'), aborted ('abort'), skipped ('skip') or bypassed for AI/bots ('bot') */
  function afterIntro(how) {
    if (introHow) return; introHow = how;
    html.classList.remove('is-building'); html.classList.add('is-ready');
    if (how !== 'bot') {
      call('Scroll', 'start');                     // Lenis start (it was stopped during the intro)
      call('SiteCursor', 'enable');                // custom red cursor + magnetic buttons
    }
    call('Hero', 'afterIntro', how);               // mouse parallax + spotlight
    call('Marquee', 'init');                       // clones the logo row ONLY now, then starts the infinite scroll
    call('Reveals', (how === 'live' || how === 'bot') ? 'initQuiet' : 'init');  // never hide content from live finishers or AI/crawlers
    call('Extras', 'afterIntro', how);             // live stats, idle companions, clock, command palette hint
    window.dispatchEvent(new CustomEvent('portfolio:ready', { detail: { how } }));
    const sec = q.get('section');
    if (sec) call('Scroll', 'toHash', '#' + sec, true);
    else if (location.hash && how !== 'live') call('Scroll', 'toHash', location.hash, true);
  }

  /* small per-layer flourishes that fire the instant an agent finishes a layer */
  function wireSwarm() {
    if (swarmWired || !window.Swarm) return;
    swarmWired = true;
    call('SoundFX', 'wireSwarm');
    Swarm.on('end', afterIntro);
    Swarm.on('layer', (el) => {
      if (el.matches('[data-count]')) call('Hero', 'countUp', el);                // 4+ / 10+ / 8 count up from 0 the moment they appear
      if (el.id === 'compare') call('Compare', 'demo');                           // wireframe <-> final auto demo
      if (el.matches('.step__node')) el.classList.add('is-lit');                  // process nodes light up as they are dropped in
      if (el.matches('.hero__pulse,.hero__dot')) el.classList.add('is-live');
    });
    Swarm.on('section', (name) => { if (name === 'proof') call('Hero', 'laurel'); });   // laurel branches draw in when the proof section commits
  }

  /* Deferred feature triggers: keep initial mobile/desktop boot lean without altering any visible behaviour */
  function wireLazyFeatures() {
    // 0. Desktop fine-pointer hover stylesheet (0 bytes on touch mobile; non-render-blocking on desktop)
    if (AppLoader.has('hover') && window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches) {
      AppLoader.load('hover');
    }

    // 1. Developer Terminal (~_ button + backtick/tilde shortcut; pre-warmed on hover/focus)
    if (!window.Terminal && AppLoader.has('terminal') && !window.__termTriggersBound) {
      window.__termTriggersBound = true;
      const openOrToggle = () => {
        if (window.Terminal) { Terminal.toggle(); return; }
        AppLoader.load('terminal').then(() => { if (window.Terminal) Terminal.open(); });
      };
      const btn = document.getElementById('termToggle');
      if (btn) {
        const prewarm = () => AppLoader.load('terminal');
        btn.addEventListener('pointerenter', prewarm, { once: true, passive: true });
        btn.addEventListener('focus', prewarm, { once: true });
        btn.addEventListener('click', openOrToggle);
      }
      window.addEventListener('keydown', (e) => {
        if ((e.key === '`' || e.key === '~') && !e.ctrlKey && !e.metaKey && !e.altKey) {
          const active = document.activeElement;
          if (active && (['INPUT', 'TEXTAREA'].includes(active.tagName) || active.isContentEditable)) return;
          const isOpen = !!(window.Terminal && Terminal.isOpen);
          if (!isOpen && (html.classList.contains('is-building') || document.querySelector('#modal.is-open, #palette.is-open, #lightbox.is-open, #menu.is-open'))) return;
          e.preventDefault();
          openOrToggle();
        }
      });
    }

    // 2. GamePreview canvas (far below the fold in #compare)
    if (AppLoader.has('gamepreview')) {
      const cmp = document.getElementById('compare');
      if (cmp && 'IntersectionObserver' in window) {
        const io = new IntersectionObserver((entries) => {
          if (entries.some((e) => e.isIntersecting)) {
            io.disconnect();
            AppLoader.load('gamepreview');
          }
        }, { rootMargin: '500px 0px' });
        io.observe(cmp);
      } else {
        AppLoader.load('gamepreview');
      }
    }

    // 3. Gallery lightbox pre-warm when user nears #work (Work.open also awaits it on deep links)
    if (!window.Gallery && typeof Gallery === 'undefined' && AppLoader.has('gallery')) {
      const work = document.getElementById('work');
      if (work && 'IntersectionObserver' in window) {
        const io = new IntersectionObserver((entries) => {
          if (entries.some((e) => e.isIntersecting)) {
            io.disconnect();
            AppLoader.load('gallery');
          }
        }, { rootMargin: '300px 0px' });
        io.observe(work);
      }
    }

    // 4. Web Audio procedural sound engine: loaded on first human gesture (or alongside Swarm)
    if (!window.SoundFX && AppLoader.has('sound') && !isBotOrAI()) {
      let triggered = false;
      const loadSfx = () => {
        if (triggered) return;
        triggered = true;
        window.removeEventListener('pointerdown', loadSfx, true);
        window.removeEventListener('keydown', loadSfx, true);
        AppLoader.load('sound').then(() => {
          call('SoundFX', 'wireSwarm');
          call('SoundFX', 'unlock');
        });
      };
      window.addEventListener('pointerdown', loadSfx, { capture: true, passive: true });
      window.addEventListener('keydown', loadSfx, { capture: true, passive: true });
    }
  }

  async function decodeHero() {
    const img = document.getElementById('heroImg'); if (!img) return;
    try { await Promise.race([img.decode(), new Promise((r) => setTimeout(r, 1500))]); } catch (e) { /* fallback SVG is shown by hero.js onerror */ }
  }

  async function boot() {
    try {
      Render.all();                                                  // 1. cards, logos, highlights, timeline … (with data-layer tags)
      call('Hero', 'init');                                          // 2. fitText + static layout (needs fonts: re-run on fonts.ready)
      call('Work', 'init'); call('Compare', 'init'); call('Journey', 'init');
      call('Scroll', 'init'); call('SiteCursor', 'init'); call('Extras', 'init');
      wireLazyFeatures();
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => requestAnimationFrame(() => call('Hero', 'fit')));
    } catch (e) { console.error('[boot]', e); }

    if (isBotOrAI()) { afterIntro('bot'); return; }
    if (skipIntro()) { afterIntro('skip'); return; }

    window.__swarmStarted = true;
    call('Scroll', 'stop');                                          // Lenis off; the swarm drives window.scrollTo itself
    await Promise.all([
      decodeHero(),
      AppLoader.load('swarm'),
      AppLoader.load('sound').then(() => call('SoundFX', 'wireSwarm'))
    ]);
    wireSwarm();
    if (!window.Swarm) { afterIntro('skip'); return; }
    const cfg = { initial: CONTENT.meta.initial, speed: +q.get('swarmSpeed') || 1 };
    if (small()) Object.assign(cfg, { startAgents: 8, maxAgents: 12, joins: [[6, 9], [17, 10], [31, 11], [48, 12]] });
    try { await Swarm.start(cfg); } catch (e) { console.error('[swarm]', e); afterIntro('abort'); }
  }

  window.PortfolioBoot = {
    afterIntro,
    replay: async () => {
      if (html.getAttribute('data-motion') === 'off') {
        call('Extras', 'toast', 'Turn Motion on to replay the rebuild');
        return;
      }
      await Promise.all([
        AppLoader.load('swarm'),
        AppLoader.load('sound').then(() => call('SoundFX', 'wireSwarm'))
      ]);
      wireSwarm();
      if (!window.Swarm) return;
      introHow = null;
      call('Scroll', 'stop');
      Swarm.replay();
    }
  };
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', boot) : boot();
})();
