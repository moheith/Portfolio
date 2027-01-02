# video/V2/v6/build_v6_proof_sheet.py
# Builds a 4-panel v6 proof sheet showing the key visual leaps over v5.0 (while keeping v5.0 untouched!)
import os
from PIL import Image, ImageDraw, ImageFont

V6_DIR = os.path.dirname(os.path.abspath(__file__))
PREV = os.path.join(V6_DIR, "previews")

def load_font(size, bold=False):
    for c in (r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()

W, H = 540, 960
PAD = 22
HDR = 96
CAP = 86
canvas = Image.new("RGB", (4 * W + 5 * PAD, HDR + H + CAP + 2 * PAD), (7, 8, 12))
d = ImageDraw.Draw(canvas)
ft = load_font(34, True); fs = load_font(18, False); fl = load_font(20, True); fm = load_font(15, False)

d.rectangle([0, 0, canvas.width, HDR], fill=(13, 14, 20))
d.rectangle([0, HDR - 3, canvas.width, HDR], fill=(255, 36, 36))
d.text((PAD, 16), "V6 DIRECTOR'S CUT — PROOF FRAMES (ISOLATED FROM v5.0)", fill=(248, 249, 255), font=ft)
d.text((PAD, 58), "4.28s Drop (2.1x faster) · Pitch-Black Wireframe->Photoreal Snap · Deep Blood-Crimson AgX · Neutral-Cool Rim · 60mm Telephoto Macro", fill=(255, 118, 108), font=fs)

tiles = [
    ("S01_TightHook.png",        "1. SHARP FRAME-1 HOOK (35.5mm)",       "Dead-sharp Frame 1 (no blur) · 100% phone-readable build", (255, 52, 46)),
    ("S02_WireframeReveal.png",  "2. PRE-DROP WIREFRAME REVEAL (2.14s)", "Live 4K OLED glows inside dark CAD wireframe -> snaps on DROP!", (48, 148, 255)),
    ("S06_TelephotoPCMacro.png", "3. 60mm TELEPHOTO PC MACRO",           "Deep blood-crimson AgX + clear glass + 4-pane top portfolio dock", (255, 52, 46)),
    ("S09_WideFinale.png",       "4. FOCAL-HIERARCHY WIDE + LOOP",       "Neutral-cool 5600K rim + dimmed wall wash -> monitor is hero", (255, 52, 46)),
]

for i, (fn, title, sub, col) in enumerate(tiles):
    x = PAD + i * (W + PAD)
    y = HDR + PAD
    im = Image.open(os.path.join(PREV, fn)).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    canvas.paste(im, (x, y))
    d.rectangle([x - 1, y - 1, x + W, y + H + CAP], outline=(40, 44, 56), width=2)
    d.rectangle([x, y + H, x + W, y + H + CAP], fill=(14, 15, 22))
    d.rectangle([x, y + H, x + W, y + H + 4], fill=col)
    d.text((x + 14, y + H + 14), title, fill=(248, 250, 255), font=fl)
    d.text((x + 14, y + H + 46), sub, fill=(185, 192, 210), font=fm)

out = os.path.join(PREV, "v6_upgrade_proof.png")
canvas.save(out, optimize=True)
print("Saved", out, canvas.size)
