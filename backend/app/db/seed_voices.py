"""
Seeds the `voices` table with a default catalog of XTTS and Piper voices.

XTTS voices: model_reference points to a reference speaker .wav used for
zero-shot voice cloning (these are short, license-free recordings the
operator places under XTTS_SPEAKERS_DIR — e.g. 6-10 seconds of clean
single-speaker speech per voice/gender/language combo).

Piper voices: model_reference points to a downloaded .onnx model file
(get official models from https://github.com/rhasspy/piper/blob/master/VOICES.md,
all free/open-source, Apache/MIT licensed) placed under PIPER_VOICES_DIR.

Run with:
  python -m app.db.seed_voices
"""
import asyncio
import os

from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models.voice import Voice

# (name, engine, language_code, gender, model_reference_relative_filename)
DEFAULT_VOICES = [
    # ---- XTTS (primary engine) ----
    ("Sara (English, Female)", "xtts", "en", "female", "default_female.wav"),
    ("James (English, Male)", "xtts", "en", "male", "default_male.wav"),
    ("Ayesha (Urdu, Female)", "xtts", "ur", "female", "urdu_female.wav"),
    ("Ahmed (Urdu, Male)", "xtts", "ur", "male", "urdu_male.wav"),
    ("Priya (Hindi, Female)", "xtts", "hi", "female", "hindi_female.wav"),
    ("Raj (Hindi, Male)", "xtts", "hi", "male", "hindi_male.wav"),
    ("Layla (Arabic, Female)", "xtts", "ar", "female", "arabic_female.wav"),
    ("Omar (Arabic, Male)", "xtts", "ar", "male", "arabic_male.wav"),
    ("Sofia (Spanish, Female)", "xtts", "es", "female", "spanish_female.wav"),
    ("Carlos (Spanish, Male)", "xtts", "es", "male", "spanish_male.wav"),
    ("Camille (French, Female)", "xtts", "fr", "female", "french_female.wav"),
    ("Hugo (French, Male)", "xtts", "fr", "male", "french_male.wav"),
    ("Greta (German, Female)", "xtts", "de", "female", "german_female.wav"),
    ("Lukas (German, Male)", "xtts", "de", "male", "german_male.wav"),
    ("Mai (Vietnamese, Female)", "xtts", "vi", "female", "vietnamese_female.wav"),
    ("Minh (Vietnamese, Male)", "xtts", "vi", "male", "vietnamese_male.wav"),
    ("Jisoo (Korean, Female)", "xtts", "ko", "female", "korean_female.wav"),
    ("Minho (Korean, Male)", "xtts", "ko", "male", "korean_male.wav"),
    # ---- Piper (lightweight CPU fallback) ----
    ("Piper English Female (fast)", "piper", "en", "female", "en_US-amy-medium.onnx"),
    ("Piper English Male (fast)", "piper", "en", "male", "en_US-ryan-medium.onnx"),
]


async def seed_voices():
    async with AsyncSessionLocal() as db:
        for name, engine, lang, gender, filename in DEFAULT_VOICES:
            base_dir = settings.XTTS_SPEAKERS_DIR if engine == "xtts" else settings.PIPER_VOICES_DIR
            model_reference = os.path.join(base_dir, filename)

            voice = Voice(
                name=name,
                engine=engine,
                language_code=lang,
                gender=gender,
                model_reference=model_reference,
                is_active=True,
            )
            db.add(voice)
        await db.commit()
    print(f"Seeded {len(DEFAULT_VOICES)} voices.")
    print(
        "NOTE: place the corresponding reference .wav (XTTS) / .onnx (Piper) "
        "files under XTTS_SPEAKERS_DIR / PIPER_VOICES_DIR before generating "
        "videos with these voices — see docs/VOICE_SETUP.md."
    )


if __name__ == "__main__":
    asyncio.run(seed_voices())
