#!/usr/bin/env python3
"""
Procedural cinematic soundscape, original score, synchronized SFX,
and broadcast-leveled narration mixer (48kHz stereo) for
"What If the Sun Suddenly Disappeared?"
"""
import json
import subprocess
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt

BASE = Path(__file__).resolve().parent.parent
SR = 48000

with open(BASE / "audio" / "vo_manifest.json", "r") as f:
    manifest = json.load(f)

TOTAL_DUR = float(manifest["total_duration"])
N = int(np.ceil(TOTAL_DUR * SR))
SCENES = {int(k): v for k, v in manifest["scenes"].items()}
LINES = manifest["lines"]

# Key visual event timestamps (locked to narration syllables & animation_engine.html!)
SUN_VANISH_T = 2.65          # hits right as narrator says "completely disappeared?"
LIGHTS_OFF_T = 15.95         # hits inside "Then, the sky switches off."
GRAVITY_SNAP_T = 42.30       # hits right as narrator says "gravity lets go too."

def read_mono_wav(path: str) -> np.ndarray:
    with wave.open(path, "rb") as w:
        assert w.getframerate() == SR, f"Expected {SR}, got {w.getframerate()}"
        raw = w.readframes(w.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if w.getnchannels() == 2:
        arr = arr.reshape(-1, 2).mean(axis=1)
    return arr

def bp_noise(dur, low, high, rng):
    n = int(dur * SR)
    x = rng.standard_normal(n).astype(np.float32)
    sos = butter(3, [max(low, 20)/(SR/2), min(high, SR/2-50)/(SR/2)], btype="band", output="sos")
    return sosfilt(sos, x).astype(np.float32)

def lp_noise(dur, cutoff, rng):
    n = int(dur * SR)
    x = rng.standard_normal(n).astype(np.float32)
    sos = butter(3, min(cutoff, SR/2-50)/(SR/2), btype="low", output="sos")
    return sosfilt(sos, x).astype(np.float32)

def place_stereo(buf, start_s, sig_l, sig_r=None):
    if sig_r is None:
        sig_r = sig_l
    i0 = max(0, int(start_s * SR))
    m = min(len(sig_l), N - i0)
    if m <= 0:
        return
    buf[i0:i0+m, 0] += sig_l[:m]
    buf[i0:i0+m, 1] += sig_r[:m]

def env_ar(n, attack_s=0.02, release_s=0.15):
    e = np.ones(n, dtype=np.float32)
    a = min(n, int(attack_s * SR))
    r = min(n, int(release_s * SR))
    if a > 0:
        e[:a] = np.linspace(0, 1, a, dtype=np.float32)
    if r > 0:
        e[-r:] = np.linspace(1, 0, r, dtype=np.float32)
    return e

def soft_bell(freq, dur, vol=0.12):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    sig = (
        np.sin(2*np.pi*freq*t) * np.exp(-2.6*t)
        + 0.35*np.sin(2*np.pi*freq*2.0*t) * np.exp(-4.5*t)
        + 0.15*np.sin(2*np.pi*freq*3.01*t) * np.exp(-6.5*t)
    )
    attack = np.minimum(1.0, t / 0.012)
    return (sig * attack * vol).astype(np.float32)

def pad_chord(freqs, dur, vol=0.08, cutoff=900.0):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    sig_l = np.zeros(n, dtype=np.float32)
    sig_r = np.zeros(n, dtype=np.float32)
    for idx, f in enumerate(freqs):
        det = 1.0 + (0.0025 * (1 if idx % 2 == 0 else -1))
        w1 = np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*f*2*t + 0.3) + 0.12*np.sin(2*np.pi*f*3*t)
        w2 = np.sin(2*np.pi*f*det*t + 0.7) + 0.32*np.sin(2*np.pi*f*det*2*t)
        lfo = 0.85 + 0.15*np.sin(2*np.pi*(0.18 + 0.05*idx)*t)
        sig_l += w1 * lfo
        sig_r += w2 * lfo
    sig_l /= max(1, len(freqs))
    sig_r /= max(1, len(freqs))
    sos = butter(2, cutoff/(SR/2), btype="low", output="sos")
    env = env_ar(n, attack_s=min(1.2, dur*0.25), release_s=min(1.6, dur*0.3))
    return (sosfilt(sos, sig_l) * env * vol).astype(np.float32), (sosfilt(sos, sig_r) * env * vol).astype(np.float32)

