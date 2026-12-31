import React, { useMemo } from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
} from 'remotion';
import beatData from '../public/audio/beat_envelope.json';
import {
  CUE,
  H,
  SAFE,
  W,
  easeInExpo,
  easeInOutCubic,
  easeInOutExpo,
  easeOutCubic,
  easeOutExpo,
  lerp,
  prog,
} from './motion';

export type ReelProps = {
  showSafeZone: boolean;
  audioMode: 'full' | 'sfx' | 'mute';
  hasBlenderBookends: boolean;
};

/* Helpers reading real 60 Hz audio energy measured directly from Sparta (Arulo / Mixkit 370) */
const kickAt = (globalFrame: number) => beatData.kick[Math.max(0, Math.min(beatData.kick.length - 1, Math.round(globalFrame)))] ?? 0;
const subAt = (globalFrame: number) => beatData.sub[Math.max(0, Math.min(beatData.sub.length - 1, Math.round(globalFrame)))] ?? 0;
const snapAt = (globalFrame: number) => beatData.snap[Math.max(0, Math.min(beatData.snap.length - 1, Math.round(globalFrame)))] ?? 0;

/* ---------- Live Beat-Reactive Atmospheric World Background ---------- */
const LiveAtmosphere: React.FC<{
  globalFrame: number;
  rgb?: string;
  baseGlow?: number;
  rayStrength?: number;
  particles?: boolean;
  gridOpacity?: number;
}> = ({ globalFrame, rgb = '255,59,48', baseGlow = 0.22, rayStrength = 0.16, particles = true, gridOpacity = 0.048 }) => {
  const kick = kickAt(globalFrame);
  const sub = subAt(globalFrame);
  const snap = snapAt(globalFrame);
  const glow = baseGlow + kick * 0.26 + sub * 0.10;
  const gridScale = 1 + sub * 0.035;

  // Deterministic atmospheric bokeh embers drifting upward gently (zero randomness flicker!)
  const embers = useMemo(() => {
    const arr = [];
    for (let i = 0; i < 24; i++) {
      const seed = (i * 9301 + 49297) % 233280;
      const r1 = seed / 233280;
      const r2 = ((seed * 37) % 233280) / 233280;
      const r3 = ((seed * 91) % 233280) / 233280;
      arr.push({
        x: r1 * 100,
        y0: r2 * 120,
        speed: 0.045 + r3 * 0.095,
        size: 3 + (i % 5) * 2.6,
        blur: i % 3 === 0 ? 4 : i % 3 === 1 ? 1.5 : 0,
        op: 0.16 + r3 * 0.34,
        drift: (r1 - 0.5) * 26,
      });
    }
    return arr;
  }, []);

  return (
    <AbsoluteFill style={{ background: '#040406', overflow: 'hidden' }}>
      {/* Primary deep radial aura breathing directly on 808 kicks */}
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse ${88 + kick * 18}% ${52 + sub * 14}% at 50% ${44 - sub * 2}%, rgba(${rgb}, ${glow.toFixed(3)}) 0%, rgba(12,12,18,0.94) 56%, #040406 100%)`,
        }}
      />

      {/* Volumetric diagonal cinema light rays fanning behind the hero/frame */}
      <AbsoluteFill
        style={{
          opacity: rayStrength + snap * 0.12 + kick * 0.10,
          background: `conic-gradient(from 192deg at 50% 44%, transparent 0deg, rgba(${rgb},0.35) 14deg, transparent 34deg, transparent 142deg, rgba(${rgb},0.22) 160deg, transparent 184deg, transparent 360deg)`,
          filter: 'blur(34px)',
          transform: `scale(${1 + kick * 0.05}) rotate(${Math.sin(globalFrame * 0.012) * 3.5}deg)`,
        }}
      />

      {/* Subtle architectural perspective grid pulsing with sub-bass */}
      <AbsoluteFill
        style={{
          opacity: gridOpacity + kick * 0.04,
          backgroundImage: `linear-gradient(rgba(255,255,255,0.22) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.22) 1px, transparent 1px)`,
          backgroundSize: '68px 68px',
          maskImage: 'radial-gradient(ellipse 84% 62% at 50% 46%, black 18%, transparent 86%)',
          transform: `scale(${gridScale}) translateY(${(globalFrame * 0.35) % 68}px)`,
        }}
      />

      {/* Subtle floating light embers / dust motes */}
      {particles &&
        embers.map((e, i) => {
          const y = ((e.y0 - globalFrame * e.speed) % 120 + 120) % 120 - 10;
          const x = e.x + Math.sin(globalFrame * 0.016 + i) * 1.4;
          const op = e.op * (0.6 + kick * 0.55);
          return (
            <div
              key={i}
              style={{
                position: 'absolute',
                left: `${x}%`,
                top: `${y}%`,
                width: e.size,
                height: e.size,
                borderRadius: '50%',
                background: `rgba(${rgb}, ${Math.min(1, op + 0.25).toFixed(2)})`,
                boxShadow: `0 0 ${e.size * 4}px rgba(${rgb}, 0.65)`,
                filter: e.blur ? `blur(${e.blur}px)` : undefined,
                opacity: op,
              }}
            />
          );
        })}

      {/* Deep cinematic edge vignette tightening subtly when quiet */}
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(ellipse 92% 72% at 50% 46%, transparent 38%, rgba(2,2,4,0.82) 100%)',
          pointerEvents: 'none',
        }}
      />
    </AbsoluteFill>
  );
};

