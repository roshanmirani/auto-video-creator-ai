"""
Step 3 of the AI workflow: scene detection.

Splits the cleaned script into "scenes" — short visual beats that each map to
one stock footage clip + one voiceover segment. This uses rule-based NLP
(sentence segmentation + punctuation/pause heuristics + keyword extraction)
rather than calling a paid LLM API, in line with the "free & open-source only"
cost-optimization requirement.

Design notes:
- A scene boundary is created at: paragraph breaks, every N sentences (so a
  single scene doesn't run too long for one footage clip), and at strong
  punctuation (. ! ? ؟ ۔ are language-aware).
- Keyword extraction uses simple stopword-filtered noun-ish token frequency
  plus a small heuristic mood/effect classifier. This is deliberately simple
  and replaceable later with a local embedding model if richer semantic
  matching is desired (see footage/matcher.py docstring for the upgrade path).
"""
import re
from dataclasses import dataclass, field

# Sentence terminators across supported languages (Urdu uses ۔ Arabic uses ؟)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?؟۔。])\s+")

# Minimal multilingual stopword set; extend per-language as needed.
STOPWORDS = {
    "en": {"the", "a", "an", "is", "are", "was", "were", "of", "in", "on", "at", "to", "and", "but", "or",
           "this", "that", "it", "he", "she", "they", "we", "you", "i", "with", "for", "as", "be", "by"},
    "ur": {"اور", "کے", "کی", "کا", "میں", "سے", "پر", "یہ", "وہ", "ہے", "ہیں", "تھا", "تھی", "نے", "کو"},
    "hi": {"और", "के", "की", "का", "में", "से", "पर", "यह", "वह", "है", "हैं", "था", "थी", "ने", "को"},
    "ar": {"و", "في", "من", "على", "إلى", "هذا", "هذه", "كان", "كانت", "أن", "التي", "الذي"},
    "es": {"el", "la", "de", "que", "y", "en", "un", "una", "los", "las", "es", "por", "con", "para"},
    "fr": {"le", "la", "de", "et", "un", "une", "les", "des", "est", "en", "pour", "avec", "que"},
    "de": {"der", "die", "das", "und", "ist", "ein", "eine", "in", "zu", "mit", "von", "den", "für"},
}

MOOD_KEYWORDS = {
    "tense": {"war", "danger", "threat", "attack", "crisis", "fear", "battle", "conflict", "جنگ", "خطرہ", "بحران"},
    "dramatic": {"suddenly", "shocking", "revealed", "secret", "betrayal", "اچانک", "راز"},
    "calm": {"peaceful", "quiet", "gentle", "calm", "morning", "nature", "sukoon", "amn"},
    "informative": {"according", "research", "study", "data", "report", "analysis", "تحقیق", "رپورٹ"},
    "horror": {"ghost", "dark", "scream", "blood", "haunted", "creepy", "shadow", "بھوت", "خوفناک"},
    "emotional": {"family", "love", "tears", "loss", "memory", "heart", "محبت", "آنسو"},
}

EFFECT_BY_MOOD = {
    "tense": "zoom_in",
    "dramatic": "zoom_in",
    "calm": "pan",
    "informative": "static",
    "horror": "zoom_in",
    "emotional": "zoom_out",
}

# Words to drop from keyword extraction regardless of language (numbers, single chars)
TOKEN_RE = re.compile(r"[\w\u0600-\u06FF\u0900-\u097F]+", re.UNICODE)


@dataclass
class DetectedScene:
    index: int
    text: str
    keywords: list[str] = field(default_factory=list)
    visual_concept: str = ""
    mood: str = "informative"
    suggested_effect: str = "static"
    estimated_word_count: int = 0


def _split_sentences(text: str) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    sentences: list[str] = []
    for para in paragraphs:
        parts = [s.strip() for s in SENTENCE_SPLIT_RE.split(para) if s.strip()]
        sentences.extend(parts if parts else [para])
    return sentences


def _group_into_scenes(sentences: list[str], max_sentences_per_scene: int = 2,
                        max_words_per_scene: int = 40) -> list[str]:
    """
    Groups sentences into scene chunks. Each scene should be roughly one
    voiceover "breath" worth of content (~6-15 seconds spoken) so it maps
    cleanly onto one stock footage clip.
    """
    scenes: list[str] = []
    buffer: list[str] = []
    word_count = 0

    for sentence in sentences:
        words_in_sentence = len(sentence.split())
        would_exceed = (len(buffer) >= max_sentences_per_scene) or (
            word_count + words_in_sentence > max_words_per_scene and buffer
        )
        if would_exceed:
            scenes.append(" ".join(buffer))
            buffer = []
            word_count = 0
        buffer.append(sentence)
        word_count += words_in_sentence

    if buffer:
        scenes.append(" ".join(buffer))

    return scenes


def _extract_keywords(text: str, language_code: str, top_n: int = 6) -> list[str]:
    lang = language_code.split("-")[0]
    stopwords = STOPWORDS.get(lang, STOPWORDS["en"])

    tokens = [t.lower() for t in TOKEN_RE.findall(text)]
    candidates = [t for t in tokens if t not in stopwords and len(t) > 2]

    # Frequency within this scene, but prioritize longer/more specific words first
    freq: dict[str, int] = {}
    for tok in candidates:
        freq[tok] = freq.get(tok, 0) + 1

    ranked = sorted(freq.items(), key=lambda kv: (-kv[1], -len(kv[0])))
    keywords = [w for w, _ in ranked[:top_n]]

    # If a scene is very short, fall back to all candidate tokens
    if not keywords:
        keywords = candidates[:top_n]

    return keywords


def _classify_mood(text: str) -> str:
    lowered = text.lower()
    scores = {mood: 0 for mood in MOOD_KEYWORDS}
    for mood, kws in MOOD_KEYWORDS.items():
        for kw in kws:
            if kw in lowered:
                scores[mood] += 1
    best_mood = max(scores, key=scores.get)
    return best_mood if scores[best_mood] > 0 else "informative"


def _build_visual_concept(keywords: list[str], mood: str) -> str:
    """
    Produces a short English search-friendly phrase describing what the scene
    should *look like* — used both as the stock footage search query and
    shown in the UI so the user can see/edit the AI's interpretation.
    """
    base = " ".join(keywords[:4]) if keywords else "abstract background"
    mood_hint = {
        "tense": "dramatic intense",
        "dramatic": "cinematic dramatic",
        "calm": "peaceful serene",
        "informative": "documentary professional",
        "horror": "dark eerie",
        "emotional": "emotional close up",
    }.get(mood, "")
    return f"{base} {mood_hint}".strip()


def detect_scenes(cleaned_script: str, language_code: str = "en") -> list[DetectedScene]:
    sentences = _split_sentences(cleaned_script)
    scene_texts = _group_into_scenes(sentences)

    scenes: list[DetectedScene] = []
    for idx, scene_text in enumerate(scene_texts):
        keywords = _extract_keywords(scene_text, language_code)
        mood = _classify_mood(scene_text)
        visual_concept = _build_visual_concept(keywords, mood)
        effect = EFFECT_BY_MOOD.get(mood, "static")

        scenes.append(
            DetectedScene(
                index=idx,
                text=scene_text,
                keywords=keywords,
                visual_concept=visual_concept,
                mood=mood,
                suggested_effect=effect,
                estimated_word_count=len(scene_text.split()),
            )
        )

    return scenes
