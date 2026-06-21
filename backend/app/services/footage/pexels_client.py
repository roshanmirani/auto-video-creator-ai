"""
Pexels Video API client.
Docs: https://www.pexels.com/api/documentation/#videos-search
Free tier: requires an API key (free signup), generous rate limits, no cost.
"""
import httpx
from loguru import logger

from app.core.config import settings

PEXELS_BASE_URL = "https://api.pexels.com/videos/search"


async def search_pexels(query: str, per_page: int = 6, min_duration: float = 3.0) -> list[dict]:
    if not settings.PEXELS_API_KEY:
        logger.warning("PEXELS_API_KEY not configured; skipping Pexels search")
        return []

    headers = {"Authorization": settings.PEXELS_API_KEY}
    params = {"query": query, "per_page": per_page, "orientation": "landscape"}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(PEXELS_BASE_URL, headers=headers, params=params)
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPError as exc:
        logger.error(f"Pexels API error for query '{query}': {exc}")
        return []

    results = []
    for video in data.get("videos", []):
        duration = video.get("duration", 0)
        if duration < min_duration:
            continue

        # Pick the best quality HD file (prefer 1080p, fallback to highest available)
        video_files = sorted(
            video.get("video_files", []),
            key=lambda f: (f.get("width") or 0),
            reverse=True,
        )
        hd_file = next((f for f in video_files if (f.get("height") or 0) >= 720), None)
        chosen_file = hd_file or (video_files[0] if video_files else None)
        if not chosen_file:
            continue

        results.append({
            "provider": "pexels",
            "provider_asset_id": str(video["id"]),
            "source_url": video.get("url", ""),
            "download_url": chosen_file["link"],
            "width": chosen_file.get("width"),
            "height": chosen_file.get("height"),
            "duration_seconds": duration,
            "tags": query.split(),
            "thumbnail_url": video.get("image", ""),
        })

    return results
