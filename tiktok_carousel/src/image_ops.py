"""Image loading / normalization helpers.

Covers: cover-fit resize+crop to an exact target size, a small random
crop + micro brightness/contrast variation so repeated runs don't all
look pixel-identical, and metadata stripping on save (standard privacy
hygiene -- portrait photos routinely carry GPS/location and device EXIF
data that has no reason to leave your machine).
"""
from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageEnhance

from .config import ProcessingConfig


def load_rgb(path: str) -> Image.Image:
    img = Image.open(path)
    img = img.convert("RGB")
    return img


def cover_fit(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Resize+center-crop so img fills exactly target_w x target_h, no distortion."""
    src_w, src_h = img.size
    src_ratio = src_w / src_h
    target_ratio = target_w / target_h

    if src_ratio > target_ratio:
        # source is relatively wider -> match height, crop width
        new_h = target_h
        new_w = round(new_h * src_ratio)
    else:
        new_w = target_w
        new_h = round(new_w / src_ratio)

    img = img.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return img.crop((left, top, left + target_w, top + target_h))


def apply_micro_variation(img: Image.Image, cfg: ProcessingConfig, rng: random.Random) -> Image.Image:
    """Small random crop + gentle brightness/contrast jitter.

    Keeps multiple carousels generated from the same source photo from
    being byte-for-byte identical. This is generic visual variation, not
    a platform-detection workaround -- only use source images you actually
    have the rights to publish.
    """
    w, h = img.size
    crop_pct = rng.uniform(cfg.random_crop_percent_min, cfg.random_crop_percent_max) / 100.0
    crop_w = int(w * crop_pct)
    crop_h = int(h * crop_pct)
    if crop_w or crop_h:
        left = rng.randint(0, crop_w) if crop_w else 0
        top = rng.randint(0, crop_h) if crop_h else 0
        right = w - (crop_w - left)
        bottom = h - (crop_h - top)
        img = img.crop((left, top, right, bottom)).resize((w, h), Image.LANCZOS)

    b_factor = 1.0 + rng.uniform(-cfg.brightness_jitter_percent, cfg.brightness_jitter_percent) / 100.0
    c_factor = 1.0 + rng.uniform(-cfg.contrast_jitter_percent, cfg.contrast_jitter_percent) / 100.0
    img = ImageEnhance.Brightness(img).enhance(b_factor)
    img = ImageEnhance.Contrast(img).enhance(c_factor)
    return img


def prepare_image(path: str, target_w: int, target_h: int, cfg: ProcessingConfig, rng: random.Random) -> Image.Image:
    img = load_rgb(path)
    img = cover_fit(img, target_w, target_h)
    img = apply_micro_variation(img, cfg, rng)
    return img


def save_clean(img: Image.Image, path: str, quality: int = 92) -> None:
    """Save without EXIF/XMP/ICC metadata (Pillow drops it by default unless
    you pass it back in explicitly, so a plain save already strips it)."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(path, format="JPEG", quality=quality, optimize=True)
