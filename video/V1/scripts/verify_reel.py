"""verify_reel.py — Automated technical & creative QA proof for both Instagram Reel masters + seamless loop."""
import os, json, subprocess, sys
import numpy as np
from PIL import Image

OUT = r"c:\Users\adith\OneDrive\Desktop\mayur\protfolio\video\out"
FULL = os.path.join(OUT, "mohieth-reel-full-1080x1920-60fps.mp4")
SFX = os.path.join(OUT, "mohieth-reel-sfx-only-1080x1920-60fps.mp4")
COVER = os.path.join(OUT, "mohieth-reel-cover-1080x1920.png")

def probe(path):
    r = subprocess.run([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-print_format", "json", path
    ], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

def loudness(path):
    r = subprocess.run([
        "ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"
    ], capture_output=True, text=True)
    lines = [l.strip() for l in r.stderr.splitlines() if any(k in l for k in ("I:", "LRA:", "Peak:"))]
    return lines[-3:]

def frame_arr(path, frame_idx):
    tmp = os.path.join(OUT, f"_chk_{frame_idx}.png")
    subprocess.run([
        "ffmpeg", "-y", "-i", path, "-vf", f"select=eq(n\\,{frame_idx})", "-vframes", "1", tmp
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    arr = np.asarray(Image.open(tmp).convert("RGB"), dtype=np.float32)
    os.remove(tmp)
    return arr

report = {}
for label, mp4 in [("FULL", FULL), ("SFX_ONLY", SFX)]:
    if not os.path.exists(mp4):
        print(f"[MISSING] {mp4}"); sys.exit(1)
    p = probe(mp4)
    vs = next(s for s in p["streams"] if s["codec_type"] == "video")
    aus = next(s for s in p["streams"] if s["codec_type"] == "audio")
    lufs = loudness(mp4)
    report[label] = {
        "file": os.path.basename(mp4),
        "size_mb": round(os.path.getsize(mp4) / (1024 * 1024), 2),
        "width": vs["width"],
        "height": vs["height"],
        "fps": vs["r_frame_rate"],
        "nb_frames": vs.get("nb_frames"),
        "pix_fmt": vs["pix_fmt"],
        "color_space": vs.get("color_space"),
        "codec": vs["codec_name"],
        "profile": vs.get("profile"),
        "duration_s": round(float(p["format"]["duration"]), 3),
        "audio_codec": aus["codec_name"],
        "audio_sr": aus["sample_rate"],
        "audio_channels": aus["channels"],
        "loudness": lufs,
    }
    print(f"\n=== {label}: {report[label]['file']} ({report[label]['size_mb']} MB) ===")
    print(f"  Video: {vs['width']}x{vs['height']} @ {vs['r_frame_rate']} | {vs['codec_name']} ({vs.get('profile')}) | {vs['pix_fmt']} | {vs.get('color_space')} | frames={vs.get('nb_frames')} | dur={report[label]['duration_s']}s")
    print(f"  Audio: {aus['codec_name']} | {aus['sample_rate']} Hz | {aus['channels']} ch")
    for ln in lufs: print("  ", ln)

# Seamless loop comparison: frame 0 vs frame 1919!
f0 = frame_arr(FULL, 0)
fl = frame_arr(FULL, 1919)
mae = float(np.mean(np.abs(f0 - fl)))
report["loop_check"] = {"frame0_mean_luma": round(float(f0.mean()), 2), "last_mean_luma": round(float(fl.mean()), 2), "mae_rgb_0_255": round(mae, 2)}
print(f"\n=== SEAMLESS LOOP CHECK ===")
print(f"  Frame 0 luma={f0.mean():.2f} | Frame 1919 luma={fl.mean():.2f} | RGB MAE={mae:.2f}/255")

# Verify cover PNG
if os.path.exists(COVER):
    im = Image.open(COVER)
    report["cover"] = {"file": os.path.basename(COVER), "size": list(im.size), "kb": round(os.path.getsize(COVER) / 1024, 1)}
    print(f"\n=== COVER: {im.size[0]}x{im.size[1]} ({report['cover']['kb']} KB) ===")

rep_path = os.path.join(OUT, "qa_report.json")
with open(rep_path, "w") as f:
    json.dump(report, f, indent=2)
print(f"\nSaved {rep_path}")
