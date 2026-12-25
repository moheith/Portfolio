# Mohieth Mayura S Y — Portfolio

Personal portfolio for **Mohieth Mayura S Y ("Mayura")** — Full Stack Developer & UI/Graphics Designer from Bengaluru, India, live at [moheith.tech](https://moheith.tech).

## Key Features
- **Autonomous Multi-Agent Swarm Intro:** 18 → 30 neon arrow cursors build all 374 `[data-layer]` elements live (wireframes, resizing, typing with typo/replace passes, color-swatch picks, rulers, section commit sweeps, finale orbit, and interactive bottom HUD dock with Pause/Resume, Speed `0.5x–4x`, Sound, Skip, Replay, and Go Live). Bots, AI crawlers, `?swarm=off`, deep links, and `prefers-reduced-motion: reduce` skip straight to full content.
- **Interactive Showcase:** Selected Work filter tabs, live search with `<mark>` highlighting and empty state, inertia drag slider, 3D hover tilt, cinema modal with keyboard pager + screenshot lightbox, and lazy CSS poster fallback if a project image fails to load.
- **Live Game Preview (`#compare`):** Dual baked-canvas synthwave shooter (wireframe vs final) with zero per-frame `shadowBlur`, offscreen static caches, lazy viewport gating, and compositor-only divider dragging.
- **Developer Tools & Polish:** Interactive zsh-style terminal (`~`), command palette (`Ctrl+K` / `/`), procedural Web Audio synthesizer, footer accent switcher (`localStorage`), live GitHub/Hugging Face/Ollama stats (`assets/live-stats.json` + cached CORS overrides), vCard download, downloadable CV (`assets/Mayura-CV.pdf`), custom SVG-halo cursor with context tags, and offline-ready PWA service worker (`sw.js`).
- **Self-Hosted & Built for Production:** All fonts, icons, and Lenis are self-hosted with zero external CDN dependencies. GitHub Pages runs `tools/build-site.js` to emit content-hashed CSS/JS bundles under `_site/assets/dist/` while keeping HTML network-first (`no-cache`).

## Repository Layout
```text
index.html                  Main document + SEO/JSON-LD/AI discovery metadata
404.html                    Standalone not-found page
sw.js                       Service worker (network-first HTML, cache-first media/dist)
.github/workflows/pages.yml Build, live-stats refresh (every 6h), and Pages deploy

css/                        8 single-responsibility stylesheets (bundled in _site/)
  fonts.css                 Self-hosted @font-face declarations
  tokens.css                Design tokens (colours, typography, spacing, z-index)
  base.css                  Reset, accessibility, playhead rail, cursor, menu, #toTop, print
  layout.css                Nav, hero, sections, slider, compare, footer, responsive rules
  components.css            Cards, fallback posters, modal, gallery lightbox, palette
  swarm.css                 Swarm overlay, cursors, ghost boxes, HUD dock
  terminal.css              Interactive developer terminal drawer
  hover.css                 Cursor states, click ripple, per-component hover personalities

js/                         Modular source scripts (bundled in _site/)
  core/
    content.js              Single source of truth for projects, stack, journey & links
    render.js               DOM renderer + image-error poster fallback
    scroll.js               Lazy Lenis loop, cached scroll spy, reveals, mobile menu
    main.js                 Boot sequence, bot bypass, and Swarm event wiring
  swarm/
    swarm.js                Multi-agent build engine
    hud.js                  Bottom studio dock UI
  features/
    hero.js                 Hero fitText, parallax, countUp, laurel draw
    work.js                 Tabs, search, inertia slider, tilt, modal
    gallery.js              Project screenshot lightbox
    compare.js              Sketch-to-shipped divider slider
    gamepreview.js          Dual-canvas live synthwave preview
    journey.js              Single-open timeline accordion
    extras.js               Motion toggle, accents, clock, palette, shortcuts, live stats
    sound.js                Procedural Web Audio engine
    terminal.js             Interactive developer terminal
    polish.js               Modal pager, vCard export, back-to-top, SW registration
  fx/
    cursor.js               Neon arrow cursor + magnetic buttons
    fx.js                   Cursor context tags, click ripple, pointer CSS vars

assets/                     Fonts, icons, images, CV PDF, Lenis vendor file, live-stats.json
tests/                      css-coverage.js, layout-check.js, qa.js, swarm-check.js
tools/                      build-site.js, check-sync.js, fetch-live-stats.js
```

Root discovery/SEO files (`CNAME`, `robots.txt`, `sitemap.xml`, `manifest.webmanifest`, `favicon.*`, `portfolio.json`, `index.html.md`, `llms.txt`, `llms-full.txt`, `feed.xml`, `ai.txt`, `humans.txt`, `.well-known/security.txt`) stay at root to preserve canonical public URLs.

## Development & Verification
Start a static server from the repo root (or a built `_site/` directory), then run the suite:

```bash
python -m http.server 8765
```

In a second terminal:

```bash
npm run build         # build production _site/ with content-hashed bundles
npm run check:sync    # verify content/JSON-LD/sitemap/discovery parity (offline)
npm run test:css      # verify every class in index.html + render.js has CSS
npm run test:layout   # responsive overflow + layer contract across 360px–2560px
npm run test:qa       # functional QA (filters, search, modal, compare, palette, motion)
npm run test:swarm    # end-to-end Swarm intro, replay, abort, controls & mobile
```

*(Note: `npm test` runs all five checks sequentially against `http://localhost:8765`, or pass `BASE=http://127.0.0.1:PORT` for a custom server.)*
