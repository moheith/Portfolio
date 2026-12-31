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

const kickAt = (gf: number) => beatData.kick[Math.max(0, Math.min(beatData.kick.length - 1, Math.round(gf)))] ?? 0;
const subAt = (gf: number) => beatData.sub[Math.max(0, Math.min(beatData.sub.length - 1, Math.round(gf)))] ?? 0;
const snapAt = (gf: number) => beatData.snap[Math.max(0, Math.min(beatData.snap.length - 1, Math.round(gf)))] ?? 0;

/* ---------- Live Beat-Reactive Atmospheric World Background ---------- */
const LiveAtmosphere: React.FC<{
  globalFrame: number;
  rgb?: string;
  baseGlow?: number;
  rayStrength?: number;
  particles?: boolean;
  gridOpacity?: number;
}> = ({ globalFrame, rgb = '255,59,48', baseGlow = 0.22, rayStrength = 0.16, particles = true, gridOpacity = 0.045 }) => {
  const kick = kickAt(globalFrame);
  const sub = subAt(globalFrame);
  const snap = snapAt(globalFrame);
  const glow = baseGlow + kick * 0.26 + sub * 0.10;
  const gridScale = 1 + sub * 0.032;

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
        size: 3 + (i % 5) * 2.5,
        blur: i % 3 === 0 ? 4 : i % 3 === 1 ? 1.5 : 0,
        op: 0.15 + r3 * 0.32,
      });
    }
    return arr;
  }, []);

  return (
    <AbsoluteFill style={{ background: '#040406', overflow: 'hidden' }}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse ${88 + kick * 18}% ${52 + sub * 14}% at 50% ${42 - sub * 2}%, rgba(${rgb}, ${glow.toFixed(3)}) 0%, rgba(12,12,18,0.94) 56%, #040406 100%)`,
        }}
      />
      <AbsoluteFill
        style={{
          opacity: rayStrength + snap * 0.12 + kick * 0.10,
          background: `conic-gradient(from 192deg at 50% 42%, transparent 0deg, rgba(${rgb},0.35) 14deg, transparent 34deg, transparent 142deg, rgba(${rgb},0.22) 160deg, transparent 184deg, transparent 360deg)`,
          filter: 'blur(34px)',
          transform: `scale(${1 + kick * 0.05}) rotate(${Math.sin(globalFrame * 0.012) * 3.5}deg)`,
        }}
      />
      <AbsoluteFill
        style={{
          opacity: gridOpacity + kick * 0.038,
          backgroundImage: `linear-gradient(rgba(255,255,255,0.22) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.22) 1px, transparent 1px)`,
          backgroundSize: '68px 68px',
          maskImage: 'radial-gradient(ellipse 84% 62% at 50% 44%, black 18%, transparent 86%)',
          transform: `scale(${gridScale}) translateY(${(globalFrame * 0.35) % 68}px)`,
        }}
      />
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
      <AbsoluteFill
        style={{
          background: 'radial-gradient(ellipse 92% 72% at 50% 44%, transparent 38%, rgba(2,2,4,0.82) 100%)',
          pointerEvents: 'none',
        }}
      />
    </AbsoluteFill>
  );
};

const FilmGrain: React.FC = () => (
  <AbsoluteFill
    style={{
      pointerEvents: 'none',
      opacity: 0.035,
      mixBlendMode: 'overlay',
      backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")`,
    }}
  />
);

/* ---------- Human-friendly Minimal Safe-Zone Headline ---------- */
const EditorialTitle: React.FC<{
  kicker?: string;
  headline: string;
  accent?: string;
  localFrame: number;
  dur: number;
  kick?: number;
  topPx?: number;
}> = ({ kicker, headline, accent = '#ff3b30', localFrame, dur, kick = 0, topPx = SAFE.top + 28 }) => {
  const enter = easeOutExpo(prog(localFrame, 0, 16));
  const exit = 1 - easeInExpo(prog(localFrame, Math.max(18, dur - 12), dur));
  const op = Math.min(enter, exit);
  return (
    <div
      style={{
        position: 'absolute',
        top: topPx,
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
            color: 'rgba(245,245,247,0.84)',
            textTransform: 'uppercase',
            textShadow: '0 4px 24px rgba(0,0,0,0.88)',
          }}
        >
          <span style={{ width: 8, height: 8, borderRadius: 99, background: accent, boxShadow: `0 0 14px ${accent}` }} />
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
          textShadow: '0 10px 42px rgba(0,0,0,0.80)',
        }}
      >
        {headline}
      </div>
    </div>
  );
};

