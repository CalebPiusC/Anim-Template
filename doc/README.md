# Agent Build Guide — Ink Stickman Vertical Animation Pipeline

This document explains **exactly** how *"What If the Sun Suddenly Disappeared?"* was engineered and rendered from start to finish so any AI coding agent (or human creator) can clone this repository, reproduce the render, or swap in a brand-new topic to produce a studio-grade **9:16 vertical (`1080 × 1920`, `30 fps`)** YouTube Short.

---

## Architecture Overview

```text
Anim-Template/
├── doc/README.md                   # This agent build playbook
├── guide/SKILL.md                  # Source style guide (character ratios, palette, caption spec)
├── assets/
│   ├── fonts/                      # Montserrat-ExtraBold.ttf & Montserrat-Bold.ttf (local OFL)
│   ├── plates/                     # 6 cohesive 9:16 ink-and-gouache background plates (no text/chars)
│   └── voices/                     # Download ryan.onnx + ryan.onnx.json here (gitignored)
├── audio/
│   └── vo_manifest.json            # Exact scene boundaries, line timings, and caption chunks
├── src/
│   └── animation_engine.html       # Self-contained HTML5 Canvas rig, scenes, FX & caption renderer
├── scripts/
│   ├── 01_generate_vo.py           # Piper TTS -> trimmed 48 kHz WAVs -> vo_manifest.json
│   ├── 02_build_soundtrack.py      # Procedural score + SFX + ducking -> -14 LUFS master_audio.wav
│   └── 03_render_video.py          # Playwright headless Chromium -> FFmpeg MP4 (--mode preview|full)
└── output/
    ├── What_If_The_Sun_Disappeared_1080p_under20MB.mp4
    ├── model_sheet.png
    └── PRODUCTION_BIBLE.md
```

### Why Hybrid Plates + Procedural HTML5 Canvas?
- **Illustrated 9:16 plates** (`assets/plates/`) provide rich hand-drawn gouache texture, architectural perspective, and atmospheric depth that pure vector shapes rarely match.
- **Procedural Canvas animation** (`src/animation_engine.html`) keeps character proportions, facial expressions, blinking, lighting transitions, weather, scientific diagrams, and captions **100% deterministic, consistent, editable, and frame-accurate** at 30 fps.

---

## Step 1 — Environment & Dependencies

Target OS: Linux (Ubuntu 24.04 tested).

```bash
# System tools
sudo apt-get update
sudo apt-get install -y ffmpeg google-chrome-stable || sudo apt-get install -y ffmpeg

# Python packages
pip install numpy scipy pillow playwright piper-tts
```

If `/usr/bin/google-chrome` is not present, install Playwright's Chromium and remove `executable_path="/usr/bin/google-chrome"` from `scripts/03_render_video.py`:

```bash
python3 -m playwright install chromium
```

### Fonts (Exact `SKILL.md` Caption Spec)
`assets/fonts/Montserrat-ExtraBold.ttf` and `Montserrat-Bold.ttf` are already included in the repo and loaded locally via `@font-face` inside `src/animation_engine.html`. To re-download them:

```bash
mkdir -p assets/fonts
curl -sL "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-ExtraBold.ttf" -o assets/fonts/Montserrat-ExtraBold.ttf
curl -sL "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-Bold.ttf" -o assets/fonts/Montserrat-Bold.ttf
```

### Local Neural Voice Model (Piper TTS)
`assets/voices/ryan.onnx` is gitignored (61 MB). Download once before regenerating audio:

```bash
mkdir -p assets/voices
curl -sL "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/medium/en_US-ryan-medium.onnx" -o assets/voices/ryan.onnx
curl -sL "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/medium/en_US-ryan-medium.onnx.json" -o assets/voices/ryan.onnx.json
```

> **Tip**: Do not rely on `edge-tts` in cloud sandboxes — Microsoft frequently drops connections (close code `1006`). Local Piper (`en_US-ryan-medium`) runs offline, deterministically, and produces clean documentary narration.

---

## Step 2 — Inspect the Style Guide Before Designing

