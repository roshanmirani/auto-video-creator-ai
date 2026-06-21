"""
Step 2 of the AI workflow: analyze the raw pasted script.

This module is intentionally dependency-light (langdetect only) so it runs
fast on CPU as the very first pipeline stage, before any GPU-heavy work
(XTTS, Whisper) is scheduled.
"""
import re

from langdetect import DetectorFactory, LangDetectException, detect

# Make langdetect deterministic across runs
DetectorFactory.seed = 0

# Map langdetect ISO codes -> human friendly labels used in the UI / prompts
LANGUAGE_LABELS = {
    "en": "English",
    "ur": "Urdu",
    "hi": "Hindi",
    "ar": "Arabic",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "bn": "Bengali",
    "vi": "Vietnamese",
    "ko": "Korean",
    "tr": "Turkish",
    "fa": "Persian",
    "ru": "Russian",
    "pt": "Portuguese",
    "id": "Indonesian",
    "zh-cn": "Chinese",
    "ja": "Japanese",
}

# RTL languages need special handling in subtitle rendering (text shaping/direction)
RTL_LANGUAGES = {"ur", "ar", "fa", "he"}


def clean_script(raw_script: str) -> str:
    """Normalize whitespace, strip stray markdown/formatting artifacts a user might paste in."""
    text = raw_script.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Strip common markdown leftovers (bold/italic markers, heading hashes)
    text = re.sub(r"[*_#`]{1,3}", "", text)
    return text.strip()


def detect_language(text: str) -> str:
    """Returns an ISO 639-1-ish code (langdetect format). Falls back to 'en' on failure."""
    try:
        sample = text[:2000]  # detection is reliable on a sample; keeps it fast on huge scripts
        code = detect(sample)
        return code
    except LangDetectException:
        return "en"


def is_rtl(language_code: str) -> bool:
    return language_code.split("-")[0] in RTL_LANGUAGES


def language_label(language_code: str) -> str:
    return LANGUAGE_LABELS.get(language_code, language_code.upper())


def analyze_script(raw_script: str) -> dict:
    """
    Entry point used by the Celery task. Returns cleaned text + detected language
    metadata that downstream stages (scene detection, TTS engine/voice defaults,
    subtitle direction) all depend on.
    """
    cleaned = clean_script(raw_script)
    lang_code = detect_language(cleaned)
    return {
        "cleaned_script": cleaned,
        "language_code": lang_code,
        "language_label": language_label(lang_code),
        "is_rtl": is_rtl(lang_code),
        "word_count": len(cleaned.split()),
        "char_count": len(cleaned),
    }
