import urllib.request
import os

base = r'C:\Users\P C\.gemini\antigravity\brain\7544b9b2-4bcc-42e9-8091-ab99572beb21\scratch\anim-work'

files = [
    '.gitignore',
    'README.md',
    'doc/README.md',
    'guide/SKILL.md',
    'output/PRODUCTION_BIBLE.md',
    'scripts/01_generate_vo.py',
    'scripts/02_build_soundtrack.py',
    'scripts/03_render_video.py',
    'audio/vo_manifest.json',
    'assets/voices/ryan.onnx.json',
    'src/animation_engine.html',
]

for f in files:
    url = f'https://raw.githubusercontent.com/Abdull247/Anim-Template/main/{f}'
    try:
        data = urllib.request.urlopen(url, timeout=60).read()
        local = os.path.join(base, f)
        os.makedirs(os.path.dirname(local), exist_ok=True)
        with open(local, 'wb') as out:
            out.write(data)
        print(f'OK: {f} ({len(data)} bytes)')
    except Exception as e:
        print(f'FAIL: {f} - {e}')

print('Done')