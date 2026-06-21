# Auto Video Creator AI

Paste a script in any language. Get a finished, narrated, captioned, HD video.

A self-hosted SaaS platform that turns a raw script into a complete video —
scene detection, matched stock footage, AI voiceover, word-by-word captions,
background music, and a rendered 1080p MP4 — using **only free and
open-source tools**. No paid APIs required.

```
Script → AI scene analysis → stock footage matching → AI voiceover
       → word-aligned subtitles → rendered MP4 → AI title/description/hashtags
```

## Features

| Area | What it does |
|---|---|
| **Script input** | Any language — English, Urdu, Hindi, Arabic, Spanish, French, German, Vietnamese, Korean, Bengali, and more, auto-detected |
| **Scene detection** | Rule-based NLP splits the script into visual beats, each with keywords, mood, and a suggested camera effect |
| **Stock footage** | Aggregates Pexels, Pixabay, and a curated Mixkit catalog; scores and ranks clips per scene |
| **AI voiceover** | Coqui **XTTS-v2** (primary, multilingual voice cloning) with **Piper** as a lightweight CPU fallback |
| **Auto subtitles** | `faster-whisper` force-alignment for word-level timestamps; burned-in, word-by-word highlighted captions |
| **Video assembly** | FFmpeg: Ken Burns zoom/pan effects, crossfade transitions, background music mixing, 1080p H.264 export |
| **Formats** | Landscape 16:9, Vertical 9:16, Square 1:1 |
| **AI metadata** | Title suggestions, description, SEO hashtags, auto-generated thumbnail |
| **Dashboard** | One-click generation, live progress, scene breakdown, history, download |

## Architecture

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│  Next.js     │─────▶│   FastAPI     │─────▶│  PostgreSQL  │
│  Frontend    │◀─────│   Backend     │◀─────│              │
└─────────────┘      └──────┬───────┘      └─────────────┘
                              │
                              ▼
                       ┌──────────────┐      ┌─────────────┐
                       │ Redis (broker)│◀────▶│   Celery     │
                       └──────────────┘      │   Worker     │
                                              │ (GPU pipeline)│
                                              └──────┬───────┘
                                                      │
                          ┌───────────────────────────┼───────────────────────────┐
                          ▼                            ▼                            ▼
                  Pexels/Pixabay/Mixkit        XTTS-v2 / Piper             faster-whisper
                     (stock footage)              (voiceover)            (subtitle alignment)
                                                      │
                                                      ▼
                                                   FFmpeg
                                            (render, transitions,
                                             BGM mix, subtitle burn-in)
```

See `docs/ARCHITECTURE.md` for the full request/pipeline flow and
`docs/DATABASE_SCHEMA.md` for the data model.

## Repository layout

```
auto-video-creator-ai/
├── backend/                 FastAPI + Celery application
│   ├── app/
│   │   ├── api/routes/      HTTP endpoints (auth, projects, voices)
│   │   ├── core/            config, security
│   │   ├── db/              SQLAlchemy session, seed scripts
│   │   ├── models/          ORM models
│   │   ├── schemas/         Pydantic request/response models
│   │   ├── services/
│   │   │   ├── ai/          script analysis, scene detection, metadata gen
│   │   │   ├── footage/     Pexels/Pixabay/Mixkit clients + matcher
│   │   │   ├── tts/         XTTS + Piper engines
│   │   │   ├── subtitles/   whisper alignment + .srt/.ass builders
│   │   │   └── render/      FFmpeg pipeline (clips, transitions, audio, final mux)
│   │   └── workers/         Celery app + master pipeline task
│   ├── alembic/              database migrations
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                 Next.js 14 + Tailwind dashboard
│   └── src/
│       ├── app/               pages (login, register, dashboard, new-project, projects/[id])
│       ├── components/        UI, dashboard, project components
│       └── lib/                API client, auth store
├── docker/
│   └── nginx/                 reverse proxy config
├── assets/
│   ├── music/                 background music library (mood-sorted)
│   └── mixkit_catalog.json    curated Mixkit clip catalog
├── docker-compose.yml
├── docker-compose.cpu.yml     CPU-only override
├── Makefile
└── docs/
    ├── ARCHITECTURE.md
    ├── DATABASE_SCHEMA.md
    ├── DEPLOYMENT.md
    ├── VOICE_SETUP.md
    └── API_REFERENCE.md
```

## Quick start

```bash
git clone <this-repo>
cd auto-video-creator-ai

make setup                  # copies .env.example files
# edit backend/.env: set SECRET_KEY, PEXELS_API_KEY, PIXABAY_API_KEY,
#                    Postgres password, XTTS_DEVICE/WHISPER_DEVICE
# edit frontend/.env: set NEXT_PUBLIC_API_BASE_URL

make up                     # GPU host
# or
make up-cpu                 # no NVIDIA GPU available

make migrate                # create database tables
make seed-voices             # populate the voice catalog (see docs/VOICE_SETUP.md)
```

Then open:
- Frontend: http://localhost:3000
- API docs: http://localhost:8000/docs
- Celery monitoring (Flower): http://localhost:5555

Full deployment instructions (including production TLS, GPU drivers, and
voice model setup) are in `docs/DEPLOYMENT.md`.

## Cost model

Every component is free/open-source software. The only recurring costs in a
self-hosted deployment are your own infrastructure (a GPU instance speeds up
XTTS/Whisper significantly but isn't required — see `docker-compose.cpu.yml`)
and free-tier API keys (Pexels, Pixabay) which have no monetary cost. Free
Pexels/Pixabay accounts are rate-limited but generous enough for moderate
production volume; the `FootageAsset` cache table avoids re-downloading the
same clip across projects.

## License note

This codebase is provided as-is for self-hosting. You are responsible for
complying with the terms of service of Pexels, Pixabay, and Mixkit, and the
licenses of any TTS models, fonts, and background music you install.
