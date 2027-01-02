# video/V2/v6/run_4k_farm_v6.py
# Bulletproof Distributed 4K Colab Pro Render Farm Orchestrator:
#   1. Detached background Blender on Colab VM (survives Wi-Fi/WebSocket drops cleanly!)
#   2. Live per-frame parallel PNG sync (~9-11 MB each) with PIL PNG verification & atomic temp renames
#   3. Real-time Crash & Health Watchdog every 60s:
#      - Checks Blender PID alive, nvidia-smi GPU util/VRAM/temp/power, stall timer (>6 min),
#        OOM/CUDA/OptiX/SIGKILL/Segfault log signatures -> logs & auto-recovers immediately!
#   4. Periodic Better-GPU Upgrade Hunter (when running on T4):
#      - Every `--probe-interval-min` minutes (default 45 min), cleanly waits for the current frame,
#        syncs all finished frames to local disk, frees the 1-GPU slot, and probes G4 -> L4 -> A100!
#      - Upgrades immediately if G4 (RTX PRO 6000), L4, or A100 allocates; falls back seamlessly to T4 High-RAM.
#      - Once on G4/L4/A100, stays on it (still crash-monitored!) until all 642 frames finish!
#   5. Immediately stops ALL Colab VMs (`colab stop --all`) the second all 642/642 frames verify on local disk.
import argparse
import concurrent.futures
import os
import re
import subprocess
import sys
import time
from PIL import Image

V6_DIR = os.path.dirname(os.path.abspath(__file__))
RENDERS_DIR = os.path.join(V6_DIR, "renders_4k")
BUNDLE_GZ = os.path.join(V6_DIR, "v6_bundle.tar.gz")
WORKER_PY = os.path.join(V6_DIR, "colab_worker_v6.py")
SYNC_PY = os.path.join(V6_DIR, "colab_sync_v6.py")
COLAB_VENV_PY = os.environ.get(
    "COLAB_VENV_PY",
    os.path.join(os.environ.get("APPDATA", ""), "uv", "tools", "google-colab-cli", "Scripts", "python.exe"),
)

BETTER_GPUS = [
    (["--gpu", "G4"], "G4"),
    (["--gpu", "L4"], "L4"),
    (["--gpu", "A100"], "A100"),
]
FALLBACK_GPUS = [
    (["--gpu", "T4", "--high-mem"], "T4_HM"),
    (["--gpu", "T4"], "T4"),
]
CRASH_PATTERNS = (
    "FATAL_RENDER_CRASH",
    "Out of memory",
    "CUDA error",
    "OPTIX_ERROR",
    "Illegal address",
    "Segmentation fault",
    "Killed",
    "System is out of GPU",
    "RuntimeError:",
)

def verify_png(path):
    if not os.path.exists(path) or os.path.getsize(path) < 100000:
        return False
    try:
        with Image.open(path) as im:
            if im.size != (2160, 3840):
                return False
            im.load()
        return True
    except Exception:
        return False

def local_verified_set(start_f, end_f):
    ok = set()
    for fr in range(start_f, end_f + 1):
        fp = os.path.join(RENDERS_DIR, f"frame_{fr:04d}.png")
        if os.path.exists(fp) and os.path.getsize(fp) > 100000:
            ok.add(fr)
    return ok

def missing_frames(start_f, end_f):
    have = local_verified_set(start_f, end_f)
    return [fr for fr in range(start_f, end_f + 1) if fr not in have]

def reattach_any_active(cfg, session):
    """Syncs any live server-side Colab assignment into cfg cleanly without losing a running VM."""
    code = f"""
from colab_cli.common import state
from colab_cli.state import SessionState
state.config_path = {cfg!r}
assigns = state.client.list_assignments()
if not assigns:
    print("NO_ACTIVE")
else:
    a = assigns[0]
    acc = a.accelerator.name if hasattr(a.accelerator, 'name') else str(a.accelerator)
    shp = a.machine_shape.name if hasattr(a.machine_shape, 'name') else str(a.machine_shape)
    var = a.variant.name if hasattr(a.variant, 'name') else str(a.variant)
    st = SessionState(
        name={session!r},
        token=a.runtime_proxy_info.token,
        url=a.runtime_proxy_info.url,
        endpoint=a.endpoint,
        token_expires_at=a.runtime_proxy_info.expires_at(),
        variant=var,
        accelerator=acc,
        machine_shape=shp,
    )
    state.store.add(st)
    print(f"ATTACHED {{acc}} {{shp}} {{a.endpoint}}")
"""
    p = subprocess.run([COLAB_VENV_PY, "-c", code], capture_output=True, text=True)
    for line in p.stdout.splitlines():
        if line.startswith("ATTACHED "):
            parts = line.split()
            return parts[1], parts[2], parts[3]
    return None

