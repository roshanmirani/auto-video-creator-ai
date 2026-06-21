"""
Background music: picks a royalty-free track from the local BGM library
(operator-curated, e.g. from Pixabay Music / YouTube Audio Library free
tracks placed under BGM_LIBRARY_DIR) matching the dominant scene mood, and
mixes it under the voiceover at a lowered volume with a fade-out at the end.
"""
import os
import random
import subprocess
from collections import Counter

from loguru import logger

from app.core.config import settings

# Subfolder-per-mood convention inside BGM_LIBRARY_DIR, e.g.
#   assets/music/tense/*.mp3, assets/music/calm/*.mp3, etc.
MOOD_FOLDERS = ["tense", "dramatic", "calm", "informative", "horror", "emotional"]


def pick_bgm_track(scene_moods: list[str], explicit_track: str | None = None) -> str | None:
    if explicit_track:
        explicit_path = os.path.join(settings.BGM_LIBRARY_DIR, explicit_track)
        if os.path.exists(explicit_path):
            return explicit_path
        logger.warning(f"Requested BGM track not found: {explicit_track}")

    if not scene_moods:
        dominant_mood = "informative"
    else:
        dominant_mood = Counter(scene_moods).most_common(1)[0][0]

    mood_dir = os.path.join(settings.BGM_LIBRARY_DIR, dominant_mood)
    if not os.path.isdir(mood_dir):
        logger.warning(f"No BGM folder for mood '{dominant_mood}'; skipping background music")
        return None

    candidates = [f for f in os.listdir(mood_dir) if f.lower().endswith((".mp3", ".wav", ".m4a"))]
    if not candidates:
        return None

    return os.path.join(mood_dir, random.choice(candidates))


def mix_voiceover_with_bgm(voiceover_path: str, bgm_path: str | None, output_path: str,
                            total_duration: float, bgm_volume_db: float | None = None) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    bgm_volume_db = bgm_volume_db if bgm_volume_db is not None else settings.BGM_DEFAULT_VOLUME_DB

    if not bgm_path:
        cmd = [settings.FFMPEG_BINARY, "-y", "-i", voiceover_path, "-c:a", "aac", "-b:a", "192k", output_path]
        subprocess.run(cmd, capture_output=True, check=True)
        return output_path

    fade_out_start = max(0.0, total_duration - 2.0)

    filter_complex = (
        f"[1:a]volume={bgm_volume_db}dB,afade=t=out:st={fade_out_start:.2f}:d=2[bgm];"
        f"[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]"
    )

    cmd = [
        settings.FFMPEG_BINARY, "-y",
        "-i", voiceover_path,
        "-stream_loop", "-1", "-i", bgm_path,
        "-filter_complex", filter_complex,
        "-map", "[aout]",
        "-t", f"{total_duration:.3f}",
        "-c:a", "aac", "-b:a", "192k",
        output_path,
    ]

    logger.info("Mixing voiceover with background music")
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg audio mix failed: {result.stderr.decode('utf-8', errors='ignore')}")

    return output_path
