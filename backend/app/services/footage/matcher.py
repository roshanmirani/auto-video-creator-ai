"""
Step 4 of the AI workflow: stock footage search + matching.

Aggregates results from all three free providers concurrently, scores them
against the scene's keywords/visual_concept/mood, and returns a ranked list.
The top result is auto-selected; the rest are kept as `footage_candidates`
on the Scene so the user can manually swap clips in the dashboard if desired.

Upgrade path (noted per user's request to keep this simple for now):
To move from keyword overlap scoring to semantic matching, replace
`_score_candidate` with a cosine-similarity comparison between a local
sentence-embedding of `scene.visual_concept` and embeddings of each
candidate's tags/title (e.g. via sentence-transformers, fully offline).
The function signature and pipeline call site would not need to change.
"""
import asyncio

from loguru import logger

from app.core.config import settings
from app.services.ai.scene_detection import DetectedScene
from app.services.footage.mixkit_client import search_mixkit
from app.services.footage.pexels_client import search_pexels
from app.services.footage.pixabay_client import search_pixabay


def _score_candidate(candidate: dict, keywords: list[str], mood: str) -> float:
    tags = {t.lower() for t in candidate.get("tags", [])}
    keyword_set = {k.lower() for k in keywords}

    overlap = len(tags & keyword_set)
    score = overlap * 10.0

    # Prefer higher resolution (HD/4K) clips for a more "professional" look
    height = candidate.get("height") or 0
    if height >= 1080:
        score += 5
    elif height >= 720:
        score += 2

    # Prefer clips not too short / not absurdly long relative to a single scene
    duration = candidate.get("duration_seconds") or 0
    if 3 <= duration <= 25:
        score += 3

    # Slight provider diversity bonus so one provider doesn't dominate every scene
    score += {"pexels": 1.0, "pixabay": 0.8, "mixkit": 0.6}.get(candidate.get("provider"), 0)

    return score


async def find_footage_for_scene(scene: DetectedScene) -> list[dict]:
    """Runs all provider searches concurrently for one scene's visual_concept query."""
    query = scene.visual_concept or " ".join(scene.keywords) or "background"

    results_lists = await asyncio.gather(
        search_pexels(query, per_page=settings.STOCK_RESULTS_PER_SCENE,
                      min_duration=settings.STOCK_MIN_DURATION_SECONDS),
        search_pixabay(query, per_page=settings.STOCK_RESULTS_PER_SCENE,
                        min_duration=settings.STOCK_MIN_DURATION_SECONDS),
        search_mixkit(query, per_page=settings.STOCK_RESULTS_PER_SCENE,
                       min_duration=settings.STOCK_MIN_DURATION_SECONDS),
        return_exceptions=True,
    )

    all_candidates: list[dict] = []
    for result in results_lists:
        if isinstance(result, Exception):
            logger.error(f"Footage provider failed: {result}")
            continue
        all_candidates.extend(result)

    if not all_candidates:
        logger.warning(f"No footage found for scene query '{query}'; will fall back to a generic clip")
        # Fallback: broaden the search to just the first keyword or a generic term
        fallback_query = scene.keywords[0] if scene.keywords else "abstract"
        fallback_results = await asyncio.gather(
            search_pexels(fallback_query, per_page=3),
            search_pixabay(fallback_query, per_page=3),
            search_mixkit(fallback_query, per_page=3),
            return_exceptions=True,
        )
        for result in fallback_results:
            if not isinstance(result, Exception):
                all_candidates.extend(result)

    for candidate in all_candidates:
        candidate["relevance_score"] = _score_candidate(candidate, scene.keywords, scene.mood)

    all_candidates.sort(key=lambda c: c["relevance_score"], reverse=True)

    return all_candidates[: settings.STOCK_RESULTS_PER_SCENE]


async def find_footage_for_all_scenes(scenes: list[DetectedScene]) -> dict[int, list[dict]]:
    """Returns {scene_index: [ranked candidates]} for every detected scene."""
    tasks = [find_footage_for_scene(scene) for scene in scenes]
    results = await asyncio.gather(*tasks)
    return {scene.index: candidates for scene, candidates in zip(scenes, results)}