rng = np.random.default_rng(42)

# 1. Build Voiceover Track + Smooth Speech Activity Envelope for Ducking
vo = np.zeros((N, 2), dtype=np.float32)
speech_mask = np.zeros(N, dtype=np.float32)

for m in LINES:
    arr = read_mono_wav(m["file"])
    # normalize individual line gently
    peak = np.max(np.abs(arr)) + 1e-6
    arr = arr * (0.86 / peak)
    place_stereo(vo, m["start"], arr, arr)
    i0 = int(m["start"] * SR)
    i1 = min(N, i0 + len(arr))
    speech_mask[i0:i1] = 1.0

# Smooth duck envelope (fast attack ~0.08s, gentle release ~0.45s)
duck_gain = np.ones(N, dtype=np.float32)
curr = 1.0
att = np.exp(-1.0 / (0.07 * SR))
rel = np.exp(-1.0 / (0.42 * SR))
# Vectorized downsample approximation for speed
block = 240  # 5ms
for b in range(0, N, block):
    active = speech_mask[b:b+block].max() > 0.5
    target = 0.34 if active else 1.0
    coeff = att ** block if target < curr else rel ** block
    curr = target + (curr - target) * coeff
    duck_gain[b:b+block] = curr

# 2. Original Cinematic Music Score
music = np.zeros((N, 2), dtype=np.float32)

# Warm morning motif (Scene 1 pre-vanish)
morning_notes = [(0.15, 349.23), (0.62, 440.0), (1.10, 523.25), (1.58, 659.25), (2.05, 587.33)]
for nt, nf in morning_notes:
    if nt < SUN_VANISH_T - 0.12:
        b = soft_bell(nf, 0.9, vol=0.10)
        place_stereo(music, nt, b * 0.9, b)

# Sudden dark drop chord right after Sun vanishes
ml, mr = pad_chord([73.42, 110.0, 146.83], SCENES[2]["end"] - SUN_VANISH_T - 0.2, vol=0.18, cutoff=420)
place_stereo(music, SUN_VANISH_T + 0.18, ml, mr)

# Scene 2 suspenseful clock ticks (representing 8:20 delay!)
tick_t = SCENES[2]["start"] + 0.35
while tick_t < LIGHTS_OFF_T - 0.25:
    t_arr = np.arange(int(0.05 * SR), dtype=np.float32) / SR
    tick = np.sin(2*np.pi*1650*t_arr) * np.exp(-95*t_arr) * 0.055
    tick += bp_noise(0.05, 1800, 4800, rng) * np.exp(-120*t_arr) * 0.045
    pan = 0.7 if int(tick_t * 2) % 2 == 0 else 1.0
    place_stereo(music, tick_t, tick * pan, tick * (1.7 - pan))
    tick_t += 0.50

# Scene 3 descending icy minor pad & fragile crystal bells
ml, mr = pad_chord([65.41, 98.0, 130.81, 155.56], SCENES[3]["duration"] + 0.8, vol=0.16, cutoff=560)
place_stereo(music, SCENES[3]["start"] - 0.2, ml, mr)
ice_notes = [293.66, 261.63, 233.08, 220.0, 196.0, 174.61]
for idx, nf in enumerate(ice_notes):
    nt = SCENES[3]["start"] + 0.8 + idx * 1.45
    if nt < SCENES[3]["end"]:
        b = soft_bell(nf * 2, 2.2, vol=0.055)
        place_stereo(music, nt, b * 0.85, b)

# Scene 4 mournful hollow fifths
ml, mr = pad_chord([55.0, 82.41, 130.81], SCENES[4]["duration"] + 0.6, vol=0.17, cutoff=480)
place_stereo(music, SCENES[4]["start"] - 0.1, ml, mr)
for idx, nf in enumerate([220.0, 207.65, 164.81, 146.83]):
    nt = SCENES[4]["start"] + 1.0 + idx * 2.0
    if nt < SCENES[4]["end"]:
        b = soft_bell(nf, 2.8, vol=0.065)
        place_stereo(music, nt, b, b * 0.88)

