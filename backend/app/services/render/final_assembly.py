"""
Final assembly step: takes the transition-concatenated silent video track,
the mixed (voiceover + bgm) audio track, and the .ass subtitle file, and
produces the final HD MP4 output.

This is the last FFmpeg pass — burning subtitles is done here (not earlier)
because subtitle burn-in benefits from happening in the same encode pass as
the final mux to avoid an extra lossy re-encode generation.
"""
import os
import subprocess

from loguru import logger

from app.core.config import settings


def assemble_final_video(
    silent_video_path: str,
    mixed_audio_path: str,
    output_path: str,
    ass_subtitle_path: str | None = None,
    burn_subtitles: bool = True,
) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    video_filters = []
    if burn_subtitles and ass_subtitle_path and os.path.exists(ass_subtitle_path):
        # FFmpeg's subtitles filter needs an escaped path (colons on Windows-style
        # paths break the filtergraph parser; harmless no-op on POSIX paths).
        escaped_path = ass_subtitle_path.replace(":", r"\:").replace("'", r"\'")
        video_filters.append(f"subtitles='{escaped_path}'")

    cmd = [
        settings.FFMPEG_BINARY, "-y",
        "-i", silent_video_path,
        "-i", mixed_audio_path,
    ]

    if video_filters:
        cmd += ["-vf", ",".join(video_filters)]

    cmd += [
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",  # web playback / streaming-friendly MP4
        "-shortest",
        output_path,
    ]

    logger.info(f"Assembling final video: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg final assembly failed: {result.stderr.decode('utf-8', errors='ignore')}")

    return output_path
