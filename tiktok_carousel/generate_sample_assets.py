"""Creates placeholder sample photos so the pipeline can be test-run without
needing real product photography. Swap these out in config.json for your
own photos (or an Unsplash API key) for actual use.
"""
from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).parent / "assets" / "sample_images"
OUT.mkdir(parents=True, exist_ok=True)

SPECS = [
    ("detail_1.jpg", (1200, 1500), (255, 214, 214), "DETTAGLIO 1"),
    ("detail_2.jpg", (1400, 1100), (214, 235, 255), "DETTAGLIO 2"),
    ("detail_3.jpg", (1100, 1400), (214, 255, 224), "DETTAGLIO 3"),
    ("detail_4.jpg", (1300, 1300), (255, 240, 200), "DETTAGLIO 4"),
    ("proof.jpg", (1600, 2000), (255, 255, 255), "RISULTATO"),
    ("packaging.jpg", (1500, 1900), (235, 235, 235), "PACKAGING"),
]


def make_placeholder(size, base_color, label) -> Image.Image:
    w, h = size
    img = Image.new("RGB", size, base_color)
    draw = ImageDraw.Draw(img)
    rng = random.Random(label)
    for _ in range(6):
        x0, y0 = rng.randint(0, w), rng.randint(0, h)
        r = rng.randint(int(w * 0.1), int(w * 0.3))
        shade = tuple(max(0, min(255, c + rng.randint(-40, 40))) for c in base_color)
        draw.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=shade)
    img = img.filter(ImageFilter.GaussianBlur(30))
    draw = ImageDraw.Draw(img)
    draw.text((w // 2, h // 2), label, fill=(60, 60, 60), anchor="mm")
    return img


def main() -> None:
    for filename, size, color, label in SPECS:
        img = make_placeholder(size, color, label)
        path = OUT / filename
        img.save(path, format="JPEG", quality=90)
        print(f"Creata {path}")


if __name__ == "__main__":
    main()
