"""Builds the 3 carousel slides on 1080x1920 canvases."""
from __future__ import annotations

import random
from typing import List

from PIL import Image, ImageDraw

from .config import CarouselConfig
from .drawing_utils import draw_badge, draw_outlined_text_block, fit_outlined_text, load_font
from .image_ops import prepare_image


def build_slide1(cfg: CarouselConfig, image_paths: List[str], rng: random.Random) -> Image.Image:
    """Hook slide: 2x2 photo grid + big centered outlined text."""
    w, h = cfg.canvas_width, cfg.canvas_height
    canvas = Image.new("RGB", (w, h))
    cell_w, cell_h = w // 2, h // 2

    positions = [(0, 0), (cell_w, 0), (0, cell_h), (cell_w, cell_h)]
    for path, (x, y) in zip(image_paths, positions):
        tile = prepare_image(path, cell_w, cell_h, cfg.processing, rng)
        canvas.paste(tile, (x, y))

    # thin dividing lines between grid cells, like the viral 2x2 layouts
    draw = ImageDraw.Draw(canvas, "RGBA")
    line_color = (255, 255, 255, 220)
    draw.line([(cell_w, 0), (cell_w, h)], fill=line_color, width=6)
    draw.line([(0, cell_h), (w, cell_h)], fill=line_color, width=6)

    # dark scrim band behind the hook text so it stays legible on any photo
    band_h = int(h * 0.30)
    band_top = h // 2 - band_h // 2
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    odraw.rectangle([0, band_top, w, band_top + band_h], fill=(0, 0, 0, 90))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")

    draw = ImageDraw.Draw(canvas)
    font = fit_outlined_text(
        draw, cfg.slide1.hook_text, cfg.fonts.bold_path,
        max_width=int(w * 0.9), max_height=band_h,
    )
    draw_outlined_text_block(draw, (w // 2, h // 2), cfg.slide1.hook_text, font)

    return canvas


def build_slide2(cfg: CarouselConfig, image_path: str, rng: random.Random) -> Image.Image:
    """Proof slide: single full-bleed clean photo, no overlays."""
    w, h = cfg.canvas_width, cfg.canvas_height
    return prepare_image(image_path, w, h, cfg.processing, rng)


def build_slide3(cfg: CarouselConfig, image_path: str, rng: random.Random) -> Image.Image:
    """Feature/CTA slide: packaging photo + claim badges + buy-now CTA badge."""
    w, h = cfg.canvas_width, cfg.canvas_height
    canvas = prepare_image(image_path, w, h, cfg.processing, rng).convert("RGBA")

    # gentle darken so white badges/text stay readable over busy photos
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 40))
    canvas = Image.alpha_composite(canvas, overlay)

    text_font = load_font(cfg.fonts.regular_path, 34)
    emoji_path = cfg.fonts.emoji_path

    claims = cfg.slide3.claims or ["Qualità Premium"]
    margin = 40
    y = 140
    for i, claim in enumerate(claims):
        # draw once off-canvas to measure the badge, then draw for real at
        # the correct edge (badge width depends on the label's length)
        probe = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        bw, bh = draw_badge(probe, (0, 0), claim, text_font, emoji_path)
        x = margin if i % 2 == 0 else (w - margin - bw)
        draw_badge(canvas, (x, y), claim, text_font, emoji_path)
        y += bh + 26

    # bottom-left CTA badge, visually distinct (bright highlight) with emoji
    cta_font = load_font(cfg.fonts.bold_path, 40)
    from .drawing_utils import TextPart, measure_parts, draw_parts

    draw = ImageDraw.Draw(canvas)
    parts = [
        TextPart(cfg.slide3.cta_text + " ", font=cta_font, fill=(20, 20, 20, 255)),
        TextPart("⬇️🛍️", emoji=True, emoji_font_path=emoji_path, emoji_size=cta_font.size),
    ]
    content_w, content_h = measure_parts(draw, parts)
    pad_x, pad_y = 26, 18
    badge_w, badge_h = content_w + pad_x * 2, content_h + pad_y * 2
    x0, y0 = margin, h - margin - badge_h
    draw.rounded_rectangle(
        [x0, y0, x0 + badge_w, y0 + badge_h], radius=28,
        fill=(255, 214, 51, 255), outline=(20, 20, 20, 255), width=4,
    )
    draw_parts(draw, canvas, (x0 + pad_x, y0 + badge_h // 2), parts, gap=4)

    return canvas.convert("RGB")
