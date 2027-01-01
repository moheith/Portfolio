# video/V2/scripts/build_motion_strip.py
# Stitches the 4 beat-progression frames (phase 0.00 -> 0.25 -> 0.50 -> 0.75) into:
#   1. moving_lights_proof.png (4-step side-by-side contact strip for Blue Match + Crimson Macro)
#   2. moving_lights_blue.gif & moving_lights_crimson.gif (looping visual proof of accurate moving lights!)
import os
from PIL import Image, ImageDraw, ImageFont

V2_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREV_DIR = os.path.join(V2_DIR, "previews")
M_DIR = os.path.join(PREV_DIR, "motion_frames")

def load_font(size, bold=False):
    for c in (r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()

f_t = load_font(30, True)
f_s = load_font(18, False)
f_l = load_font(20, True)

TW = 520
TH = 520
PAD = 18
HDR = 84
ROW_LBL = 40
W = 4 * TW + 5 * PAD
H = HDR + 2 * (TH + ROW_LBL + PAD) + PAD

sheet = Image.new("RGB", (W, H), (8, 9, 13))
draw = ImageDraw.Draw(sheet)
draw.rectangle([0, 0, W, HDR], fill=(14, 15, 22))
draw.rectangle([0, HDR - 3, W, HDR], fill=(255, 59, 48))
draw.text((PAD, 14), "ACCURATE MOVING LIGHTS + LIVE ANIMATED CURVED CPU OLED (3D CYCLES)", fill=(248, 248, 252), font=f_t)
draw.text((PAD, 50), "Live animated anime wallpaper on 90-deg curved CPU OLED · Multi-lane staggered Strimer comets · 3-layer UNI FAN chase · Spinning GPU fans", fill=(165, 195, 255), font=f_s)

for row_i, (cam, title, accent, gif_name, n_gif, dur_ms) in enumerate((
    ("CAM_00_PhotoMatchPC", "BLUE MATCH — Multi-Lane Strimer Meteors + Live Blue Anime OLED", (59, 165, 255), "moving_lights_blue.gif", 4, 240),
    ("CAM_06_TowerMacro",   "LUZ ROJA CRIMSON — Live Animated Anime Girl CPU OLED + Synchronized Wave", (255, 68, 60), "moving_lights_crimson.gif", 8, 125),
)):
    y0 = HDR + PAD + row_i * (TH + ROW_LBL + PAD)
    draw.text((PAD, y0 + 6), title, fill=accent, font=f_l)
    gif_frames = []
    # Build smooth full GIF across all available motion frames (4 or 8 frames!)
    for idx in range(n_gif):
        fp = os.path.join(M_DIR, f"{cam}_p{idx}.png")
        if not os.path.exists(fp):
            continue
        im = Image.open(fp).convert("RGB")
        w, h = im.size
        m = min(w, h)
        sq = im.crop(((w - m)//2, (h - m)//2, (w + m)//2, (h + m)//2)).resize((TW, TH), Image.Resampling.LANCZOS)
        gif_frames.append(sq)
    # Pick 4 evenly spaced beat phases for the 4-column static contact strip
    strip_indices = [0, 1, 2, 3] if n_gif <= 4 else [0, 2, 4, 6]
    for col_i, idx in enumerate(strip_indices):
        if idx >= len(gif_frames):
            continue
        sq = gif_frames[idx]
        x0 = PAD + col_i * (TW + PAD)
        sheet.paste(sq, (x0, y0 + ROW_LBL))
        draw.rectangle([x0 - 1, y0 + ROW_LBL - 1, x0 + TW, y0 + ROW_LBL + TH], outline=(42, 46, 58), width=2)
        badge = f"PHASE {col_i * 0.25:.2f} (Beat {col_i + 1}/4)"
        draw.rectangle([x0 + 10, y0 + ROW_LBL + 10, x0 + 225, y0 + ROW_LBL + 40], fill=(10, 10, 15))
        draw.rectangle([x0 + 10, y0 + ROW_LBL + 10, x0 + 14, y0 + ROW_LBL + 40], fill=accent)
        draw.text((x0 + 22, y0 + ROW_LBL + 15), badge, fill=(248, 248, 255), font=f_s)
    if gif_frames:
        gif_path = os.path.join(PREV_DIR, gif_name)
        gif_frames[0].save(gif_path, save_all=True, append_images=gif_frames[1:], duration=dur_ms, loop=0)
        print(f"Saved GIF ({len(gif_frames)} frames @ {dur_ms}ms):", gif_path)

out = os.path.join(PREV_DIR, "moving_lights_proof.png")
sheet.save(out, optimize=True)
print("Saved strip:", out, sheet.size)
