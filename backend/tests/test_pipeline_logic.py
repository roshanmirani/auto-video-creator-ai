"""
Lightweight unit tests that don't require Postgres/Redis/GPU — exercise the
pure-logic pieces of the pipeline (script analysis, scene detection, metadata
generation) so CI can catch regressions quickly. Full pipeline integration
tests would run against the docker-compose stack separately.
"""
from app.services.ai.metadata_generation import generate_hashtags, generate_titles
from app.services.ai.scene_detection import detect_scenes
from app.services.ai.script_analysis import analyze_script

SAMPLE_SCRIPT_EN = """
Iran is facing one of the worst water crises in its history.
Reservoirs across the country have dropped to record lows.
Millions of people in major cities now face daily water shortages.
Experts warn this could trigger a wider regional crisis within years.
"""


def test_analyze_script_detects_english():
    result = analyze_script(SAMPLE_SCRIPT_EN)
    assert result["language_code"] == "en"
    assert result["is_rtl"] is False
    assert result["word_count"] > 0


def test_detect_scenes_produces_multiple_scenes():
    analysis = analyze_script(SAMPLE_SCRIPT_EN)
    scenes = detect_scenes(analysis["cleaned_script"], analysis["language_code"])
    assert len(scenes) >= 2
    for scene in scenes:
        assert scene.text.strip() != ""
        assert isinstance(scene.keywords, list)
        assert scene.mood in {"tense", "dramatic", "calm", "informative", "horror", "emotional"}
        assert scene.suggested_effect in {"zoom_in", "zoom_out", "pan", "static"}


def test_generate_titles_returns_nonempty_list():
    analysis = analyze_script(SAMPLE_SCRIPT_EN)
    scenes = detect_scenes(analysis["cleaned_script"], analysis["language_code"])
    titles = generate_titles(scenes, duration_minutes=3)
    assert len(titles) == 5
    assert all(isinstance(t, str) and t for t in titles)


def test_generate_hashtags_returns_hash_prefixed_tags():
    analysis = analyze_script(SAMPLE_SCRIPT_EN)
    scenes = detect_scenes(analysis["cleaned_script"], analysis["language_code"])
    hashtags = generate_hashtags(scenes, language_code="en", count=10)
    assert len(hashtags) <= 10
    assert all(tag.startswith("#") for tag in hashtags)


def test_urdu_script_detected_as_rtl():
    urdu_script = "ایران میں پانی کا بحران شدت اختیار کر گیا ہے۔ لاکھوں لوگ متاثر ہو رہے ہیں۔"
    result = analyze_script(urdu_script)
    assert result["language_code"] == "ur"
    assert result["is_rtl"] is True
