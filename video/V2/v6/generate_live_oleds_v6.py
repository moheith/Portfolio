# video/V2/v6/generate_live_oleds_v6.py
# Generates silky 30fps 64-frame seamless loops (1 exact 4-beat bar = 2.133s @ 112.15 BPM!)
# saved as 1-indexed Blender Image Sequence JPEGs (frame_0001.jpg .. frame_0064.jpg) for:
#   - seq_aio_crimson / seq_aio_blue (1920x960 pure textless live anime wallpaper)
#   - seq_minibar_crimson / seq_minibar_blue (1920x440 pure portfolio dock — zero Chinese/Overdrive/OLED Sync)
import math
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

V6_DIR = os.path.dirname(os.path.abspath(__file__))
V2_DIR = os.path.dirname(V6_DIR)
TEX_DIR = os.path.join(V2_DIR, "blender", "textures")

N_FRAMES = 64  # Exact 4-beat bar at 112.15 BPM (64 / 30 = 2.133s) -> locks pulse dead-on every kick!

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

def build_aio_seq(mode: str, n_frames: int = N_FRAMES, size=(1920, 960)):
    src_path = os.path.join(TEX_DIR, f"aio_anime_{mode}_raw.png")
    out_dir = os.path.join(V6_DIR, f"seq_aio_{mode}")
    os.makedirs(out_dir, exist_ok=True)

    base_bgr = cv2.imread(src_path, cv2.IMREAD_COLOR)
    W, H = size
    base = cv2.resize(base_bgr, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

    if mode == "crimson":
        acc_bgr = np.array([0.08, 0.09, 1.00], dtype=np.float32)
        hot_bgr = np.array([0.45, 0.52, 1.00], dtype=np.float32)
    else:
        acc_bgr = np.array([1.00, 0.56, 0.06], dtype=np.float32)
        hot_bgr = np.array([1.00, 0.90, 0.65], dtype=np.float32)

    xs = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    grid_x = np.broadcast_to(xs * (W - 1), (H, W)).copy()
    grid_y = np.broadcast_to(ys * (H - 1), (H, W)).copy()

    char_mask = np.clip((0.54 - xs) / 0.14, 0.0, 1.0) * np.clip((ys - 0.04) / 0.10, 0.0, 1.0)
    face_dist = np.sqrt(((xs - 0.335) / 0.085) ** 2 + ((ys - 0.435) / 0.145) ** 2)
    face_keep = np.clip((face_dist - 0.78) / 0.45, 0.0, 1.0)
    hair_cloak_mask = np.clip((0.50 - xs) / 0.12, 0.0, 1.0) * face_keep * np.clip((ys - 0.05) / 0.10, 0.0, 1.0)

    lum = base.max(axis=2)
    sat = np.where(lum > 0.04, (lum - base.min(axis=2)) / (lum + 1e-5), 0.0)
    blade_zone = np.clip((xs - 0.41) / 0.08, 0.0, 1.0)
    blade_energy = np.clip((lum - 0.18) * 1.9, 0.0, 1.0) * np.clip((sat - 0.15) * 2.2 + lum * 0.65, 0.0, 1.0) * blade_zone
    blade_energy = cv2.GaussianBlur(blade_energy, (0, 0), 5.0)

    eyes = [(0.3012, 0.4214, 0.024, 0.036), (0.3673, 0.4283, 0.022, 0.034)]
    iris_mask = np.zeros((H, W), dtype=np.float32)
    for ecx, ecy, erx, ery in eyes:
        d = np.sqrt(((xs - ecx) / (erx * 1.35)) ** 2 + ((ys - ecy) / (ery * 1.35)) ** 2)
        iris_mask = np.maximum(iris_mask, np.clip(1.0 - d, 0.0, 1.0))
    iris_glow = iris_mask * np.clip((lum - 0.25) * 2.4, 0.0, 1.0)
    ig_blur = cv2.GaussianBlur(iris_glow, (0, 0), 11.0)

    vig = np.clip(1.0 - 0.18 * (np.abs(xs - 0.5) * 2.0) ** 4, 0.75, 1.0) * np.clip(1.0 - 0.22 * (np.abs(ys - 0.5) * 2.0) ** 4, 0.72, 1.0)

    rng = np.random.default_rng(42)
    n_pts = 95
    p_x0 = rng.uniform(0.02, 0.98, n_pts)
    p_y0 = rng.uniform(0.08, 0.96, n_pts)
    p_vx = rng.choice([1, 2], n_pts, p=[0.65, 0.35]).astype(np.float32) * 0.40
    p_vy = -rng.choice([1, 2], n_pts, p=[0.7, 0.3]).astype(np.float32) * 0.30
    p_rad = rng.uniform(1.8, 5.0, n_pts)
    p_phase = rng.uniform(0.0, 2 * math.pi, n_pts)
    p_bright = rng.uniform(0.55, 1.15, n_pts)

    n_sparks = 16
    s_t0 = rng.uniform(0.0, 1.0, n_sparks)
    s_yoff = rng.uniform(-0.10, 0.10, n_sparks)
    s_scale = rng.uniform(0.7, 1.4, n_sparks)

    for fi in range(n_frames):
        t = fi / float(n_frames)
        ang = 2.0 * math.pi * t
        # 4 beats per 64-frame bar -> beat_pulse peaks sharp on every 16th frame!
        beat_phase = (t * 4.0) % 1.0
        beat_kick = math.exp(-beat_phase * 5.5)

        breath_y = math.sin(ang) * 9.5 * char_mask
        breath_x = math.sin(ang - 0.65) * 6.0 * char_mask
        wave1 = np.sin(xs * 24.0 + ys * 8.5 - ang * 2.0) * 9.5
        wave2 = np.cos(xs * 38.0 - ys * 15.0 - ang * 1.0) * 4.5
        hair_dx = (wave1 + wave2) * hair_cloak_mask
        hair_dy = (wave1 * 0.55 - wave2 * 0.45) * hair_cloak_mask
        k_wave = np.sin(xs * 26.0 - ang * 2.0) * 7.5 * blade_energy
        k_dy = (np.cos(xs * 22.0 - ang * 2.0) * 6.5 + math.sin(ang) * 5.0) * blade_energy

        warped = cv2.remap(base, (grid_x - breath_x - hair_dx - k_wave).astype(np.float32),
                           (grid_y - breath_y - hair_dy - k_dy).astype(np.float32),
                           interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))

        # Kick-synced iris luminescence
        iris_pulse = 0.25 + 0.55 * beat_kick + 0.20 * (0.5 + 0.5 * math.sin(ang * 2.0))
        warped = np.clip(warped + ig_blur[..., None] * acc_bgr[None, None, :] * iris_pulse +
                         iris_glow[..., None] * hot_bgr[None, None, :] * (iris_pulse * 0.58), 0.0, 1.0)

        # Dual spiraling katana plasma surges wrapping across the 90-deg curve!
        u_blade = (xs - 0.42) / 0.58
        front1 = np.exp(-(((u_blade - ((t * 2.0) % 1.0)) + 0.5) % 1.0 - 0.5) ** 2 / (2.0 * 0.11 ** 2))
        front2 = np.exp(-(((u_blade - ((t * 2.0 + 0.5) % 1.0)) + 0.5) % 1.0 - 0.5) ** 2 / (2.0 * 0.09 ** 2))
        surge = (front1 + 0.78 * front2) * blade_energy * (0.85 + 0.45 * beat_kick)
        warped = np.clip(warped + surge[..., None] * acc_bgr[None, None, :] * 0.62 +
                         (surge ** 2)[..., None] * hot_bgr[None, None, :] * 0.68, 0.0, 1.0)

        fx = np.zeros((H, W, 3), dtype=np.float32)
        for pi in range(n_pts):
            px = int(((p_x0[pi] + p_vx[pi] * t) % 1.0) * W)
            py = int(((p_y0[pi] + p_vy[pi] * t + 0.025 * math.sin(ang * 2.0 + p_phase[pi])) % 1.0) * H)
            twinkle = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(ang * 2.0 + p_phase[pi]))
            b_val = p_bright[pi] * twinkle
            r1 = max(2, int(p_rad[pi] * 1.85))
            r2 = max(1, int(p_rad[pi] * 0.55))
            tilt = -26 + int(12 * math.sin(p_phase[pi]))
            cv2.ellipse(fx, (px, py), (r1 * 2, max(1, r2)), tilt, 0, 360, tuple((acc_bgr * b_val * 0.92).tolist()), -1, cv2.LINE_AA)
            cv2.ellipse(fx, (px + r1 // 2, py - r2 // 2), (r1, max(1, r2 // 2)), tilt, 0, 360, tuple((hot_bgr * b_val * 1.08).tolist()), -1, cv2.LINE_AA)

        for si in range(n_sparks):
            st = (s_t0[si] + t * 2.0) % 1.0
            sx = int((0.46 + st * 0.52) * W)
            sy = int((0.64 - st * 0.25 + s_yoff[si] * (0.35 + 0.65 * st)) * H)
            fade = math.sin(math.pi * st) ** 0.75
            sl = int(52 * s_scale[si])
            cv2.ellipse(fx, (sx - sl // 3, sy + int(sl * 0.14)), (sl, max(2, int(4 * s_scale[si]))), -24, 0, 360, tuple((acc_bgr * fade * 0.95).tolist()), -1, cv2.LINE_AA)
            cv2.ellipse(fx, (sx + sl // 6, sy - int(sl * 0.06)), (sl // 2, max(1, int(2.2 * s_scale[si]))), -24, 0, 360, tuple((hot_bgr * fade * 1.15).tolist()), -1, cv2.LINE_AA)

        fx_glow = cv2.GaussianBlur(fx, (0, 0), 9.0)
        final_bgr = np.clip((warped + fx * 0.82 + fx_glow * 0.72) * vig[..., None], 0.0, 1.0)
        out_u8 = (final_bgr * 255.0).astype(np.uint8)
        cv2.imwrite(os.path.join(out_dir, f"frame_{fi+1:04d}.jpg"), out_u8, [int(cv2.IMWRITE_JPEG_QUALITY), 96])
    print(f"Built {n_frames} frames in {out_dir}")

def build_minibar_seq(mode: str, n_frames: int = N_FRAMES, size=(1920, 440)):
    src_path = os.path.join(TEX_DIR, f"minibar_anime_{mode}_raw.png")
    out_dir = os.path.join(V6_DIR, f"seq_minibar_{mode}")
    os.makedirs(out_dir, exist_ok=True)

    base_bgr = cv2.imread(src_path, cv2.IMREAD_COLOR)
    W, H = size
    base = cv2.resize(base_bgr, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

    if mode == "crimson":
        acc_bgr = np.array([0.10, 0.12, 1.00], dtype=np.float32)
        hot_bgr = np.array([0.55, 0.62, 1.00], dtype=np.float32)
        acc_rgb = (255, 32, 34)
        bright_rgb = (255, 130, 124)
    else:
        acc_bgr = np.array([1.00, 0.56, 0.08], dtype=np.float32)
        hot_bgr = np.array([1.00, 0.90, 0.68], dtype=np.float32)
        acc_rgb = (24, 148, 255)
        bright_rgb = (138, 214, 255)

    xs = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    grid_x = np.broadcast_to(xs * (W - 1), (H, W)).copy()
    grid_y = np.broadcast_to(ys * (H - 1), (H, W)).copy()

    eclipse_dist = np.sqrt(((xs - 0.385) / 0.105) ** 2 + ((ys - 0.31) / 0.30) ** 2)
    corona_ring = np.exp(-((eclipse_dist - 0.85) / 0.28) ** 2)
    samurai_cloak = np.clip(1.0 - np.abs(xs - 0.39) / 0.11, 0.0, 1.0) * np.clip((ys - 0.28) / 0.20, 0.0, 1.0)
    wing_l = np.clip((0.27 - xs) / 0.12, 0.0, 1.0) * 0.74
    wing_r = np.clip((xs - 0.71) / 0.12, 0.0, 1.0) * 0.74
    wing_dim = 1.0 - np.maximum(wing_l, wing_r)

    rng = np.random.default_rng(108)
    n_pet = 55
    px0 = rng.uniform(0.0, 1.0, n_pet)
    py0 = rng.uniform(0.08, 0.92, n_pet)
    pvx = rng.choice([1, 2], n_pet, p=[0.7, 0.3]).astype(np.float32) * 0.32
    pvy = rng.uniform(-0.14, 0.10, n_pet)
    prad = rng.uniform(2.5, 6.0, n_pet)
    pph = rng.uniform(0.0, 2 * math.pi, n_pet)

    f_brand = load_font(76, display=True)
    f_sub   = load_font(17, bold=True)
    f_tag   = load_font(16, bold=True)
    f_stat_v = load_font(44, display=True)
    f_stat_l = load_font(13, bold=True)

    for fi in range(n_frames):
        t = fi / float(n_frames)
        ang = 2.0 * math.pi * t
        beat_phase = (t * 4.0) % 1.0
        beat_kick = math.exp(-beat_phase * 5.0)

        dx = np.sin(ys * 18.0 + xs * 10.0 - ang * 2.0) * 3.8 * samurai_cloak
        dy = np.cos(xs * 14.0 - ang * 1.0) * 2.2 * (1.0 - wing_l)
        warped = cv2.remap(base, (grid_x - dx).astype(np.float32), (grid_y - dy).astype(np.float32),
                           interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))

        corona_pulse = 0.22 + 0.42 * beat_kick
        warped = np.clip(warped + corona_ring[..., None] * acc_bgr[None, None, :] * corona_pulse, 0.0, 1.0)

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

        rgb_u8 = cv2.cvtColor((comp * 255.0).astype(np.uint8), cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb_u8).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        d.rectangle([50, H - 18, W - 50, H - 15], fill=(*acc_rgb, 140))
        pulse_x = int(50 + t * (W - 260))
        d.rectangle([pulse_x, H - 19, pulse_x + 180, H - 14], fill=(*bright_rgb, 240))

        lx = 56
        dot_a = int(150 + 105 * beat_kick)
        d.ellipse([lx, 118, lx + 12, 130], fill=(*acc_rgb, dot_a))
        d.text((lx + 22, 113), "PORTFOLIO  ·  2026", fill=(*bright_rgb, 235), font=f_tag)
        d.text((lx, 142), "MOHIETH", fill=(252, 253, 255, 255), font=f_brand)
        d.text((lx + 2, 242), "FULL-STACK DEV  ·  AI  ·  WEBGL", fill=(224, 230, 242, 215), font=f_sub)
        d.rounded_rectangle([lx, 282, lx + 232, 316], radius=6, fill=(14, 16, 22, 210), outline=(*acc_rgb, 185), width=2)
        d.text((lx + 16, 289), "MOHEITH.TECH", fill=(250, 252, 255, 245), font=f_tag)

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

        n_bars = 32
        bar_w, bar_gap = 7, 5
        bx0 = rx_right - n_bars * (bar_w + bar_gap)
        by_bot = 318
        for bi in range(n_bars):
            env = math.sin(math.pi * (bi + 0.5) / n_bars) ** 0.55
            wv = 0.22 + (0.48 + 0.38 * beat_kick) * abs(math.sin(bi * 0.34 - ang * 2.0) * math.cos(bi * 0.17 + ang))
            bh = int(14 + 92 * env * wv)
            bx = bx0 + bi * (bar_w + bar_gap)
            d.rounded_rectangle([bx, by_bot - bh, bx + bar_w, by_bot], radius=3, fill=(*acc_rgb, 232))
            d.rounded_rectangle([bx, by_bot - bh, bx + bar_w, min(by_bot, by_bot - bh + 12)], radius=3, fill=(*bright_rgb, 250))

        d.text((bx0, 332), "YULYA LIVE  ·  YULYA STUDIO  ·  LEARNEXA 2.0", fill=(215, 222, 236, 200), font=f_stat_l)
        merged = Image.alpha_composite(img, ov).convert("RGB")
        merged.save(os.path.join(out_dir, f"frame_{fi+1:04d}.jpg"), quality=96)
    print(f"Built {n_frames} frames in {out_dir}")

if __name__ == "__main__":
    build_aio_seq("crimson")
    build_aio_seq("blue")
    build_minibar_seq("crimson")
    build_minibar_seq("blue")
