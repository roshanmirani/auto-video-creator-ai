"""Resolution presets for each supported output format."""

FORMAT_DIMENSIONS = {
    "landscape_16_9": (1920, 1080),
    "vertical_9_16": (1080, 1920),
    "square_1_1": (1080, 1080),
}


def get_dimensions(video_format: str) -> tuple[int, int]:
    return FORMAT_DIMENSIONS.get(video_format, FORMAT_DIMENSIONS["landscape_16_9"])
