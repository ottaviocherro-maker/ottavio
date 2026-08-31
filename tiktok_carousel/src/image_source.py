"""Image sourcing.

Only two providers are supported on purpose:

- "local": you point the config at your own product/result photos
  (the right choice for affiliate content: real photos of what you're
  actually selling).
- "unsplash": fetches through the official Unsplash API using your own
  API key. That's a licensed source (Unsplash License permits this kind
  of use) as opposed to scraping Pinterest/Google Images results, which
  are someone else's copyrighted photos with no license to repost them
  as your own marketing content. Scraping is intentionally not
  implemented here.

Both providers just return a list of local file paths that the rest of
the pipeline (image_ops / slides) works on.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import List

import requests

from .config import ImageSourceConfig

UNSPLASH_API_URL = "https://api.unsplash.com/photos/random"


class ImageSourceError(RuntimeError):
    pass


def _cache_path(cache_dir: Path, url: str) -> Path:
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    return cache_dir / f"unsplash_{digest}.jpg"


def fetch_unsplash_images(query: str, count: int, api_key: str, cache_dir: str = "assets/cache") -> List[str]:
    """Download `count` licensed photos from the official Unsplash API for `query`.

    Requires a free API key from https://unsplash.com/developers.
    """
    if not api_key:
        raise ImageSourceError(
            "Nessuna Unsplash API key configurata (image_source.api_key). "
            "Registrane una gratuita su https://unsplash.com/developers "
            "oppure usa image_source.provider = 'local' con foto tue."
        )

    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)

    paths: List[str] = []
    headers = {"Authorization": f"Client-ID {api_key}"}
    params = {"query": query, "count": count, "orientation": "portrait"}

    resp = requests.get(UNSPLASH_API_URL, headers=headers, params=params, timeout=20)
    if resp.status_code != 200:
        raise ImageSourceError(f"Unsplash API error {resp.status_code}: {resp.text[:200]}")

    for item in resp.json():
        img_url = item["urls"]["regular"]
        dest = _cache_path(cache, img_url)
        if not dest.exists():
            img_resp = requests.get(img_url, timeout=20)
            img_resp.raise_for_status()
            dest.write_bytes(img_resp.content)
        paths.append(str(dest))

    if len(paths) < count:
        raise ImageSourceError(
            f"Unsplash ha restituito solo {len(paths)} immagini su {count} richieste per '{query}'."
        )
    return paths


def resolve_local_images(paths: List[str]) -> List[str]:
    missing = [p for p in paths if not Path(p).is_file()]
    if missing:
        raise ImageSourceError(f"Immagini locali non trovate: {missing}")
    return paths


def resolve_images(config: ImageSourceConfig, explicit_paths: List[str], count: int) -> List[str]:
    """Return a list of local file paths ready for processing.

    If explicit_paths are given in the slide config they always win (they're
    assumed to be your own photos). Otherwise, for provider == 'unsplash',
    fetch `count` fresh photos for image_source.query.
    """
    if explicit_paths:
        return resolve_local_images(explicit_paths)

    if config.provider == "unsplash":
        return fetch_unsplash_images(config.query, count, config.api_key)

    raise ImageSourceError(
        "Nessuna immagine specificata: fornisci i path locali nella slide "
        "oppure imposta image_source.provider = 'unsplash' con una api_key valida."
    )