/* ---------- Floating 3D Glass Viewport — always safely inside 950px IG width! ---------- */
const StageGlass: React.FC<{
  children: React.ReactNode;
  width: number;
  height: number;
  topPx?: number;
  rotX?: number;
  rotY?: number;
  scale?: number;
  tx?: number;
  glowRgb?: string;
  kick?: number;
}> = ({ children, width, height, topPx = 768, rotX = 0, rotY = 0, scale = 1, tx = 0, glowRgb = '255,59,48', kick = 0 }) => (
  <div
    style={{
      position: 'absolute',
      left: '50%',
      top: topPx,
      width,
      height,
      marginLeft: -width / 2,
      marginTop: -height / 2,
      perspective: 1900,
      transform: `translate3d(${tx}px, 0, 0)`,
    }}
  >
    <div
      style={{
        width: '100%',
        height: '100%',
        borderRadius: 22,
        overflow: 'hidden',
        border: `1.5px solid rgba(255,255,255,${(0.15 + kick * 0.14).toFixed(2)})`,
        boxShadow: `0 40px 110px rgba(0,0,0,0.88), 0 0 ${64 + kick * 65}px rgba(${glowRgb}, ${(0.22 + kick * 0.24).toFixed(2)})`,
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
  const f = useCurrentFrame();
  const match = hasBlender ? easeInOutExpo(prog(f, 122, 142)) : 1;
  const swarmZoom = lerp(1.04, 1.32, easeInOutCubic(prog(f, 120, 222))) + lerp(0, 0.20, easeInExpo(prog(f, 214, 239)));
  const swarmRotX = lerp(4, 0, easeOutCubic(prog(f, 120, 178)));
  const preDip = lerp(1, 0.32, easeInExpo(prog(f, 218, 239)));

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
            transform: `scale(${lerp(1, 1.14, easeInExpo(prog(f, 118, 142)))})`,
          }}
        >
          <OffthreadVideo src={staticFile('media/blender_intro.mp4')} muted style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
        </AbsoluteFill>
      )}

      {f >= 14 && f < 130 && (
        <div
          style={{
            position: 'absolute',
            top: SAFE.top + 40,
            left: SAFE.left,
            right: W - SAFE.right,
            textAlign: 'center',
            opacity: Math.min(easeOutExpo(prog(f, 14, 34)), 1 - easeInExpo(prog(f, 108, 128))),
            transform: `translateY(${lerp(18, 0, easeOutExpo(prog(f, 14, 34)))}px)`,
          }}
        >
          <span
            style={{
              fontFamily: "'Plus Jakarta Sans', sans-serif",
              fontSize: 44,
              fontWeight: 700,
              letterSpacing: '-0.02em',
              color: '#f5f5f7',
              textShadow: '0 8px 36px rgba(0,0,0,0.94)',
            }}
          >
            Watch it build itself.
          </span>
        </div>
      )}

      <AbsoluteFill style={{ background: '#040406', opacity: easeInExpo(prog(f, 230, 239)) * 0.58 }} />
    </AbsoluteFill>
  );
};

/* ==================================================================
   S2: 240..479 (4.00 - 8.00s) — DROP #1! Clean Framed Hero + Unclipped Typography
   ================================================================== */