Always read `guide/SKILL.md` first before changing characters, shots, or typography. Key rules enforced by this template:

| Rule | Spec |
| --- | --- |
| Frame | `9:16` vertical (`1080 × 1920`, `30 fps`) |
| Character ratios | Head diameter `H`; torso width `0.77 × H`; legs `1.10 × H`; curved quadratic Bézier limbs |
| Ink & warm face | `#1B1517` ink, `#F7F5F0` face |
| Base outfit palette | Shirt `#FFB017`, overalls `#136DAE`, scarf/beanie `#E03825`, cream trim `#FFF3CF` |
| Animation sequence | **Eyes move first → head turns → shoulders/torso follow → limbs react → contact pause → 2-frame blinks** |
| Transitions | Short `3–4` frame cross-dissolves (`0.16–0.20 s`) between scenes/cuts |
| Captions | White `#FFFFFF`, **Montserrat ExtraBold 74 px**, `12 px` black stroke, soft drop shadow, centered at **70.3% of frame height (`y = 1350 px`)**, short `2–4` word groups swapping on speech cues |

---

## Step 3 — Script & Voiceover Timing (`scripts/01_generate_vo.py`)

Design the narration **first**, because exact audio durations drive every scene boundary, SFX hit, and caption chunk.

1. Keep the hook immediate (first 2–3 seconds) and write **one complete sentence per line** in `LINES`:
   ```python
   # (id, scene_num, pause_after_s, text, length_scale)
   ("s1_1", 1, 1.35, "What if you woke up tomorrow... and the Sun had completely disappeared?", 1.12),
   ```
   - `length_scale > 1.0` slows delivery for dramatic weight.
   - `pause_after_s` creates breathing room for visual shock reactions, countdowns, and cuts.
2. Run the script:
   ```bash
   python3 scripts/01_generate_vo.py
   ```
3. It outputs:
   - Trimmed `48 kHz` mono WAVs under `audio/vo_lines/`
   - `audio/vo_manifest.json` containing:
     - `total_duration` (target `55–60 s` for YouTube Shorts)
     - Exact `scenes[1..6]` start/end timestamps (placed at midpoints of inter-scene silence gaps)
     - Character-proportional `2–4` word `captions` arrays aligned to each spoken line

---

## Step 4 — Build the Master Soundtrack (`scripts/02_build_soundtrack.py`)

Synthesize a **48 kHz stereo** mix using `numpy` and `scipy.signal`:

1. **Key event cues** — update these constants to match exact spoken words from `vo_manifest.json`:
   ```python
   SUN_VANISH_T = 2.65      # hits right inside "completely disappeared?"
   LIGHTS_OFF_T = 15.95     # hits inside "Then, the sky switches off."
   GRAVITY_SNAP_T = 42.30   # hits inside "gravity lets go too."
   ```
2. **Music arc**:
   - Opening curiosity motif → sudden silence drop & sub-bass impact → suspenseful clock ticks → descending cold minor bells → sparse mournful fifths → rising cosmic tension → quiet lonely resolution chord.
3. **Synchronized SFX**:
   - Gentle ambience, vacuum whoosh + sub-bass boom, electrical relay power-down clicks, wind gusts, crystalline frost chimes, cosmic rumble, soft inter-scene transition whooshes.
4. **Broadcast auto-ducking & loudness normalization**:
   - Smooth envelope ducks music/SFX by **~9 dB** (`gain = 0.34`) whenever speech is active.
   - Final FFmpeg pass applies `highpass=f=45`, `+2 dB @ 3.2 kHz` vocal presence EQ, and `loudnorm=I=-14:TP=-1.5:LRA=11` → `audio/master_audio.wav`.

Run:
```bash
python3 scripts/02_build_soundtrack.py
```

---

## Step 5 — Generate Cohesive 9:16 Background Plates (`assets/plates/`)

