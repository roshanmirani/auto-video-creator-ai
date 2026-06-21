"""
Step 6 of the AI workflow: auto subtitles.

Uses faster-whisper to force-align the generated voiceover audio and produce
word-level timestamps (rather than trusting TTS timing estimates), which is
what enables accurate word-by-word burned captions. faster-whisper is
open-source/free and runs efficiently on both GPU and CPU (int8).
"""
import os
from functools import lru_cache

from loguru import logger

from app.core.config import settings


@lru_cache(maxsize=1)
def _get_whisper_model():
    from faster_whisper import WhisperModel

    device = settings.WHISPER_DEVICE
    compute_type = settings.WHISPER_COMPUTE_TYPE

    try:
        model = WhisperModel(settings.WHISPER_MODEL_SIZE, device=device, compute_type=compute_type)
    except Exception as exc:
        logger.warning(f"Failed to load Whisper on {device} ({exc}); falling back to CPU/int8")
        model = WhisperModel(settings.WHISPER_MODEL_SIZE, device="cpu", compute_type="int8")

    return model


def transcribe_word_timestamps(audio_path: str, language_code: str | None = None) -> list[dict]:
    """
    Returns word-level timestamps: [{"word": str, "start": float, "end": float}, ...]
    relative to the start of `audio_path`.
    """
    model = _get_whisper_model()

    # Whisper's language codes mostly align with ISO 639-1; pass through what we have.
    segments, _info = model.transcribe(
        audio_path,
        language=language_code if language_code != "unknown" else None,
        word_timestamps=True,
        vad_filter=True,
    )

    words = []
    for segment in segments:
        if not segment.words:
            continue
        for w in segment.words:
            words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})

    return words


def build_scene_subtitle_words(scene_audio_path: str, scene_text: str, language_code: str) -> list[dict]:
    """
    Entry point used by the Celery pipeline for one scene's voiceover file.
    Falls back to an even time-split across words (using scene audio duration)
    if Whisper transcription yields nothing usable (e.g. very short clips).
    """
    try:
        words = transcribe_word_timestamps(scene_audio_path, language_code)
        if words:
            return words
    except Exception as exc:
        logger.error(f"Whisper transcription failed for {scene_audio_path}: {exc}")

    # Fallback: evenly distribute scene_text words across the known audio duration
    from pydub import AudioSegment
    duration = len(AudioSegment.from_file(scene_audio_path)) / 1000.0
    raw_words = scene_text.split()
    if not raw_words:
        return []

    per_word = duration / len(raw_words)
    words = []
    for i, w in enumerate(raw_words):
        words.append({
            "word": w,
            "start": round(i * per_word, 3),
            "end": round((i + 1) * per_word, 3),
        })
    return words
