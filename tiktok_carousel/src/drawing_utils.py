"""Pillow drawing helpers: outlined hook text, rounded badges with a real
color-emoji checkmark, and small text-measurement utilities.

Note on emoji: NotoColorEmoji ships a single fixed bitmap "strike" (its
glyphs only exist baked at one native pixel size), so it can't be loaded
with ImageFont.truetype() at an arbitrary size like a normal font. Instead
we render each emoji once at its native size and rescale the resulting
bitmap image to whatever height the surrounding text needs.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

Color = Tuple[int, int, int, int]

EMOJI_NATIVE_SIZE = 109
_emoji_font_cache: dict[str, ImageFont.FreeTypeFont] = {}
_emoji_glyph_cache: dict[tuple, Image.Image] = {}


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def _emoji_font(path: str) -> ImageFont.FreeTypeFont:
    if path not in _emoji_font_cache:
        _emoji_font_cache[path] = ImageFont.truetype(path, EMOJI_NATIVE_SIZE)
    return _emoji_font_cache[path]


def render_emoji_image(text: str, target_height: int, font_path: str) -> Image.Image:
    """Rasterizes `text` (one or more emoji) with the color-emoji font and
    returns an RGBA glyph image scaled to `target_height` pixels tall."""
    key = (text, target_height, font_path)
    if key in _emoji_glyph_cache:
        return _emoji_glyph_cache[key]

    font = _emoji_font(font_path)
    pad = 10
    canvas_size = EMOJI_NATIVE_SIZE * max(1, len(text)) + pad * 2
    tmp = Image.new("RGBA", (canvas_size, EMOJI_NATIVE_SIZE + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    d.text((pad, pad), text, font=font, embedded_color=True)

    bbox = tmp.getbbox()
    if bbox is None:
        glyph = Image.new("RGBA", (target_height, target_height), (0, 0, 0, 0))
    else:
        glyph = tmp.crop(bbox)
        w, h = glyph.size
        new_w = max(1, round(w * target_height / h))
        glyph = glyph.resize((new_w, target_height), Image.LANCZOS)

    _emoji_glyph_cache[key] = glyph
    return glyph


# ---------------------------------------------------------------------------
# Mixed regular-text + color-emoji runs (one font can't hold both, so we
# lay glyphs out manually, part by part, sharing one baseline).
# ---------------------------------------------------------------------------

@dataclass
class TextPart:
    text: str
    font: Optional[ImageFont.FreeTypeFont] = None
    fill: Color = (0, 0, 0, 255)
    emoji: bool = False
    emoji_font_path: Optional[str] = None
    emoji_size: Optional[int] = None  # target pixel height, defaults to a sibling font's size


def _part_size(p: TextPart, draw: ImageDraw.ImageDraw) -> Tuple[int, int]:
    if p.emoji:
        glyph = render_emoji_image(p.text, p.emoji_size or 32, p.emoji_font_path)
        return glyph.size
    w = draw.textlength(p.text, font=p.font)
    bbox = p.font.getbbox(p.text)
    h = (bbox[3] - bbox[1]) if bbox else p.font.size
    return int(w), int(h)


def measure_parts(draw: ImageDraw.ImageDraw, parts: List[TextPart]) -> Tuple[int, int]:
    total_w = 0
    max_h = 0
    for p in parts:
        w, h = _part_size(p, draw)
        total_w += w
        max_h = max(max_h, h)
    return total_w, max_h


def draw_parts(draw: ImageDraw.ImageDraw, image: Image.Image, xy: Tuple[int, int], parts: List[TextPart], gap: int = 0) -> int:
    """Draw parts left-to-right, vertically centered on xy[1]. Returns total width drawn.

    `image` must be the same Image `draw` was created from -- emoji glyphs are
    pasted directly (with alpha) rather than drawn via ImageDraw.text.
    """
    x, y_center = xy
    cursor = x
    for i, p in enumerate(parts):
        w, h = _part_size(p, draw)
        top = y_center - h // 2
        if p.emoji:
            glyph = render_emoji_image(p.text, p.emoji_size or 32, p.emoji_font_path)
            image.paste(glyph, (int(cursor), int(top)), glyph)
        else:
            bbox = p.font.getbbox(p.text)
            text_top = y_center - h // 2 - (bbox[1] if bbox else 0)
            draw.text((cursor, text_top), p.text, font=p.font, fill=p.fill)
        cursor += w
        if i < len(parts) - 1:
            cursor += gap
    return cursor - x


# ---------------------------------------------------------------------------
# Slide 1 hook text: big centered white text, thick black outline, auto-fit.
# ---------------------------------------------------------------------------

def fit_outlined_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_path: str,
    max_width: int,
    max_height: int,
    start_size: int = 160,
    min_size: int = 48,
) -> ImageFont.FreeTypeFont:
    """Shrink the font until every line of `text` fits within max_width and
    the whole block fits within max_height."""
    size = start_size
    while size > min_size:
        font = load_font(font_path, size)
        lines = text.split("\n")
        widths = [draw.textlength(line, font=font) for line in lines]
        line_h = font.getbbox("Ag")[3] + size // 4
        total_h = line_h * len(lines)
        if max(widths, default=0) <= max_width and total_h <= max_height:
            return font
        size -= 4
    return load_font(font_path, min_size)


def draw_outlined_text_block(
    draw: ImageDraw.ImageDraw,
    center_xy: Tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: Color = (255, 255, 255, 255),
    stroke_fill: Color = (0, 0, 0, 255),
    stroke_ratio: float = 0.09,
) -> None:
    cx, cy = center_xy
    lines = text.split("\n")
    stroke_w = max(2, int(font.size * stroke_ratio))
    line_h = font.getbbox("Ag")[3] + font.size // 4
    total_h = line_h * len(lines)
    y = cy - total_h // 2
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font, stroke_width=stroke_w)
        w = bbox[2] - bbox[0]
        x = cx - w / 2
        draw.text(
            (x, y), line, font=font, fill=fill,
            stroke_width=stroke_w, stroke_fill=stroke_fill,
        )
        y += line_h


# ---------------------------------------------------------------------------
# Slide 3 badges: white rounded rect, thin black border, black text,
# leading green-checkmark emoji.
# ---------------------------------------------------------------------------

def draw_badge(
    img: Image.Image,
    top_left: Tuple[int, int],
    label: str,
    text_font: ImageFont.FreeTypeFont,
    emoji_font_path: Optional[str],
    leading_emoji: str = "✅",  # checkmark
    fill: Color = (255, 255, 255, 255),
    border: Color = (20, 20, 20, 255),
    text_color: Color = (20, 20, 20, 255),
    border_width: int = 3,
    pad_x: int = 18,
    pad_y: int = 12,
    gap: int = 8,
    radius: int = 22,
) -> Tuple[int, int]:
    """Draws a rounded badge onto img and returns its (width, height)."""
    draw = ImageDraw.Draw(img)

    parts = []
    if leading_emoji and emoji_font_path:
        parts.append(TextPart(leading_emoji, emoji=True, emoji_font_path=emoji_font_path, emoji_size=text_font.size))
    parts.append(TextPart(label, font=text_font, fill=text_color))

    content_w, content_h = measure_parts(draw, parts)
    if len(parts) > 1:
        content_w += gap

    badge_w = content_w + pad_x * 2
    badge_h = content_h + pad_y * 2

    x0, y0 = top_left
    x1, y1 = x0 + badge_w, y0 + badge_h

    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill, outline=border, width=border_width)
    draw_parts(draw, img, (x0 + pad_x, y0 + badge_h // 2), parts, gap=gap)

    return badge_w, badge_h
