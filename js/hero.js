/* js/hero.js — fitText, parallax, spotlight, countUp, laurel */
(() => {
  'use strict';

  let parallaxWired = false;
  let parallaxRunning = false;
  let parallaxRaf = 0;
  let heroVisible = true;
  let mouseParallaxX = 0, mouseParallaxY = 0;
  let targetParallaxX = 0, targetParallaxY = 0;
  let lastScrollY = -1;

  const Hero = {
    init() {
      this.fit();
      window.addEventListener('resize', () => {
        clearTimeout(this._resizeTimer);
        this._resizeTimer = setTimeout(() => this.fit(), 100);
      }, { passive: true });

      const heroImg = document.getElementById('heroImg');
      const fallback = document.querySelector('.hero__fallback');
      if (heroImg) {
        heroImg.addEventListener('error', () => {
          heroImg.style.display = 'none';
          if (fallback) fallback.style.display = 'block';
        });
        heroImg.addEventListener('load', () => {
          heroImg.classList.add('is-loaded');
        });
      }
    },

    fit() {
      const giant = document.getElementById('giant');
      if (!giant) return;
      const vw = window.innerWidth;
      const vh = window.innerHeight;
      const isPhoneLand = vw <= 960 && vh <= 520;
      const isStacked = vw <= 960 && !isPhoneLand;
      const targetWidth = isStacked ? (vw * 0.96) : Math.min(vw * 0.94, 1680);

      // Measure intrinsic text width in 1-2 passes instead of a 14-step binary-search reflow loop
      const prevW = giant.style.width;
      const prevMW = giant.style.maxWidth;
      giant.style.width = 'max-content';
      giant.style.maxWidth = 'none';
      const probe = 100;
      giant.style.fontSize = `${probe}px`;
      const probeW = giant.getBoundingClientRect().width;
      let best = probeW > 0 ? (probe * targetWidth) / probeW : 32;
      best = Math.max(32, Math.min(640, best));
      if (isPhoneLand) best = Math.min(best, 140);
      giant.style.fontSize = `${Math.floor(best)}px`;
      const checkW = giant.getBoundingClientRect().width;
      if (checkW > targetWidth && checkW > 0) {
        best = Math.max(32, best * (targetWidth / checkW));
        giant.style.fontSize = `${Math.floor(best)}px`;
      }
      giant.style.width = prevW;
      giant.style.maxWidth = prevMW;

      const echo = document.querySelector('.hero__giant-echo');
      if (echo) echo.style.fontSize = `${Math.floor(best * 0.96)}px`;
      const photo = document.querySelector('.hero__photo');
      if (photo && vw <= 960) photo.style.transform = '';
      if (giant && vw <= 960) giant.style.transform = '';
    },

    afterIntro(how) {
      this.setupParallaxAndSpotlight();
    },

    setupParallaxAndSpotlight() {
      if (parallaxWired) return;
      parallaxWired = true;

      const hero = document.getElementById('home');
      const giant = document.getElementById('giant');
      const photo = document.querySelector('.hero__photo');
      const glow = document.querySelector('.hero__glow');
      const isOff = () => document.documentElement.getAttribute('data-motion') === 'off' ||
        (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);

      const resetTransforms = () => {
        if (giant) giant.style.transform = '';
        if (photo) photo.style.transform = '';
        if (glow) glow.style.transform = '';
      };

      const stopLoop = () => {
        parallaxRunning = false;
        if (parallaxRaf) { cancelAnimationFrame(parallaxRaf); parallaxRaf = 0; }
      };

      const tick = () => {
        parallaxRaf = 0;
        if (!heroVisible || document.hidden || isOff() || document.documentElement.classList.contains('is-building')) {
          parallaxRunning = false;
          if (isOff()) resetTransforms();
          return;
        }
        mouseParallaxX += (targetParallaxX - mouseParallaxX) * 0.08;
        mouseParallaxY += (targetParallaxY - mouseParallaxY) * 0.08;

        const scrollY = window.scrollY;
        const stacked = window.innerWidth <= 960;
        if (giant) {
          if (stacked) giant.style.transform = '';
          else giant.style.transform = `translate3d(${mouseParallaxX.toFixed(2)}px, ${(mouseParallaxY + scrollY * 0.15).toFixed(2)}px, 0)`;
        }
        if (photo) {
          if (stacked) {
            photo.style.transform = '';
          } else {
            photo.style.transform = `translate3d(calc(-50% + ${(mouseParallaxX * 0.45).toFixed(2)}px), ${(scrollY * 0.05).toFixed(2)}px, 0)`;
          }
        }
        if (glow) {
          glow.style.transform = `translate3d(calc(-50% + ${(mouseParallaxX * 0.75).toFixed(2)}px), calc(-50% + ${(mouseParallaxY * 0.75).toFixed(2)}px), 0)`;
        }

        const settled = Math.abs(targetParallaxX - mouseParallaxX) < 0.05 &&
          Math.abs(targetParallaxY - mouseParallaxY) < 0.05 &&
          scrollY === lastScrollY;
        lastScrollY = scrollY;
        if (!settled) {
          parallaxRaf = requestAnimationFrame(tick);
        } else {
          parallaxRunning = false;
        }
      };

      const kick = () => {
        if (parallaxRunning || !heroVisible || document.hidden || isOff() || document.documentElement.classList.contains('is-building')) return;
        parallaxRunning = true;
        parallaxRaf = requestAnimationFrame(tick);
      };

      window.addEventListener('mousemove', (e) => {
        if (!heroVisible || isOff()) return;
        const cx = window.innerWidth / 2;
        const cy = window.innerHeight / 2;
        targetParallaxX = ((e.clientX - cx) / cx) * 24;
        targetParallaxY = ((e.clientY - cy) / cy) * 12;
        kick();
      }, { passive: true });

      window.addEventListener('scroll', kick, { passive: true });
      document.addEventListener('visibilitychange', () => { if (document.hidden) stopLoop(); else kick(); });
      window.addEventListener('portfolio:motion', () => { if (isOff()) { stopLoop(); resetTransforms(); } else kick(); });

      if (hero && 'IntersectionObserver' in window) {
        new IntersectionObserver((entries) => {
          heroVisible = entries.some(e => e.isIntersecting);
          if (!heroVisible) stopLoop(); else kick();
        }, { threshold: 0.01 }).observe(hero);
      }

      if (!isOff()) kick();
    },

    countUp(el, to) {
      if (!el) return;
      if (to === undefined && el.dataset.counted) return;
      el.dataset.counted = 'true';

      const baseRaw = to !== undefined ? String(to) : (el.dataset.count || el.textContent || '0');
      const dataSuffix = to !== undefined ? '' : (el.dataset.suffix || '');
      const inlineSuffix = baseRaw.includes('+') ? '+' : (baseRaw.includes('%') ? '%' : '');
      const suffix = inlineSuffix || dataSuffix;
      const targetNum = parseFloat(baseRaw.replace(/[^\d.]/g, '')) || 0;
      const isDecimal = baseRaw.includes('.');
      const finalStr = (isDecimal ? targetNum.toFixed(1) : String(Math.round(targetNum))) + suffix;

      if (document.documentElement.getAttribute('data-motion') === 'off' || el.textContent.trim() === finalStr) {
        el.textContent = finalStr;
        return;
      }

      const duration = 1200;
      const start = performance.now();
      let lastPaint = 0;
      let lastStr = '';

      function tick(now) {
        const p = Math.min(1, (now - start) / duration);
        if (p < 1 && now - lastPaint < 55) {
          requestAnimationFrame(tick);
          return;
        }
        lastPaint = now;
        const ease = 1 - Math.pow(1 - p, 3); // cubic ease-out
        const current = isDecimal ? (targetNum * ease).toFixed(1) : Math.round(targetNum * ease);
        const nextStr = p < 1 ? (current + suffix) : finalStr;
        if (nextStr !== lastStr) {
          lastStr = nextStr;
          el.textContent = nextStr;
        }
        if (p < 1) requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick);
    },

    laurel() {
      if (document.documentElement.getAttribute('data-motion') === 'off') return;
      const laurels = document.querySelectorAll('.laurel path');
      const lens = [];
      laurels.forEach(p => {
        try {
          const len = p.getTotalLength();
          lens.push([p, len]);
        } catch (e) {}
      });
      lens.forEach(([p, len]) => {
        p.style.transition = 'none';
        p.style.strokeDasharray = len;
        p.style.strokeDashoffset = len;
      });
      requestAnimationFrame(() => requestAnimationFrame(() => {
        lens.forEach(([p]) => {
          p.style.transition = 'stroke-dashoffset 1s cubic-bezier(.22,1,.36,1)';
          p.style.strokeDashoffset = '0';
        });
      }));
    }
  };

  window.Hero = Hero;
})();
