# video/V2/v6/verify_final_v6.py
import csv
import json
import os
import subprocess
import numpy as np
from PIL import Image

V6_DIR = os.path.dirname(os.path.abspath(__file__))
FIN_DIR = os.path.join(V6_DIR, "final_masters")
QA_DIR = os.path.join(FIN_DIR, "_qa_decoded")
os.makedirs(QA_DIR, exist_ok=True)

qa = json.load(open(os.path.join(FIN_DIR, "qa_report.json")))
print("=== QA_REPORT.JSON ===", qa)

# 1. Telemetry summary
telem_fp = os.path.join(V6_DIR, "render_telemetry_final.csv")
rows = list(csv.DictReader(open(telem_fp)))
statuses = {}
for r in rows:
    s = r.get("status", "?")
    statuses[s] = statuses.get(s, 0) + 1
temps = [float(r["temp_c"]) for r in rows if r.get("temp_c", "").replace(".", "").isdigit()]
vrams = [float(r["vram_used_mib"]) for r in rows if r.get("vram_used_mib", "").replace(".", "").isdigit()]
effs = [float(r["eff_s_per_f"]) for r in rows if r.get("eff_s_per_f", "").replace(".", "").isdigit()]
print(f"=== TELEMETRY ({len(rows)} logged rows) === statuses={statuses}, median_eff={np.median(effs):.1f}s/f, max_vram={max(vrams)/1024:.1f}GB, max_temp={max(temps):.0f}C")

# 2. ffprobe & audio peak check on all 4 MP4s
mp4s = [
    ("MOHEITH_Portfolio_V6_4K_Master.mp4", 2160, 3840),
    ("MOHEITH_Portfolio_V6_1080p_Reels.mp4", 1080, 1920),
    ("MOHEITH_Portfolio_V6_1080p_IG_CleanSFX.mp4", 1080, 1920),
    ("QA_test_4Mbps_IG_reencode.mp4", 1080, 1920),
]
all_ok = True
for nm, exp_w, exp_h in mp4s:
    fp = os.path.join(FIN_DIR, nm)
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", fp
    ], text=True))
    vs = [s for s in info["streams"] if s["codec_type"] == "video"][0]
    as_ = [s for s in info["streams"] if s["codec_type"] == "audio"][0]
    dur = float(info["format"]["duration"])
    mbps = float(info["format"]["bit_rate"]) / 1e6
    nf = int(vs.get("nb_frames", 0))
    ok = (
        vs["width"] == exp_w and vs["height"] == exp_h
        and vs["codec_name"] == "h264"
        and vs["pix_fmt"] == "yuv420p"
        and vs.get("color_space") == "bt709"
        and vs.get("color_primaries") == "bt709"
        and vs.get("color_transfer") == "bt709"
        and nf == 642
        and as_["sample_rate"] == "48000"
    )
    if not ok:
        all_ok = False
    vd = subprocess.run(["ffmpeg", "-i", fp, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    max_vol = next((l.strip() for l in vd.splitlines() if "max_volume:" in l), "?")
    mean_vol = next((l.strip() for l in vd.splitlines() if "mean_volume:" in l), "?")
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {nm}: {vs['width']}x{vs['height']} {vs['codec_name']}/{vs.get('profile')} {vs['pix_fmt']} {vs.get('color_space')}/{vs.get('color_primaries')}/{vs.get('color_transfer')} {vs['r_frame_rate']}fps {nf}f {dur:.2f}s {mbps:.1f}Mbps | aac {as_['sample_rate']}Hz | {max_vol} | {mean_vol}")

# 3. Seamless Loop Seam check (native 4K F0642 vs F0001)
f1 = np.asarray(Image.open(os.path.join(V6_DIR, "a100_spotcheck", "frame_0001.png")), dtype=np.float32) / 255.0
f642 = np.asarray(Image.open(os.path.join(V6_DIR, "a100_spotcheck", "frame_0642.png")), dtype=np.float32) / 255.0
mse_l = float(np.mean((f1 - f642) ** 2))
mae_l = float(np.mean(np.abs(f1 - f642)))
psnr_l = 20 * np.log10(1.0 / np.sqrt(max(mse_l, 1e-9)))
print(f"=== NATIVE 4K LOOP SEAM (F0642 vs F0001) === MAE={mae_l:.4f}, PSNR={psnr_l:.2f} dB")

# 4. 4 Mbps IG Stress-Test PSNR & Visual Comparison Sheet
for tag, mp4 in [("20m", "MOHEITH_Portfolio_V6_1080p_Reels.mp4"), ("4m", "QA_test_4Mbps_IG_reencode.mp4")]:
    for t_s, lbl in [("4.40", "drop1a"), ("14.55", "blue"), ("18.00", "finale")]:
        subprocess.run(["ffmpeg", "-y", "-ss", t_s, "-i", os.path.join(FIN_DIR, mp4), "-vframes", "1", os.path.join(QA_DIR, f"{tag}_{lbl}.png")], capture_output=True, check=True)

strips = []
for lbl in ("drop1a", "blue", "finale"):
    a = np.asarray(Image.open(os.path.join(QA_DIR, f"20m_{lbl}.png")), dtype=np.float32)
    b = np.asarray(Image.open(os.path.join(QA_DIR, f"4m_{lbl}.png")), dtype=np.float32)
    psnr = 20 * np.log10(255.0 / np.sqrt(max(np.mean((a - b) ** 2), 1e-9)))
    print(f"=== 4 Mbps IG STRESS ({lbl}) === PSNR={psnr:.2f} dB, MAE={np.mean(np.abs(a-b)):.2f}/255")
    im20 = Image.open(os.path.join(QA_DIR, f"20m_{lbl}.png"))
    im4 = Image.open(os.path.join(QA_DIR, f"4m_{lbl}.png"))
    pair = Image.new("RGB", (1080, 1920))
    pair.paste(im20.crop((0, 0, 540, 1920)), (0, 0))
    pair.paste(im4.crop((540, 0, 1080, 1920)), (540, 0))
    strips.append(pair.resize((540, 960), Image.Resampling.LANCZOS))
cmp_img = Image.new("RGB", (540 * 3, 960))
for i, s in enumerate(strips):
    cmp_img.paste(s, (i * 540, 0))
cmp_img.save(os.path.join(QA_DIR, "compare_20m_vs_4m.png"))

# 5. Dark-wall temporal flicker check across 30 consecutive frames of S01 & S09
for seg, ss in [("S01_Hook_dark_bg", "0.2"), ("S09_Finale_dark_wall", "17.5")]:
    seg_dir = os.path.join(QA_DIR, seg)
    os.makedirs(seg_dir, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-ss", ss, "-t", "1.0", "-i", os.path.join(FIN_DIR, "MOHEITH_Portfolio_V6_1080p_Reels.mp4"), os.path.join(seg_dir, "f_%03d.png")], capture_output=True, check=True)
    fs = sorted([os.path.join(seg_dir, x) for x in os.listdir(seg_dir) if x.endswith(".png")])
    means = [float(np.mean(np.asarray(Image.open(fp), dtype=np.float32)[120:420, 750:1020])) for fp in fs]
    diffs = np.abs(np.diff(means))
    print(f"=== DARK-WALL FLICKER ({seg}, {len(fs)}f) === mean_luma={np.mean(means):.2f}/255, max_frame_jump={np.max(diffs):.3f}/255, std_jump={np.std(diffs):.3f}/255")

print("ALL_MP4S_VALID:", all_ok)
assert all_ok, "One or more MP4 QA checks failed!"
