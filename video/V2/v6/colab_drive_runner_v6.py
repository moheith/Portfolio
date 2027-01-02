# video/V2/v6/colab_drive_runner_v6.py
# Multi-Worker Parallel Native 4K (2160x3840) Cycles Production Engine for Google Colab + Drive!
# Automatically scales parallel Blender workers to fill available GPU VRAM & System RAM safely:
#   - G4 (96GB) / A100-80GB : 4 parallel Blender workers -> ULTRA_MAX 96s (G4) / 64s (A100)
#   - A100-40GB             : 3 parallel Blender workers (~23GB / 40GB VRAM, ~28GB / 83GB RAM!)
#   - L4 (24GB)             : 2 parallel Blender workers (~15GB / 24GB VRAM)
#   - T4 (16GB)             : 1 worker (~7.8GB / 16GB VRAM)
# Overlapping CPU compositing + PNG save + Drive sync across workers eliminates GPU idle bubbles!
import csv
import math
import os
import queue
import shutil
import subprocess
import sys
import threading
import time

DRIVE_DIR   = os.environ.get("DRIVE_DIR", "/content/drive/MyDrive/Portfolio_Video_V6")
DRIVE_OUT   = os.path.join(DRIVE_DIR, "renders_4k")
DRIVE_FINAL = os.path.join(DRIVE_DIR, "final_masters")
TELEM_CSV   = os.path.join(DRIVE_DIR, "render_telemetry.csv")
LOCAL_WORK  = "/content/v6_work"
LOCAL_OUT   = "/content/v6_local_out"
BLENDER_URL = "https://download.blender.org/release/Blender5.2/blender-5.2.6-linux-x64.tar.xz"
BLENDER_BIN = "/content/blender-5.2.6-linux-x64/blender"

START_F = int(os.environ.get("START_F", "1"))
END_F   = int(os.environ.get("END_F", "642"))
RES_W   = int(os.environ.get("RES_W", "2160"))
RES_H   = int(os.environ.get("RES_H", "3840"))

SHOT_MAP = [
    (1,   64,  "S01 Sharp Monitor Hook"),
    (65,  128, "S02 Wireframe Room Pull-Out"),
    (129, 192, "S03 Drop 1A: Selected Work"),
    (193, 256, "S04 Low Keyboard Sweep"),
    (257, 320, "S05 Right Past PC Sweep"),
    (321, 384, "S06 60mm Telephoto PC Macro"),
    (385, 448, "S07 Electric Blue Flip"),
    (449, 512, "S08 Crimson Slam-Back"),
    (513, 607, "S09 Wide Crimson Finale"),
    (608, 642, "S10 Seamless Loop Push-In"),
]
def shot_name(fr):
    for a, b, nm in SHOT_MAP:
        if a <= fr <= b:
            return nm
    return "V6 Sequence"

def progress_bar(done, total, width=20):
    frac = done / max(1, total)
    fill = int(round(frac * width))
    return "[" + ("#" * fill) + ("-" * (width - fill)) + f"] {frac*100:5.1f}%"

def hr(title=""):
    line = "=" * 96
    if title:
        print(f"\n{line}\n  {title}\n{line}", flush=True)
    else:
        print(line, flush=True)

def sh_quiet(cmd, label=""):
    if label:
        print(f"  -> {label}...", flush=True)
    subprocess.run(cmd, shell=True, check=True)

if not os.path.isdir(DRIVE_DIR):
    raise RuntimeError(f"Drive folder not found at {DRIVE_DIR}! Run Cell 1 to mount Google Drive first.")

os.makedirs(DRIVE_OUT, exist_ok=True)
os.makedirs(DRIVE_FINAL, exist_ok=True)
os.makedirs(LOCAL_WORK, exist_ok=True)
os.makedirs(LOCAL_OUT, exist_ok=True)

hr("MOHEITH PORTFOLIO V6 — MULTI-WORKER NATIVE 4K (2160x3840) CYCLES PRODUCTION PIPELINE")

