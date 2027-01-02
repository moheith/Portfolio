# video/V2/v6/colab_sync_v6.py
# Reliable chunked uploader & downloader over official `colab upload` / `colab download` CLI
# Avoids Jupyter single-PUT base64 payload resets on files >50 MB and verifies SHA-256 integrity.
import argparse
import concurrent.futures
import gzip
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()

def run_colab(cfg, args, retries=6, stdin_text=None, timeout=120):
    cmd = ["colab", "--config", cfg] + args
    last_err = ""
    for attempt in range(1, retries + 1):
        try:
            p = subprocess.run(cmd, input=stdin_text, capture_output=True, text=True, timeout=timeout)
            if p.returncode == 0:
                return p.stdout
            last_err = f"{p.stdout}\n{p.stderr}"
            low = last_err.lower()
            if ("session '" in low and "not found" in low) or "http 404" in low or "404 client error" in low:
                raise RuntimeError(f"colab session gone ({cmd}): {last_err}")
        except subprocess.TimeoutExpired:
            last_err = f"TimeoutExpired after {timeout}s"
        if attempt < retries:
            time.sleep(min(30, 5 * attempt))
        else:
            raise RuntimeError(f"colab failed ({cmd}): {last_err}")

def upload_chunked(cfg, session, local_file, remote_file, chunk_mb=6, workers=2):
    size = os.path.getsize(local_file)
    digest = sha256_file(local_file)
    chunk_bytes = chunk_mb * 1024 * 1024
    tmp_dir = tempfile.mkdtemp(prefix="colab_up_")
    parts = []
    try:
        with open(local_file, "rb") as f:
            idx = 0
            while True:
                data = f.read(chunk_bytes)
                if not data:
                    break
                pname = f"part_{idx:04d}.bin"
                ppath = os.path.join(tmp_dir, pname)
                with open(ppath, "wb") as pf:
                    pf.write(data)
                parts.append((idx, ppath, f"/content/_up_chunks/{pname}"))
                idx += 1

        print(f"Uploading {local_file} ({size/1e6:.1f} MB) in {len(parts)} x {chunk_mb}MB chunks (workers={workers})...", flush=True)
        # Ensure remote chunk dir exists (keep already uploaded valid chunks for resumability!)
        prep_code = "import os; d='/content/_up_chunks'; os.makedirs(d, exist_ok=True); print('EXISTING:', ','.join(sorted(os.listdir(d))))\n"
        out_prep = run_colab(cfg, ["exec", "-s", session, "--timeout", "60"], stdin_text=prep_code)
        existing = set()
        for line in out_prep.splitlines():
            if line.startswith("EXISTING:"):
                existing = {x.strip() for x in line.split(":", 1)[1].split(",") if x.strip()}

        t0 = time.time()
        done = 0
        def _up(item):
            _, lp, rp = item
            pname = os.path.basename(rp)
            if pname in existing:
                return rp
            run_colab(cfg, ["upload", "-s", session, lp, rp], retries=6)
            return rp

        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(_up, item) for item in parts]
            for fut in concurrent.futures.as_completed(futs):
                fut.result()
                done += 1
                if done <= 3 or done % 5 == 0 or done == len(parts):
                    elapsed = time.time() - t0
                    mb_done = min(size, done * chunk_bytes) / 1e6
                    print(f"  [{done}/{len(parts)}] {mb_done:.1f}/{size/1e6:.1f} MB ({mb_done/max(elapsed,0.1):.1f} MB/s)", flush=True)

        # Reassemble and verify SHA-256 on Colab
        join_code = (
            "import glob, hashlib, os, shutil\n"
            "parts = sorted(glob.glob('/content/_up_chunks/part_*.bin'))\n"
            f"out = {remote_file!r}\n"
            "h = hashlib.sha256()\n"
            "with open(out, 'wb') as wf:\n"
            "    for p in parts:\n"
            "        with open(p, 'rb') as rf:\n"
            "            d = rf.read()\n"
            "            wf.write(d)\n"
            "            h.update(d)\n"
            "shutil.rmtree('/content/_up_chunks', ignore_errors=True)\n"
            "got = h.hexdigest()\n"
            f"exp = {digest!r}\n"
            "print('REMOTE_SHA256:', got, 'SIZE:', os.path.getsize(out))\n"
            "assert got == exp, f'SHA mismatch: {got} != {exp}'\n"
            "print('UPLOAD_VERIFIED_OK')\n"
        )
        out = run_colab(cfg, ["exec", "-s", session, "--timeout", "180"], stdin_text=join_code)
        print(out.strip(), flush=True)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

def download_tar_chunks(cfg, session, remote_dir, local_frames_dir, workers=3):
    os.makedirs(local_frames_dir, exist_ok=True)
    list_code = (
        f"import glob, os\n"
        f"tars = sorted(glob.glob(os.path.join({remote_dir!r}, 'chunk_*.tar')))\n"
        f"for t in tars: print(t, os.path.getsize(t))\n"
    )
    out = run_colab(cfg, ["exec", "-s", session], stdin_text=list_code)
    tars = []
    for line in out.splitlines():
        parts = line.strip().split()
        if len(parts) == 2 and parts[0].endswith(".tar"):
            tars.append((parts[0], int(parts[1])))
    print(f"Found {len(tars)} remote frame chunks in {remote_dir}", flush=True)
    tmp_dir = tempfile.mkdtemp(prefix="colab_dl_")
    try:
        def _dl(item):
            rtar, rsize = item
            base = os.path.basename(rtar)
            ltar = os.path.join(tmp_dir, base)
            run_colab(cfg, ["download", "-s", session, rtar, ltar], retries=4)
            got = os.path.getsize(ltar)
            if got != rsize:
                raise RuntimeError(f"Size mismatch for {base}: {got} != {rsize}")
            subprocess.run(["tar", "-xf", ltar, "-C", local_frames_dir], check=True)
            os.remove(ltar)
            return base, rsize

        done = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(_dl, item) for item in tars]
            for fut in concurrent.futures.as_completed(futs):
                base, rsize = fut.result()
                done += 1
                print(f"  [{done}/{len(tars)}] Downloaded & extracted {base} ({rsize/1e6:.1f} MB)", flush=True)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    u = sub.add_parser("upload")
    u.add_argument("--config", required=True)
    u.add_argument("--session", required=True)
    u.add_argument("--local", required=True)
    u.add_argument("--remote", required=True)
    u.add_argument("--chunk-mb", type=int, default=10)
    u.add_argument("--workers", type=int, default=4)

    d = sub.add_parser("download-chunks")
    d.add_argument("--config", required=True)
    d.add_argument("--session", required=True)
    d.add_argument("--remote-dir", required=True)
    d.add_argument("--local-dir", required=True)
    d.add_argument("--workers", type=int, default=3)

    args = ap.parse_args()
    if args.cmd == "upload":
        upload_chunked(args.config, args.session, args.local, args.remote, args.chunk_mb, args.workers)
    elif args.cmd == "download-chunks":
        download_tar_chunks(args.config, args.session, args.remote_dir, args.local_dir, args.workers)
