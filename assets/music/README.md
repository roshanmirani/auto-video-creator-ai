# Background Music Library

Place royalty-free background music tracks (`.mp3`, `.wav`, or `.m4a`) into
the mood subfolder that best matches their tone. The render pipeline picks a
track from the folder matching the dominant mood detected across a project's
scenes (see `backend/app/services/render/audio_mix.py`).

```
assets/music/
  tense/         # urgency, conflict, news-style underscore
  dramatic/      # cinematic builds, reveals
  calm/          # ambient, ✓ nature, slow piano
  informative/   # neutral documentary-style beds (good default)
  horror/        # dark drones, unsettling textures
  emotional/     # strings, reflective piano
```

## Where to get free tracks

All of the following are free for commercial use (check each track's
specific license/attribution terms):

- **Pixabay Music** — https://pixabay.com/music/ (no attribution required)
- **YouTube Audio Library** — built into YouTube Studio, many tracks are
  attribution-free
- **Free Music Archive** — https://freemusicarchive.org/ (filter by
  CC0 / no-attribution licenses)
- **Kevin MacLeod (incompetech.com)** — large catalog, CC-BY (attribution
  required in video description)

Drop files directly into the matching folder — no manifest or code changes
needed; the pipeline scans the folder at render time.
