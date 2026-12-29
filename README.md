# Anim-Template — Ink Stickman Vertical Animation Pipeline

A reproducible, code-driven **9:16 vertical (`1080 × 1920`, `30 fps`)** animated YouTube Shorts production template built with:
- **HTML5 Canvas 2D/2.5D** procedural Ink Stickman character rig (`src/animation_engine.html`)
- **Hand-drawn ink-and-gouache background plates** (`assets/plates/`)
- **Piper neural TTS voiceover** with automatic syllable-aligned caption chunking (`scripts/01_generate_vo.py`)
- **Procedural 48 kHz stereo score, SFX & auto-ducked loudness mastering** (`scripts/02_build_soundtrack.py`)
- **Headless Chromium (Playwright) + FFmpeg rendering pipeline** (`scripts/03_render_video.py`)

## Full Agent Build Guide

Start here: **[`doc/README.md`](doc/README.md)** — a complete, step-by-step playbook another AI agent can follow to reproduce this video or build a brand-new animated short in the same style.

## Included Outputs (Example Project: *"What If the Sun Suddenly Disappeared?"*)

- [`output/What_If_The_Sun_Disappeared_1080p_under20MB.mp4`](output/What_If_The_Sun_Disappeared_1080p_under20MB.mp4) — Finished `1080 × 1920`, `30 fps`, `57.92 s` video (`17.06 MB`, 2-pass H.264, `−14.1 LUFS`)
- [`output/model_sheet.png`](output/model_sheet.png) — Character proportions, expressions, winter gear, space visor & palette sheet
- [`output/PRODUCTION_BIBLE.md`](output/PRODUCTION_BIBLE.md) — Timed shot list, VO script, scientific checks, SFX cue sheet & credits

## Quick Start

```bash
# 1. Install system & Python dependencies (Ubuntu/Debian)
sudo apt-get update && sudo apt-get install -y ffmpeg
pip install numpy scipy pillow playwright piper-tts
python3 -m playwright install chromium   # or point to system /usr/bin/google-chrome

# 2. Download Piper voice model (not committed; 61 MB)
mkdir -p assets/voices
curl -sL "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/medium/en_US-ryan-medium.onnx" -o assets/voices/ryan.onnx
curl -sL "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/medium/en_US-ryan-medium.onnx.json" -o assets/voices/ryan.onnx.json

# 3. Build voiceover -> soundtrack -> preview contact sheet -> full MP4
python3 scripts/01_generate_vo.py
python3 scripts/02_build_soundtrack.py
python3 scripts/03_render_video.py --mode preview
python3 scripts/03_render_video.py --mode full
```
