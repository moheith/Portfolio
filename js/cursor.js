/* js/cursor.js — Site cursor + magnetic pull + letter-roll + 3D card tilt & parallax */
(() => {
  'use strict';

  let enabled = false;
  let wired = false;
  let rafId = null;
  let mouseX = -100, mouseY = -100;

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
        window.addEventListener('mousemove', (e) => {
          if (!enabled) return;
          mouseX = e.clientX;
          mouseY = e.clientY;
          const cur = dot();
          if (cur) {
            cur.classList.remove('is-away');
            cur.style.transform = `translate3d(${mouseX}px, ${mouseY}px, 0)`;
          }
        }, { passive: true });

        window.addEventListener('mousedown', () => {
          if (!enabled) return;
          const cur = dot();
          if (cur) cur.classList.add('is-click');
        }, { passive: true });

        window.addEventListener('mouseup', () => {
          const cur = dot();
          if (cur) cur.classList.remove('is-click');
        }, { passive: true });

        this.setupMagnetics();
      }
    },

    disable() {
      enabled = false;
      document.documentElement.classList.remove('has-cursor');
      const d = dot();
      if (d) d.classList.add('is-away');
      if (rafId) cancelAnimationFrame(rafId);
    },

    setupMagnetics() {
      const magneticTargets = [...document.querySelectorAll('.btn, .nav__links a, .footer__social a, .cta, .poster__btn, .hero__live, .nav__motion, .compare__handle')];
      magneticTargets.forEach((btn) => {
        btn.addEventListener('mousemove', (e) => {
          if (!enabled) return;
          const rect = btn.getBoundingClientRect();
          const centerX = rect.left + rect.width / 2;
          const centerY = rect.top + rect.height / 2;
          const dist = Math.hypot(e.clientX - centerX, e.clientY - centerY);
          if (dist < 90) {
            const pullX = ((e.clientX - centerX) / 90) * 8;
            const pullY = ((e.clientY - centerY) / 90) * 8;
            btn.style.transform = `translate3d(${pullX}px, ${pullY}px, 0)`;
          }
        });
        btn.addEventListener('mouseleave', () => {
          btn.style.transform = '';
        });
      });
    }
  };

  window.SiteCursor = SiteCursor;
})();
