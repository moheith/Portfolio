"""prepare_audio.py — Build beat-locked 32.000s (1920-frame @ 60fps) masters from Sparta (Arulo / Mixkit)
+ restrained tactile SFX + 60Hz beat_envelope.json so EVERY background light, grid, ember & zoom dances with the beat."""
import os, json, wave, subprocess
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
DUR = 32.000
FPS = 60
FRAMES = int(DUR * FPS)  # 1920 exact
N = int(SR * DUR)

SPARTA_MP3 = r"C:\Users\adith\.gemini\antigravity\brain\c3e26a18-d5aa-44fc-891c-6b6f738392a1\scratch\reel\mixkit_candidates\03_sparta.mp3"
OUT_DIR = r"c:\Users\adith\OneDrive\Desktop\mayur\protfolio\video\audio"
REM_AUDIO = r"c:\Users\adith\OneDrive\Desktop\mayur\protfolio\video\remotion\public\audio"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REM_AUDIO, exist_ok=True)

# 1. Extract exact 28.000s -> 60.000s (32.000s) stereo 48kHz WAV via FFmpeg
tmp_bgm = os.path.join(OUT_DIR, "_sparta_slice.wav")
subprocess.check_call([
    "ffmpeg", "-y", "-ss", "28.000", "-t", "32.000",
    "-i", SPARTA_MP3, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", tmp_bgm
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

with wave.open(tmp_bgm, "rb") as wf:
    raw = wf.readframes(wf.getnframes())
    bgm = np.frombuffer(raw, dtype=np.int16).reshape(-1, 2).astype(np.float64) / 32768.0
if bgm.shape[0] < N:
    bgm = np.pad(bgm, ((0, N - bgm.shape[0]), (0, 0)))
else:
    bgm = bgm[:N]

# Preserve Sparta's 100% genuine blackout silence at reel 19.035..19.990s (zero bleed)!
# Apply gentle fade-in (0.00..0.35s) and smooth cinematic resolve fade-out (30.55..31.98s) so loops breathe seamlessly!
fi = int(0.35 * SR)
bgm[:fi] *= np.linspace(0.28, 1.0, fi)[:, None]
# Smooth low-pass sweep fade on final 1.45s (30.55..32.00s) so tail resolves without hitting the 60.0s hard kick!
fade_s = int(30.45 * SR)
tail = bgm[fade_s:].copy()
tail_len = tail.shape[0]
# Dual-band crossfade into low warm sub tail
lp_sos = butter(2, 520, btype="lowpass", fs=SR, output="sos")
tail_lp = np.column_stack([sosfilt(lp_sos, tail[:, 0]), sosfilt(lp_sos, tail[:, 1])])
u = np.linspace(0, 1, tail_len)[:, None]
bgm[fade_s:] = (tail * (1.0 - u) + tail_lp * u) * ((1.0 - u) ** 1.35)
# Tiny 12ms anti-click taper at absolute ends
tc = int(0.012 * SR)
bgm[:tc] *= np.linspace(0, 1, tc)[:, None]
bgm[-tc:] *= np.linspace(1, 0, tc)[:, None]

# 2. Extract 60 Hz beat envelope (exact 1 value per video frame!) for Remotion background reactivity
mono = bgm.mean(axis=1)
def band_rms_60(lo, hi):
    sos = butter(3, [lo, hi], btype="bandpass", fs=SR, output="sos")
    sig = sosfilt(sos, mono)
    spf = SR // FPS  # 800 samples per frame!
    arr = np.sqrt((sig[:FRAMES*spf].reshape(FRAMES, spf) ** 2).mean(axis=1))
    # Smooth slightly for lush lighting pulse (fast attack, gentle decay!)
    out = np.zeros_like(arr)
    for i in range(FRAMES):
        prev = out[i - 1] * 0.78 if i > 0 else 0.0
        out[i] = max(arr[i], prev)
    p99 = max(1e-6, float(np.percentile(out, 99.5)))
    return np.clip(out / p99, 0.0, 1.0)

kick_60 = band_rms_60(45, 145)
sub_60 = band_rms_60(28, 95)
snap_60 = band_rms_60(1800, 5500)
rms_60 = band_rms_60(30, 14000)

env_path = os.path.join(OUT_DIR, "beat_envelope.json")
env_obj = {
    "track": "Sparta by Arulo (Mixkit 370)",
    "src_start_s": 28.0,
    "duration_s": DUR,
    "fps": FPS,
    "frames": FRAMES,
    "drop1_f": 240,      # 4.000s
    "silence_start_f": 1142,  # 19.035s
    "drop2_f": 1200,     # 20.000s
    "kick": [round(float(x), 3) for x in kick_60],
    "sub": [round(float(x), 3) for x in sub_60],
    "snap": [round(float(x), 3) for x in snap_60],
    "rms": [round(float(x), 3) for x in rms_60],
}
with open(env_path, "w") as f:
    json.dump(env_obj, f)
# Also place inside Remotion public/audio/ for clean import/fetch
with open(os.path.join(REM_AUDIO, "beat_envelope.json"), "w") as f:
    json.dump(env_obj, f)
print(f"[audio] Saved beat_envelope.json ({FRAMES} frames) | drop1={kick_60[240]:.2f} sil={rms_60[1160]:.3f} drop2={kick_60[1200]:.2f}")

# 3. Synthesize restrained, surgical tactile SFX (complements Sparta — zero clutter, zero cringe!)
rng = np.random.default_rng(77)
def bp(sig, lo, hi):
    return sosfilt(butter(2, [lo, hi], btype="bandpass", fs=SR, output="sos"), sig)
def env_exp(n, att_ms, dec_ms):
    t = np.arange(n) / SR
    att = max(1, int(att_ms * 1e-3 * SR))
    e = np.exp(-t / max(1e-4, dec_ms * 1e-3))
    e[:att] *= np.linspace(0, 1, att)
    return e
def add_st(buf, sig, start_s, gain=1.0, pan=0.0):
    i0 = int(round(start_s * SR))
    if i0 < 0: sig = sig[-i0:]; i0 = 0
    if i0 >= buf.shape[0] or len(sig) == 0: return
    L = min(len(sig), buf.shape[0] - i0)
    ang = (pan + 1.0) * 0.25 * np.pi
    buf[i0:i0+L, 0] += sig[:L] * np.cos(ang) * gain
    buf[i0:i0+L, 1] += sig[:L] * np.sin(ang) * gain
def tick(freq, dur=0.045):
    n = int(SR * dur); t = np.arange(n) / SR
    snap = bp(rng.standard_normal(n), 2000, 6200) * env_exp(n, 0.5, 4.5) * 0.65
    tone = np.sin(2 * np.pi * freq * t) * env_exp(n, 1.0, 18.0) * 0.26
    return snap + tone
def sub_reinforce(dur=0.9, f0=78, f1=28):
    n = int(SR * dur); t = np.arange(n) / SR
    freq = f1 + (f0 - f1) * np.exp(-t / 0.055)
    body = np.sin(2 * np.pi * np.cumsum(freq) / SR) * env_exp(n, 2.0, 240.0)
    return np.tanh(body * 2.0) * 0.55
def glide_whoosh(dur=0.95):
    n = int(SR * dur); x = rng.standard_normal(n)
    lo = sosfilt(butter(2, 420, btype="lowpass", fs=SR, output="sos"), x)
    mid = bp(x, 380, 1650)
    hi = bp(x, 1500, 4200)
    u = np.linspace(0, 1, n)
    pk = np.exp(-((u - 0.56) ** 2) / 0.055)
    env = np.sin(np.pi * u) ** 1.7
    return (lo * (1 - 0.5 * pk) + mid * (0.5 + 0.7 * pk) + hi * 0.55 * pk) * env * 0.42

sfx = np.zeros((N, 2), dtype=np.float64)
# Cursor ignition clicks during dark studio opener (quiet, tactile, atmospheric)
for idx, ts in enumerate([0.35, 0.58, 0.74, 0.92, 1.08, 1.24, 1.46, 1.65, 1.88, 2.08, 2.28, 2.52, 2.74]):
    add_st(sfx, tick([880, 1046, 1318, 1175, 1568][idx % 5]), ts, 0.14 + idx * 0.008, -0.55 + (idx % 5) * 0.27)
# Subtle dive air-glide into laptop glass (2.30 -> 3.35s, ends cleanly before Drop 1!)
add_st(sfx, glide_whoosh(0.95), 2.35, 0.34, 0.0)
# Sub-reinforcement 1 frame early on Drop #1 (3.983s) & Drop #2 (19.983s) — felt in your chest!
add_st(sfx, sub_reinforce(0.95, 84, 28), 3.983, 0.42, 0.0)
add_st(sfx, sub_reinforce(1.10, 92, 27), 19.983, 0.48, 0.0)
# Subtle laser divider glide (#compare wireframe -> live at 12.6..13.5s)
add_st(sfx, glide_whoosh(0.88), 12.55, 0.28, 0.20)
# Crisp subtle tick on the 4-mood snaps (16.0, 16.5, 17.0, 17.5s)
for idx, ts in enumerate([15.983, 16.483, 16.983, 17.483]):
    add_st(sfx, tick([880, 1046.5, 1318.5, 1568][idx]), ts, 0.22, -0.3 + idx * 0.2)
# Soft pull-out air whisper into outro (28.0..29.1s)
add_st(sfx, glide_whoosh(1.05), 28.05, 0.24, 0.0)

# Keep silence window 19.04..19.96s DEAD SILENT (pure heart-stopping blackout!)
s0, s1 = int(19.04 * SR), int(19.96 * SR)
sfx[s0:s1] *= 0.0

def write_wav(path, arr):
    pcm = np.clip(arr * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

raw_full = os.path.join(OUT_DIR, "_raw_full.wav")
raw_sfx = os.path.join(OUT_DIR, "_raw_sfx.wav")
mix = bgm * 0.96 + sfx * 0.72
pk = np.max(np.abs(mix))
if pk > 0.95: mix *= (0.95 / pk)
write_wav(raw_full, mix)
sfx_out = sfx.copy()
spk = np.max(np.abs(sfx_out))
if spk > 0.88: sfx_out *= (0.88 / spk)
write_wav(raw_sfx, sfx_out)

# Two-pass loudnorm to -14.0 LUFS / -1.0 dBTP (social/IG golden standard!)
full_wav = os.path.join(REM_AUDIO, "master_full_32s.wav")
sfx_wav = os.path.join(REM_AUDIO, "master_sfx_32s.wav")
def loudnorm(src, dst, target_i="-14"):
    p1 = subprocess.run([
        "ffmpeg", "-y", "-i", src,
        "-af", f"loudnorm=I={target_i}:TP=-1.0:LRA=11:print_format=json",
        "-f", "null", "-"
    ], capture_output=True, text=True)
    jtxt = p1.stderr[p1.stderr.rfind("{"):p1.stderr.rfind("}")+1]
    stats = json.loads(jtxt)
    af = (
        f"loudnorm=I={target_i}:TP=-1.0:LRA=11:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    subprocess.check_call(["ffmpeg", "-y", "-i", src, "-af", af, "-ar", "48000", "-ac", "2", dst],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return stats

st_full = loudnorm(raw_full, full_wav, "-14")
subprocess.check_call(["ffmpeg", "-y", "-i", raw_sfx, "-ar", "48000", "-ac", "2", sfx_wav],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
# Measure final loudness!
m = subprocess.run(["ffmpeg", "-i", full_wav, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
summary = [ln.strip() for ln in m.stderr.splitlines() if any(k in ln for k in ("I:", "LRA:", "Peak:"))][-4:]
print("[audio] FULL MASTER ready:", full_wav)
for ln in summary: print("  ", ln)
print("[audio] SFX MASTER ready:", sfx_wav)
