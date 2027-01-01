# video/V2/scripts/generate_live_oleds.py
# Generates TRUE live-wallpaper animated frame sequences (seamless loops) + 4K masters for:
#   1. 90-deg Curved TRYX CPU OLED (pure anime girl live wallpaper — breathing, flowing hair/cloak,
#      natural eye blink + glowing iris flare, blazing wrapping katana plasma surge, drifting embers;
#      ZERO text clutter, ZERO Chinese words, ZERO OLED Sync/Overdrive!)
#   2. Under-Monitor Ultra-Wide OLED Mini-Bar (100% pure portfolio-related live companion dock:
#      MOHIETH | FULL-STACK · AI · WEBGL | live anime eclipse + drifting sakura petals | 4+ YRS · 10+ APPS · 8 AI · MOHEITH.TECH
#      + animated build waveform; ZERO "LIVE PORTFOLIO", ZERO "OLED SYNC", ZERO "OVERDRIVE", ZERO Chinese words!)
#   3. Top-of-PC 4-Pane Portfolio Telemetry Glass Cubes & 15-Key Developer Stream Deck textures!
import math
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

V2_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(V2_DIR, "blender", "textures")
SITE_DIR = os.path.join(V2_DIR, "site")

N_FRAMES = 16  # Smooth seamless loop (16 frames -> renders crisp animated GIFs & maps cleanly to 112.15 BPM)