/* ---------- Subtle film texture ---------- */
const FilmGrain: React.FC = () => (
  <AbsoluteFill
    style={{
      pointerEvents: 'none',
      opacity: 0.036,
      mixBlendMode: 'overlay',
      backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")`,
    }}
  />
);

/* ---------- Human-friendly Minimal Safe-Zone Caption (ZERO nerd jargon!) ---------- */
const EditorialTitle: React.FC<{
  kicker?: string;
  headline: string;
  accent?: string;
  localFrame: number;
  dur: number;
  kick?: number;
}> = ({ kicker, headline, accent = '#ff3b30', localFrame, dur, kick = 0 }) => {
  const enter = easeOutExpo(prog(localFrame, 0, 18));
  const exit = 1 - easeInExpo(prog(localFrame, Math.max(20, dur - 14), dur));
  const op = Math.min(enter, exit);
  return (
    <div
      style={{
        position: 'absolute',
        top: SAFE.top + 28,
        left: SAFE.left,
        right: W - SAFE.right,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: 10,
        opacity: op,
        transform: `translateY(${lerp(20, 0, enter)}px) scale(${1 + kick * 0.025})`,
        pointerEvents: 'none',
      }}
    >
      {kicker && (
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 10,
            fontFamily: "'Inter', sans-serif",
            fontSize: 19,
            fontWeight: 600,
            letterSpacing: '0.24em',
            color: 'rgba(245,245,247,0.82)',
            textTransform: 'uppercase',
            textShadow: '0 4px 24px rgba(0,0,0,0.85)',
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: 99,
              background: accent,
              boxShadow: `0 0 14px ${accent}`,
            }}
          />
          {kicker}
        </div>
      )}
      <div
        style={{
          fontFamily: "'Anton', sans-serif",
          fontSize: 74,
          lineHeight: 0.94,
          letterSpacing: '0.015em',
          color: '#f5f5f7',
          textAlign: 'center',
          textShadow: '0 10px 42px rgba(0,0,0,0.78)',
        }}
      >
        {headline}
      </div>
    </div>
  );
};

/* ---------- Floating 3D Glass Viewport for crisp real captures ---------- */
const StageGlass: React.FC<{
  children: React.ReactNode;
  width: number;
  height: number;
  rotX?: number;
  rotY?: number;
  scale?: number;
  tx?: number;
  ty?: number;
  glowRgb?: string;
  kick?: number;
}> = ({ children, width, height, rotX = 0, rotY = 0, scale = 1, tx = 0, ty = 0, glowRgb = '255,59,48', kick = 0 }) => (
  <div
    style={{
      position: 'absolute',
      left: '50%',
      top: '46%',
      width,
      height,
      marginLeft: -width / 2,
      marginTop: -height / 2,
      perspective: 1900,
      transform: `translate3d(${tx}px, ${ty}px, 0)`,
    }}
  >
    <div
      style={{
        width: '100%',
        height: '100%',
        borderRadius: 24,
        overflow: 'hidden',
        border: `1.5px solid rgba(255,255,255,${(0.14 + kick * 0.14).toFixed(2)})`,
        boxShadow: `0 44px 120px rgba(0,0,0,0.88), 0 0 ${70 + kick * 70}px rgba(${glowRgb}, ${(0.22 + kick * 0.24).toFixed(2)})`,
        background: '#050507',
        transform: `rotateX(${rotX}deg) rotateY(${rotY}deg) scale(${scale})`,
        transformOrigin: 'center center',
      }}
    >
      {children}
    </div>
  </div>
);

/* ==================================================================
   S1: 0..239 (0.00 - 4.00s) — Dark Studio Laptop → Dive Match-Cut into Live Swarm
   ================================================================== */
