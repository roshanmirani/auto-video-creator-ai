"""
Pixabay Video API client.
Docs: https://pixabay.com/api/docs/#api_search_videos
Free tier: requires an API key (free signup), free for commercial/non-commercial use.
"""
import httpx
from loguru import logger

from app.core.config import settings

PIXABAY_BASE_URL = "https://pixabay.com/api/videos/"


async def search_pixabay(query: str, per_page: int = 6, min_duration: float = 3.0) -> list[dict]:
    if not settings.PIXABAY_API_KEY:
        logger.warning("PIXABAY_API_KEY not configured; skipping Pixabay search")
        return []

    params = {
        "key": settings.PIXABAY_API_KEY,
        "q": query,
        "per_page": max(per_page, 3),  # Pixabay requires per_page >= 3
        "video_type": "film",
        "safesearch": "true",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(PIXABAY_BASE_URL, params=params)
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPError as exc:
        logger.error(f"Pixabay API error for query '{query}': {exc}")
        return []

    results = []
    for hit in data.get("hits", []):
        duration = hit.get("duration", 0)
        if duration < min_duration:
            continue

        videos = hit.get("videos", {})
        # Prefer "large" (1080p-ish) then "medium" then whatever's available
        chosen = videos.get("large") or videos.get("medium") or videos.get("small")
        if not chosen or not chosen.get("url"):
            continue

        results.append({
            "provider": "pixabay",
            "provider_asset_id": str(hit["id"]),
            "source_url": hit.get("pageURL", ""),
            "download_url": chosen["url"],
            "width": chosen.get("width"),
            "height": chosen.get("height"),
            "duration_seconds": duration,
            "tags": [t.strip() for t in hit.get("tags", "").split(",") if t.strip()],
            "thumbnail_url": videos.get("tiny", {}).get("thumbnail", ""),
        })

    return results
