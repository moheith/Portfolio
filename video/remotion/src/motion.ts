// motion.ts — Sparta (Arulo / Mixkit 370) 32.000s @ 60fps exact timeline & easing
export const W = 1080;
export const H = 1920;
export const FPS = 60;
export const TOTAL_FRAMES = 1920; // 32.000s (src 28.000 -> 60.000s)

// Verified 2026 Instagram Reels safe zone (top 14%, bottom 35%, sides 6%)
export const SAFE = {
  left: 65,
  right: 1015,
  top: 269,
  bottom: 1248,
  w: 950,
  h: 979,
};

// Sparta key frame landmarks (measured directly via sparta_micro.py!)
export const CUE = {
  drop1: 240,       // 4.000s (src 32.00s)
  bar2: 480,        // 8.000s (src 36.00s)
  bar3: 720,        // 12.000s (src 40.00s)
  bar4: 960,        // 16.000s (src 44.00s)
  silenceStart: 1142, // 19.035s (src 47.035s)
  drop2: 1200,      // 20.000s (src 48.00s)
  bar6: 1440,       // 24.000s (src 52.00s)
  bar7: 1680,       // 28.000s (src 56.00s)
};

export const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const easeOutExpo = (x: number) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp01(x)));
export const easeInExpo = (x: number) => (x <= 0 ? 0 : Math.pow(2, 10 * clamp01(x) - 10));
export const easeInOutExpo = (x: number) => {
  const t = clamp01(x);
  if (t === 0) return 0;
  if (t === 1) return 1;
  return t < 0.5 ? Math.pow(2, 20 * t - 10) / 2 : (2 - Math.pow(2, -20 * t + 10)) / 2;
};
export const easeOutCubic = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
export const easeInOutCubic = (x: number) => {
  const t = clamp01(x);
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
};
export const prog = (f: number, a: number, b: number) => clamp01((f - a) / Math.max(1, b - a));
