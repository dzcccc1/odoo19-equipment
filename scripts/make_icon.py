"""Generate the application icon used by the Equipment root menu."""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'addons' / 'edu_equipment' / 'static' / 'description' / 'icon.png'
OUT.parent.mkdir(parents=True, exist_ok=True)

S = 512
img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# Gradient-rounded background.
bg = Image.new('RGB', (S, S), (31, 78, 121))
px = bg.load()
for y in range(S):
    for x in range(S):
        t = (x + y) / (2 * S)
        px[x, y] = (
            int(26 + 26 * t),
            int(86 + 28 * t),
            int(139 + 42 * t),
        )
mask = Image.new('L', (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([8, 8, S - 8, S - 8], radius=92, fill=255)
img.paste(bg, (0, 0), mask)

# Monitor / equipment silhouette.
draw = ImageDraw.Draw(img)
white = (245, 249, 252, 255)
sky = (161, 208, 240, 255)
draw.rounded_rectangle([100, 120, 412, 330], radius=26, fill=white)
draw.rounded_rectangle([120, 140, 392, 300], radius=16, fill=(37, 94, 149, 255))
draw.rectangle([238, 330, 274, 374], fill=white)
draw.rounded_rectangle([172, 368, 340, 402], radius=16, fill=white)

# Inventory bars on the screen.
for i, (x, w) in enumerate([(154, 68), (236, 118), (154, 50)]):
    y = 168 + i * 34
    draw.rounded_rectangle([x, y, x + w, y + 14], radius=7, fill=sky)

# Status badge.
draw.ellipse([350, 332, 450, 432], fill=(46, 204, 113, 255))
draw.ellipse([350, 332, 450, 432], outline=(255, 255, 255, 255), width=10)
draw.line([(378, 382), (396, 402), (426, 362)], fill=(255, 255, 255, 255), width=15, joint='curve')

img = img.resize((256, 256), Image.Resampling.LANCZOS)
img.save(OUT)
print('written', OUT, OUT.stat().st_size, 'bytes')
