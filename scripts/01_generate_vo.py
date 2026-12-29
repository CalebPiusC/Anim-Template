#!/usr/bin/env python3
"""
Synthesize scene-synced narration lines using local Piper neural TTS (en_US-ryan-medium)
and compute exact cue timings targeting ~58.0 seconds for YouTube Shorts (55-60s spec).
"""
import json
import os
import subprocess
import wave
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
VOICE_MODEL = BASE / "assets" / "voices" / "ryan.onnx"
OUT_DIR = BASE / "audio" / "vo_lines"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# (id, scene, pause_after_s, text, length_scale)
# Carefully paced for dramatic suspense and ~58.0s total duration matching the 6-scene structure.
LINES = [
    # Scene 1: The Impossible Morning (0.0 - ~6.8s)
    ("s1_1", 1, 1.35, "What if you woke up tomorrow... and the Sun had completely disappeared?", 1.12),
    ("s1_2", 1, 1.15, "Just gone... without a sound.", 1.15),

    # Scene 2: The World Goes Dark (~6.8 - ~16.5s)
    ("s2_1", 2, 0.35, "Surprisingly, Earth wouldn't go dark right away.", 1.02),
    ("s2_2", 2, 0.45, "Sunlight takes eight minutes and twenty seconds to reach us, so everything still looks completely normal.", 1.00),
    ("s2_3", 2, 0.85, "Then, the sky switches off.", 1.12),

    # Scene 3: The Temperature Collapse (~16.5 - ~26.5s)
    ("s3_1", 3, 0.35, "Earth wouldn't freeze instantly, either.", 1.02),
    ("s3_2", 3, 0.40, "But without incoming warmth, temperatures drop relentlessly, day after day.", 1.00),
    ("s3_3", 3, 0.75, "Within weeks, entire cities lock beneath ice and snow.", 1.02),

    # Scene 4: Life Without Sunlight (~26.5 - ~35.5s)
    ("s4_1", 4, 0.38, "Without sunlight, photosynthesis shuts down.", 1.02),
    ("s4_2", 4, 0.75, "Plants wither, forests fall silent, and entire food chains begin to unravel.", 1.02),

    # Scene 5: Earth's Biggest Problem (~35.5 - ~47.0s)
    ("s5_1", 5, 0.35, "Yet the biggest problem happens far above your head.", 1.00),
    ("s5_2", 5, 0.42, "After those same eight minutes and twenty seconds, the Sun's gravity lets go too.", 1.00),
    ("s5_3", 5, 0.75, "Instead of orbiting, Earth flies straight off into deep space on its existing path.", 1.00),

    # Scene 6: The Final Realization (~47.0 - ~58.0s)
    ("s6_1", 6, 0.65, "Our planet becomes a silent, frozen wanderer drifting between the stars.", 1.06),
    ("s6_2", 6, 1.55, "If you only had those last eight minutes of sunlight... what would you do?", 1.10),
]

def wav_duration(path: str) -> float:
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())

def split_into_caption_chunks(text: str):
    """Split text into punchy 2-4 word groups for Montserrat ExtraBold Shorts captions."""
    clean = text.replace("...", "…")
    words = clean.split()
    chunks = []
    i = 0
    while i < len(words):
        rem = len(words) - i
        if rem == 4:
            take = 2
        elif rem <= 3:
            take = rem
        else:
            take = 3
            for k in (1, 2):
                if i + k - 1 < len(words) and words[i + k - 1][-1] in ",.?!…:;":
                    take = k
                    break
        chunks.append(" ".join(words[i:i+take]))
        i += take
    return chunks

manifest = []
cursor = 0.25

for lid, scene, pause_after, text, lscale in LINES:
    out_wav = f"{OUT_DIR}/{lid}.wav"
    cmd = [
        "piper",
        "--model", VOICE_MODEL,
        "--length_scale", str(lscale),
        "--sentence_silence", "0.24",
        "--output_file", out_wav,
    ]
    subprocess.run(cmd, input=text.encode("utf-8"), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    trimmed = f"{OUT_DIR}/{lid}_trim.wav"
    subprocess.run([
        "ffmpeg", "-y", "-i", out_wav,
        "-af", "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.06:start_threshold=-45dB,areverse",
        "-ar", "48000", "-ac", "1", trimmed
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.replace(trimmed, out_wav)

    dur = wav_duration(out_wav)
    start = cursor
    end = start + dur

    chunks = split_into_caption_chunks(text)
    total_chars = sum(len(c) for c in chunks)
    c_cursor = start
    captions = []
    for ch in chunks:
        frac = len(ch) / total_chars if total_chars else 1.0 / len(chunks)
        cd = dur * frac
        captions.append({
            "text": ch.replace("…", "..."),
            "start": round(c_cursor, 3),
            "end": round(c_cursor + cd, 3),
        })
        c_cursor += cd

    manifest.append({
        "id": lid,
        "scene": scene,
        "text": text,
        "file": out_wav,
        "start": round(start, 3),
        "end": round(end, 3),
        "duration": round(dur, 3),
        "pause_after": pause_after,
        "captions": captions,
    })
    print(f"{lid} [S{scene}] {start:6.2f}s -> {end:6.2f}s ({dur:4.2f}s) | {text}")
    cursor = end + pause_after

# Round final duration up to clean frame boundary near 58.0s
total_duration = round(cursor + 0.35, 2)
print(f"\nTOTAL DURATION: {total_duration:.2f}s (target 55-60s)")

scene_ranges = {}
for s in range(1, 7):
    s_lines = [m for m in manifest if m["scene"] == s]
    s_start = 0.0 if s == 1 else scene_ranges[s-1]["end"]
    if s < 6:
        next_first = next(m for m in manifest if m["scene"] == s + 1)
        s_end = round((s_lines[-1]["end"] + next_first["start"]) / 2.0, 3)
    else:
        s_end = total_duration
    scene_ranges[s] = {"start": s_start, "end": s_end, "duration": round(s_end - s_start, 3)}
    print(f"Scene {s}: {s_start:6.2f}s -> {s_end:6.2f}s ({s_end - s_start:.2f}s)")

out_json = BASE / "audio" / "vo_manifest.json"
with open(out_json, "w") as f:
    json.dump({"total_duration": total_duration, "scenes": scene_ranges, "lines": manifest}, f, indent=2)
print(f"Wrote {out_json}")
