"""
Coqui XTTS-v2 wrapper — the primary TTS engine for this platform (per project
config). XTTS-v2 is fully open-source, supports 17 languages out of the box
(en, es, fr, de, it, pt, pl, tr, ru, nl, cs, ar, zh-cn, hu, ko, ja, hi — and
community fine-tunes extend further), and supports zero-shot voice cloning
from a short reference .wav, which is how we offer "male/female" voice
selection per language: each Voice row in the DB points to a reference
sample under XTTS_SPEAKERS_DIR.

This module loads the model once per worker process (expensive) and reuses
it across tasks. Runs on GPU (settings.XTTS_DEVICE='cuda') for production
throughput; falls back to CPU automatically if no GPU is available, with a
warning, since correctness matters more than hard-failing.
"""
import os
from functools import lru_cache

from loguru import logger
from pydub import AudioSegment

from app.core.config import settings


@lru_cache(maxsize=1)
def _get_xtts_model():
    """Lazily loads the XTTS model once per process. Heavy import kept inside
    the function so modules that don't need TTS (e.g. API routes) stay light."""
    import torch
    from TTS.api import TTS

    device = settings.XTTS_DEVICE
    if device == "cuda" and not torch.cuda.is_available():
        logger.warning("XTTS_DEVICE=cuda but no GPU detected; falling back to CPU (will be slower)")
        device = "cpu"

    logger.info(f"Loading XTTS-v2 model on {device}...")
    tts = TTS(settings.XTTS_MODEL_NAME).to(device)
    return tts


def synthesize_xtts(text: str, language_code: str, speaker_wav_path: str, output_path: str) -> dict:
    """
    Synthesizes `text` using the given reference speaker wav (voice clone
    source) in the given language. Returns duration metadata for timeline
    placement downstream.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    # XTTS uses its own language code set; map a few common mismatches
    xtts_lang = {"zh-cn": "zh-cn", "ur": "hi"}.get(language_code, language_code)
    # NOTE: XTTS-v2 does not have native Urdu support as of its public release;
    # Urdu is mapped to Hindi phonemes (closest supported language, shares script
    # family in spoken cadence) as a practical fallback. Operators wanting native
    # Urdu prosody should fine-tune XTTS or fall back to Piper if an Urdu Piper
    # voice model is installed (see tts/piper_engine.py).

    model = _get_xtts_model()
    model.tts_to_file(
        text=text,
        speaker_wav=speaker_wav_path,
        language=xtts_lang,
        file_path=output_path,
    )

    audio = AudioSegment.from_file(output_path)
    duration_seconds = len(audio) / 1000.0

    return {"output_path": output_path, "duration_seconds": duration_seconds, "engine": "xtts"}
