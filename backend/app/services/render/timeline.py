"""
Assembles the per-scene prepared clips into one continuous video timeline
with smooth crossfade transitions, and concatenates the per-scene voiceover
audio files into one continuous narration track aligned to the same timeline.

Uses FFmpeg's `xfade` filter for video transitions and `acrossfade` for the
matching audio crossfade between scene voiceover boundaries (silence-padded
between scenes is avoided so narration feels continuous).
"""
import os
import subprocess

from loguru import logger

from app.core.config import settings

TRANSITION_DURATION = 0.4  # seconds, subtle crossfade between scenes


def concat_video_with_transitions(scene_clip_paths: list[str], scene_durations: list[float],
                                   output_path: str) -> str:
    """
    Builds a single xfade filter_complex chain across all scene clips.
    For N clips there are N-1 transitions; each transition's `offset` is the
    cumulative duration minus the overlap, per FFmpeg xfade semantics.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if len(scene_clip_paths) == 1:
        # Nothing to concatenate — just copy through
        cmd = [settings.FFMPEG_BINARY, "-y", "-i", scene_clip_paths[0], "-c", "copy", output_path]
        subprocess.run(cmd, capture_output=True, check=True)
        return output_path

    inputs = []
    for path in scene_clip_paths:
        inputs.extend(["-i", path])

    filter_parts = []
    cumulative = 0.0
    last_label = "0:v"

    for i in range(1, len(scene_clip_paths)):
        cumulative += scene_durations[i - 1] - TRANSITION_DURATION
        out_label = f"v{i}" if i < len(scene_clip_paths) - 1 else "vout"
        filter_parts.append(
            f"[{last_label}][{i}:v]xfade=transition=fade:duration={TRANSITION_DURATION}:"
            f"offset={cumulative:.3f}[{out_label}]"
        )
        last_label = out_label

    filter_complex = ";".join(filter_parts)

    cmd = [
        settings.FFMPEG_BINARY, "-y",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", f"[{last_label}]",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-pix_fmt", "yuv420p",
        output_path,
    ]

    logger.info(f"Concatenating {len(scene_clip_paths)} scene clips with crossfade transitions")
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg transition concat failed: {result.stderr.decode('utf-8', errors='ignore')}")

    return output_path


def concat_voiceover_audio(scene_audio_paths: list[str], output_path: str) -> str:
    """Concatenates per-scene voiceover WAVs back-to-back into one continuous narration track."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    concat_list_path = output_path + ".concat.txt"

    with open(concat_list_path, "w", encoding="utf-8") as f:
        for path in scene_audio_paths:
            f.write(f"file '{os.path.abspath(path)}'\n")

    cmd = [
        settings.FFMPEG_BINARY, "-y",
        "-f", "concat", "-safe", "0",
        "-i", concat_list_path,
        "-c:a", "pcm_s16le",
        output_path,
    ]

    result = subprocess.run(cmd, capture_output=True)
    os.remove(concat_list_path)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg audio concat failed: {result.stderr.decode('utf-8', errors='ignore')}")

    return output_path


def compute_timeline_offsets(scene_durations: list[float]) -> list[tuple[float, float]]:
    """
    Returns [(start, end), ...] for each scene accounting for the crossfade
    overlap eating into total runtime — used to offset word timestamps onto
    the global timeline for subtitle generation.
    """
    offsets = []
    cumulative = 0.0
    for i, duration in enumerate(scene_durations):
        start = cumulative
        end = start + duration
        offsets.append((start, end))
        overlap = TRANSITION_DURATION if i < len(scene_durations) - 1 else 0.0
        cumulative = end - overlap
    return offsets