const SceneOpen: React.FC<{ hasBlender: boolean }> = ({ hasBlender }) => {
  const f = useCurrentFrame(); // 0..239
  const kick = kickAt(f);
  // Blender intro plays 0..143 (2.40s). Smooth match-cut into full-bleed HUD-free live swarm at 124..143!
  const match = hasBlender ? easeInOutExpo(prog(f, 124, 143)) : 1;
  const swarmZoom = lerp(1.06, 1.38, easeInOutCubic(prog(f, 124, 224))) + lerp(0, 0.22, easeInExpo(prog(f, 214, 239)));
  const swarmRotX = lerp(4, 0, easeOutCubic(prog(f, 124, 180)));
  // Pre-drop tension dip (last 20 frames before Drop #1 at f240!)
  const preDip = lerp(1, 0.35, easeInExpo(prog(f, 218, 239)));

  return (
    <AbsoluteFill style={{ background: '#040406' }}>
      <LiveAtmosphere globalFrame={f} rgb="255,59,48" baseGlow={0.14} rayStrength={0.10} gridOpacity={0.03} />

      <AbsoluteFill style={{ opacity: match, filter: `brightness(${preDip})` }}>
        <AbsoluteFill style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden' }}>
          <OffthreadVideo
            src={staticFile('media/clip_swarm_hero.mp4')}
            muted
            startFrom={36}
            style={{
              width: 1920,
              height: 1080,
              maxWidth: 'none',
              objectFit: 'cover',
              transform: `perspective(1700px) rotateX(${swarmRotX}deg) scale(${swarmZoom})`,
            }}
          />
        </AbsoluteFill>
        <AbsoluteFill
          style={{
            background: 'linear-gradient(180deg, rgba(4,4,6,0.90) 0%, rgba(4,4,6,0.08) 26%, rgba(4,4,6,0.10) 68%, rgba(4,4,6,0.92) 100%)',
          }}
        />
      </AbsoluteFill>

      {hasBlender && f < 146 && (
        <AbsoluteFill
          style={{
            opacity: 1 - match,
            transform: `scale(${lerp(1, 1.14, easeInExpo(prog(f, 118, 143)))})`,
          }}
        >
          <OffthreadVideo src={staticFile('media/blender_intro.mp4')} muted style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
        </AbsoluteFill>
      )}

      {/* Simple human hook — anyone on Earth instantly leans in */}
      {f >= 18 && f < 228 && (
        <div
          style={{
            position: 'absolute',
            top: SAFE.top + 42,
            left: SAFE.left,
            right: W - SAFE.right,
            textAlign: 'center',
            opacity: Math.min(easeOutExpo(prog(f, 18, 42)), 1 - easeInExpo(prog(f, 206, 226))),
            transform: `translateY(${lerp(18, 0, easeOutExpo(prog(f, 18, 42)))}px)`,
          }}
        >
          <span
            style={{
              fontFamily: "'Plus Jakarta Sans', sans-serif",
              fontSize: 40,
              fontWeight: 700,
              letterSpacing: '-0.02em',
              color: '#f5f5f7',
              textShadow: '0 8px 36px rgba(0,0,0,0.92)',
            }}
          >
            Watch it build itself.
          </span>
        </div>
      )}

      <AbsoluteFill style={{ background: '#040406', opacity: easeInExpo(prog(f, 230, 239)) * 0.55 + kick * 0 }} />
    </AbsoluteFill>
  );
};

/* ==================================================================
   S2: 240..479 (4.00 - 8.00s) — DROP #1! Hero Portrait Slam + Beat-Reactive Room
   ================================================================== */
