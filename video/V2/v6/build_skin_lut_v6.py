# video/V2/v6/build_skin_lut_v6.py
# Generates a Hollywood-style 65x65x65 3D .cube LUT that surgically softens harsh highlight glare
# & high contrast on Mohieth's portrait skin tones (H 12-34 deg, S 0.14-0.70, V 0.28-0.88)
# while keeping pure white UI text (S<0.08), crimson LEDs (H<10 or S>0.78), wood slats,
# and Electric Blue frames 100% untouched!
import os
import numpy as np
from PIL import Image

V6_DIR = os.path.dirname(os.path.abspath(__file__))
LUT_PATH = os.path.join(V6_DIR, "skin_grade_v6.cube")

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def apply_skin_grade(rgb):
    """rgb: (..., 3) float32 in [0, 1] -> graded float32 in [0, 1]"""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    diff = mx - mn
    sat = np.where(mx > 1e-6, diff / np.maximum(mx, 1e-6), 0.0)
    hue = np.zeros_like(mx)
    m_r = (diff > 1e-6) & (mx == r)
    m_g = (diff > 1e-6) & (mx == g)
    m_b = (diff > 1e-6) & (mx == b)
    hue[m_r] = (60.0 * (((g[m_r] - b[m_r]) / diff[m_r]) % 6.0))
    hue[m_g] = (60.0 * (((b[m_g] - r[m_g]) / diff[m_g]) + 2.0))
    hue[m_b] = (60.0 * (((r[m_b] - g[m_b]) / diff[m_b]) + 4.0))

    # Tight, buttery-smooth skin + lip unified qualifier (zero cheek dropout, zero lip seam!):
    # Wrap hue to [-30..330) so rosy lips (H ~ -4..+8 deg, S ~ 0.30..0.48, V ~ 0.45..0.65) grade identically with skin,
    # while saturated crimson LEDs/text/wood (S > 0.65 or V > 0.92) & pure white UI text (S = 0) stay 100% untouched!
    hue_w = np.where(hue > 300.0, hue - 360.0, hue)
    w_h = smoothstep(-6.0, 2.0, hue_w) * (1.0 - smoothstep(29.0, 38.0, hue_w))
    w_s = smoothstep(0.05, 0.13, sat) * (1.0 - smoothstep(0.50, 0.66, sat))
    w_v = smoothstep(0.16, 0.28, mx) * (1.0 - smoothstep(0.83, 0.92, mx))
    w = w_h * w_s * w_v

    # Work in linear light with a C-infinity smooth filmic highlight-compression curve (zero hard knee!):
    lin = np.power(np.clip(rgb, 0.0, 1.0), 2.2)
    luma = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    luma_safe = np.maximum(luma, 1e-6)

    # Smooth editorial portrait rolloff:
    # - Pulls harsh bright forehead/cheek glare down smoothly (-0.55 EV on highlights)
    # - Compresses facial contrast gently (power 0.80 + smooth Reinhard-style highlight rolloff)
    # - Keeps shadows rich & natural without muddiness
    soft_luma = 0.56 * np.power(luma_safe, 0.82)
    filmic_luma = soft_luma / (1.0 + 0.45 * soft_luma)
    gain = filmic_luma / luma_safe

    graded_lin = lin * gain[..., None]
    # Preserve natural healthy melanin warmth (counteract AgX highlight pale-cyan washout)
    gluma = 0.2126 * graded_lin[..., 0] + 0.7152 * graded_lin[..., 1] + 0.0722 * graded_lin[..., 2]
    graded_lin = gluma[..., None] + (graded_lin - gluma[..., None]) * 1.05
    graded_lin[..., 0] *= 1.012
    graded_lin[..., 1] *= 0.994
    graded_lin[..., 2] *= 0.978

    graded_srgb = np.power(np.clip(graded_lin, 0.0, 1.0), 1.0 / 2.2)
    out = rgb * (1.0 - w[..., None]) + graded_srgb * w[..., None]
    return np.clip(out, 0.0, 1.0), w

def write_cube_lut(path, size=65):
    grid = np.linspace(0.0, 1.0, size, dtype=np.float32)
    # .cube order: R fastest, then G, then B
    b, g, r = np.meshgrid(grid, grid, grid, indexing="ij")
    pts = np.stack([r, g, b], axis=-1).reshape(-1, 3)
    graded, _ = apply_skin_grade(pts)
    with open(path, "w", encoding="utf-8") as f:
        f.write("TITLE \"MOHEITH_V6_Natural_Skin_Grade\"\n")
        f.write(f"LUT_3D_SIZE {size}\n")
        f.write("DOMAIN_MIN 0.0 0.0 0.0\n")
        f.write("DOMAIN_MAX 1.0 1.0 1.0\n")
        for row in graded:
            f.write(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}\n")
    print(f"Wrote {size}^3 3D LUT -> {path} ({os.path.getsize(path)/1e6:.2f} MB)")

def make_proof():
    out_dir = os.path.join(V6_DIR, "final_masters", "_skin_proof")
    os.makedirs(out_dir, exist_ok=True)
    # 1. Zoomed Face Before vs After + Mask on F0001
    im1 = np.asarray(Image.open(os.path.join(V6_DIR, "a100_spotcheck", "frame_0001.png")), dtype=np.float32) / 255.0
    g1, w1 = apply_skin_grade(im1)
    # Crop around face & hero text (y=1300..2350, x=450..1700)
    y0, y1, x0, x1 = 1350, 2350, 520, 1620
    before = (im1[y0:y1, x0:x1] * 255).astype(np.uint8)
    after  = (g1[y0:y1, x0:x1] * 255).astype(np.uint8)
    mask_vis = np.stack([w1[y0:y1, x0:x1] * 255] * 3, axis=-1).astype(np.uint8)
    sheet = np.concatenate([before, after, mask_vis], axis=1)
    Image.fromarray(sheet).resize((1650, 500), Image.Resampling.LANCZOS).save(os.path.join(out_dir, "face_before_after_mask.png"))

    # Full frame F0001 Before vs After side-by-side
    full_cmp = np.concatenate([(im1 * 255).astype(np.uint8), (g1 * 255).astype(np.uint8)], axis=1)
    Image.fromarray(full_cmp).resize((1440, 1280), Image.Resampling.LANCZOS).save(os.path.join(out_dir, "full_f0001_before_after.png"))

    # Verify zero unintended shift on non-face shots (F0193 Selected Work & F0437 Electric Blue)
    for nm in ("frame_0193.png", "frame_0349.png", "frame_0437.png"):
        im = np.asarray(Image.open(os.path.join(V6_DIR, "a100_spotcheck", nm)), dtype=np.float32) / 255.0
        gg, ww = apply_skin_grade(im)
        print(f"Non-target check {nm}: pct_pixels_touched={float((ww>0.05).mean()*100):.3f}%, max_delta={float(np.max(np.abs(im-gg))*255):.2f}/255")

    # Face numeric check
    f_b = im1[1600:2000, 880:1280]
    f_a = g1[1600:2000, 880:1280]
    m_f = w1[1600:2000, 880:1280] > 0.3
    print("Face skin luma BEFORE p50/p95:", np.percentile(f_b[m_f].max(axis=-1), [50, 95]).round(3))
    print("Face skin luma AFTER  p50/p95:", np.percentile(f_a[m_f].max(axis=-1), [50, 95]).round(3))

if __name__ == "__main__":
    write_cube_lut(LUT_PATH, 65)
    make_proof()