# Scene 5 cosmic rising tension (gravity letting go!)
ml, mr = pad_chord([73.42, 110.0, 164.81, 220.0], GRAVITY_SNAP_T - SCENES[5]["start"] + 0.5, vol=0.16, cutoff=680)
place_stereo(music, SCENES[5]["start"], ml, mr)
ml2, mr2 = pad_chord([65.41, 130.81, 196.0, 246.94], SCENES[5]["end"] - GRAVITY_SNAP_T + 1.0, vol=0.20, cutoff=820)
place_stereo(music, GRAVITY_SNAP_T, ml2, mr2)

# Arpeggio pulse drifting through deep space in Scene 5B
arp_notes = [261.63, 329.63, 392.0, 493.88, 392.0, 329.63]
at = GRAVITY_SNAP_T + 0.2
ai = 0
while at < SCENES[6]["end"] - 1.5:
    b = soft_bell(arp_notes[ai % len(arp_notes)], 1.6, vol=0.048)
    place_stereo(music, at, b * (0.7 + 0.3*(ai % 2)), b * (1.0 - 0.3*(ai % 2)))
    at += 0.65
    ai += 1

# Scene 6 vast quiet lonely finale chord + haunting bell tail
ml, mr = pad_chord([55.0, 110.0, 164.81, 196.0], SCENES[6]["duration"], vol=0.16, cutoff=520)
place_stereo(music, SCENES[6]["start"], ml, mr)
b_end = soft_bell(220.0, 3.8, vol=0.085)
place_stereo(music, TOTAL_DUR - 4.0, b_end, b_end)

# 3. Synchronized Sound Effects & Ambience
sfx = np.zeros((N, 2), dtype=np.float32)

# Gentle morning breeze + subtle songbirds (0.0 -> SUN_VANISH_T)
breeze_l = bp_noise(SUN_VANISH_T, 220, 1200, rng) * 0.025
breeze_r = bp_noise(SUN_VANISH_T, 220, 1200, rng) * 0.025
place_stereo(sfx, 0.0, breeze_l, breeze_r)
for bt, f0, f1 in [(0.45, 2900, 3850), (0.68, 3200, 4100), (1.35, 2700, 3600), (1.92, 3100, 3950)]:
    if bt < SUN_VANISH_T - 0.2:
        t = np.arange(int(0.14 * SR), dtype=np.float32) / SR
        freq = np.linspace(f0, f1, len(t)) + 180*np.sin(2*np.pi*28*t)
        chirp = np.sin(2*np.pi*np.cumsum(freq)/SR) * env_ar(len(t), 0.015, 0.05) * 0.032
        place_stereo(sfx, bt, chirp * 0.8, chirp)

# MASSIVE SUN DISAPPEARANCE WHOOSH + SUB-BASS IMPACT!
whoosh_dur = 0.55
wt = np.arange(int(whoosh_dur * SR), dtype=np.float32) / SR
wn = bp_noise(whoosh_dur, 120, 3200, rng)
w_env = np.sin(np.pi * wt / whoosh_dur) ** 1.4
whoosh = wn * w_env * 0.42
place_stereo(sfx, SUN_VANISH_T - 0.28, whoosh, np.roll(whoosh, 240))

# Deep sub-bass boom on exact disappearance frame
imp_dur = 2.6
it = np.arange(int(imp_dur * SR), dtype=np.float32) / SR
imp_f = 95.0 * np.exp(-3.2 * it) + 32.0
imp = np.sin(2*np.pi*np.cumsum(imp_f)/SR) * np.exp(-1.55 * it) * 0.65
imp_click = lp_noise(0.18, 900, rng) * np.exp(-26 * np.arange(int(0.18*SR))/SR) * 0.45
imp[:len(imp_click)] += imp_click
place_stereo(sfx, SUN_VANISH_T, imp, imp)

# Electrical power-down sweep when city sky switches off!
pd_dur = 1.15
pt = np.arange(int(pd_dur * SR), dtype=np.float32) / SR
pd_f = 460.0 * np.exp(-2.8 * pt) + 38.0
pd_sig = (np.sin(2*np.pi*np.cumsum(pd_f)/SR) + 0.35*np.sin(2*np.pi*2*np.cumsum(pd_f)/SR)) * np.exp(-2.1 * pt) * 0.22
place_stereo(sfx, LIGHTS_OFF_T, pd_sig, pd_sig)
# little relay clicks as windows go dark
for k in range(7):
    ct = LIGHTS_OFF_T + 0.08 + k * 0.14
    cl = bp_noise(0.03, 900, 4200, rng) * np.exp(-150 * np.arange(int(0.03*SR))/SR) * 0.14
    place_stereo(sfx, ct, cl * (0.6 + 0.4*(k%2)), cl * (1.0 - 0.4*(k%2)))

