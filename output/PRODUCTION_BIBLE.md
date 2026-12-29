# Production Bible — "What If the Sun Suddenly Disappeared?"

## 1. Project Overview
- **Format**: 9:16 Vertical (`1080 × 1920`), **30 fps**, H.264 MP4 (`libx264 -crf 18`, `yuv420p`)
- **Audio**: 48 kHz Stereo AAC (192 kbps), normalized to **−14 LUFS** (YouTube Shorts standard)
- **Runtime**: **57.92 seconds** (1,738 frames)
- **Style Guide**: `./01-ink-stickman/SKILL.md` (inspected alongside all 55 included study images `study-001.jpg`–`study-055.jpg`; note: the SKILL.md prose mentions 81 study images, while the provided ZIP archive contained 55).
- **Primary Output**: `output/What_If_The_Sun_Disappeared.mp4`
- **Character Model Sheet**: `output/model_sheet.png`

---

## 2. Character Construction & Palette (`./01-ink-stickman/SKILL.md`)
**Protagonist — "Pip"**
- Head diameter `H` (132–210 px depending on lens/shot scale)
- Torso width: `0.77 × H`
- Leg length: `1.10 × H`
- Curved quadratic Bézier limbs `(root, bendControl, endpoint)` with crisp ink outlines (`#1B1517`), rounded joins/caps
- Animation order enforced: **eyes move first → head turns → shoulders/torso follow → limbs respond → pause on realization/contact → 2-frame blinks**
- Independent accessories: steaming coffee mug (Scene 1), hair tuft lift on shock (Scene 1), winter puffer jacket + crimson scarf + knit beanie (Scenes 3–4, 6), clear glass space helmet visor (Scene 5)

| Role | Hex | Usage |
| --- | --- | --- |
| Ink | `#1B1517` | Outlines, limbs, shadows, caption stroke |
| Warm Face | `#F7F5F0` | Pip's face (shifts subtly cooler when freezing) |
| Shirt | `#FFB017` | Morning hoodie/shirt under overalls, tangent vector |
| Overalls | `#136DAE` | Overalls & winter puffer coat base |
| Scarf / Beanie | `#E03825` | Winter scarf & knit cap accent |
| Cream Trim | `#FFF3CF` | Mug, cuff trim, pom-pom, zipper stripe |
| Storefront Teal | `#135155` / `#23857D` | Bakery storefront continuity (Scenes 1 & 3) |
| Ice Cyan | `#9DE3FF` | Frost, thermometer, space visor rim |
| Captions | `#FFFFFF` | Montserrat ExtraBold 74 px, 12 px `#000000` stroke, soft drop shadow, centered at `70.3%` height (`y = 1350 px`) |

---

## 3. Timed Shot List & Voiceover Script

