/* js/features/extras.js — motion toggle, accent switcher, CV links, quick brief, email copy, clock, command palette, shortcuts, live stats, toast */
(() => {
  'use strict';

  let toastTimer = null;
  const ACCENT_KEYS = ['crimson', 'blue', 'violet', 'amber'];

  const isEditable = (el) => !!el && (['INPUT', 'TEXTAREA'].includes(el.tagName) || el.isContentEditable);
  const safeGet = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const safeSet = (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} };

  const ensureToast = () => {
    let el = document.getElementById('toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'toast';
      el.className = 'toast';
      document.body.appendChild(el);
    }
    return el;
  };

  const Extras = {
    init() {
      ensureToast();
      this.setupMotionToggle();
      this.setupAccentSwitcher();
      this.setupCvLinks();
      this.setupQuickBrief();
      this.setupEmailCopy();
      this.setupClock();
      this.setupCommandPalette();
      this.setupKeyboardShortcuts();
      this.setupRolodexHeadings();
    },

    toast(msg) {
      const toastEl = ensureToast();
      toastEl.textContent = msg;
      toastEl.classList.add('is-show');
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => {
        toastEl.classList.remove('is-show');
      }, 2400);
    },

    setupMotionToggle() {
      const btn = document.getElementById('motionToggle');
      if (!btn) return;

      const updateUI = (isOff) => {
        btn.setAttribute('aria-pressed', isOff ? 'true' : 'false');
        const txt = btn.querySelector('[data-layer="text"]') || btn.querySelector('span:last-child');
        if (txt) txt.textContent = isOff ? 'Motion on' : 'Motion off';
      };

      const isCurrentOff = document.documentElement.getAttribute('data-motion') === 'off';
      updateUI(isCurrentOff);

      btn.addEventListener('click', () => {
        const isOff = document.documentElement.getAttribute('data-motion') === 'off';
        if (isOff) {
          document.documentElement.setAttribute('data-motion', 'on');
          safeSet('motion', 'on');
          updateUI(false);
          if (window.SiteCursor && SiteCursor.enable) SiteCursor.enable();
          window.dispatchEvent(new CustomEvent('portfolio:motion', { detail: { off: false } }));
          this.toast('Motion on — reload to replay the intro');
        } else {
          document.documentElement.setAttribute('data-motion', 'off');
          safeSet('motion', 'off');
          updateUI(true);
          if (window.SiteCursor && SiteCursor.disable) SiteCursor.disable();
          if (window.Swarm && window.Swarm.state !== 'live' && window.Swarm.state !== 'idle' && window.Swarm.state !== 'abort') {
            window.Swarm.abort();
          }
          window.dispatchEvent(new CustomEvent('portfolio:motion', { detail: { off: true } }));
          this.toast('Motion off');
        }
      });
    },

    setupAccentSwitcher() {
      const dots = document.querySelectorAll('.accent-dot');
      const hexMap = {
        '#ff3b30': 'crimson',
        '#3b82ff': 'blue',
        '#8b5cf6': 'violet',
        '#ffb020': 'amber'
      };

      const applyAccent = (val, persist = true) => {
        const key = hexMap[val] || (ACCENT_KEYS.includes(val) ? val : 'crimson');
        const root = document.documentElement;
        root.setAttribute('data-accent', key);
        // Clear any legacy inline overrides so CSS tokens in tokens.css remain single source of truth
        ['--red', '--red-deep', '--accent', '--btn', '--guide', '--guide-rgb'].forEach(p => root.style.removeProperty(p));
        if (persist) safeSet('accent', val);

        dots.forEach(d => {
          const acc = d.getAttribute('data-accent');
          d.classList.toggle('is-active', acc === val || hexMap[acc] === key);
        });
      };

      dots.forEach(d => {
        d.addEventListener('click', () => {
          const acc = d.getAttribute('data-accent');
          applyAccent(acc, true);
        });
      });

      const saved = safeGet('accent') || '#ff3b30';
      applyAccent(saved, false);
    },

    setupCvLinks() {
      const links = document.querySelectorAll('#cvLink, #resumeLink, a[href$=".pdf"]');
      /* the CV exists now (assets/Mayura-CV.pdf): let the links download it normally */
      links.forEach(l => { l.setAttribute('download', 'Mohieth-Mayura-S-Y-CV.pdf'); });
    },

    setupQuickBrief() {
      const form = document.getElementById('brief') || document.querySelector('.brief');
      const input = document.getElementById('briefInput') || document.querySelector('.brief input');

      const submit = () => {
        const val = input ? input.value.trim() : '';
        const text = val
          ? `${CONTENT.meta.waMessage}${val}`
          : CONTENT.meta.waMessage.replace(/:\s*$/, '.');
        const msg = encodeURIComponent(text);
        const url = `https://wa.me/${CONTENT.meta.whatsapp}?text=${msg}`;
        window.open(url, '_blank', 'noopener,noreferrer');
      };

      if (form) {
        form.addEventListener('submit', (e) => {
          e.preventDefault();
          submit();
        });
      }

      const posterBtn = document.querySelector('.poster__btn');
      if (posterBtn) {
        posterBtn.addEventListener('click', (e) => {
          e.preventDefault();
          const brief = document.getElementById('brief');
          if (brief) brief.scrollIntoView({ behavior: document.documentElement.getAttribute('data-motion') === 'off' ? 'auto' : 'smooth', block: 'center' });
          if (input) setTimeout(() => input.focus(), 350);
        });
      }
    },

    setupEmailCopy() {
      const emailRow = document.getElementById('emailRow') || document.querySelector('a[href^="mailto:"]');
      if (emailRow) {
        emailRow.addEventListener('click', (e) => {
          if (e.ctrlKey || e.metaKey || e.button === 1) return;
          e.preventDefault();
          if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(CONTENT.meta.email).then(() => {
              this.toast('Email copied ✓');
            }).catch(() => {
              location.href = `mailto:${CONTENT.meta.email}`;
            });
          } else {
            location.href = `mailto:${CONTENT.meta.email}`;
          }
        });
      }
    },

    setupClock() {
      const clockEl = document.getElementById('clock');
      const update = () => {
        if (!clockEl) return;
        try {
          const now = new Date();
          const fmt = new Intl.DateTimeFormat('en-GB', {
            timeZone: 'Asia/Kolkata',
            hour: '2-digit',
            minute: '2-digit',
            hour12: false
          }).format(now);
          clockEl.textContent = `Bengaluru · ${fmt} IST`;
        } catch (e) {
          clockEl.textContent = 'Bengaluru · IST';
        }
      };
      update();
      setInterval(update, 30000);
    },

    setupCommandPalette() {
      const palette = document.getElementById('palette');
      if (!palette) return;

      palette.setAttribute('inert', '');

      const openTerm = (cmd) => {
        const go = () => {
          if (!window.Terminal) return;
          Terminal.open();
          if (cmd) setTimeout(() => Terminal.execute(cmd), 120);
        };
        if (window.Terminal) { go(); return; }
        if (window.AppLoader && AppLoader.has('terminal')) AppLoader.load('terminal').then(go);
      };

      let built = false, input = null, list = null, actions = null;
      let selectedIndex = 0;
      let filteredActions = [];
      let prevFocus = null;

      const ensureBuilt = () => {
        if (built) return;
        built = true;
        palette.innerHTML = `
        <div class="palette__box" role="dialog" aria-modal="true" aria-label="Command palette">
          <div class="palette__header">
            <span class="palette__prompt" aria-hidden="true">&gt;</span>
            <input class="palette__input" type="text" placeholder="Type a command or jump to…" autocomplete="off" role="combobox" aria-label="Search commands" aria-expanded="true" aria-controls="paletteList" aria-autocomplete="list">
          </div>
          <ul class="palette__list" id="paletteList" data-lenis-prevent role="listbox" aria-label="Commands" tabindex="0"></ul>
          <div class="palette__footer">
            <span>↑↓ to navigate</span>
            <span>↵ to select</span>
            <span>ESC to close</span>
          </div>
        </div>
      `;
        input = palette.querySelector('.palette__input');
        list = palette.querySelector('.palette__list');

        actions = [
          { label: 'Open Developer Terminal (~)', sub: 'Shell', run: () => openTerm() },
          { label: 'Terminal: cat resume', sub: 'Shell', run: () => openTerm('cat resume') },
          { label: 'Terminal: skills matrix', sub: 'Shell', run: () => openTerm('skills') },
          { label: 'Terminal: projects directory', sub: 'Shell', run: () => openTerm('projects') },
          { label: 'Jump to Hero', sub: 'Section', run: () => window.Scroll && Scroll.to('#home') },
          { label: 'Jump to Selected Work', sub: 'Section', run: () => window.Scroll && Scroll.to('#work') },
          { label: 'Jump to Proof of Work', sub: 'Section', run: () => window.Scroll && Scroll.to('#proof') },
          { label: 'Jump to From Sketch to Shipped', sub: 'Section', run: () => window.Scroll && Scroll.to('#raw') },
          { label: 'Jump to Behind the Code', sub: 'Section', run: () => window.Scroll && Scroll.to('#about') },
          { label: 'Jump to The Journey', sub: 'Section', run: () => window.Scroll && Scroll.to('#journey') },
          { label: 'Jump to Contact', sub: 'Section', run: () => window.Scroll && Scroll.to('#contact') },
          { label: 'Open GitHub Profile', sub: 'Link', run: () => window.open(CONTENT.meta.links.github, '_blank', 'noopener,noreferrer') },
          { label: 'Open Hugging Face', sub: 'Link', run: () => window.open(CONTENT.meta.links.huggingface, '_blank', 'noopener,noreferrer') },
          { label: 'Open Ollama Library', sub: 'Link', run: () => window.open(CONTENT.meta.links.ollama, '_blank', 'noopener,noreferrer') },
          { label: 'Open Instagram', sub: 'Link', run: () => window.open(CONTENT.meta.links.instagram, '_blank', 'noopener,noreferrer') },
          { label: 'Open LinkedIn', sub: 'Link', run: () => window.open(CONTENT.meta.links.linkedin, '_blank', 'noopener,noreferrer') },
          { label: 'Open X (Twitter)', sub: 'Link', run: () => window.open(CONTENT.meta.links.x, '_blank', 'noopener,noreferrer') },
          { label: 'Copy Email Address', sub: 'Action', run: () => {
            if (navigator.clipboard && navigator.clipboard.writeText) {
              navigator.clipboard.writeText(CONTENT.meta.email)
                .then(() => Extras.toast('Email copied ✓'))
                .catch(() => { location.href = `mailto:${CONTENT.meta.email}`; });
            } else {
              location.href = `mailto:${CONTENT.meta.email}`;
            }
          } },
          { label: 'Save Contact (.vcf)', sub: 'Action', run: () => window.Polish && Polish.vcard() },
          { label: 'Download CV', sub: 'Action', run: () => {
            const link = document.getElementById('cvLink');
            if (link) { link.click(); Extras.toast('Downloading CV…'); return; }
            const a = document.createElement('a');
            a.href = CONTENT.meta.cv || 'assets/Mayura-CV.pdf';
            a.download = 'Mohieth-Mayura-S-Y-CV.pdf';
            document.body.appendChild(a); a.click(); a.remove();
            Extras.toast('Downloading CV…');
          } },
          { label: 'Replay Agent Swarm Rebuild', sub: 'Action', run: () => window.PortfolioBoot && PortfolioBoot.replay() },
          { label: 'Switch Accent: Crimson', sub: 'Theme', run: () => this.switchAccent('crimson') },
          { label: 'Switch Accent: Electric Blue', sub: 'Theme', run: () => this.switchAccent('blue') },
          { label: 'Switch Accent: Violet', sub: 'Theme', run: () => this.switchAccent('violet') },
          { label: 'Switch Accent: Amber', sub: 'Theme', run: () => this.switchAccent('amber') }
        ];

        CONTENT.projects.forEach(p => {
          actions.push({
            label: `Project: ${p.title}`,
            sub: p.stack,
            run: () => {
              if (window.Terminal && Terminal.isOpen) Terminal.close();
              window.Scroll && Scroll.to('#work');
              setTimeout(() => window.Work && Work.open(p.slug), 100);
            }
          });
        });

        input.addEventListener('input', () => {
          const q = input.value.trim().toLowerCase();
          filteredActions = actions.filter(a =>
            a.label.toLowerCase().includes(q) || a.sub.toLowerCase().includes(q)
          );
          selectedIndex = 0;
          renderList();
        });

        input.addEventListener('keydown', (e) => {
          if (e.key === 'ArrowDown') {
            e.preventDefault();
            selectedIndex = (selectedIndex + 1) % Math.max(1, filteredActions.length);
            renderList();
          } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            selectedIndex = (selectedIndex - 1 + filteredActions.length) % Math.max(1, filteredActions.length);
            renderList();
          } else if (e.key === 'Enter') {
            e.preventDefault();
            if (filteredActions[selectedIndex]) {
              const act = filteredActions[selectedIndex];
              close();
              setTimeout(() => act.run(), 0);
            }
          } else if (e.key === 'Escape') {
            e.preventDefault(); e.stopPropagation();
            close();
          } else if (e.key === 'Tab') {
            e.preventDefault();
          }
        });

        palette.addEventListener('click', (e) => {
          if (e.target === palette) close();
        });
      };

      const renderList = () => {
        list.innerHTML = filteredActions.map((a, i) => `
          <li class="palette__item${i === selectedIndex ? ' is-active' : ''}" id="pal-opt-${i}" role="option" aria-selected="${i === selectedIndex ? 'true' : 'false'}" data-idx="${i}">
            <span>${Render.esc(a.label)}</span>
            <span class="palette__item-sub">${Render.esc(a.sub)}</span>
          </li>
        `).join('');

        if (filteredActions.length) input.setAttribute('aria-activedescendant', `pal-opt-${selectedIndex}`);
        else input.removeAttribute('aria-activedescendant');

        const act = list.querySelector('.is-active'); if (act && act.scrollIntoView) act.scrollIntoView({ block: 'nearest' });
        list.querySelectorAll('.palette__item').forEach(item => {
          item.addEventListener('mousemove', () => {
            const idx = +item.getAttribute('data-idx');
            if (idx === selectedIndex) return;
            selectedIndex = idx;
            list.querySelectorAll('.palette__item').forEach((n) => {
              const on = n === item;
              n.classList.toggle('is-active', on);
              n.setAttribute('aria-selected', on ? 'true' : 'false');
            });
            input.setAttribute('aria-activedescendant', `pal-opt-${selectedIndex}`);
          });
          item.addEventListener('click', () => {
            const idx = +item.getAttribute('data-idx');
            if (filteredActions[idx]) {
              const act = filteredActions[idx];
              close();
              setTimeout(() => act.run(), 0);
            }
          });
        });
      };

      const open = () => {
        ensureBuilt();
        prevFocus = document.activeElement && document.activeElement !== document.body ? document.activeElement : null;
        palette.removeAttribute('inert');
        palette.classList.add('is-open');
        palette.setAttribute('aria-hidden', 'false');
        input.value = '';
        filteredActions = [...actions];
        selectedIndex = 0;
        renderList();
        input.focus();
      };

      const close = () => {
        if (!palette.classList.contains('is-open')) return;
        palette.classList.remove('is-open');
        palette.setAttribute('aria-hidden', 'true');
        palette.setAttribute('inert', '');
        if (input) input.blur();
        const termIn = document.getElementById('termInput');
        const back = (window.Terminal && Terminal.isOpen && termIn) ? termIn : prevFocus;
        if (back && back.focus && document.contains(back)) back.focus({ preventScroll: true });
        prevFocus = null;
      };

      window.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === 'k') {
          if (document.documentElement.classList.contains('is-building') || document.querySelector('#lightbox.is-open, #menu.is-open')) return;
          e.preventDefault(); e.stopPropagation();
          if (e.repeat) return;
          palette.classList.contains('is-open') ? close() : open();
        } else if (e.key === '/' && !e.ctrlKey && !e.metaKey && !isEditable(document.activeElement)) {
          if (document.documentElement.classList.contains('is-building') || document.querySelector('#modal.is-open, #lightbox.is-open, #menu.is-open, #terminalDrawer.is-open')) return;
          e.preventDefault();
          open();
        }
      });
    },

    switchAccent(name) {
      const i = ACCENT_KEYS.indexOf(name);
      const dots = document.querySelectorAll('.accent-dot');
      if (i >= 0 && dots[i]) dots[i].click();
    },

    setupKeyboardShortcuts() {
      window.addEventListener('keydown', (e) => {
        if (isEditable(document.activeElement)) return;
        if (e.key.toLowerCase() === 'r' && !e.ctrlKey && !e.metaKey && !e.altKey && !e.shiftKey) {
          const overlayOpen = document.querySelector('#modal.is-open, #palette.is-open, #lightbox.is-open, #menu.is-open, #terminalDrawer.is-open');
          if (overlayOpen) return;
          if (window.PortfolioBoot) PortfolioBoot.replay();
        }
      });

      const replayBtn = document.getElementById('replayBtn');
      if (replayBtn) {
        replayBtn.addEventListener('click', () => {
          if (window.PortfolioBoot) PortfolioBoot.replay();
        });
      }

      // Konami code: Up Up Down Down Left Right Left Right B A
      const konami = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight', 'b', 'a'];
      let kIdx = 0;
      window.addEventListener('keydown', (e) => {
        if (e.key.toLowerCase() === konami[kIdx].toLowerCase()) {
          kIdx++;
          if (kIdx === konami.length) {
            kIdx = 0;
            Extras.toast('Swarm Orbit Activated! 🛸');
          }
        } else {
          kIdx = 0;
        }
      });
    },

    setupRolodexHeadings() {
      const sel = '.h-display .line, .h-bold, .poster__title .line, .hero__role .line, .link-all span:first-child';
      const sync = () => {
        document.querySelectorAll(sel).forEach(el => {
          if (el.children.length) return; // never flatten nested elements like TOGETHER + .contact__period
          const txt = el.textContent.trim();
          if (txt && el.getAttribute('data-text') !== txt) {
            el.setAttribute('data-text', txt);
          }
        });
      };
      sync();
      if (this._rolodexWired) return;
      this._rolodexWired = true;
      window.addEventListener('portfolio:ready', sync);
      window.addEventListener('load', sync);
    },

    afterIntro(how) {
      this.setupRolodexHeadings();
      const allowExternal = how !== 'bot';
      const run = () => this.fetchLiveStats(allowExternal);
      if ('requestIdleCallback' in window) requestIdleCallback(run, { timeout: 1500 });
      else setTimeout(run, 400);
    },

    fetchLiveStats(allowExternal = true) {
      if (this._statsFetched) return;
      this._statsFetched = true;

      const applyMetric = (selector, val, suffix = '') => {
        if (typeof val !== 'number' || !Number.isFinite(val) || val <= 0) return;
        const el = document.querySelector(selector);
        if (!el) return;
        const nextText = `${val}${suffix}`;
        if (el.textContent.trim() === nextText) return;
        el.dataset.metric = nextText;
        if (window.Hero && typeof Hero.countUp === 'function') {
          Hero.countUp(el, nextText);
        } else {
          el.textContent = nextText;
        }
      };

      const applyStats = (s) => {
        if (!s || typeof s !== 'object') return;
        if (typeof s.githubRepos === 'number') applyMetric('.hl[href="https://github.com/moheith"] .hl__val', s.githubRepos);
        if (typeof s.studioCommits === 'number') applyMetric('.hl[href="https://github.com/moheith/Studio"] .hl__val', s.studioCommits);
        if (typeof s.hfModels === 'number') {
          applyMetric('.hl[href="https://huggingface.co/moheith"] .hl__val', s.hfModels);
          applyMetric('#statModels', s.hfModels);
        }
        if (typeof s.ollamaPulls === 'number') applyMetric('.hl[href="https://ollama.com/moheith"] .hl__val', s.ollamaPulls, '+');
      };

      // 1. Same-origin live snapshot refreshed every 6h by GitHub Actions (includes Ollama pulls, zero CORS/rate-limit 403s)
      const STALE_MS = 7 * 24 * 60 * 60 * 1000;
      const isFresh = (s) => {
        if (!s || !s.updatedAt) return false;
        const ts = Date.parse(s.updatedAt);
        return Number.isFinite(ts) && (Date.now() - ts) < STALE_MS;
      };

      const fetchCorsFallback = () => {
        // 2. Fallback to direct CORS APIs only when live-stats.json is missing or >12h stale (cached 10 min)
        const CACHE_KEY = 'portfolio_live_stats_v1';
        try {
          const cached = JSON.parse(sessionStorage.getItem(CACHE_KEY) || 'null');
          if (cached && Date.now() - cached.ts < 600000) {
            applyStats(cached.data);
            return;
          }
        } catch (e) {}

        const live = {};
        const saveCache = () => {
          try { sessionStorage.setItem(CACHE_KEY, JSON.stringify({ ts: Date.now(), data: live })); } catch (e) {}
        };

        fetch('https://api.github.com/users/moheith')
          .then(r => (r.ok ? r.json() : null))
          .then(data => {
            if (data && typeof data.public_repos === 'number') {
              live.githubRepos = data.public_repos;
              applyStats({ githubRepos: data.public_repos });
              saveCache();
            }
          }).catch(() => {});

        fetch('https://api.github.com/repos/moheith/Studio/commits?per_page=1')
          .then(r => {
            if (!r.ok) return null;
            const link = r.headers.get('link') || '';
            const m = link.match(/[?&]page=(\d+)>;\s*rel="last"/);
            return m ? parseInt(m[1], 10) : r.json().then(a => (Array.isArray(a) ? a.length : null));
          })
          .then(commits => {
            if (typeof commits === 'number' && commits > 0) {
              live.studioCommits = commits;
              applyStats({ studioCommits: commits });
              saveCache();
            }
          }).catch(() => {});

        fetch('https://huggingface.co/api/models?author=moheith')
          .then(r => (r.ok ? r.json() : null))
          .then(models => {
            if (Array.isArray(models) && models.length > 0) {
              live.hfModels = models.length;
              applyStats({ hfModels: models.length });
              saveCache();
            }
          }).catch(() => {});
      };

      fetch('assets/live-stats.json', { cache: 'no-cache' })
        .then(r => (r.ok ? r.json() : null))
        .then(s => {
          if (s) applyStats(s);
          if (allowExternal && !isFresh(s)) fetchCorsFallback();
        })
        .catch(() => { if (allowExternal) fetchCorsFallback(); });
    }
  };

  window.Extras = Extras;
})();
