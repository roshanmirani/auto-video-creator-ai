# Voice Setup Guide

The platform ships with a **voice catalog schema** (the `voices` table) and
a **seed script** (`backend/app/db/seed_voices.py`) that registers expected
voice entries — but not the actual audio model files, since those are
licensing- and identity-sensitive (an XTTS reference voice is effectively a
short recording of a specific person's voice). You provide these.

## How XTTS voices work

XTTS-v2 does **zero-shot voice cloning**: given a short (6–10 second) clean
reference audio clip of a speaker, it synthesizes new speech in that
speaker's voice, in any of XTTS's supported languages. This means:

- You need **one reference `.wav` per voice** you want available (not per
  language × voice combination — the same reference clip works across
  languages, since XTTS handles the language separately from the speaker
  identity).
- The reference clip should be: mono or stereo, 16-bit PCM, ~22050Hz+
  sample rate, single speaker, minimal background noise, 6–10 seconds.
- Where to source clips: record your own (best — full rights, consistent
  brand voice across your channel), or use a voice actor who has explicitly
  licensed their voice for this kind of synthetic cloning use. **Do not**
  use a clip of a public figure or anyone who hasn't consented to voice
  cloning — this is both an ethical and (in many jurisdictions) a legal
  issue.

Place files under `tts_models/xtts_speakers/` (mounted into the containers
at `/app/tts_models/xtts_speakers`, per `XTTS_SPEAKERS_DIR` in
`backend/.env`).

## How Piper voices work

Piper voices are pre-trained, fixed-speaker, fully open-source `.onnx`
models — no cloning involved, the voice characteristics are baked into the
model file. Each language/speaker combination is its own downloadable
model.

Browse the full catalog: https://github.com/rhasspy/piper/blob/master/VOICES.md
(all Apache/MIT licensed, free for any use including commercial).

```bash
# Example: English (Amy, female, medium quality)
curl -L -o tts_models/piper/en_US-amy-medium.onnx \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx
curl -L -o tts_models/piper/en_US-amy-medium.onnx.json \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx.json
```

Place both the `.onnx` and its matching `.onnx.json` config file under
`tts_models/piper/` (`PIPER_VOICES_DIR`).

## Matching the seed script's expected filenames

`backend/app/db/seed_voices.py` defines the default catalog. Each entry
expects a specific filename under the relevant directory. After running
`make seed-voices`, the `voices` table will contain rows like:

| name | engine | language_code | expects file at |
|---|---|---|---|
| Sara (English, Female) | xtts | en | `tts_models/xtts_speakers/default_female.wav` |
| James (English, Male) | xtts | en | `tts_models/xtts_speakers/default_male.wav` |
| Ayesha (Urdu, Female) | xtts | ur | `tts_models/xtts_speakers/urdu_female.wav` |
| Ahmed (Urdu, Male) | xtts | ur | `tts_models/xtts_speakers/urdu_male.wav` |
| Priya (Hindi, Female) | xtts | hi | `tts_models/xtts_speakers/hindi_female.wav` |
| ... | | | (see seed_voices.py for the full list — covers en/ur/hi/ar/es/fr/de/vi/ko) |
| Piper English Female (fast) | piper | en | `tts_models/piper/en_US-amy-medium.onnx` |
| Piper English Male (fast) | piper | en | `tts_models/piper/en_US-ryan-medium.onnx` |

You don't need to fill in every voice before going live — a project with no
matching reference file for its selected voice will fail clearly at
generation time (not silently), so you can launch with just one or two
voices and expand the catalog over time. To add more, either:

1. Edit `DEFAULT_VOICES` in `seed_voices.py` and re-run `make seed-voices`
   (safe to run multiple times against an empty table; if you've already
   seeded, clear the `voices` table first or insert manually), or
2. Insert rows directly via SQL / a small admin script, pointing
   `model_reference` at any file path under the mounted model directories.

## Adding a new language

1. Confirm XTTS-v2 supports it natively (17 languages: en, es, fr, de, it,
   pt, pl, tr, ru, nl, cs, ar, zh-cn, hu, ko, ja, hi) — or accept the
   nearest-supported-language fallback approach already used for Urdu (see
   `backend/app/services/tts/xtts_engine.py`).
2. Record/source a reference `.wav` for that language's voice (or reuse an
   existing reference clip — XTTS's language parameter is independent of
   the speaker reference).
3. Add an entry to `DEFAULT_VOICES` in `seed_voices.py`, or insert a `Voice`
   row directly.
4. Re-run `make seed-voices` (or your direct insert).

For a language XTTS doesn't support at all, your only free/open-source path
is a dedicated Piper model if one exists for that language in the Piper
voice catalog, or fine-tuning XTTS yourself (out of scope for this guide —
see Coqui TTS's training documentation).
