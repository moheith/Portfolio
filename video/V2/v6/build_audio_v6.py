# video/V2/v6/build_audio_v6.py
# Builds the v6 21.40s 48kHz stereo soundtrack (LUZ ROJA - Slowed 13.22s -> 34.62s)
# layered cleanly with subtle, realistic cinema foley SFX:
#   - Soft lubricated mechanical keyclicks during live portfolio build (0.00 - 2.10s)
#   - Subtle low sub-riser & air swell through wireframe pull-out breath (2.14 - 4.26s)
#   - Crisp sub-bass impact + mechanical shutter snap on Drop 1A (4.28s), Blue Flip (12.84s) & Crimson Slam (14.98s)
#   - Silky directional air whooshes on the 3 major whip transitions + loop push-in (20.33s)
# Mastered to -14 LUFS / -1.0 dBTP (zero clipping, zero cheap synth beeps!)
import json
import math
import os
import subprocess
import numpy as np
from scipy.signal import butter, filtfilt

V6_DIR = os.path.dirname(os.path.abspath(__file__))
V2_DIR = os.path.dirname(V6_DIR)
SRC_MP4 = os.path.join(V2_DIR, "youtube-video.mp4")
BEAT_JSON = os.path.join(V6_DIR, "beat_map_v6.json")

with open(BEAT_JSON, "r", encoding="utf-8") as f:
    BM = json.load(f)

SR = 48000
START_S = BM["track"]["slice_start_s"]      # 13.22s
DUR_S   = BM["track"]["reel_duration_s"]    # 21.40s
N_SAMP  = int(round(DUR_S * SR))

def bandpass(sig, lo, hi, sr=SR, order=3):
    b, a = butter(order, [lo / (sr * 0.5), min(0.99, hi / (sr * 0.5))], btype="band")
    return filtfilt(b, a, sig)

def lowpass(sig, hi, sr=SR, order=3):
    b, a = butter(order, min(0.99, hi / (sr * 0.5)), btype="low")
    return filtfilt(b, a, sig)

def add_stereo(buf, t_sec, mono_sig, gain=1.0, pan=0.0):
    i0 = int(round(t_sec * SR))
    if i0 >= len(buf) or i0 + len(mono_sig) <= 0:
        return
    s0 = max(0, -i0)
    d0 = max(0, i0)
    n = min(len(mono_sig) - s0, len(buf) - d0)
    if n <= 0:
        return
    # Equal-power pan (-1..+1)
    gl = gain * math.cos((pan + 1.0) * math.pi * 0.25)
    gr = gain * math.sin((pan + 1.0) * math.pi * 0.25)
    seg = mono_sig[s0:s0 + n]
    buf[d0:d0 + n, 0] += seg * gl
    buf[d0:d0 + n, 1] += seg * gr

