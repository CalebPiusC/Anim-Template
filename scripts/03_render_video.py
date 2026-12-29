#!/usr/bin/env python3
"""
Headless Chromium + FFmpeg renderer for "What If the Sun Suddenly Disappeared?"
- --mode preview: Renders Character Model Sheet + 12 keyframe snapshots + contact sheet
- --mode full:    Renders full 1080x1920 @ 30fps MP4 synced with master_audio.wav
"""
import argparse
import json
import os
import subprocess
import time
from pathlib import Path
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent.parent
HTML_URL = (BASE / "src" / "animation_engine.html").resolve().as_uri()
AUDIO_WAV = BASE / "audio" / "master_audio.wav"
OUT_MP4 = BASE / "output" / "What_If_The_Sun_Disappeared.mp4"
PREVIEW_DIR = BASE / "scratch" / "previews"

FPS = 30

def build_timeline():
    with open(BASE / "audio/vo_manifest.json", "r") as f:
        m = json.load(f)
    captions = []
    for line in m["lines"]:
        captions.extend(line["captions"])
    return {
        "total_duration": float(m["total_duration"]),
        "sun_vanish_t": 2.65,
        "lights_off_t": 15.95,
        "gravity_snap_t": 42.30,
        "scenes": {int(k): v for k, v in m["scenes"].items()},
        "captions": captions,
    }

def wait_ready(page):
    page.wait_for_function("() => window.assetsReady === true", timeout=30000)
    page.evaluate("() => document.fonts.ready")
    time.sleep(0.15)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["preview", "full"], default="preview")
    ap.add_argument(
        "--chrome-path",
        default=None,
        help="Path to Chrome/Chromium executable (defaults to Playwright's bundled Chromium)",
    )
    args = ap.parse_args()

    tl = build_timeline()
    total_dur = tl["total_duration"]
    total_frames = int(round(total_dur * FPS))

    os.makedirs(PREVIEW_DIR, exist_ok=True)
    os.makedirs(OUT_MP4.parent, exist_ok=True)

    with sync_playwright() as p:
        launch_kwargs = {
            "args": [
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--allow-file-access-from-files",
            ],
        }
        if args.chrome_path:
            launch_kwargs["executable_path"] = args.chrome_path

        browser = p.chromium.launch(**launch_kwargs)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(HTML_URL)
        wait_ready(page)
        page.evaluate("(tl) => window.setTimeline(tl)", tl)

        if args.mode == "preview":
            # 1. Model sheet
            page.evaluate("() => window.renderModelSheet()")
            ms_path = BASE / "output/model_sheet.png"
            page.screenshot(path=str(ms_path), type="png")
            print(f"Saved model sheet -> {ms_path}")

            # 2. 12 keyframe storyboard checks across all 6 scenes
            sample_times = [
                (1.10, "s1_morning"),
                (2.78, "s1_vanish_shock"),
                (5.20, "s1_aftermath"),
                (9.20, "s2_space_delay"),
                (14.50, "s2_city_lit"),
                (16.60, "s2_city_dark"),
                (19.60, "s3_cold_start"),
                (25.20, "s3_frozen_peak"),
                (31.80, "s4_forest_plant"),
                (39.40, "s5_orbit_hold"),
                (45.20, "s5_tangent_escape"),
                (51.00, "s6_hill_zoom"),
                (55.40, "s6_final_earth"),
            ]
            imgs = []
            for t_val, label in sample_times:
                page.evaluate("(t) => window.renderFrame(t)", t_val)
                out = PREVIEW_DIR / f"{label}.png"
                page.screenshot(path=str(out), type="png")
                imgs.append((out, f"{t_val:.2f}s {label}"))
                print(f"Saved preview {out.name}")

            # Make visual review contact sheet
            cols, rows = 5, 3
            tw, th = 270, 480
            sheet = Image.new("RGB", (cols*tw, rows*th), (12, 14, 24))
            draw = ImageDraw.Draw(sheet)
            for idx, (path, lbl) in enumerate(imgs):
                im = Image.open(path).convert("RGB").resize((tw-6, th-26), Image.LANCZOS)
                r, c = divmod(idx, cols)
                sheet.paste(im, (c*tw + 3, r*th + 22))
                draw.text((c*tw + 8, r*th + 5), lbl, fill=(255, 224, 110))
            cs_path = PREVIEW_DIR / "preview_sheet.jpg"
            sheet.save(cs_path, quality=92)
            print(f"Saved contact sheet -> {cs_path}")

        else:
            print(f"Rendering {total_frames} frames ({total_dur:.2f}s @ {FPS}fps) -> {OUT_MP4}")
            ff_cmd = [
                "ffmpeg", "-y",
                "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(FPS), "-i", "-",
                "-i", str(AUDIO_WAV),
                "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-shortest",
                str(OUT_MP4),
            ]
            proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
            t0 = time.time()
            for f_idx in range(total_frames):
                t_val = f_idx / float(FPS)
                page.evaluate("(t) => window.renderFrame(t)", t_val)
                # Fast high-quality JPEG pipe (quality=95 keeps razor-sharp ink + 4x faster render!)
                jpg_bytes = page.screenshot(type="jpeg", quality=95)
                proc.stdin.write(jpg_bytes)
                if f_idx % 120 == 0 or f_idx == total_frames - 1:
                    elapsed = time.time() - t0
                    fps_r = (f_idx + 1) / max(elapsed, 0.001)
                    print(f"  frame {f_idx+1:4d}/{total_frames} ({100*(f_idx+1)/total_frames:5.1f}%) | t={t_val:5.2f}s | {fps_r:5.2f} fps render", flush=True)

            proc.stdin.close()
            ret = proc.wait()
            if ret != 0:
                raise RuntimeError(f"FFmpeg exited with code {ret}")
            size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
            print(f"DONE! Rendered {OUT_MP4} ({size_mb:.2f} MB) in {time.time() - t0:.1f}s")

        browser.close()

if __name__ == "__main__":
    main()
