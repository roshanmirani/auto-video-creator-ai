"""
Downloads and locally caches a selected footage clip so the renderer (FFmpeg)
can work against local files rather than re-streaming from the provider on
every render, and so repeated projects reusing the same clip don't re-download it.
"""
import hashlib
import os

import httpx
from loguru import logger

from app.core.config import settings


def _cache_filename(provider: str, provider_asset_id: str, download_url: str) -> str:
    url_hash = hashlib.sha1(download_url.encode("utf-8")).hexdigest()[:10]
    return f"{provider}_{provider_asset_id}_{url_hash}.mp4"


async def download_and_cache_footage(provider: str, provider_asset_id: str, download_url: str) -> str:
    """Returns the local filesystem path to the cached clip, downloading it if necessary."""
    os.makedirs(settings.FOOTAGE_CACHE_DIR, exist_ok=True)
    filename = _cache_filename(provider, provider_asset_id, download_url)
    local_path = os.path.join(settings.FOOTAGE_CACHE_DIR, filename)

    if os.path.exists(local_path) and os.path.getsize(local_path) > 0:
        return local_path

    logger.info(f"Downloading footage clip from {provider}: {download_url}")
    async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
        async with client.stream("GET", download_url) as response:
            response.raise_for_status()
            tmp_path = local_path + ".part"
            with open(tmp_path, "wb") as f:
                async for chunk in response.aiter_bytes(chunk_size=1024 * 256):
                    f.write(chunk)
            os.rename(tmp_path, local_path)

    return local_path
