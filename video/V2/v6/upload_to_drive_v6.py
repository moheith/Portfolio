# video/V2/v6/upload_to_drive_v6.py
# Creates Portfolio_Video_V6/renders_4k & final_masters on Google Drive, generates a clean 1-click
# Colab Pro notebook (MOHEITH_V6_4K_Render_Colab.ipynb), and uploads the 516.9 MB v6 bundle, audio stems,
# runner & mastering scripts, and all already-rendered 4K PNGs (skipping anything already uploaded!).
import concurrent.futures
import glob
import json
import os
import re
import subprocess
import sys
import time

V6_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_FOLDER_ID = os.environ.get("DRIVE_ROOT_FOLDER_ID", "")  # Set to target Drive folder ID before running

def run_gdrive(args, retries=4):
    cmd = ["gdrive"] + args
    last = ""
    for attempt in range(1, retries + 1):
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode == 0:
            return p.stdout
        last = f"{p.stdout}\n{p.stderr}"
        if attempt < retries:
            time.sleep(3 * attempt)
    raise RuntimeError(f"gdrive failed ({cmd}): {last}")

def list_folder_map(folder_id):
    out = run_gdrive(["--json", "readonly", "ls", folder_id])
    data = json.loads(out)
    items = data if isinstance(data, list) else data.get("files", [])
    return {it["name"]: it["id"] for it in items if "name" in it and "id" in it}

def ensure_subfolder(parent_id, name):
    existing = list_folder_map(parent_id)
    if name in existing:
        print(f"Subfolder '{name}' already exists: {existing[name]}", flush=True)
        return existing[name]
    out = run_gdrive(["mutate", "mkdir", name, "--parent", parent_id])
    m = re.search(r"ID:\s*([A-Za-z0-9_-]+)", out)
    if not m:
        raise RuntimeError(f"Could not parse folder ID from: {out}")
    fid = m.group(1)
    print(f"Created subfolder '{name}': {fid}", flush=True)
    return fid

def build_notebook(out_path):
    nb = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.10.0"},
            "accelerator": "GPU",
            "colab": {"name": "MOHEITH_V6_4K_Render_Colab.ipynb", "provenance": [], "gpuType": "G4"},
        },
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# MOHEITH Portfolio V6 — True Native 4K (`2160×3840`) Cycles OPTIX Render + Mastering\n",
                    "All assets, resumable 4K frames, and final MP4 masters live in Google Drive at `MyDrive/Portfolio_Video_V6/`.\n",
                    "- **Select GPU:** `Runtime -> Change runtime type -> G4 GPU` (or `L4` / `A100` / `T4`)\n",
                    "- **Auto Quality Profile:** `G4` -> `96 samples (0.015)` ULTRA MAX | `L4/A100` -> `64 samples (0.022)` | `T4` -> `48 samples (0.030)`\n",
                    "- **100% Resumable:** Every completed 4K PNG is atomically saved to `MyDrive/Portfolio_Video_V6/renders_4k/` immediately.\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Cell 1: Mount Google Drive & Verify Hardware\n",
                    "from google.colab import drive\n",
                    "drive.mount('/content/drive')\n",
                    "!nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader\n",
                    "!ls -lh /content/drive/MyDrive/Portfolio_Video_V6\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Cell 2: Run Resumable Native 4K Cycles Render + Auto-Mastering to Google Drive\n",
                    "# (Safe to re-run after any disconnect or GPU upgrade — automatically skips completed PNGs on Drive!)\n",
                    "!python3 -u /content/drive/MyDrive/Portfolio_Video_V6/colab_drive_runner_v6.py\n",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Cell 3: Verify Final Masters & QA Outputs on Google Drive\n",
                    "!ls -lh /content/drive/MyDrive/Portfolio_Video_V6/final_masters\n",
                    "!cat /content/drive/MyDrive/Portfolio_Video_V6/final_masters/qa_report.json 2>/dev/null || true\n",
                ],
            },
        ],
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=2)
    print(f"Generated Colab notebook: {out_path}", flush=True)