def colab_exec(cfg, session, code, timeout=45):
    try:
        p = subprocess.run(
            ["colab", "--config", cfg, "exec", "-s", session, "--timeout", str(timeout)],
            input=code, capture_output=True, text=True, timeout=max(timeout + 30, 90)
        )
        return p.returncode, p.stdout, p.stderr
    except Exception as exc:
        return 1, "", str(exc)

def sync_completed_frames(cfg, session, remote_dir="/content/v6_out", workers=2):
    """Downloads any newly completed frame_XXXX.png files from Colab directly to renders_4k/."""
    p = subprocess.run(["colab", "--config", cfg, "ls", "-s", session, remote_dir], capture_output=True, text=True, timeout=60)
    if p.returncode != 0:
        return 0
    remote_frames = []
    for line in p.stdout.splitlines():
        name = line.strip()
        m = re.match(r"^frame_(\d{4})\.png$", name)
        if not m:
            continue
        fr = int(m.group(1))
        lp = os.path.join(RENDERS_DIR, name)
        if not (os.path.exists(lp) and os.path.getsize(lp) > 100000):
            remote_frames.append((fr, f"{remote_dir}/{name}", lp))
    if not remote_frames:
        return 0

    def _dl(item):
        fr, rp, lp = item
        tmp = lp + ".part"
        for attempt in range(1, 4):
            try:
                r = subprocess.run(["colab", "--config", cfg, "download", "-s", session, rp, tmp], capture_output=True, text=True, timeout=240)
                if r.returncode == 0 and verify_png(tmp):
                    os.replace(tmp, lp)
                    return fr, os.path.getsize(lp)
            except Exception as exc:
                print(f"    [DL_RETRY {attempt}] F{fr:04d}: {exc}", flush=True)
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass
            time.sleep(2 * attempt)
        return None

    pulled = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(_dl, remote_frames):
            if res is not None:
                pulled += 1
    if pulled:
        print(f"  [SYNC] Pulled & verified {pulled}/{len(remote_frames)} new 4K PNGs -> {RENDERS_DIR}", flush=True)
    return pulled

def stop_all_colab(cfg):
    # Re-attach first so stop --all definitely releases any active server assignment!
    reattach_any_active(cfg, "v6-gpu")
    subprocess.run(["colab", "--config", cfg, "stop", "--all"], capture_output=True, text=True)
    # Double-check server assignments via API
    code = """
from colab_cli.common import state
for a in state.client.list_assignments():
    try:
        state.client.unassign(a.endpoint)
        print('UNASSIGNED', a.endpoint)
    except Exception as e:
        print('UNASSIGN_ERR', a.endpoint, e)
"""
    subprocess.run([COLAB_VENV_PY, "-c", code], capture_output=True, text=True)

def ensure_bundle_uploaded(cfg, session):
    rc, out, _ = colab_exec(cfg, session, "import os; print('HAS_BUNDLE' if (os.path.exists('/content/v6_work/pc_setup_v6_anim.blend') or os.path.exists('/content/v6_bundle.tar.gz')) else 'NEED_BUNDLE')", timeout=30)
    if "HAS_BUNDLE" in out:
        print("[UPLOAD] Remote bundle already present on VM — skipping upload.", flush=True)
        return
    print("[UPLOAD] Uploading v6_bundle.tar.gz in resilient 6MB chunks (workers=2)...", flush=True)
    for attempt in range(1, 8):
        up = subprocess.run([
            sys.executable, SYNC_PY, "upload", "--config", cfg, "--session", session,
            "--local", BUNDLE_GZ, "--remote", "/content/v6_bundle.tar.gz", "--chunk-mb", "6", "--workers", "2"
        ])
        if up.returncode == 0:
            return
        wait_s = min(60, 15 * attempt)
        print(f"  [UPLOAD_RETRY {attempt}/7] waiting {wait_s}s for network/DNS recovery...", flush=True)
        time.sleep(wait_s)
    raise RuntimeError("Failed uploading bundle after 7 attempts")