Generate clean background illustrations **with NO text, NO letters, and NO main character**. Keep style prompts consistent:
- *Prompt anchor*: `"Vertical 9:16 hand-drawn 2D comic illustration background environment, no characters, no people, no text, no letters. Crisp hand-drawn dark ink outlines (#1B1517), textured gouache brush grain, bold flat color blocks, matching European graphic-novel animation style."`
- **For the Sun in Scene 1**: omit the Sun disc from the sky plate so the animation engine can render a glowing dynamic Sun and make it vanish instantaneously.
- **For state-change continuity** (e.g., `bg_morning_street.jpg` → `bg_frozen_street.jpg`): use image-to-image editing referencing the first plate so architecture, camera angle, and props stay identical.

### Pro Tip: Draw Coordinate Grids Before Placing Characters/Props
Before coding scene coordinates, render a quick `108 px × 96 px` labeled coordinate grid onto each background plate using Pillow so feet, tabletops, tree stumps, and facade windows align pixel-perfectly on the first pass:

```python
from PIL import Image, ImageDraw
im = Image.open("assets/plates/bg_dark_forest.jpg").convert("RGB").resize((540, 960))
d = ImageDraw.Draw(im)
for x in range(0, 540, 54):
    d.line([(x,0),(x,960)], fill=(255,255,0))
    d.text((x+2, 4), str(x*2), fill=(255,255,0))
for y in range(0, 960, 48):
    d.line([(0,y),(540,y)], fill=(0,255,255))
    d.text((4, y+2), str(y*2), fill=(0,255,255))
im.save("scratch/grid_forest.jpg")
```

---

## Step 6 — Character Rig & Scene Engine (`src/animation_engine.html`)

### Core API Exposed to Playwright
- `window.assetsReady` — boolean set true once all 6 plate images load
- `window.setTimeline(tl)` — injects `vo_manifest.json` scene times, captions, and event cues
- `window.renderFrame(t)` — deterministically renders frame at timestamp `t` (seconds)
- `window.renderModelSheet()` — renders the character proportions, outfits, expressions, and palette sheet

### Critical Framing Rule for `9:16` Shorts Captions
Because captions sit centered at `70.3%` height (`y = 1350 px`), **always keep the character's head/face clearly above `y ≈ 1260 px`** (feet grounded near `y = 1660–1715 px` with `headD = 185–210 px`). Letting captions cross legs/torso keeps faces fully expressive and legible (matching the reference studies).

### Reusable Rig Highlights (`drawPip`)
- Independent `eyeX`, `eyeY`, `pupilScale` so eyes always lead head tilts
- `headTilt`, `lean`, `crouch`, `shiver`, `breathing` sine loop
- Automatic `2`-frame blinks (`blink: true`)
- `hairLift` independent secondary physics pop on shock
- Swappable outfits & props: `winter` (puffer coat, fluttering crimson scarf, knit beanie), `helmet` (glass space visor with hair tuft tucked inside — beanie automatically hidden!), `mug` (hand-attached coffee cup with steam), `silhouette` (rooftop backlit mode with moonlight rim arc)

### Important Bug Checks Learned During Production
1. **Eyebrow tilt signs**: Positive rotation (`ang = +side * 0.28`) lifts inner brows UP for *worried/cold* empathy; negative tilts them angrily down.
2. **Space helmet clipping**: Hide the knit beanie pom-pom when `helmet: true` so nothing pierces the glass bubble.
3. **Orbital escape direction**: Check tangent vector sign `(tx, ty)` so the escaping planet flies cleanly into open sky rather than behind bottom captions.
4. **Thermometer/badge padding**: Leave generous horizontal margins so negative temperatures (`-68°C`) never crowd borders.
5. **Hard-coded key timestamps**: Keep `SUN_VANISH_T`, `LIGHTS_OFF_T`, and `GRAVITY_SNAP_T` identical across `scripts/02_build_soundtrack.py`, `src/animation_engine.html`, and `scripts/03_render_video.py`.

---

## Step 7 — Preview & Motion Test Pass (Before Full Render)

**Never render all 1,738 frames blind.** Always generate and visually inspect the model sheet + keyframe contact sheet first:

```bash
python3 scripts/03_render_video.py --mode preview
```

Outputs:
- `output/model_sheet.png` — Inspect proportions, expressions, props, clothing layers, and swatches
- `scratch/previews/preview_sheet.jpg` — Inspect 13 keyframes across every scene, cut, and transition