def upload_or_update(local_path, parent_id, existing_map):
    name = os.path.basename(local_path)
    sz = os.path.getsize(local_path) / 1e6
    if name in existing_map:
        # Update small scripts/notebooks in place; skip huge binaries/verified PNGs already present
        if local_path.endswith((".py", ".ipynb", ".json")):
            print(f"  [UPDATE] {name} ({sz:.2f} MB)...", flush=True)
            run_gdrive(["mutate", "update", existing_map[name], local_path])
        else:
            print(f"  [SKIP_EXISTS] {name} ({sz:.1f} MB)", flush=True)
        return name
    t0 = time.time()
    print(f"  [UPLOAD] {name} ({sz:.1f} MB)...", flush=True)
    run_gdrive(["mutate", "upload", local_path, "--parent", parent_id])
    dt = time.time() - t0
    print(f"  [OK] {name} ({sz:.1f} MB in {dt:.1f}s = {sz/max(dt,0.1):.1f} MB/s)", flush=True)
    return name

def main():
    nb_path = os.path.join(V6_DIR, "MOHEITH_V6_4K_Render_Colab.ipynb")
    build_notebook(nb_path)

    renders_fid = ensure_subfolder(ROOT_FOLDER_ID, "renders_4k")
    final_fid = ensure_subfolder(ROOT_FOLDER_ID, "final_masters")

    root_map = list_folder_map(ROOT_FOLDER_ID)
    core_files = [
        os.path.join(V6_DIR, "colab_drive_runner_v6.py"),
        os.path.join(V6_DIR, "master_and_qa_v6.py"),
        nb_path,
        os.path.join(V6_DIR, "beat_map_v6.json"),
        os.path.join(V6_DIR, "audio_v6_full.wav"),
        os.path.join(V6_DIR, "audio_v6_sfx_only.wav"),
        os.path.join(V6_DIR, "v6_bundle.tar.gz"),
    ]
    print("\n=== UPLOADING CORE FILES + 516.9 MB BUNDLE TO Portfolio_Video_V6/ ===", flush=True)
    for fp in core_files:
        if os.path.exists(fp):
            upload_or_update(fp, ROOT_FOLDER_ID, root_map)

    # Save folder IDs locally for easy download/sync later
    ids_path = os.path.join(V6_DIR, "drive_folder_ids.json")
    root_map2 = list_folder_map(ROOT_FOLDER_ID)
    with open(ids_path, "w") as f:
        json.dump({
            "Portfolio_Video_V6": ROOT_FOLDER_ID,
            "renders_4k": renders_fid,
            "final_masters": final_fid,
            "notebook_id": root_map2.get("MOHEITH_V6_4K_Render_Colab.ipynb", ""),
            "bundle_id": root_map2.get("v6_bundle.tar.gz", ""),
        }, f, indent=2)
    print(f"Saved Drive IDs -> {ids_path}", flush=True)

    # Upload all already-rendered 4K PNGs into Portfolio_Video_V6/renders_4k/ (4 parallel workers!)
    local_pngs = sorted(glob.glob(os.path.join(V6_DIR, "renders_4k", "frame_*.png")))
    if local_pngs:
        r_map = list_folder_map(renders_fid)
        todo = [p for p in local_pngs if os.path.basename(p) not in r_map]
        print(f"\n=== UPLOADING {len(todo)}/{len(local_pngs)} ALREADY-RENDERED 4K PNGs TO Portfolio_Video_V6/renders_4k/ ===", flush=True)
        done = 0
        def _up_png(fp):
            run_gdrive(["mutate", "upload", fp, "--parent", renders_fid])
            return os.path.basename(fp)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            for nm in ex.map(_up_png, todo):
                done += 1
                if done <= 3 or done % 10 == 0 or done == len(todo):
                    print(f"  [PNG {done}/{len(todo)}] uploaded {nm}", flush=True)

    print("\nDRIVE_UPLOAD_ALL_OK!", flush=True)

if __name__ == "__main__":
    main()
