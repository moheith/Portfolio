# video/V2/scripts/build_oled_contrast_check.py
# Generates a side-by-side comparison of raw portfolio screenshot (mon_hero_active.png)
# vs the rendered 3D OLED screen crop in CAM_01_FrontHook.png so we verify 1:1 natural color & contrast!
import os
from PIL import Image, ImageDraw

V2_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_PATH = os.path.join(V2_DIR, "blender", "textures", "mon_hero_active.png")
CAM1_PATH = os.path.join(V2_DIR, "previews", "CAM_01_FrontHook.png")
OUT_PATH = os.path.join(V2_DIR, "previews", "oled_contrast_verification.png")

raw = Image.open(RAW_PATH).convert("RGB")
cam = Image.open(CAM1_PATH).convert("RGB")

# Crop the monitor region of CAM_01_FrontHook (centered vertically around ~34%..62% of frame)
cw, ch = cam.size
crop_box = (int(cw * 0.03), int(ch * 0.33), int(cw * 0.97), int(ch * 0.63))
mon_crop = cam.crop(crop_box)

target_w = 960
raw_r = raw.resize((target_w, int(raw.height * target_w / raw.width)), Image.Resampling.LANCZOS)
mon_r = mon_crop.resize((target_w, int(mon_crop.height * target_w / mon_crop.width)), Image.Resampling.LANCZOS)

pad = 24
h_top = 60
canvas_w = target_w * 2 + pad * 3
canvas_h = h_top + max(raw_r.height, mon_r.height) + pad * 2
out = Image.new("RGB", (canvas_w, canvas_h), (12, 13, 16))
d = ImageDraw.Draw(out)
d.text((pad, 18), "LEFT: RAW WEBSITE CAPTURE (mon_hero_active.png — GROUND TRUTH)", fill=(230, 235, 245))
d.text((target_w + pad * 2, 18), "RIGHT: RENDERED 3D OLED MONITOR IN CYCLES AgX (CAM_01_FrontHook)", fill=(255, 110, 95))
out.paste(raw_r, (pad, h_top))
out.paste(mon_r, (target_w + pad * 2, h_top))
out.save(OUT_PATH)
print("Saved OLED contrast verification:", OUT_PATH)