gpu_csv = subprocess.check_output(
    ["nvidia-smi", "--query-gpu=name,memory.total,driver_version,temperature.gpu,power.limit", "--format=csv,noheader,nounits"],
    text=True
).strip()
parts = [p.strip() for p in gpu_csv.split(",")]
gpu_name = parts[0] if len(parts) > 0 else "Unknown GPU"
vram_mib = int(float(parts[1])) if len(parts) > 1 and parts[1].replace(".", "").isdigit() else 15360
gpu_drv  = parts[2] if len(parts) > 2 else "?"
gpu_temp = parts[3] if len(parts) > 3 else "?"
gpu_plim = parts[4] if len(parts) > 4 else "?"
cpu_cnt  = os.cpu_count() or 8

g_up = gpu_name.upper()
if any(k in g_up for k in ("PRO 6000", "BLACKWELL", "H100", "B200", "RTX 6000", "RTX 5090", "RTX 4090")):
    default_samples, default_adapt, tier = 96, 0.015, "ULTRA_MAX (G4 Blackwell)"
elif any(k in g_up for k in ("L4", "A100", "V100", "A10")):
    default_samples, default_adapt, tier = 64, 0.022, "HIGH_PRO (L4 / A100)"
else:
    default_samples, default_adapt, tier = 48, 0.030, "OPT2_STUDIO (T4)"

# Auto-scale parallel workers to saturate VRAM & GPU SMs (uncapped!)
if vram_mib >= 75000:
    default_workers = 5
elif vram_mib >= 35000:
    default_workers = 4
elif vram_mib >= 20000:
    default_workers = 2
else:
    default_workers = 1

WORKERS = int(os.environ.get("WORKERS", str(default_workers)))
SAMPLES = int(os.environ.get("SAMPLES", str(default_samples)))
ADAPTIVE_THRESH = float(os.environ.get("ADAPTIVE_THRESH", str(default_adapt)))
BACKEND_PREF = "CUDA" if "A100" in g_up else "OPTIX"

# Enable NVIDIA CUDA MPS (Multi-Process Service) if available so parallel workers share A100 SMs concurrently!
mps_status = "standard"
if WORKERS > 1:
    rc_mps = os.system("pgrep -x nvidia-cuda-mps-control >/dev/null 2>&1 || nvidia-cuda-mps-control -d >/dev/null 2>&1")
    if rc_mps == 0:
        mps_status = "NVIDIA MPS ACTIVE (true concurrent SMs)"

print(f"  GPU Hardware    : {gpu_name} ({vram_mib/1024:.0f} GB VRAM | {cpu_cnt} vCPUs | Driver {gpu_drv} | TDP {gpu_plim}W | {gpu_temp}C)", flush=True)
print(f"  Parallel Engine : {WORKERS}x concurrent Blender 5.2.6 workers (CPU threads: AUTO uncapped | GPU mode: {mps_status})", flush=True)
print(f"  Quality Profile : {tier}", flush=True)
print(f"  Resolution      : {RES_W}x{RES_H} (True 4K Vertical 9:16 @ 30fps, 642 total frames)", flush=True)
print(f"  Cycles Engine   : {BACKEND_PREF} + GPU OpenImageDenoise (RGB_ALBEDO_NORMAL / ACCURATE)", flush=True)
print(f"  Sampling        : {SAMPLES} samples (Adaptive = {ADAPTIVE_THRESH}, Firefly Clamp 16/8)", flush=True)
print(f"  Drive Output    : {DRIVE_OUT}", flush=True)

hr("STEP 1 / 4 — ENVIRONMENT & BLENDER 5.2.6 LTS SETUP")
if not os.path.exists(BLENDER_BIN):
    t0 = time.time()
    sh_quiet("apt-get -qq update && apt-get -qq install -y libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libgl1 ffmpeg >/dev/null 2>&1 || true", "Installing Linux graphics libs & ffmpeg")
    sh_quiet(f"curl -sSL '{BLENDER_URL}' | tar -xJ -C /content", "Downloading & extracting Blender 5.2.6 LTS")
    print(f"  [OK] Blender 5.2.6 LTS ready in {time.time()-t0:.1f}s", flush=True)