| Scene | Time | Camera & Action | Narration (One Complete Sentence per Line) |
| --- | --- | --- | --- |
| **1 — The Impossible Morning** | `0.00–6.66s` | Warm morning push-in outside teal bakery; radiant Sun pulses & clouds drift. At **2.65s**, Sun implodes with shockwave ring; Pip's eyes snap up first, head tilts, hair lifts, mug freezes, sky drains to stars. | `What if you woke up tomorrow... and the Sun had completely disappeared?`<br>`Just gone... without a sound.` |
| **2 — The World Goes Dark** | `6.66–17.44s` | **Shot 2A**: Deep-space diagram showing empty Sun ring, traveling last-sunlight beam & `08:20 → 00:00` countdown.<br>**Shot 2B** (3-frame dissolve): Twilight city facade windows glowing warm gold, then cascading OFF at **15.95s** while silhouetted Pip gazes upward from a rooftop ledge. | `Surprisingly, Earth wouldn't go dark right away.`<br>`Sunlight takes eight minutes and twenty seconds to reach us, so everything still looks completely normal.`<br>`Then, the sky switches off.` |
| **3 — The Temperature Collapse** | `17.44–28.07s` | Exact same bakery street corner locked in snow & icicles. Vintage thermometer drops `+15°C → −70°C`, frost creeps across corners, snow intensifies, `WEEKS LATER` badge appears. Pip shivers, bundles in coat/scarf/beanie, emits warm breath puffs. | `Earth wouldn't freeze instantly, either.`<br>`But without incoming warmth, temperatures drop relentlessly, day after day.`<br>`Within weeks, entire cities lock beneath ice and snow.` |
| **4 — Life Without Sunlight** | `28.07–36.15s` | Moody ink forest clearing; dying amber light beam fades, dry leaves drift, distant deer silhouette searches ground. Sprout in terracotta pot seated on mossy stump droops and browns. Pip's eyes look down first, reaching gently in worry. | `Without sunlight, photosynthesis shuts down.`<br>`Plants wither, forests fall silent, and entire food chains begin to unravel.` |
| **5 — Earth's Biggest Problem** | `36.15–48.02s` | Deep-space view with Pip foreground-left wearing clear glass helmet visor. Dashed circular orbit & gravity tether hold Earth until **42.30s**, when the tether snaps and Earth flies straight UP-RIGHT along its tangent (`~30 km/s · NO ORBIT`). | `Yet the biggest problem happens far above your head.`<br>`After those same eight minutes and twenty seconds, the Sun's gravity lets go too.`<br>`Instead of orbiting, Earth flies straight off into deep space on its existing path.` |
| **6 — The Final Realization** | `48.02–57.92s` | **Shot 6A**: Lonely snowy hilltop ridge, scarf whipping, slow zoom into Pip's awe-filled star-lit face with soft DOF blur.<br>**Shot 6B** (4-frame dissolve): Tiny frozen Earth drifts away into endless darkness beneath `"8 MINUTES. / WHAT WOULD YOU DO?"`. | `Our planet becomes a silent, frozen wanderer drifting between the stars.`<br>`If you only had those last eight minutes of sunlight... what would you do?` |

---

## 4. Scientific Accuracy Check
- **Light travel delay**: ≈ 8 minutes 20 seconds (shown via countdown `08:20 → 00:00` before darkness hits Earth).
- **Gravity travel delay**: Equal to speed of light (≈ 8 min 20 s) — Earth orbits normally during that window before releasing at `t = 42.30s`.
- **Cooling rate**: Explicitly states Earth does **not** freeze instantly; progressive drop over days/weeks (`+15°C → −70°C`).
- **Ecosystem collapse**: Photosynthesis halts without incoming light; plants wither and food chains unravel over time.
- **Orbital mechanics**: Earth moves straight along its instantaneous tangent velocity (~30 km/s) rather than stopping or curving back.

---

## 5. Sound Design & Music Cue Sheet
- **Voiceover**: Local Piper neural TTS (`en_US-ryan-medium`), high-pass 45 Hz, subtle presence boost +2 dB @ 3.2 kHz, auto-ducking music/SFX by ~9 dB during speech.
- **Score** (procedural 48 kHz stereo synthesis in `scripts/02_build_soundtrack.py`):
  - `0.00–2.45s`: Warm F-major morning bell arpeggio
  - `2.65–17.44s`: Sudden silence drop → deep D-minor sub drone + 8:20 suspenseful clock ticks
  - `17.44–28.07s`: Colder descending minor crystal bells & filtered pad
  - `28.07–36.15s`: Sparse mournful fifths
  - `36.15–48.02s`: Rising cosmic harmonic tension → floating deep-space arpeggio pulse
  - `48.02–57.92s`: Ethereal lonely chord & resonant bell tail
- **SFX Sync Points**:
  - `0.00–2.45s`: Gentle morning breeze + subtle bird chirps
  - `2.65s`: Vacuum whoosh + deep sub-bass impact boom (exact Sun disappearance)
  - `15.95s`: Electrical power-down pitch sweep + cascading relay clicks
  - `17.44–28.07s`: Arctic wind gusts + subtle crystalline frost chimes
  - `42.30s`: Deep cosmic rumble + gravity snap whoosh
  - Transitions: Subtle soft atmospheric whooshes between scenes

---

## 6. Project Assets & Reproduction
- `scripts/01_generate_vo.py` — Synthesizes all 15 VO lines via Piper & generates `audio/vo_manifest.json`
- `scripts/02_build_soundtrack.py` — Synthesizes original score, SFX, ducking & −14 LUFS master WAV
- `src/animation_engine.html` — Editable HTML5 Canvas 2D/2.5D Ink Stickman engine (all scenes + model sheet)
- `scripts/03_render_video.py` — Headless Chromium + FFmpeg renderer (`--mode preview` / `--mode full`)
- `assets/plates/` — 6 cohesive hand-drawn 9:16 gouache/ink background plates (morning street, city twilight, frozen street continuity plate, dark forest, deep space, frozen hilltop)
- `assets/fonts/Montserrat-ExtraBold.ttf` — Local OFL font matching `SKILL.md` caption spec
- `assets/voices/ryan.onnx` — Local Piper neural voice model (`en_US-ryan-medium`)
- `guide/` — Extracted reference archive (`SKILL.md` and 55 `refs/study-*.jpg` images)

### Credits
- Reference Style Guide: `./01-ink-stickman/SKILL.md` & accompanying study images.
- Font: **Montserrat** (SIL Open Font License, Julieta Ulanovsky / The Montserrat Project Authors).
- Voice Synthesis: **Piper TTS** (`en_US-ryan-medium` voice model).
- Environment Plates: Original AI-generated 9:16 ink-and-gouache plates created for this production.
- Score, SFX, Character Rig, and Animation Engine: Original procedural code created for this production.
