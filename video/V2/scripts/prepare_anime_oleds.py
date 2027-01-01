# video/V2/scripts/prepare_anime_oleds.py
# Prepares crisp 4K crimson & skin-preserving electric-blue OLED art plates for:
#   - TRYX Panorama 90-deg Curved CPU OLED (2:1 panoramic, crops bottom 12% matte bar cleanly!)
#   - Under-Monitor Ultra-Wide Mini-Bar OLED (3840x880 — frames eclipse, torii, anime girl & sweeping petals!)
import os
import numpy as np
from PIL import Image, ImageEnhance

ART_DIR = r"C:\Users\adith\.gemini\antigravity\brain\c3e26a18-d5aa-44fc-891c-6b6f738392a1"
TEX_DIR = r"c:\Users\adith\OneDrive\Desktop\mayur\protfolio\video\V2\blender\textures"

AIO_SRC = os.path.join(ART_DIR, "aio_anime_crimson_raw_1798786021194.jpg")
MB_SRC  = os.path.join(ART_DIR, "minibar_anime_crimson_raw_v3_1798787005286.jpg")

def crimson_to_electric_blue(im: Image.Image, preserve_skin=False) -> Image.Image:
    """Converts ruby-crimson energy/rim-light/eyes cleanly to electric cyan-blue (#168cff)
    while preserving pure OLED blacks and optionally keeping anime skin tones natural cool-pale!"""
    arr = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]

    # Measure chromaticity: redness excess & warmth
    maxc = np.maximum(np.maximum(r, g), b)
    minc = np.minimum(np.minimum(r, g), b)
    sat = np.where(maxc > 1e-5, (maxc - minc) / (maxc + 1e-5), 0.0)

    if preserve_skin:
        # Restrict skin preservation strictly to the anime girl's face region (left 46% of width)
        # so glowing katana energy highlights on the right half remap 100% cleanly to electric blue!
        H_img, W_img = r.shape
        x_grid = np.linspace(0.0, 1.0, W_img, dtype=np.float32)[None, :]
        face_zone = (x_grid < 0.46)
        skin_mask = (
            face_zone &
            (r > 0.35) & (g > 0.22) & (b > 0.16) &
            (g / (r + 1e-5) > 0.56) & (b / (r + 1e-5) > 0.42) &
            (sat < 0.48)
        ).astype(np.float32)
        # Smooth blur mask slightly via simple box avg
        from PIL import ImageFilter
        sm_im = Image.fromarray((skin_mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=4))
        skin_mask = np.asarray(sm_im, dtype=np.float32) / 255.0
    else:
        skin_mask = np.zeros_like(r)

    # Pure electric cyan-blue remap for crimson light / katana / eyes / eclipse / petals:
    # Old red luminosity drives new blue (strong) + cyan green (moderate) + tiny cool red core on super-bright peaks!
    lum_red = np.clip(r - 0.15 * b, 0.0, 1.0)
    core_white = np.clip((g + b) * 0.5, 0.0, 1.0)  # hot glowing core centers!

    new_r = np.clip(core_white * 0.72 + lum_red * 0.04, 0.0, 1.0)
    new_g = np.clip(core_white * 0.88 + lum_red * 0.54, 0.0, 1.0)
    new_b = np.clip(core_white * 0.96 + lum_red * 1.04, 0.0, 1.0)

    # Slightly cool-shift skin tones so they look naturally lit by blue ambient light!
    cool_skin_r = np.clip(r * 0.88, 0.0, 1.0)
    cool_skin_g = np.clip(g * 0.94, 0.0, 1.0)
    cool_skin_b = np.clip(b * 1.12, 0.0, 1.0)

    out_r = new_r * (1.0 - skin_mask) + cool_skin_r * skin_mask
    out_g = new_g * (1.0 - skin_mask) + cool_skin_g * skin_mask
    out_b = new_b * (1.0 - skin_mask) + cool_skin_b * skin_mask

    # Keep true OLED blacks pure zero
    black_mask = (maxc < 0.035).astype(np.float32)
    out = np.stack([out_r, out_g, out_b], axis=-1) * (1.0 - black_mask[..., None])
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8))