def load_font(size, bold=False, display=False):
    candidates = []
    if display:
        candidates += [r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
    elif bold:
        candidates += [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
    else:
        candidates += [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()

def build_aio_live_sequence(mode: str, n_frames: int = N_FRAMES, size=(1920, 960)):
    """Builds a true 2.5D Wallpaper-Engine live-animated loop for the 90-deg Curved CPU OLED."""
    src_path = os.path.join(TEX_DIR, f"aio_anime_{mode}_raw.png")
    out_dir = os.path.join(TEX_DIR, f"live_aio_{mode}")
    os.makedirs(out_dir, exist_ok=True)

    base_bgr = cv2.imread(src_path, cv2.IMREAD_COLOR)
    if base_bgr is None:
        raise FileNotFoundError(src_path)
    W, H = size
    base = cv2.resize(base_bgr, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

    # Accent BGR colors (OpenCV uses B, G, R)
    if mode == "crimson":
        acc_bgr = np.array([0.12, 0.14, 1.00], dtype=np.float32)
        hot_bgr = np.array([0.65, 0.72, 1.00], dtype=np.float32)
        lid_bgr = np.array([0.10, 0.08, 0.11], dtype=np.float32)  # dark anime upper eyelid lash tone
    else:
        acc_bgr = np.array([1.00, 0.56, 0.08], dtype=np.float32)
        hot_bgr = np.array([1.00, 0.90, 0.68], dtype=np.float32)
        lid_bgr = np.array([0.12, 0.10, 0.09], dtype=np.float32)

    # Normalized pixel grids
    xs = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    grid_x = np.broadcast_to(xs * (W - 1), (H, W)).copy()
    grid_y = np.broadcast_to(ys * (H - 1), (H, W)).copy()

    # Smooth spatial masks for natural 2.5D motion:
    # 1) Character body/head breathing region (x < 0.52, avoiding hard screen edges)
    char_mask = np.clip((0.54 - xs) / 0.14, 0.0, 1.0) * np.clip((ys - 0.04) / 0.10, 0.0, 1.0)
    # 2) Flowing hair & cloak region (upper hair crown + left flowing hood/cloak folds, keeping face core stable!)
    face_dist = np.sqrt(((xs - 0.335) / 0.085) ** 2 + ((ys - 0.435) / 0.145) ** 2)
    face_keep = np.clip((face_dist - 0.78) / 0.45, 0.0, 1.0)
    hair_cloak_mask = np.clip((0.50 - xs) / 0.12, 0.0, 1.0) * face_keep * np.clip((ys - 0.05) / 0.10, 0.0, 1.0)
    # 3) Glowing katana & energy slash region (x > 0.42, weighted by luminance/saturation of blade energy!)
    lum = base.max(axis=2)
    sat = np.where(lum > 0.04, (lum - base.min(axis=2)) / (lum + 1e-5), 0.0)
    blade_zone = np.clip((xs - 0.41) / 0.08, 0.0, 1.0)
    blade_energy = np.clip((lum - 0.18) * 1.9, 0.0, 1.0) * np.clip((sat - 0.15) * 2.2 + lum * 0.65, 0.0, 1.0) * blade_zone
    blade_energy = cv2.GaussianBlur(blade_energy, (0, 0), 5.0)

    # 4) Exact eye centers detected on aio_anime_crimson_raw.png:
    #    Left eye: (0.3012, 0.4214), Right eye: (0.3673, 0.4283)
    eyes = [
        (0.3012, 0.4214, 0.024, 0.036),
        (0.3673, 0.4283, 0.022, 0.034),
    ]
    # Precompute iris glow mask (bright saturated iris pixels inside eyes)
    iris_mask = np.zeros((H, W), dtype=np.float32)
    for ecx, ecy, erx, ery in eyes:
        d = np.sqrt(((xs - ecx) / (erx * 1.35)) ** 2 + ((ys - ecy) / (ery * 1.35)) ** 2)
        iris_mask = np.maximum(iris_mask, np.clip(1.0 - d, 0.0, 1.0))
    iris_glow = iris_mask * np.clip((lum - 0.25) * 2.4, 0.0, 1.0)

    # Deterministic seamless-looping 3D-parallax glowing embers & plasma sparks (85 particles!)
    rng = np.random.default_rng(42 if mode == "crimson" else 42)
    n_pts = 85
    p_x0 = rng.uniform(0.02, 0.98, n_pts)
    p_y0 = rng.uniform(0.08, 0.96, n_pts)
    p_vx = rng.choice([1, 2], n_pts, p=[0.65, 0.35]).astype(np.float32) * 0.32  # wraps seamlessly mod 1.0!
    p_vy = -rng.choice([1, 2], n_pts, p=[0.7, 0.3]).astype(np.float32) * 0.26
    p_rad = rng.uniform(1.8, 5.2, n_pts)
    p_len = rng.uniform(10.0, 38.0, n_pts)
    p_phase = rng.uniform(0.0, 2 * math.pi, n_pts)
    p_bright = rng.uniform(0.55, 1.15, n_pts)

    # Also build 10 curved katana plasma spark ribbons that zip along the blade trajectory (0.44,0.68) -> (0.98,0.40)
    n_sparks = 14
    s_t0 = rng.uniform(0.0, 1.0, n_sparks)
    s_yoff = rng.uniform(-0.10, 0.10, n_sparks)
    s_scale = rng.uniform(0.7, 1.4, n_sparks)

    frames_pil = []
    for fi in range(n_frames):
        t = fi / float(n_frames)  # [0, 1) seamless loop!
        ang = 2.0 * math.pi * t

        # A. Dense 2.5D Wallpaper-Engine Mesh Displacement Field:
        # 1) Expressive breathing chest/head + subtle sword-ready stance shift
        breath_y = math.sin(ang) * 9.5 * char_mask
        breath_x = math.sin(ang - 0.65) * 6.0 * char_mask

        # 2) Dramatic wind-blown hair strands & billowing dark cloak ripples (multi-harmonic traveling waves!)
        wave1 = np.sin(xs * 24.0 + ys * 8.5 - ang * 2.0) * 9.5
        wave2 = np.cos(xs * 38.0 - ys * 15.0 - ang * 1.0) * 4.5
        hair_dx = (wave1 + wave2) * hair_cloak_mask
        hair_dy = (wave1 * 0.55 - wave2 * 0.45) * hair_cloak_mask

        # 3) Katana energy plasma heat-shimmer & slash sway wrapping across the 90-deg bend!
        k_wave = np.sin(xs * 26.0 - ang * 2.0) * 7.5 * blade_energy
        k_dy = (np.cos(xs * 22.0 - ang * 2.0) * 6.5 + math.sin(ang) * 5.0) * blade_energy

        map_x = (grid_x - breath_x - hair_dx - k_wave).astype(np.float32)
        map_y = (grid_y - breath_y - hair_dy - k_dy).astype(np.float32)

        warped = cv2.remap(base, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))

        # B. Intense Anime Glowing Iris Energy Pulse + Subtle Luminous Eye-Glint Flare (zero painted grey boxes!)
        iris_pulse = 0.25 + 0.65 * (0.5 + 0.5 * math.sin(ang * 2.0 - 0.4))
        ig_blur = cv2.GaussianBlur(iris_glow, (0, 0), 11.0)
        warped = np.clip(warped + ig_blur[..., None] * acc_bgr[None, None, :] * iris_pulse +
                         iris_glow[..., None] * hot_bgr[None, None, :] * (iris_pulse * 0.62), 0.0, 1.0)

        # C. Blazing Katana Energy Plasma Surge sweeping continuously from hilt -> blade tip across the 90-deg curve!
        u_blade = (xs - 0.42) / 0.58
        front1 = np.exp(-(((u_blade - ((t * 1.0) % 1.0)) + 0.5) % 1.0 - 0.5) ** 2 / (2.0 * 0.12 ** 2))
        front2 = np.exp(-(((u_blade - ((t * 1.0 + 0.50) % 1.0)) + 0.5) % 1.0 - 0.5) ** 2 / (2.0 * 0.09 ** 2))
        surge = (front1 + 0.78 * front2) * blade_energy
        warped = np.clip(warped + surge[..., None] * acc_bgr[None, None, :] * 0.65 +
                         (surge ** 2)[..., None] * hot_bgr[None, None, :] * 0.72, 0.0, 1.0)

        # D. Organic Anime Embers, Flame Shards & Tapered Katana Plasma Trails!
        fx = np.zeros((H, W, 3), dtype=np.float32)
        # 1) Soft organic glowing ember shards drifting seamlessly upward-right with gentle curve
        for pi in range(n_pts):
            px_f = ((p_x0[pi] + p_vx[pi] * t) % 1.0) * W
            py_f = ((p_y0[pi] + p_vy[pi] * t + 0.025 * math.sin(ang * 2.0 + p_phase[pi])) % 1.0) * H
            px, py = int(px_f), int(py_f)
            twinkle = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(ang * 2.0 + p_phase[pi]))
            b_val = p_bright[pi] * twinkle
            r1 = max(2, int(p_rad[pi] * 1.85))
            r2 = max(1, int(p_rad[pi] * 0.55))
            tilt = -26 + int(12 * math.sin(p_phase[pi]))
            # Tapered ember shard (no symmetric circle-on-a-stick!)
            col_outer = tuple((acc_bgr * b_val * 0.92).tolist())
            col_core = tuple((hot_bgr * b_val * 1.08).tolist())
            cv2.ellipse(fx, (px, py), (r1 * 2, max(1, r2)), tilt, 0, 360, col_outer, -1, cv2.LINE_AA)
            cv2.ellipse(fx, (px + r1 // 2, py - r2 // 2), (r1, max(1, r2 // 2)), tilt, 0, 360, col_core, -1, cv2.LINE_AA)

        # 2) Blazing tapered katana plasma wisps racing along the blade trajectory across the 90-deg curve!
        for si in range(n_sparks):
            st = (s_t0[si] + t) % 1.0
            sx = int((0.46 + st * 0.52) * W)
            sy = int((0.64 - st * 0.25 + s_yoff[si] * (0.35 + 0.65 * st)) * H)
            fade = math.sin(math.pi * st) ** 0.75
            sl = int(52 * s_scale[si])
            col_o = tuple((acc_bgr * fade * 0.95).tolist())
            col_s = tuple((hot_bgr * fade * 1.15).tolist())
            # Tapered teardrop flame wisp (leading bright head + fading tail behind!)
            cv2.ellipse(fx, (sx - sl // 3, sy + int(sl * 0.14)), (sl, max(2, int(4 * s_scale[si]))), -24, 0, 360, col_o, -1, cv2.LINE_AA)
            cv2.ellipse(fx, (sx + sl // 6, sy - int(sl * 0.06)), (sl // 2, max(1, int(2.2 * s_scale[si]))), -24, 0, 360, col_s, -1, cv2.LINE_AA)

        # Soft bloom halo on embers & streaks
        fx_glow = cv2.GaussianBlur(fx, (0, 0), 9.0)
        final_bgr = np.clip(warped + fx * 0.85 + fx_glow * 0.75, 0.0, 1.0)

        # Crisp subtle OLED edge vignette (zero text, pure edge-to-edge live anime wallpaper!)
        vig = np.clip(1.0 - 0.18 * (np.abs(xs - 0.5) * 2.0) ** 4, 0.75, 1.0) * np.clip(1.0 - 0.22 * (np.abs(ys - 0.5) * 2.0) ** 4, 0.72, 1.0)
        final_bgr = np.clip(final_bgr * vig[..., None], 0.0, 1.0)

        out_u8 = (final_bgr * 255.0).astype(np.uint8)
        fp = os.path.join(out_dir, f"frame_{fi:02d}.png")
        cv2.imwrite(fp, out_u8)
        if fi == 4:
            # Also save crisp 4K static fallback master (pure textless anime girl live frame!)
            hi = cv2.resize(out_u8, (3840, 1920), interpolation=cv2.INTER_LANCZOS4)
            cv2.imwrite(os.path.join(TEX_DIR, f"aio_panorama_{mode}.png"), hi)
        if fi % 1 == 0:
            frames_pil.append(Image.fromarray(cv2.cvtColor(cv2.resize(out_u8, (640, 320)), cv2.COLOR_BGR2RGB)))

    # Save animated preview GIF of the curved OLED live wallpaper itself!
    gif_p = os.path.join(V2_DIR, "previews", f"oled_cpu_live_{mode}.gif")
    frames_pil[0].save(gif_p, save_all=True, append_images=frames_pil[1:], duration=67, loop=0)
    print(f"Built {n_frames} live CPU OLED frames ({mode}, {W}x{H}) + preview GIF: {gif_p}")

def build_minibar_live_sequence(mode: str, n_frames: int = N_FRAMES, size=(1920, 440)):
    """Builds a 100% pure portfolio-related live-animated OLED Mini-Bar sequence!
    ZERO 'LIVE PORTFOLIO', ZERO 'OLED SYNC', ZERO 'OVERDRIVE', ZERO Chinese characters, ZERO '112 BPM'."""
    src_path = os.path.join(TEX_DIR, f"minibar_anime_{mode}_raw.png")
    out_dir = os.path.join(TEX_DIR, f"live_minibar_{mode}")
    os.makedirs(out_dir, exist_ok=True)

    base_bgr = cv2.imread(src_path, cv2.IMREAD_COLOR)
    W, H = size
    base = cv2.resize(base_bgr, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

    if mode == "crimson":
        acc_bgr = np.array([0.14, 0.16, 1.00], dtype=np.float32)
        hot_bgr = np.array([0.64, 0.72, 1.00], dtype=np.float32)
        acc_rgb = (255, 38, 42)
        bright_rgb = (255, 138, 132)
    else:
        acc_bgr = np.array([1.00, 0.56, 0.08], dtype=np.float32)
        hot_bgr = np.array([1.00, 0.90, 0.68], dtype=np.float32)
        acc_rgb = (24, 148, 255)
        bright_rgb = (138, 214, 255)

    xs = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    grid_x = np.broadcast_to(xs * (W - 1), (H, W)).copy()
    grid_y = np.broadcast_to(ys * (H - 1), (H, W)).copy()

    # Eclipse corona region & sweeping sakura ribbon mask
    eclipse_dist = np.sqrt(((xs - 0.385) / 0.105) ** 2 + ((ys - 0.31) / 0.30) ** 2)
    corona_ring = np.exp(-((eclipse_dist - 0.85) / 0.28) ** 2)
    samurai_cloak = np.clip(1.0 - np.abs(xs - 0.39) / 0.11, 0.0, 1.0) * np.clip((ys - 0.28) / 0.20, 0.0, 1.0)

    # Smooth OLED dark wing fades so typography on left & right wings pops cleanly on jet-black OLED
    wing_l = np.clip((0.27 - xs) / 0.12, 0.0, 1.0) * 0.72
    wing_r = np.clip((xs - 0.71) / 0.12, 0.0, 1.0) * 0.72
    wing_dim = 1.0 - np.maximum(wing_l, wing_r)

    # Deterministic drifting glowing sakura petals & light trails (55 petals)
    rng = np.random.default_rng(108)
    n_pet = 55
    px0 = rng.uniform(0.0, 1.0, n_pet)
    py0 = rng.uniform(0.08, 0.92, n_pet)
    pvx = rng.choice([1, 2], n_pet, p=[0.7, 0.3]).astype(np.float32) * 0.28
    pvy = rng.uniform(-0.14, 0.10, n_pet)
    prad = rng.uniform(2.5, 6.0, n_pet)
    pph = rng.uniform(0.0, 2 * math.pi, n_pet)

    f_brand = load_font(76, display=True)
    f_sub   = load_font(17, bold=True)
    f_tag   = load_font(16, bold=True)
    f_stat_v = load_font(44, display=True)
    f_stat_l = load_font(13, bold=True)
    f_url   = load_font(22, bold=True)

    frames_pil = []
    for fi in range(n_frames):
        t = fi / float(n_frames)
        ang = 2.0 * math.pi * t

        # Subtle wind ripple on samurai scarf/cloak + flowing sakura waves
        dx = np.sin(ys * 18.0 + xs * 10.0 - ang * 2.0) * 3.8 * samurai_cloak
        dy = np.cos(xs * 14.0 - ang * 1.0) * 2.2 * (1.0 - wing_l)
        warped = cv2.remap(base, (grid_x - dx).astype(np.float32), (grid_y - dy).astype(np.float32),
                           interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))

        # Living breathing eclipse solar corona glow
        corona_pulse = 0.24 + 0.32 * (0.5 + 0.5 * math.sin(ang * 2.0))
        warped = np.clip(warped + corona_ring[..., None] * acc_bgr[None, None, :] * corona_pulse, 0.0, 1.0)

        # Drifting glowing sakura petals
        fx = np.zeros((H, W, 3), dtype=np.float32)
        for pi in range(n_pet):
            cx = int(((px0[pi] + pvx[pi] * t) % 1.0) * W)
            cy = int(((py0[pi] + pvy[pi] * t + 0.04 * math.sin(ang * 2.0 + pph[pi])) % 1.0) * H)
            ang_p = int(math.degrees(ang + pph[pi]))
            r1 = max(2, int(prad[pi] * 1.5))
            r2 = max(1, int(prad[pi] * 0.65))
            tw = 0.55 + 0.45 * math.sin(ang * 2.0 + pph[pi])
            cv2.ellipse(fx, (cx, cy), (r1, r2), ang_p, 0, 360, tuple((hot_bgr * tw).tolist()), -1, cv2.LINE_AA)
        fx_glow = cv2.GaussianBlur(fx, (0, 0), 7.0)
        comp = np.clip((warped + fx * 0.78 + fx_glow * 0.65) * wing_dim[..., None], 0.0, 1.0)

        # Render ultra-crisp PURE PORTFOLIO UI overlay (PIL RGBA composited cleanly on top!)
        rgb_u8 = cv2.cvtColor((comp * 255.0).astype(np.uint8), cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb_u8).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Thin sleek bottom accent hairline with traveling light pulse!
        d.rectangle([50, H - 18, W - 50, H - 15], fill=(*acc_rgb, 140))
        pulse_x = int(50 + ((t * 1.0) % 1.0) * (W - 260))
        d.rectangle([pulse_x, H - 19, pulse_x + 180, H - 14], fill=(*bright_rgb, 240))

        # LEFT WING: Pure Mohieth Portfolio Identity (NO Chinese, NO OLED Sync, NO Overdrive!)
        lx = 56
        # Live breathing status dot + section indicator
        dot_a = int(160 + 95 * (0.5 + 0.5 * math.sin(ang * 2.0)))
        d.ellipse([lx, 118, lx + 12, 130], fill=(*acc_rgb, dot_a))
        d.text((lx + 22, 113), "PORTFOLIO  ·  2026", fill=(*bright_rgb, 235), font=f_tag)
        d.text((lx, 142), "MOHIETH", fill=(252, 253, 255, 255), font=f_brand)
        d.text((lx + 2, 242), "FULL-STACK DEV  ·  AI  ·  WEBGL", fill=(224, 230, 242, 215), font=f_sub)
        # Subtle active-build pill
        d.rounded_rectangle([lx, 282, lx + 232, 316], radius=6, fill=(14, 16, 22, 210), outline=(*acc_rgb, 175), width=2)
        d.text((lx + 16, 289), "MOHEITH.TECH", fill=(250, 252, 255, 245), font=f_tag)

        # RIGHT WING: Pure Mayur Portfolio Metrics + Live Animated Build Activity Waveform!
        rx_right = W - 56
        stats = [("4+", "YRS ENG"), ("10+", "SHIPPED"), ("8", "AI MODELS")]
        col_w = 132
        sx0 = rx_right - col_w * 3 + 12
        for si, (val, lbl) in enumerate(stats):
            cx = sx0 + si * col_w
            d.text((cx, 112), val, fill=(255, 255, 255, 255), font=f_stat_v)
            d.text((cx, 166), lbl, fill=(*bright_rgb, 220), font=f_stat_l)
            if si < 2:
                d.line([(cx + col_w - 22, 120), (cx + col_w - 22, 180)], fill=(255, 255, 255, 42), width=1)

        # Live animated smooth build-activity spectrum bars below portfolio metrics
        n_bars = 32
        bar_w = 7
        bar_gap = 5
        total_bw = n_bars * (bar_w + bar_gap)
        bx0 = rx_right - total_bw
        by_bot = 318
        for bi in range(n_bars):
            env = math.sin(math.pi * (bi + 0.5) / n_bars) ** 0.55
            wv = 0.25 + 0.75 * abs(math.sin(bi * 0.34 - ang * 2.0) * math.cos(bi * 0.17 + ang))
            bh = int(14 + 86 * env * wv)
            bx = bx0 + bi * (bar_w + bar_gap)
            d.rounded_rectangle([bx, by_bot - bh, bx + bar_w, by_bot], radius=3, fill=(*acc_rgb, 230))
            d.rounded_rectangle([bx, by_bot - bh, bx + bar_w, min(by_bot, by_bot - bh + 12)], radius=3, fill=(*bright_rgb, 250))

        # Tiny clean featured project ticker below bars
        d.text((bx0, 332), "YULYA LIVE  ·  YULYA STUDIO  ·  LEARNEXA 2.0", fill=(215, 222, 236, 200), font=f_stat_l)

        merged = Image.alpha_composite(img, ov).convert("RGB")
        fp = os.path.join(out_dir, f"frame_{fi:02d}.png")
        merged.save(fp)
        if fi == 4:
            # 4K static master
            merged.resize((3840, 880), Image.Resampling.LANCZOS).save(os.path.join(TEX_DIR, f"minibar_{mode}.png"))
        frames_pil.append(merged.resize((720, 165), Image.Resampling.LANCZOS))

    gif_p = os.path.join(V2_DIR, "previews", f"oled_minibar_live_{mode}.gif")
    frames_pil[0].save(gif_p, save_all=True, append_images=frames_pil[1:], duration=67, loop=0)
    print(f"Built {n_frames} live Portfolio Mini-Bar OLED frames ({mode}, {W}x{H}) + GIF: {gif_p}")

def build_hardware_aux_oleds():
    """Generates pure portfolio-related textures for:
      - Top-of-PC 4-Pane Portfolio Glass Telemetry Dock (topdock_crimson/blue.png)
      - 15-Key Developer Stream Deck Macro Pad (streamdeck_crimson/blue.png)"""
    f_big = load_font(74, display=True)
    f_med = load_font(34, bold=True)
    f_key = load_font(34, display=True)
    f_ksub = load_font(18, bold=True)

    for mode, acc, bright in (
        ("crimson", (255, 36, 40), (255, 138, 132)),
        ("blue",    (22, 148, 255), (140, 214, 255)),
    ):
        # 1. 4-Pane Top-of-PC Portfolio Glass Dock (1600x400 -> 4 clean 400x400 glass panes!)
        im = Image.new("RGB", (1600, 400), (2, 3, 5))
        d = ImageDraw.Draw(im)
        panes = [
            ("MOHIETH", "PORTFOLIO", "01"),
            ("YULYA",   "AI STUDIO", "02"),
            ("10+",     "SHIPPED",   "03"),
            ("8 AI",    "MODELS",    "04"),
        ]
        for idx, (main_t, sub_t, num) in enumerate(panes):
            x0 = idx * 400
            d.rounded_rectangle([x0 + 18, 18, x0 + 382, 382], radius=24, fill=(6, 7, 11), outline=acc, width=4)
            d.rectangle([x0 + 52, 330, x0 + 348, 336], fill=acc)
            d.text((x0 + 42, 42), num, fill=bright, font=f_med)
            d.text((x0 + 42, 138), main_t, fill=(252, 253, 255), font=f_big)
            d.text((x0 + 42, 240), sub_t, fill=bright, font=f_med)
        im.save(os.path.join(TEX_DIR, f"topdock_{mode}.png"))

        # 2. 15-Key Developer Stream Deck Display (5 cols x 3 rows = 1000x600)
        sd = Image.new("RGB", (1000, 600), (3, 4, 6))
        ds = ImageDraw.Draw(sd)
        keys = [
            ("CODE", "VS"), ("GIT", "PUSH"), ("AI", "LLM"), ("3D", "GLSL"), ("SHIP", "PROD"),
            ("HERO", "01"), ("WORK", "02"),  ("PROOF","03"),("BUILD","04"), ("LIVE", "WEB"),
            ("REACT","UI"), ("NEXT", "APP"), ("PY",  "ML"), ("NODE", "API"), ("TECH", "DEV"),
        ]
        for ki, (k_main, k_sub) in enumerate(keys):
            r, c = divmod(ki, 5)
            x0, y0 = c * 200 + 14, r * 200 + 14
            fill_c = (18, 8, 10) if (ki in (0, 2, 4, 9) and mode == "crimson") else (8, 14, 24) if ki in (0, 2, 4, 9) else (9, 10, 14)
            ds.rounded_rectangle([x0, y0, x0 + 172, y0 + 172], radius=20, fill=fill_c, outline=acc, width=3)
            ds.text((x0 + 24, y0 + 44), k_main, fill=(252, 253, 255), font=f_key)
            ds.text((x0 + 26, y0 + 106), k_sub, fill=bright, font=f_ksub)
        sd.save(os.path.join(TEX_DIR, f"streamdeck_{mode}.png"))
    print("Built Top-of-PC 4-Pane Portfolio Dock & 15-Key Stream Deck textures.")

if __name__ == "__main__":
    build_aio_live_sequence("crimson")
    build_aio_live_sequence("blue")
    build_minibar_live_sequence("crimson")
    build_minibar_live_sequence("blue")
    build_hardware_aux_oleds()
