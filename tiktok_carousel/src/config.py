"""Config loading for the carousel generator: JSON file + CLI overrides."""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional


@dataclass
class ProcessingConfig:
    random_crop_percent_min: float = 1.0
    random_crop_percent_max: float = 3.0
    brightness_jitter_percent: float = 2.0
    contrast_jitter_percent: float = 2.0
    strip_exif: bool = True
    seed: Optional[int] = None  # set for reproducible test runs


@dataclass
class FontConfig:
    bold_path: str = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
    regular_path: str = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
    emoji_path: str = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"


@dataclass
class Slide1Config:
    hook_text: str = "MIGLIOR\nPRODOTTO"
    grid_images: list = field(default_factory=list)


@dataclass
class Slide2Config:
    proof_image: str = ""


@dataclass
class Slide3Config:
    packaging_image: str = ""
    claims: list = field(default_factory=list)  # list[str], checkmark is added automatically
    cta_text: str = "Compra qua"


@dataclass
class ImageSourceConfig:
    # "local"  -> read files listed directly in slideN config
    # "unsplash" -> fetch via the official Unsplash API (needs api_key), licensed use only
    provider: str = "local"
    api_key: str = ""
    query: str = ""


@dataclass
class CarouselConfig:
    product_name: str = "Prodotto"
    output_dir: str = "output"
    canvas_width: int = 1080
    canvas_height: int = 1920
    slide1: Slide1Config = field(default_factory=Slide1Config)
    slide2: Slide2Config = field(default_factory=Slide2Config)
    slide3: Slide3Config = field(default_factory=Slide3Config)
    processing: ProcessingConfig = field(default_factory=ProcessingConfig)
    fonts: FontConfig = field(default_factory=FontConfig)
    image_source: ImageSourceConfig = field(default_factory=ImageSourceConfig)

    @classmethod
    def from_json(cls, path: str | Path) -> "CarouselConfig":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict) -> "CarouselConfig":
        cfg = cls()
        cfg.product_name = data.get("product_name", cfg.product_name)
        cfg.output_dir = data.get("output_dir", cfg.output_dir)
        canvas = data.get("canvas", {})
        cfg.canvas_width = canvas.get("width", cfg.canvas_width)
        cfg.canvas_height = canvas.get("height", cfg.canvas_height)

        s1 = data.get("slide1", {})
        cfg.slide1 = Slide1Config(
            hook_text=s1.get("hook_text", cfg.slide1.hook_text),
            grid_images=s1.get("grid_images", []),
        )

        s2 = data.get("slide2", {})
        cfg.slide2 = Slide2Config(proof_image=s2.get("proof_image", ""))

        s3 = data.get("slide3", {})
        cfg.slide3 = Slide3Config(
            packaging_image=s3.get("packaging_image", ""),
            claims=s3.get("claims", []),
            cta_text=s3.get("cta_text", cfg.slide3.cta_text),
        )

        proc = data.get("processing", {})
        crop_range = proc.get("random_crop_percent", [1, 3])
        cfg.processing = ProcessingConfig(
            random_crop_percent_min=crop_range[0],
            random_crop_percent_max=crop_range[1],
            brightness_jitter_percent=proc.get("brightness_jitter_percent", 2.0),
            contrast_jitter_percent=proc.get("contrast_jitter_percent", 2.0),
            strip_exif=proc.get("strip_exif", True),
            seed=proc.get("seed"),
        )

        fonts = data.get("font", {})
        cfg.fonts = FontConfig(
            bold_path=fonts.get("bold_path", cfg.fonts.bold_path),
            regular_path=fonts.get("regular_path", cfg.fonts.regular_path),
            emoji_path=fonts.get("emoji_path", cfg.fonts.emoji_path),
        )

        src = data.get("image_source", {})
        cfg.image_source = ImageSourceConfig(
            provider=src.get("provider", "local"),
            api_key=src.get("api_key", ""),
            query=src.get("query", cfg.product_name),
        )
        return cfg

    def to_json(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