const SceneDropOne: React.FC = () => {
  const f = useCurrentFrame(); // 0..239
  const gf = CUE.drop1 + f;
  const kick = kickAt(gf);
  const punch = lerp(1.18, 1.0, easeOutExpo(prog(f, 0, 24)));
  const beatBreath = 1 + kick * 0.032;
  const panX = lerp(-180, 140, easeInOutCubic(prog(f, 20, 215)));
  const rotY = lerp(6, -5, easeInOutCubic(prog(f, 0, 239)));
  const flash = lerp(0.75, 0, easeOutExpo(prog(f, 0, 18)));

  return (
    <AbsoluteFill style={{ background: '#040406' }}>
      <LiveAtmosphere globalFrame={gf} rgb="255,59,48" baseGlow={0.30} rayStrength={0.24} gridOpacity={0.055} />

      <AbsoluteFill style={{ overflow: 'hidden', perspective: 1800 }}>
        <div
          style={{
            position: 'absolute',
            left: '50%',
            top: '44%',
            width: 1960,
            height: 1102,
            marginLeft: -980,
            marginTop: -551,
            transform: `translate3d(${panX}px, 0, 0) rotateY(${rotY}deg) scale(${punch * beatBreath})`,
            boxShadow: `0 0 ${110 + kick * 90}px rgba(255,59,48,${(0.24 + kick * 0.22).toFixed(2)})`,
          }}
        >
          <Img src={staticFile('media/hero_crimson.png')} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
        </div>
        <AbsoluteFill
          style={{
            background: 'linear-gradient(180deg, rgba(4,4,6,0.88) 0%, rgba(4,4,6,0.04) 24%, rgba(4,4,6,0.0) 60%, rgba(4,4,6,0.92) 100%)',
          }}
        />
      </AbsoluteFill>

      {/* Crimson impact flash on Drop #1 */}
      <AbsoluteFill
        style={{
          background: 'radial-gradient(circle at 50% 42%, rgba(255,110,85,0.82) 0%, rgba(255,59,48,0.18) 46%, transparent 74%)',
          opacity: flash,
          mixBlendMode: 'screen',
          pointerEvents: 'none',
        }}
      />

      <div
        style={{
          position: 'absolute',
          top: SAFE.bottom - 146,
          left: SAFE.left,
          right: W - SAFE.right,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 10,
          opacity: Math.min(easeOutExpo(prog(f, 8, 26)), 1 - easeInExpo(prog(f, 224, 239))),
          transform: `translateY(${lerp(20, 0, easeOutExpo(prog(f, 8, 26)))}px) scale(${1 + kick * 0.02})`,
        }}
      >
        <div
          style={{
            fontFamily: "'Anton', sans-serif",
            fontSize: 70,
            letterSpacing: '0.02em',
            color: '#f5f5f7',
            lineHeight: 0.94,
            textShadow: '0 10px 40px rgba(0,0,0,0.92)',
          }}
        >
          MOHIETH <span style={{ color: '#ff3b30' }}>MAYURA.</span>
        </div>
        <div
          style={{
            fontFamily: "'Inter', sans-serif",
            fontSize: 22,
            fontWeight: 500,
            letterSpacing: '0.24em',
            color: 'rgba(245,245,247,0.84)',
            textTransform: 'uppercase',
          }}
        >
          DESIGNER · BUILDER · INDIA
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ==================================================================
   S3: 480..719 (8.00 - 12.00s) — Real Products (Plain English, zero jargon!)
   ================================================================== */
const SceneProducts: React.FC = () => {
  const f = useCurrentFrame();
  const gf = CUE.bar2 + f;
  const kick = kickAt(gf);
  const pan = easeInOutCubic(prog(f, 0, 239));

  return (
    <AbsoluteFill style={{ background: '#040406' }}>
      <LiveAtmosphere globalFrame={gf} rgb="255,59,48" baseGlow={0.22} rayStrength={0.18} />

      <StageGlass
        width={1260}
        height={709}
        rotX={lerp(7, 1.5, pan)}
        rotY={lerp(11, -8, pan)}
        tx={lerp(120, -40, pan) + lerp(260, 0, easeOutExpo(prog(f, 0, 18)))}
        ty={62}
        scale={lerp(1.06, 1.24, pan) + kick * 0.025}
        glowRgb="255,59,48"
        kick={kick}
      >
        <OffthreadVideo src={staticFile('media/clip_work.mp4')} muted style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
      </StageGlass>

      <EditorialTitle
        kicker="REAL PRODUCTS"
        headline="NOT JUST MOCKUPS."
        accent="#ff3b30"
        localFrame={f}
        dur={240}
        kick={kick}
      />

      <div
        style={{
          position: 'absolute',
          top: SAFE.bottom - 90,
          left: SAFE.left,
          right: W - SAFE.right,
          display: 'flex',
          justifyContent: 'center',
          gap: 14,
          opacity: Math.min(easeOutExpo(prog(f, 10, 26)), 1 - easeInExpo(prog(f, 224, 239))),
        }}
      >
        {[
          { label: 'VOICE AI', range: [0, 82] },
          { label: 'GAME STUDIO', range: [82, 162] },
          { label: 'AI MODELS', range: [162, 240] },
        ].map((p) => {
          const active = f >= p.range[0] && f < p.range[1];
          return (
            <div
              key={p.label}
              style={{
                padding: '10px 20px',
                borderRadius: 999,
                fontFamily: "'Inter', sans-serif",
                fontSize: 19,
                fontWeight: 600,
                letterSpacing: '0.16em',
                color: active ? '#07070a' : 'rgba(245,245,247,0.58)',
                background: active ? '#ff3b30' : 'rgba(255,255,255,0.06)',
                border: active ? '1px solid #ff6a5e' : '1px solid rgba(255,255,255,0.12)',
                boxShadow: active ? `0 0 ${24 + kick * 24}px rgba(255,59,48,0.55)` : 'none',
              }}
            >
              {p.label}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ==================================================================
   S4: 720..959 (12.00 - 16.00s) — Wireframe → Living Game World (#compare)
   Entire room shifts crimson → electric cyan + synthwave violet!
   ================================================================== */
const SceneSketchToAlive: React.FC = () => {
  const f = useCurrentFrame();
  const gf = CUE.bar3 + f;
  const kick = kickAt(gf);
  const revealed = f >= 76;
  const glowRgb = revealed ? '0,224,255' : '120,160,255';
  const hit = f >= 76 && f < 106 ? lerp(1.07, 1.0, easeOutExpo(prog(f, 76, 106))) : 1.0;

  return (
    <AbsoluteFill style={{ background: '#040509' }}>
      <LiveAtmosphere globalFrame={gf} rgb={glowRgb} baseGlow={revealed ? 0.28 : 0.18} rayStrength={revealed ? 0.24 : 0.14} />

      <StageGlass
        width={984}
        height={618}
        rotX={lerp(4.5, 0.5, easeOutCubic(prog(f, 0, 90)))}
        rotY={lerp(-5, 4.5, easeInOutCubic(prog(f, 0, 239)))}
        ty={72}
        scale={lerp(0.95, 1.08, easeInOutCubic(prog(f, 0, 239))) * hit + kick * 0.018}
        glowRgb={glowRgb}
        kick={kick}
      >
        <OffthreadVideo src={staticFile('media/clip_compare.mp4')} muted style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
      </StageGlass>

      {revealed && (
        <AbsoluteFill
          style={{
            background: 'radial-gradient(circle at 50% 48%, rgba(0,224,255,0.42) 0%, rgba(255,77,141,0.16) 44%, transparent 72%)',
            opacity: lerp(0.55, 0, easeOutExpo(prog(f, 76, 110))),
            mixBlendMode: 'screen',
            pointerEvents: 'none',
          }}
        />
      )}

      <EditorialTitle
        kicker="IN REAL TIME"
        headline={revealed ? 'TO ALIVE.' : 'FROM SKETCH.'}
        accent={revealed ? '#00e0ff' : '#78a0ff'}
        localFrame={f}
        dur={240}
        kick={kick}
      />
    </AbsoluteFill>
  );
};

/* ==================================================================
   S5: 960..1139 (16.00 - 19.00s) — 4-Mood Whole-World Snap (ZERO jargon!)
   ================================================================== */
const MOODS = [
  { hex: '#ff3b30', rgb: '255,59,48', img: 'media/hero_crimson.png', start: 0 },
  { hex: '#3b82ff', rgb: '59,130,255', img: 'media/hero_blue.png', start: 36 },
  { hex: '#8b5cf6', rgb: '139,92,246', img: 'media/hero_violet.png', start: 72 },
  { hex: '#f59e0b', rgb: '245,158,11', img: 'media/hero_amber.png', start: 108 },
];

const SceneMoodFlip: React.FC = () => {
  const f = useCurrentFrame(); // 0..179 (3.00s before silence!)
  const gf = CUE.bar4 + f;
  const kick = kickAt(gf);
  let idx = 0;
  for (let i = 0; i < MOODS.length; i++) if (f >= MOODS[i].start) idx = i;
  const localSnap = f - MOODS[idx].start;
  const mood = MOODS[idx];
  const snapKick = lerp(1.09, 1.0, easeOutExpo(prog(localSnap, 0, 14)));
  const fadeOut = 1 - easeInExpo(prog(f, 162, 179));

  return (
    <AbsoluteFill style={{ background: '#040406', opacity: fadeOut }}>
      <LiveAtmosphere globalFrame={gf} rgb={mood.rgb} baseGlow={0.34} rayStrength={0.28} />

      <StageGlass
        width={1064}
        height={598}
        rotX={2}
        rotY={idx % 2 === 0 ? -3 : 3}
        ty={62}
        scale={snapKick + kick * 0.015}
        glowRgb={mood.rgb}
        kick={kick}
      >
        <Img src={staticFile(mood.img)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
      </StageGlass>

      <AbsoluteFill
        style={{
          background: mood.hex,
          opacity: lerp(0.32, 0, easeOutExpo(prog(localSnap, 0, 10))),
          mixBlendMode: 'soft-light',
          pointerEvents: 'none',
        }}
      />

      <EditorialTitle headline="ONE SYSTEM." accent={mood.hex} localFrame={f} dur={180} kick={kick} />

      <div
        style={{
          position: 'absolute',
          top: SAFE.bottom - 78,
          left: 0,
          right: 0,
          display: 'flex',
          justifyContent: 'center',
          gap: 18,
        }}
      >
        {MOODS.map((m, i) => (
          <div
            key={m.hex}
            style={{
              width: i === idx ? 52 : 14,
              height: 14,
              borderRadius: 999,
              background: m.hex,
              opacity: i === idx ? 1 : 0.3,
              boxShadow: i === idx ? `0 0 26px ${m.hex}` : 'none',
            }}
          />
        ))}
      </div>
    </AbsoluteFill>
  );
};

/* ==================================================================
   S6: 1140..1199 (19.00 - 20.00s) — TOTAL HEART-STOPPING BLACKOUT SILENCE!
   Matches Sparta's real 0.955s dead silence (47.035 -> 47.990s)
   ================================================================== */
const SceneSilenceBreath: React.FC = () => {
  const f = useCurrentFrame(); // 0..59 (1.00s!)
  const op = Math.min(easeOutCubic(prog(f, 4, 18)), 1 - easeInExpo(prog(f, 46, 59)));
  return (
    <AbsoluteFill style={{ background: '#030305', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <div
        style={{
          position: 'absolute',
          top: '42%',
          left: SAFE.left,
          right: W - SAFE.right,
          textAlign: 'center',
          opacity: op,
          transform: `translateY(${lerp(8, 0, easeOutCubic(prog(f, 4, 24)))}px)`,
        }}
      >
        <div
          style={{
            fontFamily: "'Plus Jakarta Sans', sans-serif",
            fontSize: 44,
            fontWeight: 500,
            letterSpacing: '-0.015em',
            color: 'rgba(245,245,247,0.92)',
          }}
        >
          All built by <span style={{ color: '#ff3b30', fontWeight: 700 }}>one person.</span>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ==================================================================
   S7: 1200..1439 (20.00 - 24.00s) — DROP #2! Human-Language Proof Stats
   Zero repos/commits/CDN jargon — numbers ANY human feels instantly!
   ================================================================== */
const HUMAN_STATS = [
  { val: '4+', unit: 'YEARS BUILDING', color: '#f5f5f7', beat: 0 },
  { val: '10+', unit: 'PRODUCTS LIVE', color: '#ff3b30', beat: 45 },
  { val: '8', unit: 'AI MODELS PUBLISHED', color: '#f5f5f7', beat: 90 },
  { val: '15.7K+', unit: 'DOWNLOADS WORLDWIDE', color: '#ff3b30', beat: 135 },
];

const SceneDropTwoStats: React.FC = () => {
  const f = useCurrentFrame();
  const gf = CUE.drop2 + f;
  const kick = kickAt(gf);
  const flash = lerp(0.80, 0, easeOutExpo(prog(f, 0, 20)));
  const exit = 1 - easeInExpo(prog(f, 222, 239));

  return (
    <AbsoluteFill style={{ background: '#040406' }}>
      <LiveAtmosphere globalFrame={gf} rgb="255,59,48" baseGlow={0.34} rayStrength={0.30} gridOpacity={0.07} />

      <AbsoluteFill style={{ opacity: 0.14 * exit }}>
        <Img src={staticFile('media/proof_section.png')} style={{ width: '100%', height: '100%', objectFit: 'cover', filter: 'blur(7px) scale(1.12)' }} />
      </AbsoluteFill>

      {/* Drop #2 blast flash */}
      <AbsoluteFill
        style={{
          background: 'radial-gradient(circle at 50% 44%, rgba(255,105,80,0.85) 0%, rgba(255,59,48,0.16) 46%, transparent 74%)',
          opacity: flash,
          mixBlendMode: 'screen',
          pointerEvents: 'none',
        }}
      />

      <div
        style={{
          position: 'absolute',
          top: SAFE.top + 88,
          left: SAFE.left + 16,
          right: W - SAFE.right + 16,
          display: 'grid',
          gridTemplateColumns: '1fr',
          gap: 24,
          opacity: exit,
        }}
      >
        {HUMAN_STATS.map((s) => {
          const t = easeOutExpo(prog(f, s.beat, s.beat + 18));
          const pop = lerp(1.16, 1.0, easeOutExpo(prog(f, s.beat, s.beat + 20)));
          return (
            <div
              key={s.unit}
              style={{
                padding: '28px 34px',
                borderRadius: 24,
                background: 'rgba(14,14,20,0.80)',
                border: `1.5px solid rgba(255,255,255,${(0.10 + kick * 0.12).toFixed(2)})`,
                boxShadow: `0 22px 60px rgba(0,0,0,0.65), 0 0 ${kick * 45}px rgba(255,59,48,0.22)`,
                backdropFilter: 'blur(12px)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                opacity: t,
                transform: `translateY(${lerp(28, 0, t)}px) scale(${pop})`,
              }}
            >
              <div
                style={{
                  fontFamily: "'Anton', sans-serif",
                  fontSize: 108,
                  lineHeight: 0.9,
                  color: s.color,
                  letterSpacing: '0.01em',
                }}
              >
                {s.val}
              </div>
              <div
                style={{
                  fontFamily: "'Inter', sans-serif",
                  fontSize: 22,
                  fontWeight: 700,
                  letterSpacing: '0.16em',
                  color: 'rgba(245,245,247,0.82)',
                  textAlign: 'right',
                  maxWidth: 320,
                }}
              >
                {s.unit}
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ==================================================================
   S8: 1440..1679 (24.00 - 28.00s) — Beat-Synced World Montage → DESIGN IT. SHIP IT.
   ================================================================== */
const MONTAGE = [
  { img: 'media/proj_yulya_card.png', tag: 'AI VOICE COMPANION', rgb: '139,92,246' },
  { img: 'media/proj_yulya-models.png', tag: '8 OPEN AI MODELS', rgb: '163,230,53' },
  { img: 'media/proj_learnexa.png', tag: 'SKILL EXCHANGE', rgb: '16,185,129' },
  { img: 'media/proj_brand-identity.png', tag: 'BRAND SYSTEMS', rgb: '245,180,40' },
  { img: 'media/proj_graphic-design.png', tag: 'VISUAL DESIGN', rgb: '255,59,48' },
];

const SceneWorldMontage: React.FC = () => {
  const f = useCurrentFrame(); // 0..239
  const gf = CUE.bar6 + f;
  const kick = kickAt(gf);
  // 0..149: 5 rapid 30-frame (0.50s) world flashes! 150..239: slam into DESIGN IT. SHIP IT. poster!
  const inPoster = f >= 150;
  const mIdx = Math.min(MONTAGE.length - 1, Math.floor(f / 30));
  const mLocal = f - mIdx * 30;
  const item = MONTAGE[mIdx];

  return (
    <AbsoluteFill style={{ background: '#040406' }}>
      <LiveAtmosphere
        globalFrame={gf}
        rgb={inPoster ? '255,59,48' : item.rgb}
        baseGlow={0.28}
        rayStrength={0.22}
      />

      {!inPoster ? (
        <>
          <StageGlass
            width={1020}
            height={574}
            rotX={lerp(6, 0, easeOutExpo(prog(mLocal, 0, 12)))}
            rotY={mIdx % 2 === 0 ? -4 : 4}
            ty={56}
            scale={lerp(1.12, 1.0, easeOutExpo(prog(mLocal, 0, 14))) + kick * 0.02}
            glowRgb={item.rgb}
            kick={kick}
          >
            <Img src={staticFile(item.img)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
          </StageGlass>
          <EditorialTitle
            kicker={`0${mIdx + 1} / 05`}
            headline={item.tag}
            accent={`rgb(${item.rgb})`}
            localFrame={mLocal}
            dur={30}
            kick={kick}
          />
        </>
      ) : (
        <AbsoluteFill style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div
            style={{
              width: 780,
              borderRadius: 24,
              overflow: 'hidden',
              border: '1.5px solid rgba(255,255,255,0.16)',
              boxShadow: `0 44px 120px rgba(0,0,0,0.88), 0 0 ${70 + kick * 65}px rgba(255,59,48,0.34)`,
              transform: `translateY(-136px) scale(${lerp(1.14, 1.0, easeOutExpo(prog(f, 150, 174)))})`,
            }}
          >
            <Img src={staticFile('media/poster_card.png')} style={{ width: '100%', display: 'block' }} />
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};

/* ==================================================================
   S9: 1680..1919 (28.00 - 32.00s) — Seamless Blender 5.2 Pull-Out + Calm URL Hold
   ================================================================== */
const SceneOutro: React.FC<{ hasBlender: boolean }> = ({ hasBlender }) => {
  const f = useCurrentFrame(); // 0..239 (4.00s: hold poster 0..59, Blender 180f pull-out 60..239!)
  const gf = CUE.bar7 + f;
  const kick = kickAt(gf);
  const pullStart = 60;
  const pullMix = hasBlender ? easeInOutCubic(prog(f, pullStart, pullStart + 26)) : 0;
  const ctaOp = Math.min(easeOutExpo(prog(f, 16, 40)), 1 - easeInExpo(prog(f, 200, 232)));
  const bFrame = Math.max(0, f - pullStart);

  return (
    <AbsoluteFill style={{ background: '#040406' }}>
      <LiveAtmosphere globalFrame={gf} rgb="255,59,48" baseGlow={0.22} rayStrength={0.14} />

      <AbsoluteFill
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          opacity: hasBlender ? 1 - pullMix : 1,
        }}
      >
        <div
          style={{
            width: 780,
            borderRadius: 24,
            overflow: 'hidden',
            border: '1.5px solid rgba(255,255,255,0.14)',
            boxShadow: '0 40px 110px rgba(0,0,0,0.85), 0 0 80px rgba(255,59,48,0.24)',
            transform: `translateY(-136px) scale(${lerp(1.0, 0.96, easeInOutCubic(prog(f, 0, 80)))})`,
          }}
        >
          <Img src={staticFile('media/poster_card.png')} style={{ width: '100%', display: 'block' }} />
        </div>
      </AbsoluteFill>

      {hasBlender && f >= pullStart && (
        <AbsoluteFill style={{ opacity: pullMix }}>
          <Sequence from={pullStart} durationInFrames={180}>
            <OffthreadVideo
              src={staticFile('media/blender_outro.mp4')}
              muted
              style={{ width: '100%', height: '100%', objectFit: 'cover' }}
            />
          </Sequence>
        </AbsoluteFill>
      )}

      {/* Calm, iconic URL + Handle inside exact IG safe zone (held >2.5s!) */}
      <div
        style={{
          position: 'absolute',
          top: SAFE.bottom - 208,
          left: SAFE.left,
          right: W - SAFE.right,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 12,
          opacity: ctaOp,
          transform: `translateY(${lerp(18, 0, easeOutExpo(prog(f, 16, 40)))}px) scale(${1 + kick * 0.012})`,
        }}
      >
        <div
          style={{
            padding: '16px 40px',
            borderRadius: 999,
            background: 'rgba(8,8,12,0.84)',
            border: '1.5px solid rgba(255,59,48,0.58)',
            boxShadow: '0 0 54px rgba(255,59,48,0.30), 0 22px 54px rgba(0,0,0,0.72)',
            backdropFilter: 'blur(16px)',
            fontFamily: "'Anton', sans-serif",
            fontSize: 56,
            letterSpacing: '0.03em',
            color: '#f5f5f7',
            lineHeight: 1.0,
          }}
        >
          moheith<span style={{ color: '#ff3b30' }}>.tech</span>
        </div>
        <div
          style={{
            fontFamily: "'Inter', sans-serif",
            fontSize: 24,
            fontWeight: 600,
            letterSpacing: '0.18em',
            color: 'rgba(245,245,247,0.88)',
            textShadow: '0 4px 20px rgba(0,0,0,0.9)',
          }}
        >
          @moheith_mayura
        </div>
      </div>

      {/* Gentle final fade into exact Frame 0 dark studio pose */}
      {bFrame >= 166 && (
        <AbsoluteFill
          style={{
            background: '#040406',
            opacity: easeInOutCubic(prog(bFrame, 166, 179)) * (hasBlender ? 0.08 : 0.90),
            pointerEvents: 'none',
          }}
        />
      )}
    </AbsoluteFill>
  );
};

const SafeZoneOverlay: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 999 }}>
    <div style={{ position: 'absolute', left: 0, right: 0, top: 0, height: SAFE.top, background: 'rgba(255,0,80,0.22)', borderBottom: '2px dashed #ff2d55' }} />
    <div style={{ position: 'absolute', left: 0, right: 0, top: SAFE.bottom, bottom: 0, background: 'rgba(255,0,80,0.22)', borderTop: '2px dashed #ff2d55' }} />
    <div style={{ position: 'absolute', left: 0, top: SAFE.top, width: SAFE.left, height: SAFE.h, background: 'rgba(255,200,0,0.22)', borderRight: '2px dashed #ffc400' }} />
    <div style={{ position: 'absolute', left: SAFE.right, top: SAFE.top, right: 0, height: SAFE.h, background: 'rgba(255,200,0,0.22)', borderLeft: '2px dashed #ffc400' }} />
  </AbsoluteFill>
);

export const MohiethReel: React.FC<ReelProps> = ({
  showSafeZone = false,
  audioMode = 'full',
  hasBlenderBookends = true,
}) => (
  <AbsoluteFill style={{ width: W, height: H, background: '#040406', overflow: 'hidden' }}>
    {audioMode === 'full' && <Audio src={staticFile('audio/master_full_32s.wav')} volume={1} />}
    {audioMode === 'sfx' && <Audio src={staticFile('audio/master_sfx_32s.wav')} volume={1} />}

    <Sequence from={0} durationInFrames={240}><SceneOpen hasBlender={hasBlenderBookends} /></Sequence>
    <Sequence from={240} durationInFrames={240}><SceneDropOne /></Sequence>
    <Sequence from={480} durationInFrames={240}><SceneProducts /></Sequence>
    <Sequence from={720} durationInFrames={240}><SceneSketchToAlive /></Sequence>
    <Sequence from={960} durationInFrames={180}><SceneMoodFlip /></Sequence>
    <Sequence from={1140} durationInFrames={60}><SceneSilenceBreath /></Sequence>
    <Sequence from={1200} durationInFrames={240}><SceneDropTwoStats /></Sequence>
    <Sequence from={1440} durationInFrames={240}><SceneWorldMontage /></Sequence>
    <Sequence from={1680} durationInFrames={240}><SceneOutro hasBlender={hasBlenderBookends} /></Sequence>

    <FilmGrain />
    {showSafeZone && <SafeZoneOverlay />}
  </AbsoluteFill>
);
