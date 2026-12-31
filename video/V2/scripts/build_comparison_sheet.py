# video/V2/scripts/build_comparison_sheet.py
# Builds a clean side-by-side comparison: User's Real Reference Photo vs Photoreal Blender Cycles Render (Blue Match + Crimson Hero)
import os
from PIL import Image, ImageDraw, ImageFont

V2_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREV_DIR = os.path.join(V2_DIR, "previews")
REF_PHOTO = r"C:\Users\adith\.gemini\antigravity\brain\c3e26a18-d5aa-44fc-891c-6b6f738392a1\.user_uploaded\media_1798736532428_65b19893.jpg"

def load_font(size, bold=False):
    for c in (r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()

S = 840
PAD = 24
HEADER = 88
CAP = 64
W = 3 * S + 4 * PAD
H = HEADER + S + CAP + 2 * PAD

canvas = Image.new("RGB", (W, H), (8, 9, 13))
draw = ImageDraw.Draw(canvas)
f_t = load_font(34, True)
f_s = load_font(19, False)
f_l = load_font(22, True)

draw.rectangle([0, 0, W, HEADER], fill=(14, 15, 22))
draw.rectangle([0, HEADER - 3, W, HEADER], fill=(255, 59, 48))
draw.text((PAD, 16), "PHOTOREALISM BENCHMARK — REAL PHOTO vs BLENDER 5.2 CYCLES OPTIX", fill=(248, 248, 252), font=f_t)
draw.text((PAD, 56), "Lian Li O11D EVO RGB · Tilted 3-Fan GPU · TRYX 90-deg Curved AMOLED · UNI FAN Infinity Hubs · Animated Strimer Wave Shader · Sony FX3 Optics", fill=(160, 195, 255), font=f_s)

def fit_square(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    m = min(w, h)
    im = im.crop(((w - m)//2, (h - m)//2, (w + m)//2, (h + m)//2))
    return im.resize((S, S), Image.Resampling.LANCZOS)

items = [
    (REF_PHOTO, "1. YOUR REAL REFERENCE PHOTO", (140, 190, 255)),
    (os.path.join(PREV_DIR, "CAM_00_PhotoMatchPC.png"), "2. BLENDER 5.2 CYCLES — BLUE MATCH (CAM_00)", (59, 165, 255)),
    (os.path.join(PREV_DIR, "CAM_06_TowerMacro.png"), "3. BLENDER 5.2 CYCLES — LUZ ROJA CRIMSON (CAM_06)", (255, 72, 62)),
]

for idx, (fp, label, col) in enumerate(items):
    x = PAD + idx * (S + PAD)
    y = HEADER + PAD
    tile = fit_square(fp)
    canvas.paste(tile, (x, y))
    draw.rectangle([x - 1, y - 1, x + S, y + S + CAP], outline=(42, 46, 58), width=2)
    draw.rectangle([x, y + S, x + S, y + S + CAP], fill=(15, 16, 22))
    draw.rectangle([x, y + S, x + S, y + S + 4], fill=col)
    draw.text((x + 16, y + S + 18), label, fill=(246, 248, 255), font=f_l)

out = os.path.join(PREV_DIR, "photo_vs_blender_comparison.png")
canvas.save(out, optimize=True)
print("Saved", out, canvas.size)
