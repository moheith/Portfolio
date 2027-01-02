# video/V2/v6/colab_worker_v6.py
# Runs INSIDE a Google Colab Pro GPU VM (G4 / L4 / A100 / T4):
#   - Installs Blender 5.2.6 LTS Linux x64 (cached in /content)
#   - Extracts /content/v6_bundle.tar.gz (cached in /content/v6_work)
#   - Configures verified OPT2 Cycles studio pipeline (PSNR 39.95 dB vs 96s reference!)
#   - Auto-selects OPTIX on RT-core GPUs (G4/L4/T4) and CUDA on A100 (or OPTIX fallback)
#   - Supports DETACHED=1 mode: launches Blender via nohup so WebSocket drops NEVER stop rendering,
#     keeping the Jupyter kernel 100% IDLE for live crash/GPU monitoring & per-frame downloads!
import os
import subprocess
import sys
import time

FRAMES_CSV = os.environ.get("FRAMES_CSV", "").strip()
START_F = int(os.environ.get("START_F", "1"))
END_F   = int(os.environ.get("END_F", "642"))
RES_W   = int(os.environ.get("RES_W", "2160"))
RES_H   = int(os.environ.get("RES_H", "3840"))
SAMPLES = int(os.environ.get("SAMPLES", "48"))
ADAPTIVE_THRESH = float(os.environ.get("ADAPTIVE_THRESH", "0.030"))
DETACHED = os.environ.get("DETACHED", "1") == "1"

BLENDER_URL = "https://download.blender.org/release/Blender5.2/blender-5.2.6-linux-x64.tar.xz"
BLENDER_DIR = "/content/blender-5.2.6-linux-x64"
BLENDER_BIN = f"{BLENDER_DIR}/blender"
WORK_DIR    = "/content/v6_work"
OUT_DIR     = os.environ.get("OUT_DIR", "/content/v6_out")
BUNDLE_TAR  = os.environ.get("BUNDLE_TAR", "/content/v6_bundle.tar.gz")
LOG_FILE    = "/content/v6_render.log"
PID_FILE    = "/content/v6_blender.pid"
STATUS_FILE = "/content/v6_status.txt"

def sh(cmd):
    print(f"$ {cmd}", flush=True)
    p = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    for line in p.stdout:
        print(line.rstrip("\r\n"), flush=True)
    rc = p.wait()
    if rc != 0:
        raise subprocess.CalledProcessError(rc, cmd)

print("=== 1. HARDWARE CHECK ===", flush=True)
gpu_info = subprocess.check_output(
    ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"], text=True
).strip()
print("GPU:", gpu_info, flush=True)

if not os.path.exists(BLENDER_BIN):
    print("=== 2. INSTALLING BLENDER 5.2.6 LTS ===", flush=True)
    sh("apt-get -qq update && apt-get -qq install -y libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libgl1 >/dev/null 2>&1 || true")
    sh(f"curl -sSL '{BLENDER_URL}' | tar -xJ -C /content")
else:
    print("Blender 5.2.6 already installed.", flush=True)