Verify:
- Character faces stay clear of captions at `y = 1350 px`
- Props sit firmly on ground/stump planes with contact shadows
- Scientific overlays and countdown timers are crisp and legible
- Continuity matches across connected scenes (e.g., morning vs. frozen bakery)

Fix any issue in `src/animation_engine.html` and re-run `--mode preview` until every frame passes.

---

## Step 8 — Full Render & Optional Under-20 MB Export

Render the full `1080 × 1920 @ 30 fps` master MP4 (streams JPEG quality 95 directly from headless Chrome into FFmpeg `image2pipe` — takes ~4.5 minutes at ~6.3 fps on CPU):

```bash
python3 scripts/03_render_video.py --mode full
```

Output: `output/What_If_The_Sun_Disappeared.mp4` (`~41 MB`, `CRF 18`, `~5.9 Mbps`, `192 kbps` AAC).

### Creating a Single Under-20 MB 1080p Shareable Copy
Flat ink lines and bold gouache regions compress extremely cleanly with **2-pass slow H.264** (`~17 MB` at full `1080 × 1920`):

```bash
SRC=output/What_If_The_Sun_Disappeared.mp4
DST=output/What_If_The_Sun_Disappeared_1080p_under20MB.mp4
LOG=scratch/x264_2pass

ffmpeg -y -i "$SRC" -c:v libx264 -preset slow -b:v 2200k -maxrate 3200k -bufsize 4400k \
  -pass 1 -passlogfile "$LOG" -an -f null /dev/null
ffmpeg -y -i "$SRC" -c:v libx264 -preset slow -b:v 2200k -maxrate 3200k -bufsize 4400k \
  -pass 2 -passlogfile "$LOG" -pix_fmt yuv420p -movflags +faststart \
  -c:a aac -b:a 128k -ar 48000 "$DST"
```

---

## Step 9 — Final Technical & Visual Quality Control

Run stream inspection, loudness measurement, and extract decoded frames **from the finished MP4** (not just HTML previews):

```bash
MP4=output/What_If_The_Sun_Disappeared_1080p_under20MB.mp4

ffprobe -v error \
  -show_entries format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels \
  -of default=noprint_wrappers=1 "$MP4"

ffmpeg -i "$MP4" -af ebur128=framelog=verbose -f null - 2>&1 | tail -n 12

# Spot-check frames
for t in 0.1 2.75 5.0 9.0 14.8 16.5 21.0 26.2 32.0 39.8 45.2 51.5 55.5 57.6; do
  ffmpeg -y -ss "$t" -i "$MP4" -frames:v 1 -q:v 2 "scratch/qc/f_${t}.jpg" 2>/dev/null
done
```

Checklist before shipping:
- [ ] `1080 × 1920`, `30/1 fps`, `yuv420p` H.264, `48 kHz` stereo AAC
- [ ] Duration within `55–60 s` (YouTube Shorts spec)
- [ ] Integrated loudness near `−14 LUFS`
- [ ] First frame hooks visually within 2–3 seconds; final frame resolves cleanly
- [ ] Captions legible, accurate, centered at `70.3%` height
- [ ] Scientific claims verified and documented in `output/PRODUCTION_BIBLE.md`
- [ ] Never commit secrets, API tokens, or temporary render caches

---

## Adapting This Template to a New Video

To create a completely new Ink Stickman Short:
1. Replace `LINES` in `scripts/01_generate_vo.py` and re-run it to generate new scene timings and captions.
2. Update music motifs, SFX cues, and event timestamps in `scripts/02_build_soundtrack.py` and re-run it.
3. Generate new `9:16` plates into `assets/plates/` (no text, no characters).
4. Map plate coordinates with the grid helper script.
5. Update `PLATE_FILES`, `SC_FUNCS`, and event timestamps inside `src/animation_engine.html`.
6. Update `output/PRODUCTION_BIBLE.md` with the new script, facts, and credits.
7. Run `--mode preview`, inspect and fix, then run `--mode full` and final QC.
