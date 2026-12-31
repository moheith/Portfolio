# video/V2/scripts/build_preview_sheet.py
# Stitches all 9 beat-synced camera angle renders into a crisp labeled 3x3 storyboard contact sheet
# showing camera ID, timestamp window, beat trigger, lens mm, and portfolio section on screen.
import json
import os
from PIL import Image, ImageDraw, ImageFont

V2_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREV_DIR = os.path.join(V2_DIR, "previews")
BEAT_PATH = os.path.join(V2_DIR, "audio", "beat_map.json")

with open(BEAT_PATH, "r", encoding="utf-8") as f:
    bm = json.load(f)

CAM_FILES = [
    "CAM_01_FrontHook.png",
    "CAM_02_PreDropBreath.png",
    "CAM_03_Hero34Sweep.png",
    "CAM_04_LowKeyboard.png",
    "CAM_05_RightPastPC.png",
    "CAM_06_TowerMacro.png",
    "CAM_07A_BlueFlipWide.png",
    "CAM_07B_CrimsonSlam.png",
    "CAM_08_WideFinale.png",
]

W, H = 540, 960
PAD = 24
HEADER = 110
CAPTION = 112
COLS, ROWS = 3, 3

canvas_w = COLS * W + (COLS + 1) * PAD
canvas_h = HEADER + ROWS * (H + CAPTION) + (ROWS + 1) * PAD
sheet = Image.new("RGB", (canvas_w, canvas_h), (8, 8, 12))
draw = ImageDraw.Draw(sheet)

def load_font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()

f_title = load_font(38, True)
f_sub = load_font(20, False)
f_cam = load_font(22, True)
f_meta = load_font(16, False)

# Header bar
draw.rectangle([0, 0, canvas_w, HEADER], fill=(14, 14, 20))
draw.rectangle([0, HEADER - 3, canvas_w, HEADER], fill=(255, 59, 48))
draw.text((PAD, 20), "V2 PORTFOLIO REEL — PC SETUP & 9 BEAT-SYNCED CAMERA ANGLES", fill=(248, 248, 252), font=f_title)
draw.text((PAD, 68), "Track: bxkq - LUZ ROJA (Slowed) · 112.15 BPM (0.535s/beat) · Slice 0:08.55 -> 0:34.30 (25.75s) · Cycles OPTIX AgX", fill=(255, 110, 95), font=f_sub)

for idx, (fname, shot) in enumerate(zip(CAM_FILES, bm["shots"])):
    r, c = divmod(idx, COLS)
    x = PAD + c * (W + PAD)
    y = HEADER + PAD + r * (H + CAPTION + PAD)

    fp = os.path.join(PREV_DIR, fname)
    im = Image.open(fp).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    sheet.paste(im, (x, y))

    accent_col = (59, 130, 255) if shot["accent"] == "blue" else (255, 59, 48)
    # Crisp thin border around tile
    draw.rectangle([x - 1, y - 1, x + W, y + H + CAPTION], outline=(42, 42, 54), width=2)
    draw.rectangle([x, y + H, x + W, y + H + CAPTION], fill=(15, 15, 21))
    draw.rectangle([x, y + H, x + W, y + H + 4], fill=accent_col)

    # Top-left badge pill on image
    badge = f"{shot['id']}  |  {shot['start_s']:.2f}s - {shot['end_s']:.2f}s  |  {shot['lens_mm']}mm"
    draw.rectangle([x + 12, y + 12, x + 12 + len(badge) * 10 + 18, y + 46], fill=(10, 10, 15))
    draw.rectangle([x + 12, y + 12, x + 16, y + 46], fill=accent_col)
    draw.text((x + 24, y + 17), badge, fill=(250, 250, 255), font=f_meta)

    # Caption block below image
    draw.text((x + 14, y + H + 12), f"{shot['id']}: {shot['name']}", fill=(250, 250, 255), font=f_cam)
    p_line = f"Screen: {shot['portfolio_focus']}"
    if len(p_line) > 68:
        p_line = p_line[:65] + "..."
    m_line = f"Move: {shot['movement']}"
    if len(m_line) > 68:
        m_line = m_line[:65] + "..."
    draw.text((x + 14, y + H + 46), p_line, fill=(255, 145, 130) if shot["accent"] == "crimson" else (140, 195, 255), font=f_meta)
    draw.text((x + 14, y + H + 74), m_line, fill=(185, 185, 200), font=f_meta)

out_path = os.path.join(PREV_DIR, "camera_angles_storyboard.png")
sheet.save(out_path, optimize=True)
print(f"Saved storyboard contact sheet: {out_path} ({sheet.size[0]}x{sheet.size[1]})")