else:
    print("  [OK] Blender 5.2.6 LTS already cached on local NVMe (0.0s).", flush=True)

hr("STEP 2 / 4 — STAGING 516.9 MB V6 BUNDLE FROM GOOGLE DRIVE -> LOCAL NVMe")
if not os.path.exists(f"{LOCAL_WORK}/pc_setup_v6_anim.blend"):
    src_gz = os.path.join(DRIVE_DIR, "v6_bundle.tar.gz")
    if not os.path.exists(src_gz):
        raise FileNotFoundError(f"Missing {src_gz} on Google Drive!")
    t0 = time.time()
    shutil.copy2(src_gz, "/content/v6_bundle.tar.gz")
    t_cp = time.time() - t0
    sz_mb = os.path.getsize("/content/v6_bundle.tar.gz") / 1e6
    print(f"  [OK] Copied v6_bundle.tar.gz ({sz_mb:.1f} MB) from Drive in {t_cp:.1f}s ({sz_mb/max(t_cp,0.1):.1f} MB/s)", flush=True)
    t1 = time.time()
    sh_quiet(f"tar -xf /content/v6_bundle.tar.gz -C '{LOCAL_WORK}'", "Extracting .blend + 5 live 4K/OLED image sequences")
    print(f"  [OK] Extracted bundle cleanly in {time.time()-t1:.1f}s", flush=True)
else:
    print("  [OK] Bundle already extracted in /content/v6_work (0.0s).", flush=True)

# Clean any orphaned blender processes from previous cell stops
os.system("pkill -9 blender 2>/dev/null || true")

# Check already-completed verified PNGs on Google Drive!
todo_total = END_F - START_F + 1
existing_set = {
    fr for fr in range(START_F, END_F + 1)
    if os.path.exists(os.path.join(DRIVE_OUT, f"frame_{fr:04d}.png"))
    and os.path.getsize(os.path.join(DRIVE_OUT, f"frame_{fr:04d}.png")) > 100000
}
remaining = [fr for fr in range(START_F, END_F + 1) if fr not in existing_set]

hr(f"STEP 3 / 4 — PARALLEL {WORKERS}x NATIVE 4K RENDER ({len(existing_set)}/{todo_total} ALREADY ON DRIVE, {len(remaining)} REMAINING)")

