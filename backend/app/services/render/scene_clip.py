"""
Prepares one scene's footage clip: scales/crops to the target output format,
trims or loops it to match the scene's voiceover duration, and applies the
AI-suggested Ken Burns-style effect (zoom_in / zoom_out / pan / static).

Each prepared clip is a silent, format-correct .mp4 segment ready to be
concatenated in timeline.py. Keeping this as a discrete step (rather than
one giant FFmpeg filter graph) keeps failures isolated to a single scene and
makes the pipeline resumable/debuggable.
"""
import os
import subprocess

from loguru import logger

from app.core.config import settings
from app.services.render.formats import get_dimensions

# zoompan filter params tuned for a subtle, professional Ken Burns effect
# rather than an aggressive/jarring zoom.
ZOOM_EFFECTS = {
    "zoom_in": "zoom='min(zoom+0.0015,1.15)':d=125:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
    "zoom_out": "zoom='if(eq(on,1),1.15,max(1.0,zoom-0.0015))':d=125:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
    "pan": "zoom=1.08:d=125:x='if(eq(on,1),0,x+1)':y='ih/2-(ih/zoom/2)'",
    "static": None,  # no zoompan filter applied
}


def _build_scale_crop_filter(width: int, height: int) -> str:
    """Scale to cover the target frame, then center-crop — avoids letterboxing
    regardless of the source clip's aspect ratio."""
    return (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height}"
    )


def prepare_scene_clip(
    source_clip_path: str,
    target_duration: float,
    video_format: str,
    effect: str,
    output_path: str,
    fps: int | None = None,
) -> str:
    fps = fps or settings.DEFAULT_FPS
    width, height = get_dimensions(video_format)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    scale_crop = _build_scale_crop_filter(width, height)
    zoom_filter = ZOOM_EFFECTS.get(effect)

    filters = [scale_crop]
    if zoom_filter:
        # zoompan requires a fixed frame count; scale d (duration in frames) to match target_duration
        frame_count = max(1, int(target_duration * fps))
        zoom_filter = zoom_filter.replace("d=125", f"d={frame_count}")
        filters.append(f"{zoom_filter}:s={width}x{height}:fps={fps}")
    else:
        filters.append(f"fps={fps}")

    filter_chain = ",".join(filters)

    # -stream_loop -1 lets short clips loop to cover target_duration; -t trims to exact length
    cmd = [
        settings.FFMPEG_BINARY, "-y",
        "-stream_loop", "-1",
        "-i", source_clip_path,
        "-t", f"{target_duration:.3f}",
        "-vf", filter_chain,
        "-an",  # strip original clip audio; voiceover/music are layered separately
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-pix_fmt", "yuv420p",
        output_path,
    ]

    logger.info(f"Preparing scene clip: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg scene clip prep failed: {result.stderr.decode('utf-8', errors='ignore')}")

    return output_path
