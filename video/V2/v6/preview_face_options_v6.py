# video/V2/v6/preview_face_options_v6.py
# Generates 6 distinct DaVinci-style 3D LUT face-grade presets (A..F) on real A100 4K F0001
# so the user can visually compare both close-up AND in-room context and pick their exact favorite!
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

V6_DIR = os.path.dirname(os.path.abspath(__file__))
ART_DIR = os.environ.get("V6_OUT_DIR", os.path.join(V6_DIR, "final_masters", "_face_options"))
os.makedirs(ART_DIR, exist_ok=True)

def load_font(sz, bold=True):
    for p in (r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def skin_mask(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    diff = mx - mn
    sat = np.where(mx > 1e-6, diff / np.maximum(mx, 1e-6), 0.0)
    hue = np.zeros_like(mx)
    m_r = (diff > 1e-6) & (mx == r)
    m_g = (diff > 1e-6) & (mx == g)
    m_b = (diff > 1e-6) & (mx == b)
    hue[m_r] = 60.0 * (((g[m_r] - b[m_r]) / diff[m_r]) % 6.0)
    hue[m_g] = 60.0 * (((b[m_g] - r[m_g]) / diff[m_g]) + 2.0)
    hue[m_b] = 60.0 * (((r[m_b] - g[m_b]) / diff[m_b]) + 4.0)
    hue_w = np.where(hue > 300.0, hue - 360.0, hue)
    w_h = smoothstep(-6.0, 2.0, hue_w) * (1.0 - smoothstep(29.0, 38.0, hue_w))
    w_s = smoothstep(0.05, 0.13, sat) * (1.0 - smoothstep(0.50, 0.66, sat))
    w_v = smoothstep(0.16, 0.28, mx) * (1.0 - smoothstep(0.83, 0.92, mx))
    return w_h * w_s * w_v

# 6 clearly distinct, calibrated presets:
# (key, title, subtitle, gain_mul, gamma_pow, rolloff_k, sat_mul, r_m, g_m, b_m)
PRESETS = [
    ("A", "A — ORIGINAL (Untouched)",       "Raw A100 render baseline (brightest)",           1.00, 1.00, 0.00, 1.00, 1.000, 1.000, 1.000),
    ("B", "B — SUBTLE GLARE FIX",           "Still bright & lively, only tames top shine",    0.94, 0.94, 0.18, 1.03, 1.005, 0.998, 0.990),
    ("C", "C — BALANCED STUDIO (Rec.)",     "Crisp natural portrait, soft contrast, no glare",0.86, 0.91, 0.24, 1.06, 1.010, 0.996, 0.982),
    ("D", "D — WARM CINEMA POP",            "Punchy warm golden studio key matching red room",0.84, 0.96, 0.22, 1.13, 1.028, 0.995, 0.955),
    ("E", "E — MATTE MAGAZINE SOFT",        "Smooth low-glare matte finish, gentle shadows",  0.76, 0.85, 0.30, 1.05, 1.010, 0.995, 0.980),
    ("F", "F — MOODY DARK (Prev. Pass)",    "Previous heavier -0.65 EV pass (for reference)", 0.56, 0.82, 0.45, 1.05, 1.012, 0.994, 0.978),
]

def apply_preset(rgb, preset):
    _, _, _, gain_mul, gamma_pow, rolloff_k, sat_mul, r_m, g_m, b_m = preset
    if gain_mul == 1.0 and gamma_pow == 1.0 and rolloff_k == 0.0:
        return rgb.copy()
    w = skin_mask(rgb)
    lin = np.power(np.clip(rgb, 0.0, 1.0), 2.2)
    luma = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    luma_safe = np.maximum(luma, 1e-6)
    soft_luma = gain_mul * np.power(luma_safe, gamma_pow)
    filmic_luma = soft_luma / (1.0 + rolloff_k * soft_luma)
    gain = filmic_luma / luma_safe
    glin = lin * gain[..., None]
    gluma = 0.2126 * glin[..., 0] + 0.7152 * glin[..., 1] + 0.0722 * glin[..., 2]
    glin = gluma[..., None] + (glin - gluma[..., None]) * sat_mul
    glin[..., 0] *= r_m
    glin[..., 1] *= g_m
    glin[..., 2] *= b_m
    gsrgb = np.power(np.clip(glin, 0.0, 1.0), 1.0 / 2.2)
    return np.clip(rgb * (1.0 - w[..., None]) + gsrgb * w[..., None], 0.0, 1.0)

def write_lut_for_preset(preset_key, out_cube, size=65):
    preset = [p for p in PRESETS if p[0] == preset_key][0]
    grid = np.linspace(0.0, 1.0, size, dtype=np.float32)
    b, g, r = np.meshgrid(grid, grid, grid, indexing="ij")
    pts = np.stack([r, g, b], axis=-1).reshape(-1, 3)
    graded = apply_preset(pts, preset)
    with open(out_cube, "w", encoding="utf-8") as f:
        f.write(f"TITLE \"MOHEITH_V6_Skin_Preset_{preset_key}\"\n")
        f.write(f"LUT_3D_SIZE {size}\n")
        f.write("DOMAIN_MIN 0.0 0.0 0.0\n")
        f.write("DOMAIN_MAX 1.0 1.0 1.0\n")
        for row in graded:
            f.write(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}\n")
    print(f"Wrote preset {preset_key} 3D LUT -> {out_cube}")

def build_sheets():
    src_im = np.asarray(Image.open(os.path.join(V6_DIR, "a100_spotcheck", "frame_0001.png")), dtype=np.float32) / 255.0
    w_ref = skin_mask(src_im)[1600:2000, 880:1280] > 0.3

    ft = load_font(30, True)
    fs = load_font(18, False)
    fh = load_font(36, True)

    # Sheet 1: Close-up face comparison (3 cols x 2 rows)
    cw, ch = 640, 640
    pad, cap, hdr = 14, 72, 84
    s_close = Image.new("RGB", (3 * cw + 4 * pad, hdr + 2 * (ch + cap + pad) + pad), (9, 10, 14))
    dc = ImageDraw.Draw(s_close)
    dc.rectangle([0, 0, s_close.width, hdr], fill=(15, 16, 22))
    dc.rectangle([0, hdr - 3, s_close.width, hdr], fill=(255, 42, 42))
    dc.text((pad, 20), "CHOOSE YOUR FACE GRADE (A - F) — CLOSE-UP COMPARISON", fill=(250, 250, 255), font=fh)

    # Sheet 2: Full monitor-in-room context (3 cols x 2 rows)
    fw, fh_tile = 540, 960
    s_full = Image.new("RGB", (3 * fw + 4 * pad, hdr + 2 * (fh_tile + cap + pad) + pad), (9, 10, 14))
    df = ImageDraw.Draw(s_full)
    df.rectangle([0, 0, s_full.width, hdr], fill=(15, 16, 22))
    df.rectangle([0, hdr - 3, s_full.width, hdr], fill=(255, 42, 42))
    df.text((pad, 20), "CHOOSE YOUR FACE GRADE (A - F) — IN-ROOM CONTEXT", fill=(250, 250, 255), font=fh)

    for idx, p in enumerate(PRESETS):
        key, title, sub = p[0], p[1], p[2]
        g = apply_preset(src_im, p)
        med, p95 = np.percentile(g[1600:2000, 880:1280][w_ref].max(axis=-1), [50, 95])
        print(f"Preset {key} ({title}): skin median={med:.3f}, peak_p95={p95:.3f}")

        r, c = divmod(idx, 3)
        # Close-up crop (y=1420..2260, x=660..1500)
        crop = Image.fromarray((g[1420:2260, 660:1500] * 255).astype(np.uint8)).resize((cw, ch), Image.Resampling.LANCZOS)
        xc = pad + c * (cw + pad)
        yc = hdr + pad + r * (ch + cap + pad)
        s_close.paste(crop, (xc, yc))
        dc.rectangle([xc, yc + ch, xc + cw, yc + ch + cap], fill=(16, 17, 24))
        dc.text((xc + 12, yc + ch + 8), title, fill=(255, 255, 255) if key != "C" else (255, 110, 90), font=ft)
        dc.text((xc + 12, yc + ch + 44), f"{sub}  (peak {p95:.2f})", fill=(195, 200, 212), font=fs)

        # Full-frame preview
        full_t = Image.fromarray((g * 255).astype(np.uint8)).resize((fw, fh_tile), Image.Resampling.LANCZOS)
        xf = pad + c * (fw + pad)
        yf = hdr + pad + r * (fh_tile + cap + pad)
        s_full.paste(full_t, (xf, yf))
        df.rectangle([xf, yf + fh_tile, xf + fw, yf + fh_tile + cap], fill=(16, 17, 24))
        df.text((xf + 10, yf + fh_tile + 8), title, fill=(255, 255, 255) if key != "C" else (255, 110, 90), font=load_font(25, True))
        df.text((xf + 10, yf + fh_tile + 42), f"{sub}", fill=(195, 200, 212), font=load_font(15, False))

    p_close = os.path.join(ART_DIR, "face_options_closeup.png")
    p_full  = os.path.join(ART_DIR, "face_options_fullframe.png")
    s_close.save(p_close, optimize=True)
    s_full.save(p_full, optimize=True)
    print("Saved:", p_close, p_full)

if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 3 and sys.argv[1] == "--export-lut":
        write_lut_for_preset(sys.argv[2].upper(), os.path.join(V6_DIR, "skin_grade_v6.cube"))
    else:
        build_sheets()
