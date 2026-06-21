# Instructions for AI Agent: Deploy "Auto Video Creator AI"

## What this is
A complete, production-ready source code repository for a SaaS web app
called "Auto Video Creator AI" — it takes a pasted script and automatically
generates a video (stock footage + AI voiceover + subtitles + background
music). Stack: FastAPI + Celery backend, Next.js 14 frontend, PostgreSQL,
Redis, FFmpeg, Docker. Full docs are inside the repo under `docs/`.

The code is complete and was already written — your job is **deployment**,
not writing new application code (though you may need to fix minor
environment-specific issues during deployment).

## Source code location
The attached `auto-video-creator-ai.zip` (or `.tar.gz`) contains the entire
repository. Unzip it — you'll get a folder with this structure:
```
auto-video-creator-ai/
  backend/        FastAPI + Celery app (Dockerfile included)
  frontend/       Next.js dashboard (Dockerfile included)
  docker-compose.yml          (GPU deployment)
  docker-compose.cpu.yml      (CPU-only override)
  docker/nginx/                reverse proxy config
  assets/                       music + stock footage catalog placeholders
  docs/
    ARCHITECTURE.md             full pipeline design rationale
    DATABASE_SCHEMA.md          table-by-table schema docs
    DEPLOYMENT.md                step-by-step deployment guide (READ THIS FIRST)
    VOICE_SETUP.md                how to source/install TTS voice files
    API_REFERENCE.md             all API endpoints
  README.md                      project overview
```

## Your task, in order

1. **Read `docs/DEPLOYMENT.md` first** — it has the full prerequisites,
   environment variable setup, and step-by-step commands already written.
   Follow it as the primary source of truth.

2. **Push the code to a GitHub repository** (create one if none exists),
   preserving the full folder structure exactly as provided — do not
   flatten folders or skip nested files.

3. **Choose a hosting target** appropriate for a Docker Compose multi-service
   app (Postgres + Redis + FastAPI + Celery worker + Next.js + optional
   GPU). Good options to evaluate: Railway, Render, a VPS (e.g. Hetzner,
   DigitalOcean) with Docker installed, or a GPU cloud host (RunPod, Lambda,
   Vast.ai) if GPU-accelerated AI voiceover (XTTS) is desired. If no GPU is
   available, deploy with `docker-compose.cpu.yml` instead and set
   `XTTS_DEVICE=cpu`, `WHISPER_DEVICE=cpu`, `WHISPER_COMPUTE_TYPE=int8` in
   `backend/.env` — note voiceover generation will be much slower on CPU.

4. **Set required environment variables** — copy `.env.example` →`.env` at
   root, `backend/.env.example` → `backend/.env`, and
   `frontend/.env.example` → `frontend/.env`, then fill in:
   - `SECRET_KEY` (generate: `openssl rand -hex 32`)
   - `POSTGRES_PASSWORD` (must match in root `.env` and `backend/.env`)
   - `PEXELS_API_KEY` — free key from https://www.pexels.com/api/
   - `PIXABAY_API_KEY` — free key from https://pixabay.com/api/docs/
   - `NEXT_PUBLIC_API_BASE_URL` in `frontend/.env` — must be the public URL
     where the backend will be reachable, e.g. `https://api.yourdomain.com/api/v1`
   - `CORS_ORIGINS` in `backend/.env` — must include the frontend's public URL

5. **Build and start services**:
   ```bash
   docker compose up -d --build
   # or, CPU-only:
   docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d --build
   ```

6. **Run database migrations and seed voices**:
   ```bash
   docker compose exec api alembic upgrade head
   docker compose exec api python -m app.db.seed_voices
   ```
   Note: `seed_voices.py` registers voice catalog entries pointing at audio
   model files that are NOT included in this repo (licensing reasons — see
   `docs/VOICE_SETUP.md`). At minimum, provide one XTTS reference `.wav`
   (any 6-10s clean speech clip) at the path the seed script expects under
   `tts_models/xtts_speakers/`, or the app will run but voice generation
   will fail until a voice file is present. Follow `docs/VOICE_SETUP.md`
   for full details on sourcing/placing these files.

7. **Verify**: `curl https://<backend-url>/api/v1/health` should return
   `{"status":"ok",...}`. Then open the frontend URL, register an account,
   and confirm the dashboard loads.

8. **Report back to me**: once deployed, give me the live frontend URL so
   I can register and start using the tool from my phone's browser. Also
   tell me clearly if voice files or background music still need to be
   added before video generation will fully work, and what (if anything)
   is still incomplete or needs a decision from me (e.g. domain name,
   budget for GPU hosting, etc).

## Important constraints to respect
- Do not remove the free/open-source-only design (no paid LLM/TTS API
  calls were used anywhere in this codebase — keep it that way unless I
  explicitly ask you to change it).
- Do not commit `.env` files or secrets to GitHub.
- If you hit a genuine blocker (e.g. a hosting platform doesn't support
  GPU, or free tier resource limits crash the app), explain the tradeoff
  in plain language and ask me before picking a paid plan.
