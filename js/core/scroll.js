/* js/scroll.js — Lenis + cached-offset spy + playhead + Reveals (zero layout thrash on scroll) */
(() => {
  'use strict';

  let lenisInstance = null;
  let isStopped = false;
  let lenisRaf = 0;
  let lenisWakeUntil = 0;
  let activeAnchor = null;

  const clearAnchor = () => { activeAnchor = null; };

  function wakeLenis(ms = 1400) {
    if (!lenisInstance || isStopped) return;
    lenisWakeUntil = Math.max(lenisWakeUntil, performance.now() + ms);
    if (!lenisRaf) {
      const tick = (now) => {
        if (!lenisInstance || isStopped) { lenisRaf = 0; return; }
        lenisInstance.raf(now);
        const moving = Math.abs((lenisInstance.targetScroll || 0) - (lenisInstance.animatedScroll || 0)) > 0.1 ||
          Math.abs(lenisInstance.velocity || 0) > 0.05;
        if (moving || now < lenisWakeUntil) {
          lenisRaf = requestAnimationFrame(tick);
        } else {
          lenisRaf = 0;
        }
      };
      lenisRaf = requestAnimationFrame(tick);
    }
  }

  const ensureLenis = () => {
    if (lenisInstance || typeof window.Lenis === 'undefined') return lenisInstance;
    if (document.documentElement.getAttribute('data-motion') === 'off') return null;
    try {
      lenisInstance = new Lenis({
        lerp: 0.09,
        smoothWheel: true
      });
      const wake = () => wakeLenis(1200);
      const cancelAnchorAndWake = () => { clearAnchor(); wake(); };
      window.addEventListener('wheel', cancelAnchorAndWake, { passive: true });
      window.addEventListener('touchstart', cancelAnchorAndWake, { passive: true });
      window.addEventListener('touchmove', cancelAnchorAndWake, { passive: true });
      window.addEventListener('keydown', cancelAnchorAndWake, { passive: true });
      window.addEventListener('resize', () => wakeLenis(600), { passive: true });
      window.addEventListener('scroll', () => wakeLenis(600), { passive: true });
      wakeLenis(400);
    } catch (e) {
      console.warn('[Scroll] Lenis init failed, using native:', e);
    }
    return lenisInstance;
  };

  const Scroll = {
    init() {
      // Lenis is instantiated lazily in start() so bots, Lighthouse, and reduced-motion never pay its boot layout cost.
      this.setupSpyAndPlayhead();
      this.setupAnchors();
      this.setupMenu();
    },

    start() {
      isStopped = false;
      if (typeof window.Lenis === 'undefined' && document.documentElement.getAttribute('data-motion') !== 'off' && window.AppLoader && AppLoader.has('lenis')) {
        AppLoader.load('lenis').then(() => {
          if (isStopped) return;
          const inst = ensureLenis();
          if (inst) { try { inst.start(); wakeLenis(600); } catch (e) {} }
        });
        return;
      }
      const inst = ensureLenis();
      if (inst) {
        try { inst.start(); wakeLenis(600); } catch (e) {}
      }
    },

    stop() {
      isStopped = true;
      if (lenisRaf) { cancelAnimationFrame(lenisRaf); lenisRaf = 0; }
      if (lenisInstance) {
        try { lenisInstance.stop(); } catch (e) {}
      }
    },

    to(target, opts = {}) {
      const reduced = document.documentElement.getAttribute('data-motion') === 'off' ||
        (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
      if (typeof target === 'number') {
        const y = Math.max(0, target);
        if (opts.immediate || reduced) {
          window.scrollTo({ top: y, behavior: 'auto' });
        } else if (lenisInstance && !isStopped) {
          lenisInstance.scrollTo(y);
          wakeLenis(1800);
        } else {
          window.scrollTo({ top: y, behavior: 'smooth' });
        }
        return;
      }

      const offset = opts.offset !== undefined ? opts.offset : -64;
      const el = typeof target === 'string' ? document.querySelector(target) : target;
      if (!el) return;

      if (opts.immediate || reduced) {
        const top = el.getBoundingClientRect().top + window.scrollY + offset;
        window.scrollTo({ top, behavior: 'auto' });
        return;
      }

      if (lenisInstance && !isStopped) {
        const hardCap = performance.now() + 4500;
        const onArrived = () => {
          if (!activeAnchor || activeAnchor.el !== el || !lenisInstance || isStopped) return;
          if (typeof lenisInstance.resize === 'function') lenisInstance.resize();
          const maxY = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
          const wantY = Math.min(maxY, Math.max(0, el.getBoundingClientRect().top + window.scrollY + offset));
          if (Math.abs(wantY - window.scrollY) > 6 && performance.now() < hardCap) {
            lenisInstance.scrollTo(wantY, { onComplete: onArrived });
            wakeLenis(1200);
          } else {
            clearAnchor();
          }
        };
        activeAnchor = { el, offset, until: performance.now() + 2600, hardCap, onArrived };
        lenisInstance.scrollTo(el, { offset, onComplete: onArrived });
        wakeLenis(2600);
      } else {
        const hardCap = performance.now() + 4500;
        activeAnchor = { el, offset, until: performance.now() + 2600, hardCap, onArrived: null };
        const top = el.getBoundingClientRect().top + window.scrollY + offset;
        window.scrollTo({ top, behavior: 'smooth' });
      }
    },

    toHash(hash, immediate = false) {
      if (!hash) return;
      if (hash.startsWith('#work/') && window.Work) {
        const slug = hash.replace('#work/', '');
        this.to('#work', { immediate });
        setTimeout(() => window.Work.open && window.Work.open(slug), 100);
        return;
      }
      this.to(hash, { immediate });
    },

    setupSpyAndPlayhead() {
      const sections = ['#home', '#work', '#logos', '#proof', '#raw', '#about', '#journey', '#contact']
        .map(id => document.querySelector(id))
        .filter(Boolean);

      const navLinks = [...document.querySelectorAll('.nav__links a[data-spy]')];
      const navUnderline = document.querySelector('.nav__underline');
      const navLinksContainer = document.querySelector('.nav__links');
      const playheadFill = document.getElementById('playheadFill');
      const playheadReadout = document.getElementById('playheadReadout');

      // Cache geometry so scroll frames perform ZERO getBoundingClientRect() / layout reads
      let vpH = 0;
      let maxDocScroll = 0;
      let secBoxes = [];
      const linkMetrics = new Map();
      let lastReadout = '';
      let lastActiveId = '';

      const measureAll = () => {
        const sy = window.scrollY;
        vpH = window.innerHeight;
        maxDocScroll = Math.max(0, document.documentElement.scrollHeight - vpH);
        secBoxes = sections.map(sec => {
          const r = sec.getBoundingClientRect();
          return { id: sec.id, top: r.top + sy, bottom: r.bottom + sy };
        });
        if (navUnderline && navLinksContainer) {
          const cRect = navLinksContainer.getBoundingClientRect();
          navLinks.forEach(link => {
            const lRect = link.getBoundingClientRect();
            linkMetrics.set(link.getAttribute('data-spy'), {
              x: lRect.left - cRect.left,
              w: lRect.width
            });
          });
        }
        if (window.Reveals && typeof window.Reveals._remeasure === 'function') {
          window.Reveals._remeasure();
        }
      };

      const syncUnderline = (id) => {
        if (!navLinksContainer) return;
        const m = id ? linkMetrics.get(id) : null;
        if (m && m.w > 0) {
          navLinksContainer.style.setProperty('--ul-x', `${m.x}px`);
          navLinksContainer.style.setProperty('--ul-w', `${m.w}px`);
        } else {
          navLinksContainer.style.setProperty('--ul-w', '0px');
        }
      };

      const update = (forceUnderline = false) => {
        if (!secBoxes.length) measureAll();
        const scrollY = window.scrollY;
        const progress = maxDocScroll > 0 ? Math.min(1, Math.max(0, scrollY / maxDocScroll)) : 0;

        if (playheadFill) {
          playheadFill.style.transform = `scaleY(${progress.toFixed(4)})`;
        }

        const triggerY = scrollY + vpH * 0.45;
        let currentId = secBoxes.length ? secBoxes[0].id : '';
        for (let i = 0; i < secBoxes.length; i++) {
          const s = secBoxes[i];
          if (s.top <= triggerY && s.bottom >= scrollY) currentId = s.id;
        }

        if (currentId) {
          if (playheadReadout) {
            const pctStr = String(Math.round(progress * 100)).padStart(3, '0');
            const nextTxt = `${pctStr}% · ${currentId.toUpperCase()}`;
            if (nextTxt !== lastReadout) {
              lastReadout = nextTxt;
              playheadReadout.textContent = nextTxt;
            }
          }

          if (currentId !== lastActiveId) {
            lastActiveId = currentId;
            navLinks.forEach(link => {
              link.classList.toggle('is-active', link.getAttribute('data-spy') === currentId);
            });
            syncUnderline(currentId);
          } else if (forceUnderline) {
            syncUnderline(currentId);
          }
        }

        if (window.Reveals && typeof window.Reveals._onScroll === 'function') {
          window.Reveals._onScroll(scrollY, vpH);
        }
      };

      let spyRaf = 0;
      const scheduleUpdate = () => {
        if (spyRaf) return;
        spyRaf = requestAnimationFrame(() => { spyRaf = 0; update(); });
      };

      let resizeTimer = 0;
      const scheduleMeasure = () => {
        if (!secBoxes.length) return;
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(() => { measureAll(); update(true); }, 100);
      };

      window.addEventListener('scroll', scheduleUpdate, { passive: true });
      window.addEventListener('resize', scheduleMeasure, { passive: true });
      window.addEventListener('wheel', clearAnchor, { passive: true });
      window.addEventListener('touchstart', clearAnchor, { passive: true });
      window.addEventListener('keydown', clearAnchor, { passive: true });
      let readyMeasureDone = false;
      window.addEventListener('portfolio:ready', () => {
        if (readyMeasureDone) return;
        readyMeasureDone = true;
        if (secBoxes.length) scheduleMeasure();
      });
      if ('ResizeObserver' in window) {
        let roFirst = true;
        new ResizeObserver(() => {
          if (roFirst) { roFirst = false; return; }
          if (document.documentElement.classList.contains('is-building')) return;
          if (activeAnchor && performance.now() < activeAnchor.hardCap) {
            const { el, offset, onArrived } = activeAnchor;
            if (lenisInstance && !isStopped) {
              if (typeof lenisInstance.resize === 'function') lenisInstance.resize();
              activeAnchor.until = Math.min(activeAnchor.hardCap, performance.now() + 1800);
              lenisInstance.scrollTo(el, { offset, onComplete: onArrived });
              wakeLenis(1800);
            } else {
              const maxY = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
              const wantY = Math.min(maxY, Math.max(0, el.getBoundingClientRect().top + window.scrollY + offset));
              if (Math.abs(wantY - window.scrollY) > 6) {
                window.scrollTo({ top: wantY, behavior: 'smooth' });
              } else {
                clearAnchor();
              }
            }
          }
          if (secBoxes.length) scheduleMeasure();
        }).observe(document.body);
      }
      if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(() => {
          if (secBoxes.length) scheduleMeasure();
        });
      }
      if (location.hash && location.hash !== '#' && location.hash !== '#home') {
        requestAnimationFrame(() => { measureAll(); update(true); });
      }
    },

    setupAnchors() {
      document.addEventListener('click', (e) => {
        const a = e.target.closest('a[href^="#"]');
        if (!a) return;
        const href = a.getAttribute('href');
        if (href === '#' || href === '') return;
        if (href.startsWith('#work/')) return; // handled by work.js
        const target = document.querySelector(href);
        if (target) {
          e.preventDefault();
          this.to(target);
          if (history.pushState) history.pushState(null, '', href);
        }
      });
    },

    setupMenu() {
      const burger = document.getElementById('burger');
      const menu = document.getElementById('menu');
      if (!burger || !menu) return;

      function openMenu() {
        document.documentElement.classList.add('menu-open');
        burger.setAttribute('aria-expanded', 'true');
        burger.setAttribute('aria-label', 'Close menu');
        menu.classList.add('is-open');
        menu.setAttribute('aria-hidden', 'false'); menu.removeAttribute('inert');
        const firstLink = menu.querySelector('a');
        if (firstLink) firstLink.focus({ preventScroll: true });
      }
      function closeMenu(restoreFocus = false) {
        document.documentElement.classList.remove('menu-open');
        burger.setAttribute('aria-expanded', 'false');
        burger.setAttribute('aria-label', 'Open menu');
        menu.classList.remove('is-open');
        menu.setAttribute('aria-hidden', 'true'); menu.setAttribute('inert', '');
        if (restoreFocus && burger.focus) burger.focus({ preventScroll: true });
      }

      burger.addEventListener('click', () => {
        const isOpen = menu.classList.contains('is-open');
        isOpen ? closeMenu(true) : openMenu();
      });

      menu.querySelectorAll('a').forEach(link => {
        link.addEventListener('click', () => closeMenu(false));
      });

      window.addEventListener('resize', () => {
        if (window.innerWidth > 860 && menu.classList.contains('is-open')) closeMenu(false);
      }, { passive: true });

      window.addEventListener('keydown', (e) => {
        if (!menu.classList.contains('is-open')) return;
        if (e.key === 'Escape') {
          if (e.defaultPrevented || document.querySelector('#palette.is-open, #terminalDrawer.is-open')) return;
          e.preventDefault();
          e.stopPropagation();
          closeMenu(true);
        } else if (e.key === 'Tab') {
          const focusables = [burger, ...menu.querySelectorAll('a')];
          const first = focusables[0], last = focusables[focusables.length - 1];
          if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
          else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
        }
      });
    }
  };

  const Reveals = {
    init() {
      if (document.documentElement.getAttribute('data-motion') === 'off') {
        this.initQuiet();
        return;
      }
      this.initQuiet();
    },

    initQuiet() {
      if (this._wired) return;
      this._wired = true;
      // Wire spines and step nodes using cached document offsets (piggybacks on Scroll's single rAF loop)
      const processSpine = document.querySelector('.process__spine');
      const journeySpine = document.querySelector('.tl__spine');
      const stepNodes = [...document.querySelectorAll('.step__node')];
      let pBox = null, jBox = null, nodeTops = [];
      let lastP = -1, lastJ = -1;
      let pNear = !('IntersectionObserver' in window);
      let jNear = !('IntersectionObserver' in window);

      this._remeasure = () => {
        const sy = window.scrollY;
        if (pNear && processSpine && processSpine.parentElement) {
          const r = processSpine.parentElement.getBoundingClientRect();
          pBox = { top: r.top + sy, h: Math.max(1, r.height) };
          nodeTops = stepNodes.map(n => n.getBoundingClientRect().top + sy);
        }
        if (jNear && journeySpine && journeySpine.parentElement) {
          const r = journeySpine.parentElement.getBoundingClientRect();
          jBox = { top: r.top + sy, h: Math.max(1, r.height) };
        }
      };

      if ('IntersectionObserver' in window) {
        const obs = new IntersectionObserver((entries) => {
          let dirty = false;
          for (const en of entries) {
            if (!en.isIntersecting) continue;
            if (en.target.id === 'about' && !pNear) { pNear = true; dirty = true; obs.unobserve(en.target); }
            if (en.target.id === 'journey' && !jNear) { jNear = true; dirty = true; obs.unobserve(en.target); }
          }
          if (dirty) { this._remeasure(); this._onScroll(window.scrollY, window.innerHeight); }
        }, { rootMargin: '400px 0px' });
        const ab = document.getElementById('about'); if (ab) obs.observe(ab);
        const jn = document.getElementById('journey'); if (jn) obs.observe(jn);
      }

      this._onScroll = (scrollY, vpH) => {
        if (pBox && processSpine) {
          const prog = Math.min(1, Math.max(0, (scrollY + vpH * 0.7 - pBox.top) / pBox.h));
          const q = Math.round(prog * 1000) / 1000;
          if (q !== lastP) { lastP = q; processSpine.style.transform = `scaleY(${q})`; }
        }
        if (jBox && journeySpine) {
          const prog = Math.min(1, Math.max(0, (scrollY + vpH * 0.7 - jBox.top) / jBox.h));
          const q = Math.round(prog * 1000) / 1000;
          if (q !== lastJ) { lastJ = q; journeySpine.style.transform = `scaleY(${q})`; }
        }
        const limit = scrollY + vpH * 0.75;
        for (let i = 0; i < stepNodes.length; i++) {
          if (nodeTops[i] <= limit && !stepNodes[i].classList.contains('is-lit')) {
            stepNodes[i].classList.add('is-lit');
          }
        }
      };

      if (pNear || jNear) {
        requestAnimationFrame(() => {
          this._remeasure();
          this._onScroll(window.scrollY, window.innerHeight);
        });
      }
    }
  };

  window.Scroll = Scroll;
  window.Reveals = Reveals;
})();