def provision_best_gpu(cfg, session, prefer_better=True):
    """Stops active slot and probes G4 -> L4 -> A100 -> T4_HM -> T4."""
    stop_all_colab(cfg)
    time.sleep(3)
    env = os.environ.copy()
    env["COLAB_CLI_ASSIGN_RETRIES"] = "0"
    order = (BETTER_GPUS + FALLBACK_GPUS) if prefer_better else FALLBACK_GPUS
    for flags, label in order:
        print(f"[PROVISION] Trying Colab Pro {label}...", flush=True)
        try:
            p = subprocess.run(["colab", "--config", cfg, "new", "-s", session] + flags, env=env, capture_output=True, text=True, timeout=120)
        except Exception as exc:
            print(f"  -> {label} timed out/err: {exc}", flush=True)
            continue
        if p.returncode == 0:
            print(f"[PROVISION] SUCCESS! Allocated Colab Pro {label}!", flush=True)
            ensure_bundle_uploaded(cfg, session)
            return label
        else:
            err = (p.stderr or p.stdout).strip().splitlines()
            short = err[-1] if err else "failed"
            print(f"  -> {label} unavailable: {short[:140]}", flush=True)
    raise RuntimeError("Could not allocate any Colab GPU!")

def launch_detached_worker(cfg, session, todo_frames, samples, adaptive):
    csv_frames = ",".join(str(x) for x in todo_frames)
    # Write csv via upload if huge, or pass via FRAMES_CSV (max ~2.5KB for 642 frames — totally fine!)
    p = subprocess.run([
        "colab", "--config", cfg, "exec", "-s", session, "--timeout", "0",
        "--env", f"FRAMES_CSV={csv_frames}",
        "--env", "RES_W=2160",
        "--env", "RES_H=3840",
        "--env", f"SAMPLES={samples}",
        "--env", f"ADAPTIVE_THRESH={adaptive}",
        "--env", "DETACHED=1",
        "-f", WORKER_PY,
    ], capture_output=True, text=True, timeout=600)
    print(p.stdout.strip(), flush=True)
    if p.returncode != 0 or "DETACHED_LAUNCH_OK" not in p.stdout:
        print(p.stderr.strip(), flush=True)
        raise RuntimeError(f"Failed launching detached worker (rc={p.returncode})")