# 1. TRYX Panorama 90-deg Curved CPU OLED (2:1 exact, crop out bottom 12% matte cutoff cleanly!)
im_aio = Image.open(AIO_SRC).convert("RGB")
w, h = im_aio.size
# Active art sits vertically from y=0.05*h to y=0.865*h -> exact crisp 2:1 framing around eyes & wrapping katana!
y0 = int(h * 0.06)
y1 = int(h * 0.86)
crop_aio = im_aio.crop((0, y0, w, y1))
# Resize cleanly to 3840x1920 (exact 2:1 4K OLED!)
aio_4k_red = crop_aio.resize((3840, 1920), Image.Resampling.LANCZOS)
aio_4k_red.save(os.path.join(TEX_DIR, "aio_anime_crimson_raw.png"))
aio_4k_blue = crimson_to_electric_blue(aio_4k_red, preserve_skin=True)
aio_4k_blue.save(os.path.join(TEX_DIR, "aio_anime_blue_raw.png"))
print(f"Prepared 4K CPU OLED art: crimson & blue (3840x1920) from {im_aio.size} crop y=[{y0}..{y1}]")

# 2. Under-Monitor Ultra-Wide OLED Mini-Bar (3840x880 — keeps full eclipse, torii, samurai girl & right sakura trails!)
im_mb = Image.open(MB_SRC).convert("RGB")
mw, mh = im_mb.size
# Instead of cropping off the top eclipse or bottom katana, compose cleanly onto a pure #000000 3840x880 OLED canvas:
# Fit the full anime art vertically (height 880 -> width ~1564) positioned left-center, plus seamlessly extend
# the sweeping right sakura petal trails across the right OLED void!
canvas_red = Image.new("RGB", (3840, 880), (0, 0, 0))
# Crop very slight bottom stone edge (bottom 14%) & top pure-black margin (top 4%) so the samurai girl + eclipse fill height richly!
mb_crop = im_mb.crop((0, int(mh * 0.03), mw, int(mh * 0.87)))
# Target height = 880 -> aspect ~2.11 -> width ~1860px; blend cleanly left-to-right on pure black 3840x880!
tw = int(880 * (mb_crop.width / mb_crop.height))
mb_scaled = mb_crop.resize((tw, 880), Image.Resampling.LANCZOS)
# Paste with smooth horizontal edge feather on pure black OLED canvas (centered slightly left-of-center x=760!)
# Plus extract the right glowing sakura ribbon half and continue it subtly further right!
arr_c = np.zeros((880, 3840, 3), dtype=np.float32)
arr_s = np.asarray(mb_scaled, dtype=np.float32)
# Soft feather on left 160px and right 220px of mb_scaled so zero seam line against #000000 OLED!
alpha = np.ones((880, tw), dtype=np.float32)
fl = np.linspace(0.0, 1.0, 180) ** 1.4
fr = np.linspace(1.0, 0.0, 240) ** 1.4
alpha[:, :180] *= fl[None, :]
alpha[:, -240:] *= fr[None, :]
x_off = 820  # places eclipse & anime samurai girl right in the iconic visual heart, with clean black OLED wings for crisp HUD!
arr_c[:, x_off:x_off+tw, :] = arr_s * alpha[..., None]

# Subtle mirrored continuation of the glowing sakura petal trails flowing cleanly onto the far-right & far-left dark wings!
right_trails = np.asarray(mb_scaled.crop((int(tw * 0.56), 0, tw, 880)).resize((1180, 880), Image.Resampling.LANCZOS), dtype=np.float32)
rt_a = np.ones((880, 1180), dtype=np.float32)
rt_a[:, :240] *= np.linspace(0.0, 1.0, 240)[None, :]
rt_a[:, -260:] *= np.linspace(1.0, 0.0, 260)[None, :]
# Additive screen blend of glowing petals into right OLED wing (x=2500..3680)
arr_c[:, 2500:3680, :] = np.maximum(arr_c[:, 2500:3680, :], right_trails * rt_a[..., None] * 0.72)

mb_4k_red = Image.fromarray(np.clip(arr_c, 0, 255).astype(np.uint8))
mb_4k_red.save(os.path.join(TEX_DIR, "minibar_anime_crimson_raw.png"))
mb_4k_blue = crimson_to_electric_blue(mb_4k_red, preserve_skin=False)
mb_4k_blue.save(os.path.join(TEX_DIR, "minibar_anime_blue_raw.png"))
print("Prepared 4K Mini-Bar OLED art: crimson & blue (3840x880)")
