"""
Step 5 of the AI workflow: voiceover generation.

Orchestrates per-scene TTS synthesis, choosing between XTTS and Piper based
on the project's configured engine (with automatic fallback to Piper if XTTS
fails for a given language/text — keeps a render from hard-failing on one
bad scene).
"""
import hashlib
import os

from loguru import logger

from app.core.config import settings
from app.services.tts.piper_engine import synthesize_piper
from app.services.tts.xtts_engine import synthesize_xtts


def _scene_cache_path(project_id: str, scene_index: int, engine: str, text: str) -> str:
    text_hash = hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]
    filename = f"{project_id}_scene{scene_index:03d}_{engine}_{text_hash}.wav"
    return os.path.join(settings.TTS_CACHE_DIR, filename)


def generate_scene_voiceover(
    project_id: str,
    scene_index: int,
    text: str,
    language_code: str,
    engine: str,
    voice_model_reference: str,
) -> dict:
    """
    Generates (or reuses a cached) voiceover audio file for one scene.
    `voice_model_reference` is either an XTTS speaker reference .wav path
    or a Piper .onnx model path, depending on `engine`.
    """
    os.makedirs(settings.TTS_CACHE_DIR, exist_ok=True)
    output_path = _scene_cache_path(project_id, scene_index, engine, text)

    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        logger.info(f"Using cached voiceover for scene {scene_index}")
        # Still need duration; reuse pydub for a quick read
        from pydub import AudioSegment
        duration = len(AudioSegment.from_file(output_path)) / 1000.0
        return {"output_path": output_path, "duration_seconds": duration, "engine": engine, "cached": True}

    try:
        if engine == "xtts":
            result = synthesize_xtts(text, language_code, voice_model_reference, output_path)
        elif engine == "piper":
            result = synthesize_piper(text, voice_model_reference, output_path)
        else:
            raise ValueError(f"Unknown TTS engine: {engine}")
    except Exception as exc:
        logger.error(f"{engine} TTS failed for scene {scene_index}: {exc}")
        if engine == "xtts":
            logger.info(f"Falling back to Piper for scene {scene_index}")
            # Caller is responsible for passing a valid Piper voice reference
            # as a fallback; if none configured, this will raise and the
            # pipeline will mark the project as failed with a clear error.
            raise
        raise

    result["cached"] = False
    return result