def inspect_remote_health(cfg, session):
    probe_py = """
import os, subprocess
pid = open('/content/v6_blender.pid').read().strip() if os.path.exists('/content/v6_blender.pid') else ''
alive = False
if pid and pid.isdigit():
    alive = os.path.exists(f'/proc/{pid}')
status = open('/content/v6_status.txt').read().strip() if os.path.exists('/content/v6_status.txt') else 'NONE'
gpu = subprocess.check_output(['nvidia-smi','--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw','--format=csv,noheader'], text=True).strip()
log_tail = ''
if os.path.exists('/content/v6_render.log'):
    lines = open('/content/v6_render.log', errors='ignore').read().splitlines()
    # Filter sample spam, keep meaningful lines
    keep = [l for l in lines if ('Sample ' not in l or 'Remaining:' not in l) and 'Corrupt JPEG' not in l]
    log_tail = '\\n'.join(keep[-12:])
print(f'ALIVE={alive} PID={pid}')
print(f'STATUS={status}')
print(f'GPU={gpu}')
print('---LOG_TAIL---')
print(log_tail)
"""
    rc, out, err = colab_exec(cfg, session, probe_py, timeout=30)
    if rc != 0:
        return None
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--session", default="v6-gpu")
    ap.add_argument("--start-f", type=int, default=1)
    ap.add_argument("--end-f", type=int, default=642)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--adaptive", type=float, default=0.030)
    ap.add_argument("--probe-interval-min", type=float, default=45.0, help="How often (min) to probe G4/L4/A100 when stuck on T4")
    ap.add_argument("--probe-now", action="store_true", help="Immediately rescue current frames, stop T4, and probe G4/L4/A100 right away")
    ap.add_argument("--stop-on-done", action="store_true", default=True)
    args = ap.parse_args()

    os.makedirs(RENDERS_DIR, exist_ok=True)
    cfg = args.config
    session = args.session

    # Step 0: Re-attach any active VM and rescue already-rendered frames FIRST!
    att = reattach_any_active(cfg, session)
    current_gpu = None
    if att:
        acc, shp, ep = att
        current_gpu = f"{acc}_{shp}"
        print(f"[INIT] Re-attached active VM: {current_gpu} ({ep})", flush=True)
        try:
            sync_completed_frames(cfg, session)
        except Exception as exc:
            print(f"  [INIT_SYNC_WARN] {exc}", flush=True)
        if args.probe_now and acc == "T4":
            print("[INIT] --probe-now set while on T4: probing G4 -> L4 -> A100 immediately!", flush=True)
            current_gpu = provision_best_gpu(cfg, session, prefer_better=True)
        else:
            try:
                ensure_bundle_uploaded(cfg, session)
            except Exception as exc:
                print(f"  [INIT_UPLOAD_ERR] {exc} — re-provisioning fresh VM...", flush=True)
                current_gpu = provision_best_gpu(cfg, session, prefer_better=True)
    else:
        current_gpu = provision_best_gpu(cfg, session, prefer_better=True)

    last_probe_ts = time.time()
    is_better_gpu = any(g in (current_gpu or "") for g in ("G4", "L4", "A100"))
    print(f"[FARM] Starting render loop on {current_gpu} (high_tier={is_better_gpu}), local frames: {len(local_verified_set(args.start_f, args.end_f))}/{args.end_f - args.start_f + 1}", flush=True)

    while True:
        todo = missing_frames(args.start_f, args.end_f)
        if not todo:
            print(f"\n=== ALL {args.end_f - args.start_f + 1} NATIVE 4K FRAMES VERIFIED ON LOCAL DISK! ===", flush=True)
            break

        # Launch detached worker for remaining missing frames
        print(f"\n[LAUNCH] {len(todo)} frames remaining (F{todo[0]:04d}..F{todo[-1]:04d}) on {current_gpu}", flush=True)
        try:
            launch_detached_worker(cfg, session, todo, args.samples, args.adaptive)
        except Exception as e:
            print(f"[CRASH/LAUNCH_ERR] {e} — re-provisioning best available GPU...", flush=True)
            current_gpu = provision_best_gpu(cfg, session, prefer_better=True)
            is_better_gpu = any(g in current_gpu for g in ("G4", "L4", "A100"))
            last_probe_ts = time.time()
            continue

        last_progress_ts = time.time()
        last_local_count = len(local_verified_set(args.start_f, args.end_f))
        net_failures = 0

        # Watchdog monitoring loop (every 60s)
        while True:
            time.sleep(60)
            # 1. Pull any newly finished frames immediately
            try:
                pulled = sync_completed_frames(cfg, session)
                net_failures = 0
            except Exception as e:
                net_failures += 1
                print(f"  [NET_WARN {net_failures}] sync error: {e}", flush=True)
                reattach_any_active(cfg, session)
                if net_failures >= 5:
                    print("[RECOVER] Persistent network/VM loss — re-provisioning...", flush=True)
                    current_gpu = provision_best_gpu(cfg, session, prefer_better=True)
                    is_better_gpu = any(g in current_gpu for g in ("G4", "L4", "A100"))
                    last_probe_ts = time.time()
                    break
                continue

            now_count = len(local_verified_set(args.start_f, args.end_f))
            if now_count > last_local_count:
                last_local_count = now_count
                last_progress_ts = time.time()
            if now_count >= (args.end_f - args.start_f + 1):
                print(f"[DONE] Reached {now_count}/{args.end_f - args.start_f + 1} frames!", flush=True)
                break

            # 2. Health & Crash Watchdog
            health = inspect_remote_health(cfg, session)
            if health is None:
                net_failures += 1
                print(f"  [HEALTH_WARN {net_failures}] Failed querying VM health; attempting re-attach...", flush=True)
                att2 = reattach_any_active(cfg, session)
                if not att2 or net_failures >= 3:
                    print("[CRASH/VM_GONE] VM vanished or crashed! Re-provisioning best GPU...", flush=True)
                    current_gpu = provision_best_gpu(cfg, session, prefer_better=True)
                    is_better_gpu = any(g in current_gpu for g in ("G4", "L4", "A100"))
                    last_probe_ts = time.time()
                    break
                continue

            alive = "ALIVE=True" in health
            status_line = next((l for l in health.splitlines() if l.startswith("STATUS=")), "STATUS=?")
            gpu_line = next((l for l in health.splitlines() if l.startswith("GPU=")), "GPU=?")
            print(f"[WATCHDOG {time.strftime('%H:%M:%S')}] local={now_count}/{args.end_f-args.start_f+1} | {current_gpu} | {status_line} | {gpu_line}", flush=True)

            # Explicit crash signature check!
            crashed_hit = [p for p in CRASH_PATTERNS if p in health]
            if crashed_hit or "STATUS=CRASHED" in health:
                print(f"[CRASH_DETECTED] Patterns={crashed_hit} on {current_gpu}!\n{health}", flush=True)
                sync_completed_frames(cfg, session)
                # If a better GPU crashed (e.g. driver/OptiX crash), re-launch cleanly or re-provision
                if not alive:
                    print("[RECOVER] Restarting worker after crash...", flush=True)
                    break

            if not alive:
                # Worker exited cleanly or unexpectedly -> sync final frames and re-check missing
                sync_completed_frames(cfg, session)
                if "STATUS=DONE" in health:
                    print("[WORKER_FINISHED] Remote batch completed cleanly.", flush=True)
                    break
                print(f"[CRASH_DETECTED] Blender PID exited unexpectedly!\n{health}", flush=True)
                break

            # Stall detector (> 6.5 min with 0 new frames)
            stall_s = time.time() - last_progress_ts
            if stall_s > 390:
                print(f"[STALL_DETECTED] No new frame for {stall_s:.0f}s on {current_gpu}!\n{health}", flush=True)
                sync_completed_frames(cfg, session)
                # Restart Blender on same VM first (or re-provision if GPU wedged at 0%)
                if ", 0 %," in gpu_line:
                    print("[RECOVER] GPU at 0% while stalled -> re-provisioning fresh GPU...", flush=True)
                    current_gpu = provision_best_gpu(cfg, session, prefer_better=True)
                    is_better_gpu = any(g in current_gpu for g in ("G4", "L4", "A100"))
                    last_probe_ts = time.time()
                break

            # 3. Periodic Better-GPU Upgrade Hunter (when on T4!)
            if (not is_better_gpu) and ((time.time() - last_probe_ts) >= args.probe_interval_min * 60.0):
                print(f"\n[GPU_UPGRADE_HUNT] {args.probe_interval_min:.0f}m elapsed on {current_gpu}. Waiting for active frame & verifying 100% sync before probing G4 -> L4 -> A100...", flush=True)
                # Pause after current frame finishes by killing blender cleanly only AFTER waiting up to 95s for next save
                t_wait = time.time()
                start_cnt = now_count
                while time.time() - t_wait < 95:
                    time.sleep(15)
                    sync_completed_frames(cfg, session)
                    if len(local_verified_set(args.start_f, args.end_f)) > start_cnt:
                        break
                # Stop blender so no new half-frame starts, then do a final guaranteed sync pass (up to 3 tries)
                colab_exec(cfg, session, "import os; os.system('pkill -9 blender 2>/dev/null || true')", timeout=20)
                for _ in range(3):
                    pulled2 = sync_completed_frames(cfg, session)
                    if pulled2 == 0:
                        break
                current_gpu = provision_best_gpu(cfg, session, prefer_better=True)
                is_better_gpu = any(g in current_gpu for g in ("G4", "L4", "A100"))
                last_probe_ts = time.time()
                break

    if args.stop_on_done:
        print("[TEARDOWN] Stopping ALL Colab VMs immediately to save compute units...", flush=True)
        stop_all_colab(cfg)
    print("FARM_COMPLETE_OK", flush=True)

if __name__ == "__main__":
    for outer_try in range(1, 25):
        try:
            main()
            break
        except KeyboardInterrupt:
            raise
        except Exception as exc:
            print(f"\n[OUTER_RECOVER {outer_try}/24] Unhandled transient error: {exc}. Sleeping 45s and resuming...", flush=True)
            time.sleep(45)
