/* js/hud.js — bottom studio dock for the Agent Swarm intro (3 states: scan · build · done).
   Subscribes to Swarm events; owns NO build logic. Controls: Pause/Resume, Speed (1x/2x/4x/0.5x), Sound, Skip intro, Go live, Replay. */
(() => {
  'use strict';
  const S = window.Swarm; if (!S) return;
  const hud = document.getElementById('sw-hud'); if (!hud) return;
  const SPEEDS = [1, 2, 4, 0.5];
  const COLORS = ['#00f0ff', '#ff2d55', '#ff7a00', '#a855f7', '#00ff88'];
  const ICON_ON = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 5 6 9H3v6h3l5 4z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13"/></svg>';
  const ICON_OFF = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 5 6 9H3v6h3l5 4z"/><path d="M22 9l-6 6M16 9l6 6"/></svg>';
  const ICON_PAUSE = '<svg width="11" height="11" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg>';
  const ICON_PLAY = '<svg width="11" height="11" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 4.5a1 1 0 0 1 1.5-.86l12 7.5a1 1 0 0 1 0 1.72l-12 7.5A1 1 0 0 1 6 19.5z"/></svg>';
  const X = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M5 5l14 14M19 5 5 19"/></svg>';
  let mode = null, refs = {};

  const stack = () => `<span class="stack" aria-hidden="true">${COLORS.map((c) => `<i style="background:${c}"></i>`).join('')}</span>`;
  const unlocked = () => !!(window.SoundFX && window.SoundFX.isUnlocked && window.SoundFX.isUnlocked());
  const isMuted = () => !!(window.SoundFX && window.SoundFX.isEnabled && !window.SoundFX.isEnabled());

  const speaker = () => {
    if (isMuted()) return `<button type="button" data-a="sound" class="spk is-muted" aria-pressed="true" aria-label="Sound is muted. Turn sound on" title="Sound muted — click to unmute">${ICON_OFF}<span class="spk__txt">Muted</span></button>`;
    if (!unlocked()) return `<button type="button" data-a="sound" class="spk is-off" aria-label="Enable build soundtrack" title="Click to enable sound">${ICON_ON}<span class="spk__txt">Sound</span></button>`;
    return `<button type="button" data-a="sound" class="spk is-on" aria-pressed="false" aria-label="Sound is on. Mute" title="Sound on — click to mute">${ICON_ON}<span class="spk__bars" aria-hidden="true"><i></i><i></i><i></i></span></button>`;
  };

  const pauseBtn = () => {
    const p = !!S.paused;
    return `<button type="button" data-a="pause" id="hPause" class="ctrl${p ? ' is-active' : ''}" aria-pressed="${p}" aria-label="${p ? 'Resume build' : 'Pause build'}" title="${p ? 'Resume build' : 'Pause build'}">${p ? ICON_PLAY : ICON_PAUSE}<span>${p ? 'Resume' : 'Pause'}</span></button>`;
  };

  const speedBtn = () => `<button type="button" data-a="speed" id="hSp" class="ctrl ctrl--mono${S.speed !== 1 ? ' is-fast' : ''}" aria-label="Change build speed (currently ${S.speed}x)" title="Cycle speed (1x / 2x / 4x / 0.5x)">${S.speed}x</button>`;
  const skipBtn = () => `<button type="button" data-a="close" class="skip-intro" aria-label="Skip the intro and enter the portfolio" title="Skip intro (Esc)">Skip intro →</button>`;
  const closeBtn = () => `<button type="button" data-a="close" class="ctrl ctrl--icon" aria-label="Close build bar" title="Close (Esc)">${X}</button>`;

  function syncRefs() {
    refs = {
      ag: hud.querySelector('#hAg'),
      bu: hud.querySelector('#hBu'),
      to: hud.querySelector('#hTo'),
      pct: hud.querySelector('#hPct'),
      bar: hud.querySelector('#hBar'),
      pause: hud.querySelector('#hPause'),
      sp: hud.querySelector('#hSp')
    };
  }

  function render(next) {
    if (next === mode) return;
    mode = next;
    hud.classList.add('on');
    hud.dataset.mode = next;

    if (next === 'scan') {
      hud.innerHTML =
        `<span class="hud-group hud-group--info">` +
          `<span class="hud-dot" aria-hidden="true"></span>` +
          `${stack()}` +
          `<span class="txt">Scanning canvas…</span>` +
          `<span class="track indet"><i></i></span>` +
        `</span>` +
        `<span class="div" aria-hidden="true"></span>` +
        `<span class="hud-group hud-group--actions">${pauseBtn()}${speedBtn()}${speaker()}${skipBtn()}</span>`;
    } else if (next === 'build') {
      const pct = S.total ? Math.round((S.built / S.total) * 100) : 0;
      hud.innerHTML =
        `<span class="hud-group hud-group--info">` +
          `<span class="hud-dot${S.paused ? ' is-paused' : ''}" aria-hidden="true"></span>` +
          `${stack()}` +
          `<span class="txt"><b id="hAg">${S.agents.length}</b> agents</span>` +
          `<span class="div" aria-hidden="true"></span>` +
          `<span class="txt txt--num"><b id="hBu">${S.built}</b><span class="txt--dim"> / <span id="hTo">${S.total}</span></span></span>` +
          `<span class="track"><i id="hBar" style="transform:scaleX(${(pct / 100).toFixed(3)})"></i></span>` +
          `<span class="txt txt--pct" id="hPct">${pct}%</span>` +
        `</span>` +
        `<span class="div" aria-hidden="true"></span>` +
        `<span class="hud-group hud-group--actions">${pauseBtn()}${speedBtn()}${speaker()}${skipBtn()}</span>`;
    } else if (next === 'done') {
      hud.innerHTML =
        `<span class="hud-group hud-group--info">` +
          `<span class="hud-dot is-done" aria-hidden="true"></span>` +
          `<span class="txt">Rebuilt by <b>${S.agents.length} agents</b> in <b>${S.doneSeconds.toFixed(1)}s</b></span>` +
          `<span class="track wide"><i style="transform:scaleX(1)"></i></span>` +
        `</span>` +
        `<span class="div" aria-hidden="true"></span>` +
        `<span class="hud-group hud-group--actions">` +
          `<button type="button" data-a="live" class="skip-intro">Go live →</button>` +
          `<button type="button" data-a="replay" class="ctrl">Replay ↺</button>` +
          `${speaker()}${closeBtn()}` +
        `</span>`;
    }
    syncRefs();
  }

  S.on('state', (s) => {
    if (s === 'scan') render('scan');
    else if (s === 'build') render('build');
    else if (s === 'finale') render('done');
    else if (s === 'live' || s === 'abort') { hud.classList.remove('on'); hud.removeAttribute('data-mode'); hud.innerHTML = ''; mode = null; refs = {}; }
  });

  let lastDraw = 0;
  S.on('progress', (b, t) => {
    const n = performance.now(); if (mode !== 'build' || (n - lastDraw < 75 && b < t)) return; lastDraw = n;
    const pct = t ? Math.round((b / t) * 100) : 0;
    if (refs.bu) refs.bu.textContent = b;
    if (refs.to) refs.to.textContent = t;
    if (refs.pct) refs.pct.textContent = pct + '%';
    if (refs.bar) refs.bar.style.transform = `scaleX(${(pct / 100).toFixed(3)})`;
  });

  S.on('agents', (n) => { if (refs.ag) refs.ag.textContent = n; });

  S.on('pause', (p) => {
    const dot = hud.querySelector('.hud-dot');
    if (dot) dot.classList.toggle('is-paused', !!p);
    hud.querySelectorAll('[data-a="pause"]').forEach((b) => { b.outerHTML = pauseBtn(); });
    syncRefs();
  });

  S.on('speed', (v) => {
    hud.querySelectorAll('[data-a="speed"]').forEach((b) => {
      b.textContent = v + 'x';
      b.classList.toggle('is-fast', v !== 1);
      b.setAttribute('aria-label', `Change build speed (currently ${v}x)`);
    });
  });

  const refreshSpeaker = () => {
    hud.querySelectorAll('[data-a="sound"]').forEach((b) => { b.outerHTML = speaker(); });
    syncRefs();
  };
  window.addEventListener('sfx:unlock', refreshSpeaker);
  window.addEventListener('sfx:mute', refreshSpeaker);

  hud.addEventListener('click', (e) => {
    e.stopPropagation();
    const b = e.target.closest('button'); if (!b) return;
    const a = b.dataset.a;
    if (a === 'pause') S.setPaused(!S.paused);
    else if (a === 'speed') S.setSpeed(SPEEDS[(SPEEDS.indexOf(S.speed) + 1) % SPEEDS.length]);
    else if (a === 'sound') { if (window.SoundFX) { if (isMuted() || !unlocked()) SoundFX.enable(); else SoundFX.disable(); } }
    else if (a === 'close') S.abort();
    else if (a === 'live') S.goLive();
    else if (a === 'replay') S.replay();
  });
})();
