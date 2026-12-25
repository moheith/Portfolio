/* js/cursor.js — Site cursor + magnetic pull (rAF-coalesced, cached rects, zero mousemove reflows) */
(() => {
  'use strict';

  let enabled = false;
  let wired = false;
  let curVisible = false;
  let rafId = 0;
  let mouseX = -100, mouseY = -100;
  const resetMagnetics = [];

  const dot = () => document.getElementById('cursorDot');

  const SiteCursor = {
    init() {
      const d = dot();
      if (d) d.classList.add('is-away');
    },

    enable() {
      if (enabled) return;
      if (window.matchMedia && !window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
      if (document.documentElement.getAttribute('data-motion') === 'off') return;

      enabled = true;
      const d = dot();
      if (d) d.classList.add('is-away');
      document.documentElement.classList.add('has-cursor');

      if (!wired) {
        wired = true;
        const cur = dot();
        const applyPos = () => {
          rafId = 0;
          if (!enabled || !cur) return;
          if (!curVisible) { cur.classList.remove('is-away'); curVisible = true; }
          cur.style.transform = `translate3d(${mouseX}px, ${mouseY}px, 0)`;
        };
        window.addEventListener('mousemove', (e) => {
          if (!enabled) return;
          mouseX = e.clientX;
          mouseY = e.clientY;
          if (!rafId) rafId = requestAnimationFrame(applyPos);
        }, { passive: true });
        document.documentElement.addEventListener('mouseleave', () => { curVisible = false; });

        window.addEventListener('mousedown', () => {
          if (!enabled || !cur) return;
          cur.classList.add('is-click');
        }, { passive: true });

        window.addEventListener('mouseup', () => {
          if (!enabled || !cur) return;
          cur.classList.remove('is-click');
        }, { passive: true });

        this.setupMagnetics();
      }
    },

    disable() {
      enabled = false;
      curVisible = false;
      document.documentElement.classList.remove('has-cursor');
      const d = dot();
      if (d) { d.classList.add('is-away'); d.classList.remove('is-click'); }
      if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
      for (let i = 0; i < resetMagnetics.length; i++) resetMagnetics[i]();
    },

    setupMagnetics() {
      const magneticTargets = [...document.querySelectorAll('.btn, .nav__links a, .footer__social a, .cta, .poster__btn, .hero__live, .nav__motion')];
      const clearFns = [];
      const clearAll = () => { for (let i = 0; i < clearFns.length; i++) clearFns[i](); };
      window.addEventListener('scroll', clearAll, { passive: true });
      window.addEventListener('resize', clearAll, { passive: true });

      magneticTargets.forEach((btn) => {
        let rect = null, mRaf = 0, mx = 0, my = 0;
        clearFns.push(() => { rect = null; });
        resetMagnetics.push(() => {
          if (mRaf) { cancelAnimationFrame(mRaf); mRaf = 0; }
          rect = null;
          btn.style.transform = '';
        });
        const apply = () => {
          mRaf = 0;
          if (!enabled || !rect) return;
          const centerX = rect.left + rect.width / 2;
          const centerY = rect.top + rect.height / 2;
          const dist = Math.hypot(mx - centerX, my - centerY);
          if (dist < 90) {
            const pullX = ((mx - centerX) / 90) * 8;
            const pullY = ((my - centerY) / 90) * 8;
            btn.style.transform = `translate3d(${pullX.toFixed(2)}px, ${pullY.toFixed(2)}px, 0)`;
          }
        };
        btn.addEventListener('mouseenter', () => { rect = btn.getBoundingClientRect(); }, { passive: true });
        btn.addEventListener('mousemove', (e) => {
          if (!enabled) return;
          if (!rect) rect = btn.getBoundingClientRect();
          mx = e.clientX; my = e.clientY;
          if (!mRaf) mRaf = requestAnimationFrame(apply);
        }, { passive: true });
        btn.addEventListener('mouseleave', () => {
          if (mRaf) { cancelAnimationFrame(mRaf); mRaf = 0; }
          rect = null;
          btn.style.transform = '';
        }, { passive: true });
      });
    }
  };

  window.SiteCursor = SiteCursor;
})();
