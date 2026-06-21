"""
Builds subtitle files from per-scene word timestamps (already offset onto
the global project timeline by the pipeline before calling these builders).

Two outputs are supported:
- .srt — standard subtitle file (for soft-subs / download alongside video)
- .ass — Advanced SubStation Alpha, used for burned-in styled captions
  (word-by-word highlight, bold, colored, positioned), since FFmpeg's
  `subtitles` filter renders .ass styling directly during encode.
"""
import os

SUBTITLE_STYLE_PRESETS = {
    "word_by_word_bold": {
        "fontname": "Arial Black",
        "fontsize": 18,
        "primary_colour": "&H00FFFFFF",   # white
        "highlight_colour": "&H0000D7FF", # gold/yellow highlight for active word
        "outline_colour": "&H00000000",
        "outline": 3,
        "bold": -1,
        "alignment": 2,  # bottom-center
        "margin_v": 60,
    },
    "classic_clean": {
        "fontname": "Arial",
        "fontsize": 16,
        "primary_colour": "&H00FFFFFF",
        "highlight_colour": "&H00FFFFFF",
        "outline_colour": "&H00000000",
        "outline": 2,
        "bold": 0,
        "alignment": 2,
        "margin_v": 40,
    },
    "top_minimal": {
        "fontname": "Arial",
        "fontsize": 14,
        "primary_colour": "&H00FFFFFF",
        "highlight_colour": "&H00FFFFFF",
        "outline_colour": "&H00000000",
        "outline": 2,
        "bold": 0,
        "alignment": 8,  # top-center
        "margin_v": 40,
    },
}


def _seconds_to_ass_time(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours}:{minutes:02d}:{secs:05.2f}"


def _seconds_to_srt_time(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def build_srt(all_words: list[dict], words_per_line: int = 5) -> str:
    """all_words: [{"word", "start", "end"}, ...] already on the global project timeline."""
    lines = []
    counter = 1
    for i in range(0, len(all_words), words_per_line):
        chunk = all_words[i:i + words_per_line]
        if not chunk:
            continue
        start = chunk[0]["start"]
        end = chunk[-1]["end"]
        text = " ".join(w["word"] for w in chunk)
        lines.append(f"{counter}\n{_seconds_to_srt_time(start)} --> {_seconds_to_srt_time(end)}\n{text}\n")
        counter += 1
    return "\n".join(lines)


def build_ass(all_words: list[dict], style_name: str, video_width: int, video_height: int,
              words_per_line: int = 4) -> str:
    """
    Builds an .ass file with word-by-word highlight: for each on-screen line,
    one Dialogue event is emitted per *word* so the active word can be styled
    differently (color pop) while the rest of the line stays visible —
    achieved via \\k karaoke-style timing tags, the standard trick for
    "TikTok style" word-highlight captions.
    """
    style = SUBTITLE_STYLE_PRESETS.get(style_name, SUBTITLE_STYLE_PRESETS["word_by_word_bold"])

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {video_width}
PlayResY: {video_height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{style['fontname']},{style['fontsize']},{style['primary_colour']},{style['highlight_colour']},{style['outline_colour']},&H00000000,{style['bold']},0,0,0,100,100,0,0,1,{style['outline']},0,{style['alignment']},20,20,{style['margin_v']},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    events = []
    for i in range(0, len(all_words), words_per_line):
        chunk = all_words[i:i + words_per_line]
        if not chunk:
            continue
        line_start = chunk[0]["start"]
        line_end = chunk[-1]["end"]

        for active_idx, active_word in enumerate(chunk):
            seg_start = active_word["start"]
            seg_end = active_word["end"]

            rendered_words = []
            for idx, w in enumerate(chunk):
                if idx == active_idx:
                    rendered_words.append(f"{{\\c{style['highlight_colour']}}}{w['word']}{{\\c{style['primary_colour']}}}")
                else:
                    rendered_words.append(w["word"])
            text = " ".join(rendered_words)

            events.append(
                f"Dialogue: 0,{_seconds_to_ass_time(seg_start)},{_seconds_to_ass_time(seg_end)},Default,,0,0,0,,{text}"
            )

    return header + "\n".join(events) + "\n"


def write_subtitle_files(all_words: list[dict], style_name: str, video_width: int, video_height: int,
                          output_dir: str, basename: str) -> dict:
    os.makedirs(output_dir, exist_ok=True)

    srt_path = os.path.join(output_dir, f"{basename}.srt")
    ass_path = os.path.join(output_dir, f"{basename}.ass")

    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(build_srt(all_words))

    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(build_ass(all_words, style_name, video_width, video_height))

    return {"srt_path": srt_path, "ass_path": ass_path}