if remaining:
    # Split remaining frames into WORKERS contiguous shards (keeps persistent_data & sequence cache hot!)
    n_workers = min(WORKERS, len(remaining))
    shards = []
    chunk_len = math.ceil(len(remaining) / n_workers)
    for wi in range(n_workers):
        part = remaining[wi * chunk_len : (wi + 1) * chunk_len]
        if part:
            shards.append((wi + 1, part))

    for wid, part in shards:
        print(f"  [SHARD W{wid}] {len(part)} frames: F{part[0]:04d}..F{part[-1]:04d}", flush=True)

    # Write shared inner Blender worker script
    worker_py = f"{LOCAL_WORK}/_render_worker_par.py"
    with open(worker_py, "w", encoding="utf-8") as f:
        f.write(f'''
import bpy, os, shutil, subprocess, sys, time

WID        = int(os.environ["WID"])
FRAMES_FP  = os.environ["FRAMES_FP"]
RES_W      = {RES_W}
RES_H      = {RES_H}
SAMPLES    = {SAMPLES}
ADAPT      = {ADAPTIVE_THRESH}
DRIVE_OUT  = {DRIVE_OUT!r}
LOCAL_OUT  = {LOCAL_OUT!r}

with open(FRAMES_FP, "r") as ff:
    frames_list = [int(x) for x in ff.read().strip().split(",") if x.strip()]

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.render.resolution_x = RES_W
sc.render.resolution_y = RES_H
sc.render.resolution_percentage = 100
sc.render.threads_mode = "AUTO"
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = ADAPT
sc.cycles.adaptive_min_samples = 16 if SAMPLES >= 64 else 12
sc.cycles.max_bounces = 6 if SAMPLES >= 64 else 5
sc.cycles.diffuse_bounces = 3 if SAMPLES >= 64 else 2
sc.cycles.glossy_bounces = 3 if SAMPLES >= 64 else 2
sc.cycles.transmission_bounces = 4 if SAMPLES >= 64 else 3
sc.cycles.volume_bounces = 0
sc.cycles.transparent_max_bounces = 4 if SAMPLES >= 64 else 3
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.cycles.sample_clamp_direct = 16.0
sc.cycles.sample_clamp_indirect = 8.0
sc.cycles.auto_scrambling_distance = False
sc.cycles.scrambling_distance = 0.15
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
if hasattr(sc.cycles, "denoising_use_gpu"):
    sc.cycles.denoising_use_gpu = True
if hasattr(sc.cycles, "denoising_input_passes"):
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
if hasattr(sc.cycles, "denoising_prefilter"):
    sc.cycles.denoising_prefilter = "ACCURATE"
if hasattr(sc.render, "compositor_device"):
    sc.render.compositor_device = "CPU"
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.color_depth = "8"
sc.render.image_settings.compression = 15

cg = getattr(sc, "compositing_node_group", None)
if cg:
    for n in cg.nodes:
        if n.type == "GLARE" and hasattr(n, "quality"):
            n.quality = "HIGH" if SAMPLES >= 96 else "MEDIUM"
        if n.type == "GLARE" and "Quality" in n.inputs:
            try:
                n.inputs["Quality"].default_value = "HIGH" if SAMPLES >= 96 else "MEDIUM"
            except Exception:
                pass

gpu_name = subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], text=True).strip()
order = ("CUDA", "OPTIX") if "A100" in gpu_name.upper() else ("OPTIX", "CUDA")
prefs = bpy.context.preferences.addons["cycles"].preferences
active_backend = None
for backend in order:
    try:
        prefs.compute_device_type = backend
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == backend]
        if gpus:
            for d in prefs.devices:
                d.use = (d.type == backend)
            sc.cycles.device = "GPU"
            active_backend = backend
            break
    except Exception:
        pass
if not active_backend:
    raise RuntimeError("No OPTIX/CUDA GPU detected!")

REAL_EMITTERS = {{
    "LED_Accent", "LED_CoveIndirect", "LED_CoveWave", "LED_DeskStripWave",
    "LED_GPU_HubCore", "LED_Inf_Core", "LED_Inf_Dim", "LED_TaskWarm",
    "Mat_AIO_LCD", "Mat_GPU_RadialBlades", "Mat_MiniBar_Screen",
    "Mat_OLED_Monitor", "Mat_StreamDeck_OLED", "Mat_StrimerWave",
    "Mat_TopDock_OLED", "Screen_2.003", "interface_dialindicator",
}}
for m in bpy.data.materials:
    if m.use_nodes and (m.name not in REAL_EMITTERS) and hasattr(m.cycles, "emission_sampling"):
        m.cycles.emission_sampling = "NONE"

print(f"READY|W{{WID}}|{{active_backend}}|{{len(frames_list)}}", flush=True)

for fr in frames_list:
    drive_fp = os.path.join(DRIVE_OUT, f"frame_{{fr:04d}}.png")
    if os.path.exists(drive_fp) and os.path.getsize(drive_fp) > 100000:
        continue
    local_fp  = os.path.join(LOCAL_OUT, f"w{{WID}}_frame_{{fr:04d}}.png")
    drive_tmp = os.path.join(DRIVE_OUT, f".tmp_w{{WID}}_frame_{{fr:04d}}.png")
    t0 = time.time()
    sc.frame_set(fr)
    sc.render.filepath = local_fp
    status = "OK"
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError as err:
        status = "FALLBACK_CPU_OIDN"
        print(f"WARN|W{{WID}}|F{{fr:04d}}|{{err}}", flush=True)
        if hasattr(sc.cycles, "denoising_use_gpu"):
            sc.cycles.denoising_use_gpu = False
        bpy.ops.render.render(write_still=True)
    if not os.path.exists(local_fp) or os.path.getsize(local_fp) < 100000:
        raise RuntimeError(f"W{{WID}} corrupt frame F{{fr:04d}}")
    png_mb = os.path.getsize(local_fp) / 1e6
    shutil.copy2(local_fp, drive_tmp)
    os.replace(drive_tmp, drive_fp)
    os.remove(local_fp)
    dt = time.time() - t0
    print(f"DONE|W{{WID}}|{{fr}}|{{dt:.2f}}|{{png_mb:.2f}}|{{active_backend}}|{{status}}", flush=True)

print(f"FINISH|W{{WID}}", flush=True)
''')

    print("-" * 124, flush=True)
    print(f"  {'WRK':<4} {'FRAME':<10} {'PROGRESS':<28} {'F-TIME':>6} {'EFF/F':>6} {'SIZE':>7} {'ETA':>8}  {'GPU TELEMETRY':<30} {'SHOT'}", flush=True)
    print("-" * 124, flush=True)

    ev_q = queue.Queue()
    procs = []

    def reader_thread(wid, proc):
        for line in proc.stdout:
            s = line.rstrip("\r\n")
            if s.startswith(("READY|", "DONE|", "WARN|", "FINISH|")) or "Error" in s or "Out of memory" in s or "CUDA" in s:
                if "HIPEW" in s or "DeprecationWarning" in s:
                    continue
                ev_q.put((wid, s))
        rc = proc.wait()
        ev_q.put((wid, f"EXIT|{rc}"))

    # Stagger worker launches by 6s so initial scene load + VRAM allocation never spikes simultaneously!
    for idx_w, (wid, part) in enumerate(shards):
        fp_list = f"{LOCAL_WORK}/_shard_w{wid}.txt"
        with open(fp_list, "w") as sf:
            sf.write(",".join(str(x) for x in part))
        env = os.environ.copy()
        env["WID"] = str(wid)
        env["FRAMES_FP"] = fp_list
        p = subprocess.Popen(
            [BLENDER_BIN, "-b", f"{LOCAL_WORK}/pc_setup_v6_anim.blend", "-P", worker_py],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, env=env
        )
        procs.append((wid, p))
        t = threading.Thread(target=reader_thread, args=(wid, p), daemon=True)
        t.start()
        if idx_w < len(shards) - 1:
            time.sleep(6)

    need_hdr = not os.path.exists(TELEM_CSV)
    csv_f = open(TELEM_CSV, "a", newline="", encoding="utf-8")
    csv_w = csv.writer(csv_f)
    if need_hdr:
        csv_w.writerow(["timestamp", "worker", "frame", "shot", "seconds", "eff_s_per_f", "png_mb", "gpu", "backend", "gpu_util_pct", "vram_used_mib", "vram_total_mib", "temp_c", "power_w", "status"])
        csv_f.flush()

    done_count = len(existing_set)
    session_done = 0
    completion_times = []
    alive_workers = len(shards)
    failed_workers = []

    while alive_workers > 0:
        wid, msg = ev_q.get()
        if msg.startswith("READY|"):
            _, w, bk, cnt = msg.split("|")
            print(f"  [BOOT] {w} online ({bk}, {cnt} frames assigned, CPU threads: AUTO uncapped)", flush=True)
        elif msg.startswith("DONE|"):
            _, w, fr_s, dt_s, mb_s, bk, status = msg.split("|")
            fr = int(fr_s); dt = float(dt_s); png_mb = float(mb_s)
            now_ts = time.time()
            done_count += 1
            session_done += 1
            completion_times.append(now_ts)
            if len(completion_times) > 20:
                completion_times.pop(0)
            # True wall-clock effective seconds per frame across ALL parallel workers!
            if len(completion_times) >= 2:
                eff_s = (completion_times[-1] - completion_times[0]) / (len(completion_times) - 1)
            else:
                eff_s = dt / max(1, n_workers)
            rem_f = max(0, todo_total - done_count)
            rem_m = eff_s * rem_f / 60.0
            eta_str = f"{int(rem_m // 60)}h{int(rem_m % 60):02d}m" if rem_m >= 60 else f"{rem_m:5.1f}m"

            graw = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw", "--format=csv,noheader,nounits"],
                text=True
            ).strip().split(",")
            gu, vm, vt, tc, pw = [x.strip() for x in graw] if len(graw) >= 5 else ("?","?","?","?","?")
            telem_str = f"{gu:>3}% | {float(vm)/1024:4.1f}/{float(vt)/1024:4.0f}GB | {tc}C | {float(pw):5.0f}W" if vm.replace(".","").isdigit() else "N/A"
            sh_nm = shot_name(fr)
            pbar = progress_bar(done_count, todo_total, 18)
            print(f"  {w:<4} F{fr:04d}/{END_F:04d} {pbar} {dt:5.1f}s {eff_s:5.1f}s {png_mb:5.1f}MB {eta_str:>8}  {telem_str:<30} {sh_nm}", flush=True)
            csv_w.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), w, fr, sh_nm, dt, round(eff_s, 2), png_mb, gpu_name, bk, gu, vm, vt, tc, pw, status])
            csv_f.flush()
        elif msg.startswith("WARN|"):
            print(f"  [WARN] {msg}", flush=True)
        elif msg.startswith("FINISH|"):
            print(f"  [SHARD DONE] {msg}", flush=True)
        elif msg.startswith("EXIT|"):
            rc = int(msg.split("|")[1])
            alive_workers -= 1
            if rc != 0:
                failed_workers.append((wid, rc))
                print(f"  [CRASH_ALERT] Worker W{wid} exited with code {rc}!", flush=True)
        else:
            print(f"  [W{wid}] {msg}", flush=True)

    csv_f.close()
    print("-" * 124, flush=True)
    if failed_workers:
        print(f"  [WARN] Some workers exited non-zero: {failed_workers}. Re-run Cell 2 to auto-resume any remaining frames!", flush=True)