# Arctic cold wind howling softly through Scene 3 & 6
def add_wind(t0, dur, vol):
    nl = lp_noise(dur, 480, rng)
    nr = lp_noise(dur, 520, rng)
    t = np.arange(len(nl), dtype=np.float32) / SR
    gust = 0.55 + 0.45*np.sin(2*np.pi*0.23*t + 0.5) * np.sin(2*np.pi*0.09*t)
    env = env_ar(len(nl), 1.0, 1.2)
    place_stereo(sfx, t0, nl * gust * env * vol, nr * gust * env * vol)

add_wind(SCENES[3]["start"] - 0.3, SCENES[3]["duration"] + 1.0, 0.20)
add_wind(SCENES[4]["start"], SCENES[4]["duration"], 0.11)
add_wind(SCENES[6]["start"], SCENES[6]["duration"] - 0.8, 0.16)

# Subtle frost crackle / ice crystal chimes during Scene 3
for k in range(9):
    ft = SCENES[3]["start"] + 1.1 + k * 0.85
    if ft < SCENES[3]["end"] - 0.4:
        ch = soft_bell(rng.uniform(2100, 4200), 0.55, vol=0.025)
        place_stereo(sfx, ft, ch * 0.7, ch)

# Deep space rumble bed + orbital gravity release whoosh (Scene 5)
sp_dur = SCENES[5]["duration"] + 1.5
sp_l = lp_noise(sp_dur, 140, rng) * env_ar(int(sp_dur*SR), 0.9, 1.5) * 0.25
sp_r = lp_noise(sp_dur, 155, rng) * env_ar(int(sp_dur*SR), 0.9, 1.5) * 0.25
place_stereo(sfx, SCENES[5]["start"], sp_l, sp_r)

snap_dur = 1.6
st = np.arange(int(snap_dur * SR), dtype=np.float32) / SR
snap_whoosh = bp_noise(snap_dur, 80, 2200, rng) * np.sin(np.pi * st / snap_dur) ** 1.3 * 0.28
snap_sub = np.sin(2*np.pi*np.cumsum(78*np.exp(-2.1*st) + 28)/SR) * np.exp(-1.6*st) * 0.42
place_stereo(sfx, GRAVITY_SNAP_T - 0.2, snap_whoosh + snap_sub, np.roll(snap_whoosh, 180) + snap_sub)

# Gentle transition whooshes between scenes
for s_idx in [2, 3, 4, 5, 6]:
    tr_t = SCENES[s_idx]["start"] - 0.25
    tr = bp_noise(0.55, 160, 1400, rng) * np.sin(np.pi * np.arange(int(0.55*SR))/SR/0.55) ** 1.6 * 0.14
    place_stereo(sfx, tr_t, tr, np.roll(tr, 150))

# Combine with ducking on music & gentle ambient ducking on SFX
bg = (music * 0.92 + sfx * 0.78) * duck_gain[:, None]
mix = vo * 1.05 + bg

# Gentle soft clip to protect headroom
mix = np.tanh(mix * 1.05) * 0.92

# Fade out last 0.6s cleanly
fade_n = int(0.6 * SR)
mix[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]

raw_wav = BASE / "audio" / "master_raw.wav"
final_wav = BASE / "audio" / "master_audio.wav"
with wave.open(raw_wav, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(mix, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes())

# Normalize to YouTube Shorts target loudness (-14 LUFS) with true peak -1.5 dBTP
subprocess.run([
    "ffmpeg", "-y", "-i", raw_wav,
    "-af", "highpass=f=45,equalizer=f=3200:t=q:w=1.2:g=2.0,loudnorm=I=-14:TP=-1.5:LRA=11",
    "-ar", "48000", "-ac", "2", final_wav
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

print(f"Soundtrack built! Duration={TOTAL_DUR:.2f}s -> {final_wav}")
print(f"Key cues: SUN_VANISH_T={SUN_VANISH_T:.2f}s | LIGHTS_OFF_T={LIGHTS_OFF_T:.2f}s | GRAVITY_SNAP_T={GRAVITY_SNAP_T:.2f}s")
