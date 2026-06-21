"""
Extra features: AI title / description / SEO hashtag generation.

Implemented as a free, deterministic keyword+template engine so the whole
platform can run with zero paid API calls. If the operator later wants to
plug in a local LLM (e.g. via Ollama) or a paid API for richer copywriting,
this module is the single integration point — swap generate_* internals,
keep the function signatures the same.
"""
import re
from collections import Counter

from app.services.ai.scene_detection import DetectedScene

TITLE_TEMPLATES = [
    "{hook} | The Untold Story of {topic}",
    "{topic}: What Nobody Is Telling You",
    "The Truth About {topic} ({hook})",
    "{topic} Explained in {duration} Minutes",
    "Why {topic} Is Changing Everything",
]

HOOK_WORDS = ["Shocking", "Revealed", "Untold", "Real Story", "Inside Look", "Breaking Down"]


def _top_keywords(scenes: list[DetectedScene], n: int = 5) -> list[str]:
    counter: Counter = Counter()
    for scene in scenes:
        counter.update(scene.keywords)
    return [w for w, _ in counter.most_common(n)]


def _guess_topic(scenes: list[DetectedScene]) -> str:
    keywords = _top_keywords(scenes, n=3)
    if not keywords:
        return "This Story"
    return " ".join(w.capitalize() for w in keywords)


def generate_titles(scenes: list[DetectedScene], duration_minutes: float, count: int = 5) -> list[str]:
    topic = _guess_topic(scenes)
    titles = []
    for i, template in enumerate(TITLE_TEMPLATES[:count]):
        hook = HOOK_WORDS[i % len(HOOK_WORDS)]
        titles.append(
            template.format(hook=hook, topic=topic, duration=max(1, round(duration_minutes)))
        )
    return titles


def generate_description(scenes: list[DetectedScene], language_label: str) -> str:
    topic = _guess_topic(scenes)
    keywords = _top_keywords(scenes, n=8)
    intro = scenes[0].text.strip() if scenes else ""
    intro_snippet = (intro[:180] + "…") if len(intro) > 180 else intro

    lines = [
        f"{intro_snippet}",
        "",
        f"In this video, we explore {topic.lower()} in detail — covering the key facts, context, "
        f"and what it means going forward.",
        "",
        f"🔑 Topics covered: {', '.join(keywords)}" if keywords else "",
        f"🌐 Language: {language_label}",
        "",
        "👍 Like, subscribe, and turn on notifications for more content like this.",
    ]
    return "\n".join(line for line in lines if line is not None)


def generate_hashtags(scenes: list[DetectedScene], language_code: str, count: int = 12) -> list[str]:
    keywords = _top_keywords(scenes, n=count)
    tags = [f"#{re.sub(r'[^a-zA-Z0-9_]', '', kw)}" for kw in keywords if kw]
    tags = [t for t in tags if len(t) > 1]

    evergreen = ["#shorts", "#viral", "#trending", "#explained", "#documentary"]
    for tag in evergreen:
        if len(tags) >= count:
            break
        if tag not in tags:
            tags.append(tag)

    return tags[:count]


def generate_video_metadata(scenes: list[DetectedScene], duration_seconds: float, language_label: str,
                             language_code: str) -> dict:
    duration_minutes = duration_seconds / 60.0
    return {
        "title_suggestions": generate_titles(scenes, duration_minutes),
        "description": generate_description(scenes, language_label),
        "hashtags": generate_hashtags(scenes, language_code),
    }