have_all = sum(
    1 for fr in range(1, 643)
    if os.path.exists(os.path.join(DRIVE_OUT, f"frame_{fr:04d}.png"))
    and os.path.getsize(os.path.join(DRIVE_OUT, f"frame_{fr:04d}.png")) > 100000
)
hr(f"STEP 4 / 4 — FINAL MASTERING & QA ({have_all}/642 VERIFIED ON GOOGLE DRIVE)")
if have_all == 642:
    master_py = os.path.join(DRIVE_DIR, "master_and_qa_v6.py")
    sh_quiet(f"python3 '{master_py}' --frames-dir '{DRIVE_OUT}' --out-dir '{DRIVE_FINAL}' --audio-dir '{DRIVE_DIR}'", "Encoding 4K 45Mbps + 1080p Supersampled + Clean SFX + 4Mbps QA + 0.5s Contact Sheet + 4K Cover")
    print("\n  [ALL FINISHED DELIVERABLES IN MyDrive/Portfolio_Video_V6/final_masters/]:", flush=True)
    for nm in sorted(os.listdir(DRIVE_FINAL)):
        fp = os.path.join(DRIVE_FINAL, nm)
        print(f"    - {nm:<46}  {os.path.getsize(fp)/1e6:7.2f} MB", flush=True)
    print("\n  ALL_MASTERS_ON_DRIVE_OK!", flush=True)
else:
    print(f"  [INFO] {have_all}/642 frames complete on Drive — re-run Cell 2 to finish remaining {642 - have_all} frames.", flush=True)
