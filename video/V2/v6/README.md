# Portfolio Reel v6 — Native 4K Blender Cycles & 10-Bit HDR Pipeline

Photorealistic 9:16 3D studio showcase of [`moheith.tech`](https://moheith.tech), built in **Blender 5.2.6 LTS (Cycles)**, rendered at native vertical 4K (**`2160x3840` @ 30 fps**, `642` frames / `21.40s`), and mastered to **10-bit 2K HDR10 HLG** + **1080p SDR** for Instagram Reels.

## Render & QA Telemetry (Verified)

| Stage | Spec / Measured Result |
|---|---|
| **3D Engine** | Blender 5.2.6 LTS, Cycles CUDA + GPU OpenImageDenoise (`RGB_ALBEDO_NORMAL / ACCURATE`), `64` samples (`0.022` adaptive), `17` physical studio OLED/LED emitters |
| **Compute** | Google Colab Pro `NVIDIA A100-SXM4-40GB` running `4x` parallel Blender workers + NVIDIA CUDA MPS (`33.2s/f` median effective, `33.4 / 40 GB` peak VRAM, `51°C` max, `0` crashes) |
| **Frames** | `642 / 642` native `2160x3840` PNGs |
| **Seamless Loop** | `F0642 -> F0001` MAE `0.0029`, PSNR `39.63 dB` (downscaled QA MAE `0.0012`) |
| **Temporal Stability** | Dark-wall max frame-to-frame jump `0.28–0.31 / 255` (`std 0.07`); `0` flash violations (`<= 3/s`) |
| **Face Color Grade** | Surgical `65^3` 3D `.cube` skin LUT (**Preset B — Subtle Glare Fix**) applied only on Hero portrait frames (`F0001–F0128`, `F0513–F0642`) |
| **Delivery Masters** | 4K H.264 Archival (`45.6 Mbps`), 2K 10-bit HEVC `Rec.2100 HLG` (`1440x2560`, `hvc1`, `CAS=0.22`), 1080p `Rec.709` SDR (`CAS=0.22`), plus Clean-SFX stems and 4K/1080p covers |

## Pipeline Scripts

- `build_pc_scene_v6.py` — Constructs the flush-corner studio, PC hardware, calibrated OLED shaders, and studio lighting (`pc_setup_v6.blend`).
- `capture_portfolio_sequence_v6.js` / `fix_hero_seq_v6.js` — Frame-stepped deterministic capture of live portfolio UI sequences (`moheith.tech`) mapped onto the curved 3D OLEDs.
- `generate_live_oleds_v6.py` — Builds animated live sequences for the curved CPU AIO AMOLED and sub-monitor OLED bar.
- `build_animated_v6.py` — Beat-synced (`112.15 BPM`, `beat_map_v6.json`) camera choreography, crimson-to-blue lighting flip, wireframe reveal, and seamless loop.
- `build_audio_v6.py` — Mixes 48 kHz stereo music slice with procedural cinema foley (PBT mechanical keyclicks, sub-riser, shutter snaps, directional whooshes).
- `colab_drive_runner_v6.py` / `MOHEITH_V6_4K_Render_Colab.ipynb` — Resumable `4x` parallel CUDA MPS Colab A100 renderer with Google Drive checkpointing and live CSV telemetry (`render_telemetry_final.csv`).
- `master_and_qa_v6.py` / `verify_final_v6.py` — Final encoding, 0.5s phone-width contact sheet (`final_masters/v6_qa_contact_sheet_05s.png`), 4 Mbps compression QA (`final_masters/qa_report.json`), and temporal audit.
- `preview_face_options_v6.py` / `build_skin_lut_v6.py` — Generates `65^3` 3D skin-grade `.cube` LUT presets (`python preview_face_options_v6.py --export-lut B`).

## Notes on Repo Hygiene

Rendered `.mp4` masters, `.blend` scene files, raw 4K PNG frame sequences, `.wav` audio stems, generated `.cube` LUTs, and local Google Drive IDs are intentionally excluded via `video/.gitignore` to keep the repository lightweight and clear of third-party copyrighted audio.