const SceneDropOne: React.FC = () => {
  const f = useCurrentFrame();
  const gf = CUE.drop1 + f;
  const kick = kickAt(gf);
  const punch = lerp(1.16, 1.0, easeOutExpo(prog(f, 0, 24)));
  const beatBreath = 1 + kick * 0.024;
  const rotY = lerp(5, -4, easeInOutCubic(prog(f, 0, 239)));
  const flash = lerp(0.75, 0, easeOutExpo(prog(f, 0, 18)));

  return (
    <AbsoluteFill style={{ background: '#040406' }}>
      <LiveAtmosphere globalFrame={gf} rgb="255,59,48" baseGlow={0.32} rayStrength={0.26} gridOpacity={0.055} />

      {/* FULL unclipped 16:9 hero inside sleek glass stage — every letter, portrait, and stat crisp! */}
      <StageGlass
        width={936}
        height={527}
        topPx={720}
        rotX={lerp(5, 1, easeOutCubic(prog(f, 0, 60)))}
        rotY={rotY}
        scale={punch * beatBreath * lerp(0.98, 1.03, easeInOutCubic(prog(f, 0, 239)))}
        glowRgb="255,59,48"
        kick={kick}
      >
        <Img src={staticFile('media/hero_crimson.png')} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
      </StageGlass>

      <EditorialTitle
        kicker="INTRODUCING"
        headline="PORTFOLIO 2026."
        accent="#ff3b30"
        localFrame={f}
        dur={240}
        kick={kick}
        topPx={SAFE.top + 32}
      />

      {/* Crimson impact flash on Drop #1 */}
      <AbsoluteFill
        style={{
          background: 'radial-gradient(circle at 50% 44%, rgba(255,110,85,0.82) 0%, rgba(255,59,48,0.18) 46%, transparent 74%)',
          opacity: flash,
          mixBlendMode: 'screen',
          pointerEvents: 'none',
        }}
      />

      <div
        style={{
          position: 'absolute',
          top: 1034,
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
            fontSize: 72,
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
            fontSize: 21,
            fontWeight: 600,
            letterSpacing: '0.24em',
            color: 'rgba(245,245,247,0.82)',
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
   S3: 480..719 (8.00 - 12.00s) — Real Products (ZERO pill overlap!)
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
        width={936}
        height={527}
        topPx={734}
        rotX={lerp(6, 1.5, pan)}
        rotY={lerp(7, -6, pan)}
        tx={lerp(180, 0, easeOutExpo(prog(f, 0, 18)))}
        scale={lerp(0.99, 1.04, pan) + kick * 0.016}
        glowRgb="255,59,48"
        kick={kick}
      >
        <OffthreadVideo src={staticFile('media/clip_work.mp4')} muted playbackRate={0.5} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
      </StageGlass>

      <EditorialTitle
        kicker="REAL PRODUCTS"
        headline="NOT JUST MOCKUPS."
        accent="#ff3b30"
        localFrame={f}
        dur={240}
        kick={kick}
        topPx={SAFE.top + 32}
      />

      {/* Cleanly positioned BELOW the glass viewport (zero overlap!) */}
      <div
        style={{
          position: 'absolute',
          top: 1052,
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
                padding: '12px 22px',
                borderRadius: 999,
                fontFamily: "'Inter', sans-serif",
                fontSize: 19,
                fontWeight: 600,
                letterSpacing: '0.15em',
                color: active ? '#07070a' : 'rgba(245,245,247,0.62)',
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
   S4: 720..959 (12.00 - 16.00s) — Wireframe → Living Game World
   ================================================================== */
const SceneSketchToAlive: React.FC = () => {
  const f = useCurrentFrame();
  const gf = CUE.bar3 + f;
  const kick = kickAt(gf);
  const revealed = f >= 76;
  const glowRgb = revealed ? '0,224,255' : '120,160,255';
  const hit = f >= 76 && f < 106 ? lerp(1.06, 1.0, easeOutExpo(prog(f, 76, 106))) : 1.0;

  return (
    <AbsoluteFill style={{ background: '#040509' }}>
      <LiveAtmosphere globalFrame={gf} rgb={glowRgb} baseGlow={revealed ? 0.28 : 0.18} rayStrength={revealed ? 0.24 : 0.14} />

      <StageGlass
        width={912}
        height={573}
        topPx={788}
        rotX={lerp(4.5, 0.5, easeOutCubic(prog(f, 0, 90)))}
        rotY={lerp(-4.5, 4.0, easeInOutCubic(prog(f, 0, 239)))}
        scale={lerp(0.95, 1.02, easeInOutCubic(prog(f, 0, 239))) * hit + kick * 0.015}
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
        topPx={SAFE.top + 32}
      />
    </AbsoluteFill>
  );
};

/* ==================================================================
   S5: 960..1139 (16.00 - 19.00s) — 4-Mood Snap (Dots cleanly below card!)
   ================================================================== */
const MOODS = [
  { hex: '#ff3b30', rgb: '255,59,48', img: 'media/hero_crimson.png', start: 0 },
  { hex: '#3b82ff', rgb: '59,130,255', img: 'media/hero_blue.png', start: 36 },
  { hex: '#8b5cf6', rgb: '139,92,246', img: 'media/hero_violet.png', start: 72 },
  { hex: '#f59e0b', rgb: '245,158,11', img: 'media/hero_amber.png', start: 108 },
];

const SceneMoodFlip: React.FC = () => {
  const f = useCurrentFrame();
  const gf = CUE.bar4 + f;
  const kick = kickAt(gf);
  let idx = 0;
  for (let i = 0; i < MOODS.length; i++) if (f >= MOODS[i].start) idx = i;
  const localSnap = f - MOODS[idx].start;
  const mood = MOODS[idx];
  const snapKick = lerp(1.06, 1.0, easeOutExpo(prog(localSnap, 0, 14)));
  const fadeOut = 1 - easeInExpo(prog(f, 162, 179));

  return (
    <AbsoluteFill style={{ background: '#040406', opacity: fadeOut }}>
      <LiveAtmosphere globalFrame={gf} rgb={mood.rgb} baseGlow={0.34} rayStrength={0.28} />

      <StageGlass
        width={912}
        height={513}
        topPx={744}
        rotX={2}
        rotY={idx % 2 === 0 ? -3 : 3}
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

      <EditorialTitle kicker="ONE SYSTEM" headline="FOUR MOODS." accent={mood.hex} localFrame={f} dur={180} kick={kick} topPx={SAFE.top + 32} />

      <div
        style={{
          position: 'absolute',
          top: 1054,
          left: 0,
          right: 0,
          display: 'flex',
          justifyContent: 'center',
          gap: 20,
        }}
      >
        {MOODS.map((m, i) => (
          <div
            key={m.hex}
            style={{
              width: i === idx ? 58 : 16,
              height: 16,
              borderRadius: 999,
              background: m.hex,
              opacity: i === idx ? 1 : 0.3,
              boxShadow: i === idx ? `0 0 28px ${m.hex}` : 'none',
            }}
          />
        ))}
      </div>
    </AbsoluteFill>
  );
};

/* ==================================================================
   S6: 1140..1199 (19.00 - 20.00s) — BLACKOUT SILENCE (Sparta 47.035 -> 47.990s)
   ================================================================== */
const SceneSilenceBreath: React.FC = () => {
  const f = useCurrentFrame();
  const op = Math.min(easeOutCubic(prog(f, 4, 18)), 1 - easeInExpo(prog(f, 46, 59)));
  return (
    <AbsoluteFill style={{ background: '#030305', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <div
        style={{
          position: 'absolute',
          top: '39%',
          left: SAFE.left,
          right: W - SAFE.right,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 22,
          opacity: op,
          transform: `translateY(${lerp(8, 0, easeOutCubic(prog(f, 4, 24)))}px)`,
        }}
      >
        <div
          style={{
            fontFamily: "'Plus Jakarta Sans', sans-serif",
            fontSize: 50,
            fontWeight: 500,
            letterSpacing: '-0.015em',
            color: 'rgba(245,245,247,0.94)',
            textAlign: 'center',
          }}
        >
          All built by <span style={{ color: '#ff3b30', fontWeight: 700 }}>one person.</span>
        </div>
        <div style={{ width: lerp(18, 86, easeOutExpo(prog(f, 8, 34))), height: 3, borderRadius: 99, background: '#ff3b30', boxShadow: '0 0 18px rgba(255,59,48,0.75)' }} />
      </div>
    </AbsoluteFill>
  );
};

/* ==================================================================
   S7: 1200..1439 (20.00 - 24.00s) — DROP #2! Clean Human-Language Proof Stats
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

      <AbsoluteFill
        style={{
          background: 'radial-gradient(circle at 50% 44%, rgba(255,105,80,0.85) 0%, rgba(255,59,48,0.16) 46%, transparent 74%)',
          opacity: flash,
          mixBlendMode: 'screen',
          pointerEvents: 'none',
        }}
      />

      <EditorialTitle kicker="VERIFIED LIVE" headline="THE NUMBERS." accent="#ff3b30" localFrame={f} dur={240} kick={kick} topPx={SAFE.top + 16} />

      <div
        style={{
          position: 'absolute',
          top: SAFE.top + 168,
          left: SAFE.left + 16,
          right: W - SAFE.right + 16,
          display: 'grid',
          gridTemplateColumns: '1fr',
          gap: 20,
          opacity: exit,
        }}
      >
        {HUMAN_STATS.map((s) => {
          const t = easeOutExpo(prog(f, s.beat, s.beat + 18));
          const pop = lerp(1.14, 1.0, easeOutExpo(prog(f, s.beat, s.beat + 20)));
          return (
            <div
              key={s.unit}
              style={{
                padding: '24px 34px',
                borderRadius: 22,
                background: 'rgba(14,14,20,0.84)',
                border: `1.5px solid rgba(255,255,255,${(0.11 + kick * 0.12).toFixed(2)})`,
                boxShadow: `0 22px 60px rgba(0,0,0,0.65), 0 0 ${kick * 45}px rgba(255,59,48,0.22)`,
                backdropFilter: 'blur(12px)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                opacity: t,
                transform: `translateY(${lerp(24, 0, t)}px) scale(${pop})`,
              }}
            >
              <div style={{ fontFamily: "'Anton', sans-serif", fontSize: 102, lineHeight: 0.9, color: s.color, letterSpacing: '0.01em' }}>
                {s.val}
              </div>
              <div
                style={{
                  fontFamily: "'Inter', sans-serif",
                  fontSize: 21,
                  fontWeight: 700,
                  letterSpacing: '0.16em',
                  color: 'rgba(245,245,247,0.84)',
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
   S8: 1440..1679 (24.00 - 28.00s) — Beat-Synced Curated Dark Showcase → Poster
   ================================================================== */
const MONTAGE = [
  { img: 'media/proj_yulya_card.png', tag: 'AI VOICE COMPANION', rgb: '139,92,246' },
  { img: 'media/proj_yulya-models.png', tag: '8 OPEN AI MODELS', rgb: '163,230,53' },
  { img: 'media/proj_learnexa.png', tag: 'SKILL EXCHANGE', rgb: '16,185,129' },
  { img: 'media/proj_brand-identity.png', tag: 'BRAND SYSTEMS', rgb: '245,180,40' },
  { img: 'media/proj_graphic-design.png', tag: 'VISUAL DESIGN', rgb: '255,59,48' },
];

const SceneWorldMontage: React.FC = () => {
  const f = useCurrentFrame();
  const gf = CUE.bar6 + f;
  const kick = kickAt(gf);
  const inPoster = f >= 150;
  const mIdx = Math.min(MONTAGE.length - 1, Math.floor(f / 30));
  const mLocal = f - mIdx * 30;
  const item = MONTAGE[mIdx];

  return (
    <AbsoluteFill style={{ background: '#040406' }}>
      <LiveAtmosphere globalFrame={gf} rgb={inPoster ? '255,59,48' : item.rgb} baseGlow={0.28} rayStrength={0.22} />

      {!inPoster ? (
        <>
          <StageGlass
            width={912}
            height={513}
            topPx={788}
            rotX={lerp(5, 0, easeOutExpo(prog(mLocal, 0, 12)))}
            rotY={mIdx % 2 === 0 ? -3.5 : 3.5}
            scale={lerp(1.06, 1.0, easeOutExpo(prog(mLocal, 0, 14))) + kick * 0.015}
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
            topPx={SAFE.top + 32}
          />
        </>
      ) : (
        <AbsoluteFill style={{ background: '#040406' }}>
          <LiveAtmosphere globalFrame={gf} rgb="255,59,48" baseGlow={0.24} rayStrength={0.18} />
          <div
            style={{
              position: 'absolute',
              left: '50%',
              top: 310,
              width: 640,
              marginLeft: -320,
              borderRadius: 24,
              overflow: 'hidden',
              border: '1.5px solid rgba(255,255,255,0.16)',
              boxShadow: `0 44px 120px rgba(0,0,0,0.88), 0 0 ${70 + kick * 65}px rgba(255,59,48,0.34)`,
              transform: `scale(${lerp(1.12, 1.0, easeOutExpo(prog(f, 150, 174)))})`,
              transformOrigin: 'center center',
            }}
          >
            <Img src={staticFile('media/poster_card.png')} style={{ width: '100%', display: 'block' }} />
          </div>
          {/* URL + Handle arrives cleanly underneath poster at 26.6s -> hands off seamlessly into SceneOutro! */}
          <div
            style={{
              position: 'absolute',
              top: 948,
              left: SAFE.left,
              right: W - SAFE.right,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 14,
              opacity: easeOutExpo(prog(f, 156, 176)),
              transform: `translateY(${lerp(18, 0, easeOutExpo(prog(f, 156, 176)))}px) scale(${1 + kick * 0.012})`,
            }}
          >
            <div
              style={{
                padding: '18px 46px',
                borderRadius: 999,
                background: 'rgba(8,8,12,0.86)',
                border: '1.5px solid rgba(255,59,48,0.58)',
                boxShadow: '0 0 54px rgba(255,59,48,0.32), 0 22px 54px rgba(0,0,0,0.72)',
                backdropFilter: 'blur(16px)',
                fontFamily: "'Anton', sans-serif",
                fontSize: 58,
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
                fontSize: 25,
                fontWeight: 600,
                letterSpacing: '0.18em',
                color: 'rgba(245,245,247,0.90)',
                textShadow: '0 4px 20px rgba(0,0,0,0.9)',
              }}
            >
              @moheith_mayura
            </div>
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};

/* ==================================================================
   S9: 1680..1919 (28.00 - 32.00s) — Seamless Pull-Out + ZERO Overlap URL CTA
   ================================================================== */
const SceneOutro: React.FC<{ hasBlender: boolean }> = ({ hasBlender }) => {
  const f = useCurrentFrame();
  const gf = CUE.bar7 + f;
  const kick = kickAt(gf);
  const pullStart = 68;
  const pullMix = hasBlender ? easeInOutCubic(prog(f, pullStart, pullStart + 26)) : 0;
  // Already visible entering from SceneWorldMontage! Fade cleanly at f=52..66 before 3D zoom-out covers DESIGN IT. SHIP IT.
  const ctaOp = 1 - easeInExpo(prog(f, 52, 66));
  const bFrame = Math.max(0, f - pullStart);

  return (
    <AbsoluteFill style={{ background: '#040406' }}>
      <LiveAtmosphere globalFrame={gf} rgb="255,59,48" baseGlow={0.22} rayStrength={0.14} />

      <AbsoluteFill style={{ opacity: hasBlender ? 1 - pullMix : 1 }}>
        <div
          style={{
            position: 'absolute',
            left: '50%',
            top: 310,
            width: 640,
            marginLeft: -320,
            borderRadius: 24,
            overflow: 'hidden',
            border: '1.5px solid rgba(255,255,255,0.14)',
            boxShadow: '0 40px 110px rgba(0,0,0,0.85), 0 0 80px rgba(255,59,48,0.24)',
            transform: `scale(${lerp(1.0, 0.96, easeInOutCubic(prog(f, 0, 80)))})`,
          }}
        >
          <Img src={staticFile('media/poster_card.png')} style={{ width: '100%', display: 'block' }} />
        </div>
      </AbsoluteFill>

      {hasBlender && f >= pullStart && (
        <AbsoluteFill style={{ opacity: pullMix }}>
          <Sequence from={pullStart} durationInFrames={180}>
            <OffthreadVideo src={staticFile('media/blender_outro.mp4')} muted style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
          </Sequence>
        </AbsoluteFill>
      )}

      {/* Calm URL + Handle cleanly BELOW poster (y=948..1110, ZERO overlap!) */}
      <div
        style={{
          position: 'absolute',
          top: 948,
          left: SAFE.left,
          right: W - SAFE.right,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 14,
          opacity: ctaOp,
          transform: `translateY(${lerp(18, 0, easeOutExpo(prog(f, 12, 34)))}px) scale(${1 + kick * 0.012})`,
        }}
      >
        <div
          style={{
            padding: '18px 46px',
            borderRadius: 999,
            background: 'rgba(8,8,12,0.86)',
            border: '1.5px solid rgba(255,59,48,0.58)',
            boxShadow: '0 0 54px rgba(255,59,48,0.32), 0 22px 54px rgba(0,0,0,0.72)',
            backdropFilter: 'blur(16px)',
            fontFamily: "'Anton', sans-serif",
            fontSize: 58,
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
            fontSize: 25,
            fontWeight: 600,
            letterSpacing: '0.18em',
            color: 'rgba(245,245,247,0.90)',
            textShadow: '0 4px 20px rgba(0,0,0,0.9)',
          }}
        >
          @moheith_mayura
        </div>
      </div>

      {bFrame >= 166 && !hasBlender && (
        <AbsoluteFill
          style={{
            background: '#040406',
            opacity: easeInOutCubic(prog(bFrame, 166, 179)) * 0.90,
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