os.makedirs(WORK_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

if not os.path.exists(f"{WORK_DIR}/pc_setup_v6_anim.blend"):
    print("=== 3. EXTRACTING V6 BUNDLE ===", flush=True)
    if not os.path.exists(BUNDLE_TAR) and os.path.exists("/content/v6_bundle.tar"):
        BUNDLE_TAR = "/content/v6_bundle.tar"
    sh(f"tar -xf '{BUNDLE_TAR}' -C '{WORK_DIR}'")

# Write frames list to file so env var never overflows command-line length
frames_file = f"{WORK_DIR}/_frames_todo.txt"
if FRAMES_CSV:
    with open(frames_file, "w", encoding="utf-8") as ff:
        ff.write(FRAMES_CSV)
else:
    with open(frames_file, "w", encoding="utf-8") as ff:
        ff.write(",".join(str(x) for x in range(START_F, END_F + 1)))

# Kill any stale blender before starting fresh detached job
os.system("pkill -9 blender 2>/dev/null || true")
with open(STATUS_FILE, "w") as sf:
    sf.write("STARTING\n")

inner_py = f"{WORK_DIR}/_render_chunk.py"
with open(inner_py, "w", encoding="utf-8") as f:
    f.write(f'''
import bpy, os, subprocess, sys, time, traceback

RES_W   = {RES_W}
RES_H   = {RES_H}
SAMPLES = {SAMPLES}
OUT_DIR = {OUT_DIR!r}
FRAMES_FILE = {frames_file!r}
STATUS_FILE = {STATUS_FILE!r}

def set_status(msg):
    with open(STATUS_FILE, "w") as sf:
        sf.write(msg + "\\n")

try:
    with open(FRAMES_FILE, "r") as ff:
        frames_list = [int(x) for x in ff.read().strip().split(",") if x.strip()]

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x = RES_W
    sc.render.resolution_y = RES_H
    sc.render.resolution_percentage = 100
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = {ADAPTIVE_THRESH}
    sc.cycles.adaptive_min_samples = 12
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 3
    sc.cycles.volume_bounces = 0
    sc.cycles.transparent_max_bounces = 3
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
                n.quality = "MEDIUM"
            if n.type == "GLARE" and "Quality" in n.inputs:
                try:
                    n.inputs["Quality"].default_value = "MEDIUM"
                except Exception:
                    pass

    gpu_name = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], text=True
    ).strip()
    # A100 has no hardware RT cores: CUDA is faster and rock-solid; G4/L4/T4 have RT cores -> OPTIX!
    order = ("CUDA", "OPTIX") if "A100" in gpu_name.upper() else ("OPTIX", "CUDA")
    prefs = bpy.context.preferences.addons["cycles"].preferences
    gpu_ok = False
    for backend in order:
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                sc.cycles.device = "GPU"
                print(f"CLOUD_CYCLES_GPU={{backend}} ({{[d.name for d in gpus]}})", flush=True)
                gpu_ok = True
                break
        except Exception as e:
            print(f"Backend {{backend}} skip: {{e}}", flush=True)
    if not gpu_ok:
        raise RuntimeError("No OPTIX/CUDA GPU detected on Colab VM!")

    REAL_EMITTERS = {{
        "LED_Accent", "LED_CoveIndirect", "LED_CoveWave", "LED_DeskStripWave",
        "LED_GPU_HubCore", "LED_Inf_Core", "LED_Inf_Dim", "LED_TaskWarm",
        "Mat_AIO_LCD", "Mat_GPU_RadialBlades", "Mat_MiniBar_Screen",
        "Mat_OLED_Monitor", "Mat_StreamDeck_OLED", "Mat_StrimerWave",
        "Mat_TopDock_OLED", "Screen_2.003", "interface_dialindicator",
    }}
    kept, stripped = 0, 0
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        if m.name in REAL_EMITTERS:
            kept += 1
        elif hasattr(m.cycles, "emission_sampling"):
            m.cycles.emission_sampling = "NONE"
            stripped += 1
    print(f"LIGHT_TREE_OK: kept={{kept}}, stripped={{stripped}}", flush=True)

    missing = []
    for im in bpy.data.images:
        if im.source == "SEQUENCE":
            abs_p = bpy.path.abspath(im.filepath)
            if not os.path.exists(abs_p):
                missing.append((im.name, im.filepath, abs_p))
            else:
                print(f"SEQ_OK: {{im.name}} -> {{abs_p}}", flush=True)
    if missing:
        raise FileNotFoundError(f"Missing sequence files: {{missing}}")

    set_status(f"RUNNING 0/{{len(frames_list)}} GPU={{gpu_name}}")
    t_all = time.time()
    rendered = 0
    skipped = 0
    todo = len(frames_list)
    for idx_f, fr in enumerate(frames_list):
        out_fp = os.path.join(OUT_DIR, f"frame_{{fr:04d}}.png")
        tmp_fp = os.path.join(OUT_DIR, f".tmp_frame_{{fr:04d}}.png")
        if os.path.exists(out_fp) and os.path.getsize(out_fp) > 100000:
            skipped += 1
            continue
        t0 = time.time()
        sc.frame_set(fr)
        # Render to dot-prefixed temp file then atomic rename so live downloader NEVER sees half-written PNGs!
        sc.render.filepath = tmp_fp
        bpy.ops.render.render(write_still=True)
        os.replace(tmp_fp, out_fp)
        dt = time.time() - t0
        rendered += 1
        avg = (time.time() - t_all) / max(1, rendered)
        done_total = rendered + skipped
        eta_m = avg * (todo - done_total) / 60.0
        msg = f"[F{{fr:04d}}/{{frames_list[-1]:04d}}] {{dt:.1f}}s (done={{done_total}}/{{todo}}, avg={{avg:.1f}}s/f, ETA={{eta_m:.1f}}m)"
        print(msg, flush=True)
        set_status(f"RUNNING {{done_total}}/{{todo}} LAST=F{{fr:04d}} {{dt:.1f}}s avg={{avg:.1f}}s/f")

    set_status(f"DONE {{rendered+skipped}}/{{todo}}")
    print(f"WORKER_DONE_OK rendered={{rendered}} skipped={{skipped}} total={{todo}} in {{(time.time()-t_all)/60.0:.1f}} min", flush=True)
except Exception as exc:
    tb = traceback.format_exc()
    print("FATAL_RENDER_CRASH:", exc, flush=True)
    print(tb, flush=True)
    set_status(f"CRASHED: {{exc}}")
    sys.exit(1)
''')

if DETACHED:
    cmd = f"nohup '{BLENDER_BIN}' -b '{WORK_DIR}/pc_setup_v6_anim.blend' -P '{inner_py}' > '{LOG_FILE}' 2>&1 & echo $! > '{PID_FILE}'"
    subprocess.run(cmd, shell=True, check=True)
    time.sleep(2)
    pid = open(PID_FILE).read().strip()
    print(f"DETACHED_LAUNCH_OK pid={pid} log={LOG_FILE}", flush=True)
else:
    sh(f"'{BLENDER_BIN}' -b '{WORK_DIR}/pc_setup_v6_anim.blend' -P '{inner_py}'")
