"""
Extra feature: AI thumbnail generation.

Free/local approach — no paid image-gen API. Picks a high-contrast,
non-blurry frame from the rendered video (using a simple Laplacian variance
sharpness heuristic with OpenCV) and overlays bold styled title text using
Pillow, producing a YouTube-ready 1280x720 thumbnail.
"""
import os
import subprocess

import cv2
import numpy as np
from loguru import logger
from PIL import Image, ImageDraw, ImageFont

from app.core.config import settings

THUMBNAIL_SIZE = (1280, 720)
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoNastaliqUrdu-Bold.ttf",
]


def _extract_candidate_frames(video_path: str, output_dir: str, count: int = 8) -> list[str]:
    os.makedirs(output_dir, exist_ok=True)
    cmd = [
        settings.FFMPEG_BINARY, "-y", "-i", video_path,
        "-vf", f"select='not(mod(n\\,30))',scale={THUMBNAIL_SIZE[0]}:{THUMBNAIL_SIZE[1]}",
        "-vsync", "vfr",
        "-frames:v", str(count),
        os.path.join(output_dir, "candidate_%02d.jpg"),
    ]
    subprocess.run(cmd, capture_output=True, check=True)
    return sorted(
        os.path.join(output_dir, f) for f in os.listdir(output_dir) if f.startswith("candidate_")
    )


def _sharpness_score(image_path: str) -> float:
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return 0.0
    return float(cv2.Laplacian(img, cv2.CV_64F).var())


def _pick_sharpest_frame(frame_paths: list[str]) -> str:
    scored = [(path, _sharpness_score(path)) for path in frame_paths]
    scored.sort(key=lambda p: p[1], reverse=True)
    return scored[0][0]


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _overlay_title(frame_path: str, title_text: str, output_path: str) -> str:
    image = Image.open(frame_path).convert("RGB")
    draw = ImageDraw.Draw(image)

    # Darken the lower third for text contrast
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    band_top = int(THUMBNAIL_SIZE[1] * 0.62)
    overlay_draw.rectangle([0, band_top, THUMBNAIL_SIZE[0], THUMBNAIL_SIZE[1]], fill=(0, 0, 0, 160))
    image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(image)

    font = _load_font(64)
    # Simple word-wrap to keep title within frame width
    words = title_text.split()
    lines, current = [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] > THUMBNAIL_SIZE[0] - 80:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    lines = lines[:2]  # keep thumbnail text punchy — max 2 lines

    y = band_top + 20
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        x = (THUMBNAIL_SIZE[0] - (bbox[2] - bbox[0])) // 2
        draw.text((x, y), line, font=font, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
        y += (bbox[3] - bbox[1]) + 16

    image.save(output_path, quality=92)
    return output_path


def generate_thumbnail(video_path: str, title_text: str, output_path: str) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    tmp_dir = output_path + "_frames_tmp"

    try:
        frames = _extract_candidate_frames(video_path, tmp_dir)
        if not frames:
            raise RuntimeError("No candidate frames extracted for thumbnail")
        best_frame = _pick_sharpest_frame(frames)
        _overlay_title(best_frame, title_text, output_path)
    finally:
        for f in os.listdir(tmp_dir) if os.path.isdir(tmp_dir) else []:
            try:
                os.remove(os.path.join(tmp_dir, f))
            except OSError:
                pass
        if os.path.isdir(tmp_dir):
            os.rmdir(tmp_dir)

    logger.info(f"Generated thumbnail: {output_path}")
    return output_path
