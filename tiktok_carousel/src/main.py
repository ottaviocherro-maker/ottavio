"""CLI entrypoint: python -m src.main --config config/config.json [overrides]"""
from __future__ import annotations

import argparse
import random
import re
from pathlib import Path

from .config import CarouselConfig
from .image_ops import save_clean
from .image_source import ImageSourceError, resolve_images
from .slides import build_slide1, build_slide2, build_slide3


def slugify(text: str) -> str:
    text = re.sub(r"[^\w\s-]", "", text.lower()).strip()
    return re.sub(r"[\s_-]+", "_", text) or "prodotto"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Genera un carosello TikTok Shop (3 slide, 1080x1920).")
    p.add_argument("--config", default="config/config.json", help="Path al file config.json")
    p.add_argument("--product-name", default=None)
    p.add_argument("--hook-text", default=None, help="Testo slide 1, usa \\n per andare a capo")
    p.add_argument("--claims", default=None, help="Claim slide 3 separati da virgola")
    p.add_argument("--cta-text", default=None)
    p.add_argument("--output-dir", default=None)
    p.add_argument("--seed", type=int, default=None, help="Seed per risultati riproducibili")
    return p.parse_args()


def apply_overrides(cfg: CarouselConfig, args: argparse.Namespace) -> CarouselConfig:
    if args.product_name:
        cfg.product_name = args.product_name
    if args.hook_text:
        cfg.slide1.hook_text = args.hook_text.replace("\\n", "\n")
    if args.claims:
        cfg.slide3.claims = [c.strip() for c in args.claims.split(",") if c.strip()]
    if args.cta_text:
        cfg.slide3.cta_text = args.cta_text
    if args.output_dir:
        cfg.output_dir = args.output_dir
    if args.seed is not None:
        cfg.processing.seed = args.seed
    return cfg


def run(cfg: CarouselConfig) -> list[str]:
    rng = random.Random(cfg.processing.seed)

    slide1_images = resolve_images(cfg.image_source, cfg.slide1.grid_images, count=4)
    if len(slide1_images) < 4:
        raise ImageSourceError(f"Servono 4 immagini per la griglia slide 1, trovate {len(slide1_images)}.")

    slide2_images = resolve_images(cfg.image_source, [cfg.slide2.proof_image] if cfg.slide2.proof_image else [], count=1)
    slide3_images = resolve_images(cfg.image_source, [cfg.slide3.packaging_image] if cfg.slide3.packaging_image else [], count=1)

    s1 = build_slide1(cfg, slide1_images[:4], rng)
    s2 = build_slide2(cfg, slide2_images[0], rng)
    s3 = build_slide3(cfg, slide3_images[0], rng)

    out_dir = Path(cfg.output_dir)
    slug = slugify(cfg.product_name)
    paths = [
        str(out_dir / f"{slug}_slide1_hook.jpg"),
        str(out_dir / f"{slug}_slide2_proof.jpg"),
        str(out_dir / f"{slug}_slide3_cta.jpg"),
    ]
    for img, path in zip([s1, s2, s3], paths):
        save_clean(img, path)

    return paths


def main() -> None:
    args = parse_args()
    cfg = CarouselConfig.from_json(args.config)
    cfg = apply_overrides(cfg, args)
    paths = run(cfg)
    print("Carosello generato:")
    for p in paths:
        print(f"  - {p}")


if __name__ == "__main__":
    main()
