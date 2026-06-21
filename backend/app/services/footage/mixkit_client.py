"""
Mixkit does not provide an official search API, so this client works against
a locally maintained catalog JSON (storage/mixkit_catalog.json) that the
operator curates/updates periodically — e.g. by exporting direct .mp4 links
of Mixkit's free clips (all royalty-free, no attribution required) into
categories. This keeps the integration 100% free and ToS-compliant (no
scraping at request time).

Catalog format:
[
  {
    "id": "mixkit-001",
    "tags": ["ocean", "water", "waves", "nature"],
    "download_url": "https://assets.mixkit.co/videos/.../mp4/preview.mp4",
    "width": 1920, "height": 1080, "duration_seconds": 12.0,
    "thumbnail_url": "https://assets.mixkit.co/videos/.../thumb.jpg"
  },
  ...
]

To extend coverage, add more entries to the catalog file — no code changes
needed.
"""
import json
import os
from functools import lru_cache

from loguru import logger

CATALOG_PATH = os.environ.get("MIXKIT_CATALOG_PATH", "/app/assets/mixkit_catalog.json")


@lru_cache(maxsize=1)
def _load_catalog() -> list[dict]:
    if not os.path.exists(CATALOG_PATH):
        logger.warning(f"Mixkit catalog not found at {CATALOG_PATH}; Mixkit search will return no results")
        return []
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _score_overlap(query_tokens: set[str], clip_tags: list[str]) -> int:
    clip_tokens = {t.lower() for t in clip_tags}
    return len(query_tokens & clip_tokens)


async def search_mixkit(query: str, per_page: int = 6, min_duration: float = 3.0) -> list[dict]:
    catalog = _load_catalog()
    if not catalog:
        return []

    query_tokens = {t.lower() for t in query.split()}

    scored = []
    for clip in catalog:
        if (clip.get("duration_seconds") or 0) < min_duration:
            continue
        score = _score_overlap(query_tokens, clip.get("tags", []))
        if score > 0:
            scored.append((score, clip))

    scored.sort(key=lambda pair: pair[0], reverse=True)

    results = []
    for _, clip in scored[:per_page]:
        results.append({
            "provider": "mixkit",
            "provider_asset_id": clip["id"],
            "source_url": clip.get("download_url", ""),
            "download_url": clip["download_url"],
            "width": clip.get("width"),
            "height": clip.get("height"),
            "duration_seconds": clip.get("duration_seconds"),
            "tags": clip.get("tags", []),
            "thumbnail_url": clip.get("thumbnail_url", ""),
        })

    return results