def make_keyclick(rng, pitch_hz=1850.0):
    """Realistic lubricated PBT mechanical keyswitch thock + crisp top click (~35ms)."""
    n = int(0.042 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Tactile top transient (filtered micro-burst)
    burst = rng.standard_normal(n).astype(np.float32) * np.exp(-t / 0.0032)
    click = bandpass(burst, pitch_hz * 0.7, min(14000, pitch_hz * 2.4))
    # Woody PBT housing thock resonance (~240-360Hz)
    thock = np.sin(2.0 * math.pi * (240.0 + pitch_hz * 0.05) * t) * np.exp(-t / 0.009)
    sig = click * 0.65 + thock * 0.45
    return sig / (np.max(np.abs(sig)) + 1e-6)

def make_whoosh(rng, dur_s=0.34, peak_ratio=0.58, lo_hz=180.0, hi_hz=2600.0):
    """Silky cinematic directional air whoosh (filtered pink-ish noise sweep, zero synth cheese!)."""
    n = int(dur_s * SR)
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    noise = rng.standard_normal(n).astype(np.float32)
    # Soft bell envelope peaking smoothly at peak_ratio
    env = np.where(t < peak_ratio, (t / peak_ratio) ** 2.2, ((1.0 - t) / (1.0 - peak_ratio)) ** 2.8)
    w_low = bandpass(noise, lo_hz, hi_hz * 0.45)
    w_mid = bandpass(noise, lo_hz * 2.2, hi_hz)
    # Crossfade low -> mid -> low across the sweep!
    sweep = w_low * (1.0 - env * 0.6) + w_mid * (env * 0.85)
    sig = sweep * env
    return sig / (np.max(np.abs(sig)) + 1e-6)

def make_sub_impact(rng, dur_s=0.58, start_hz=118.0, end_hz=36.0):
    """Deep theatrical sub-bass impact + crisp camera shutter snap."""
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Exponential pitch drop from punchy chest thump down to sub-bass tail
    freq = end_hz + (start_hz - end_hz) * np.exp(-t / 0.055)
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    sub = np.sin(phase) * np.exp(-t / 0.19) * np.minimum(1.0, t / 0.004)
    # Subtle mechanical transient click on attack
    snap = bandpass(rng.standard_normal(n).astype(np.float32) * np.exp(-t / 0.008), 650, 4800) * 0.28
    sig = sub + snap
    return sig / (np.max(np.abs(sig)) + 1e-6)

def make_riser(rng, dur_s=2.12):
    """Smooth dark architectural tension swell rising into Drop 1A (2.14s -> 4.26s)."""
    n = int(dur_s * SR)
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    noise = rng.standard_normal(n).astype(np.float32)
    env = (t ** 2.6) * np.minimum(1.0, (1.0 - t) / 0.03)
    low_air = bandpass(noise, 110, 620)
    hi_air  = bandpass(noise, 550, 3200)
    # Subtle sub-harmonic rumble rising 38Hz -> 68Hz
    t_sec = np.arange(n, dtype=np.float32) / SR
    rumble = np.sin(2.0 * math.pi * np.cumsum(38.0 + 30.0 * (t ** 2)) / SR) * 0.42
    sig = (low_air * (1.0 - 0.5 * t) + hi_air * (t ** 1.5) * 0.75 + rumble) * env
    return sig / (np.max(np.abs(sig)) + 1e-6)

def write_wav(path, stereo_f32):
    clamped = np.clip(stereo_f32, -0.98, 0.98)
    pcm16 = (clamped * 32767.0).astype(np.int16)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", path]
    subprocess.run(cmd, input=pcm16.tobytes(), check=True)

def main():
    # 1. Extract exact 21.40s stereo 48kHz music slice from user's local LUZ ROJA file
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{START_S:.4f}", "-t", f"{DUR_S:.4f}",
           "-i", SRC_MP4, "-ar", str(SR), "-ac", "2", "-f", "f32le", "-"]
    raw = subprocess.check_output(cmd)
    music = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()
    if len(music) < N_SAMP:
        music = np.pad(music, ((0, N_SAMP - len(music)), (0, 0)))
    else:
        music = music[:N_SAMP]

    # Tiny 12ms micro-fade on exact slice endpoints for zero click on seamless loop!
    fade_n = int(0.015 * SR)
    music[:fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]
    music[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]

    # 2. Build realistic subtle foley SFX layer
    sfx = np.zeros((N_SAMP, 2), dtype=np.float32)
    rng = np.random.default_rng(2026)

    # A. Subtle tactile mechanical keyclicks during live portfolio swarm build (0.08s -> 2.02s)
    t_click = 0.08
    while t_click < 2.02:
        kc = make_keyclick(rng, pitch_hz=float(rng.uniform(1450, 2350)))
        add_stereo(sfx, t_click, kc, gain=float(rng.uniform(0.075, 0.13)), pan=float(rng.uniform(-0.35, 0.35)))
        t_click += float(rng.uniform(0.068, 0.145))

    # B. Tension air/sub riser during Wireframe Room Pull-Out Breath (2.14s -> 4.26s)
    add_stereo(sfx, 2.14, make_riser(rng, 2.12), gain=0.22, pan=0.0)

    # C. Whooshes + Sub Impacts ONLY on the 3 heroic whip transitions + subtle loop push-in!
    #    1) DROP 1A Wireframe -> Photoreal Snap (4.28s)
    add_stereo(sfx, 4.04, make_whoosh(rng, 0.34, 0.65, 160, 2400), gain=0.24, pan=-0.18)
    add_stereo(sfx, 4.275, make_sub_impact(rng, 0.60, 125, 36), gain=0.34, pan=0.0)

    #    2) DROP 1B Atomic Electric Blue Flip (12.84s)
    add_stereo(sfx, 12.60, make_whoosh(rng, 0.32, 0.65, 220, 3200), gain=0.24, pan=+0.22)
    add_stereo(sfx, 12.835, make_sub_impact(rng, 0.56, 132, 38), gain=0.36, pan=0.0)

    #    3) Crimson Slam-Back Sketch Wipe (14.98s)
    add_stereo(sfx, 14.76, make_whoosh(rng, 0.30, 0.62, 180, 2600), gain=0.22, pan=-0.20)
    add_stereo(sfx, 14.975, make_sub_impact(rng, 0.48, 118, 40), gain=0.30, pan=0.0)

    #    4) Seamless Loop Monitor Push-In Air Glide (20.33s -> 21.35s)
    add_stereo(sfx, 20.30, make_whoosh(rng, 0.85, 0.72, 140, 1500), gain=0.14, pan=0.0)

    # Save standalone SFX-only stem + raw combined mix, then loudness-normalize cleanly to -14 LUFS / -1 dBTP!
    sfx_wav = os.path.join(V6_DIR, "audio_v6_sfx_only.wav")
    raw_mix = os.path.join(V6_DIR, "_audio_v6_raw.wav")
    full_wav = os.path.join(V6_DIR, "audio_v6_full.wav")

    write_wav(sfx_wav, sfx * 1.4)
    # Tuck music slightly by -1.2 dB so SFX transients breathe without ever clipping!
    combined = music * 0.84 + sfx * 0.78
    peak = float(np.max(np.abs(combined)))
    if peak > 0.94:
        combined = combined * (0.94 / peak)
    write_wav(raw_mix, combined)

    # Single-pass broadcast EBU R128 loudnorm (-14 LUFS, -1.0 dBTP, 48kHz stereo)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", raw_mix,
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=9",
        "-ar", str(SR), "-ac", "2", full_wav
    ], check=True)
    if os.path.exists(raw_mix):
        os.remove(raw_mix)
    print(f"Built v6 audio masters:\n  FULL: {full_wav}\n  SFX:  {sfx_wav}")

if __name__ == "__main__":
    main()
