/* js/compare.js — Before/After slider with pointer + keyboard + auto-demo (compositor-only transforms) */
(() => {
  'use strict';

  let touched = false;
  let demoPlayed = false;
  let cachedRect = null;
  let cachedW = 0;
  let cmpEl = null, lineEl = null, handleEl = null;

  const updateRect = () => {
    if (cmpEl) {
      cachedRect = cmpEl.getBoundingClientRect();
      cachedW = cmpEl.clientWidth;
    }
  };

  const Compare = {
    init() {
      cmpEl = document.getElementById('compare');
      if (!cmpEl) return;
      lineEl = document.getElementById('cmpLine');
      handleEl = document.getElementById('cmpHandle');

      cmpEl.style.setProperty('--pos', '50%');
      cmpEl.setAttribute('tabindex', '0');
      cmpEl.setAttribute('role', 'slider');
      cmpEl.setAttribute('aria-valuemin', '0');
      cmpEl.setAttribute('aria-valuemax', '100');
      cmpEl.setAttribute('aria-valuenow', '50');
      cmpEl.setAttribute('aria-label', 'Compare wireframe and final UI');

      let active = !('IntersectionObserver' in window);
      const activate = () => {
        if (active) return;
        active = true;
        updateRect();
        const cur = parseFloat(cmpEl.getAttribute('aria-valuenow'));
        this.set(Number.isFinite(cur) ? cur : 50);
      };

      if ('IntersectionObserver' in window) {
        const io = new IntersectionObserver((entries) => {
          if (entries.some(e => e.isIntersecting)) {
            io.disconnect();
            activate();
          }
        }, { rootMargin: '250px 0px' });
        io.observe(cmpEl);
      } else {
        requestAnimationFrame(() => { updateRect(); this.set(50); });
      }

      if ('ResizeObserver' in window) {
        new ResizeObserver(() => {
          if (!active) return;
          updateRect();
          const cur = parseFloat(cmpEl.getAttribute('aria-valuenow'));
          this.set(Number.isFinite(cur) ? cur : 50);
        }).observe(cmpEl);
      } else {
        window.addEventListener('resize', () => { if (active) updateRect(); }, { passive: true });
      }

      let isDown = false;
      let moveRaf = 0, lastClientX = 0;

      const applyMove = () => {
        moveRaf = 0;
        if (!isDown) return;
        const rect = cachedRect || cmpEl.getBoundingClientRect();
        const x = Math.min(rect.width, Math.max(0, lastClientX - rect.left));
        const pct = rect.width > 0 ? (x / rect.width) * 100 : 50;
        this.set(pct);
      };

      const onPointerMove = (e) => {
        if (!isDown) return;
        lastClientX = e.clientX;
        if (!moveRaf) moveRaf = requestAnimationFrame(applyMove);
      };

      const onPointerUp = (e) => {
        if (!isDown) return;
        if (moveRaf) { cancelAnimationFrame(moveRaf); moveRaf = 0; applyMove(); }
        isDown = false;
        try { cmpEl.releasePointerCapture(e.pointerId); } catch (err) {}
      };

      cmpEl.addEventListener('pointerdown', (e) => {
        touched = true;
        isDown = true;
        updateRect();
        try { cmpEl.setPointerCapture(e.pointerId); } catch (err) {}
        lastClientX = e.clientX;
        applyMove();
      });

      cmpEl.addEventListener('pointermove', onPointerMove);
      cmpEl.addEventListener('pointerup', onPointerUp);
      cmpEl.addEventListener('pointercancel', onPointerUp);

      cmpEl.addEventListener('keydown', (e) => {
        const raw = parseFloat(cmpEl.getAttribute('aria-valuenow'));
        const cur = Number.isFinite(raw) ? raw : 50;
        if (e.key === 'ArrowLeft') {
          e.preventDefault();
          touched = true;
          this.set(Math.max(0, cur - 5));
        } else if (e.key === 'ArrowRight') {
          e.preventDefault();
          touched = true;
          this.set(Math.min(100, cur + 5));
        } else if (e.key === 'Home') {
          e.preventDefault();
          touched = true;
          this.set(0);
        } else if (e.key === 'End') {
          e.preventDefault();
          touched = true;
          this.set(100);
        }
      });
    },

    set(pct) {
      if (!cmpEl) cmpEl = document.getElementById('compare');
      if (!cmpEl) return;
      const clamped = Math.min(100, Math.max(0, pct));
      cmpEl.style.setProperty('--pos', `${clamped}%`);
      const w = cachedW || cmpEl.clientWidth;
      if (w > 0) {
        const tx = ((clamped / 100) * w).toFixed(2);
        const tf = `translate3d(${tx}px, 0, 0)`;
        if (lineEl) lineEl.style.transform = tf;
        if (handleEl) handleEl.style.transform = tf;
      }
      cmpEl.setAttribute('aria-valuenow', Math.round(clamped));
    },

    demo() {
      if (demoPlayed || touched) return;
      if (document.documentElement.getAttribute('data-motion') === 'off') return;
      demoPlayed = true;
      updateRect();

      const duration = 2400;
      const start = performance.now();

      const tick = (now) => {
        if (touched) return;
        const t = Math.min(1, (now - start) / duration);
        const wave = Math.sin(t * Math.PI * 2);
        const val = 50 + wave * 35;
        this.set(val);
        if (t < 1) requestAnimationFrame(tick);
        else this.set(50);
      };
      requestAnimationFrame(tick);
    }
  };

  window.Compare = Compare;
})();
