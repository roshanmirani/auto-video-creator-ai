# Deployment Guide

## 1. Prerequisites

### Hardware
- **GPU deployment (recommended):** NVIDIA GPU with ≥8GB VRAM (e.g. RTX
  3060/4060 or better, or a cloud GPU instance — A10G/T4 class is sufficient
  for moderate throughput). XTTS-v2 and faster-whisper both benefit
  significantly from GPU acceleration.
- **CPU-only deployment:** works, but XTTS-v2 voiceover generation will be
  considerably slower (expect several minutes per video rather than
  seconds-to-tens-of-seconds). Piper is recommended as the primary TTS
  engine in CPU-only deployments.
- **Disk:** at least 30GB free for TTS models, stock footage cache, and
  rendered video storage. Plan more if you expect high volume — set up a
  retention/cleanup policy for `storage/renders` and `footage_cache` if
  disk is constrained.

### Software
- Docker Engine ≥ 24.0 and Docker Compose v2
- (GPU only) [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)
  installed on the host, and NVIDIA drivers ≥ 535
- A domain name (for production, to obtain a TLS certificate)

### Accounts (all free tier)
- [Pexels API key](https://www.pexels.com/api/) — free signup
- [Pixabay API key](https://pixabay.com/api/docs/) — free signup

## 2. GPU host setup (skip if CPU-only)

```bash
# Verify the host sees the GPU
nvidia-smi

# Install NVIDIA Container Toolkit (Ubuntu/Debian example)
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | \
  sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
  sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list

sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker

# Verify Docker can see the GPU
docker run --rm --gpus all nvidia/cuda:12.1.1-base-ubuntu22.04 nvidia-smi
```

## 3. Clone and configure

```bash
git clone <this-repo>
cd auto-video-creator-ai
make setup
```

This copies `.env.example` → `.env` at the root, `backend/`, and
`frontend/`. Edit each:

### `backend/.env` — required changes
```ini
SECRET_KEY=<generate with: openssl rand -hex 32>
POSTGRES_PASSWORD=<a strong password>
DATABASE_URL=postgresql+asyncpg://avc_user:<same password>@postgres:5432/auto_video_creator
DATABASE_URL_SYNC=postgresql+psycopg2://avc_user:<same password>@postgres:5432/auto_video_creator
PEXELS_API_KEY=<your key>
PIXABAY_API_KEY=<your key>
CORS_ORIGINS=https://yourdomain.com
PUBLIC_BASE_URL=https://api.yourdomain.com
# GPU host: leave as-is (XTTS_DEVICE=cuda, WHISPER_DEVICE=cuda)
# CPU-only host: set XTTS_DEVICE=cpu, WHISPER_DEVICE=cpu, WHISPER_COMPUTE_TYPE=int8
```

### `.env` (root) — must match backend Postgres credentials
```ini
POSTGRES_USER=avc_user
POSTGRES_PASSWORD=<same password as backend/.env>
POSTGRES_DB=auto_video_creator
```

### `frontend/.env`
```ini
NEXT_PUBLIC_API_BASE_URL=https://api.yourdomain.com/api/v1
```

## 4. Install TTS voice models

The pipeline ships with no bundled voice audio (licensing reasons — you
choose/own your reference voices). See `docs/VOICE_SETUP.md` for full
instructions. Minimal viable setup for a first test:

```bash
mkdir -p tts_models/xtts_speakers tts_models/piper

# XTTS: any 6-10s clean speech .wav per voice, e.g.:
cp my_voice_sample.wav tts_models/xtts_speakers/default_female.wav

# Piper: download an official model
curl -L -o tts_models/piper/en_US-amy-medium.onnx \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx
curl -L -o tts_models/piper/en_US-amy-medium.onnx.json \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx.json
```

## 5. Add background music (optional but recommended)

Drop royalty-free tracks into `assets/music/<mood>/` — see
`assets/music/README.md`. Without any tracks, `add_background_music` will
simply produce voiceover-only audio (the pipeline degrades gracefully).

## 6. Build and start

```bash
# GPU host
make up

# CPU-only host
make up-cpu
```

First build will take a while — it downloads the CUDA base image, installs
PyTorch/TTS/faster-whisper, and on first API/worker startup, XTTS will
download its model weights (~2GB) automatically into the container's model
cache. This happens once; subsequent restarts reuse the cached model
(consider adding a named volume for `~/.local/share/tts` if you want this
to survive container rebuilds, not just restarts).

## 7. Initialize the database

```bash
make migrate
make seed-voices
```

`make seed-voices` populates the `voices` table with the default catalog
referenced in `docs/VOICE_SETUP.md` — it inserts rows pointing at the
`.wav`/`.onnx` files you placed in step 4. Voices whose reference file
doesn't exist will fail at generation time with a clear error, not at seed
time, so you can seed the full catalog and fill in files incrementally.

## 8. Verify

```bash
curl http://localhost:8000/api/v1/health
# {"status":"ok","service":"auto-video-creator-ai-backend"}
```

Open http://localhost:3000, register an account, paste a short test script,
and generate a video. Watch progress in the dashboard, or tail worker logs:

```bash
docker compose logs -f worker
```

## 9. Production hardening

### TLS / reverse proxy
The `nginx` service in `docker-compose.yml` is behind the `production`
profile:

```bash
docker compose --profile production up -d
```

Obtain a certificate (e.g. via `certbot`) and place `fullchain.pem` /
`privkey.pem` under `docker/nginx/certs/`, then uncomment the HTTPS server
block in `docker/nginx/nginx.conf` and the HTTP→HTTPS redirect.

### Secrets
Never commit `.env` files. In production, prefer injecting secrets via your
orchestrator's secret store (Docker Swarm secrets, Kubernetes Secrets, or
your cloud provider's secrets manager) rather than plain `.env` files on
disk.

### Database backups
```bash
docker compose exec postgres pg_dump -U avc_user auto_video_creator > backup_$(date +%F).sql
```
Automate this on a cron schedule and ship backups off-host.

### Storage growth
Rendered videos, footage cache, and TTS cache all grow unbounded by
default. Recommended: a scheduled job (cron + `find ... -mtime +N -delete`,
or a small Celery beat task) to prune `storage/renders` for projects past a
retention window, and `storage/footage_cache` entries not referenced by any
recent project.

### Scaling the worker
Each `worker` container processes jobs from the `rendering` queue with
`--concurrency=2`. For higher throughput on a single GPU, keep concurrency
modest (XTTS and Whisper are VRAM-hungry); for multiple GPUs, run multiple
worker replicas, each pinned to a different GPU via
`NVIDIA_VISIBLE_DEVICES`.

### Monitoring
Flower (http://localhost:5555) gives task-level visibility. For
production, put it behind nginx auth or restrict it to an internal network
— it is not authenticated by default.

## 10. Updating

```bash
git pull
docker compose build
docker compose up -d
docker compose exec api alembic upgrade head
```

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Worker fails immediately with CUDA errors | NVIDIA Container Toolkit not installed/configured on host, or `deploy.resources` GPU block left in a CPU-only deployment |
| "No stock footage could be found" | `PEXELS_API_KEY` / `PIXABAY_API_KEY` missing or invalid; check `docker compose logs api` |
| XTTS voice sounds wrong / generic | The seeded `model_reference` path doesn't point at a real file — check `tts_models/xtts_speakers/` |
| Subtitles missing or empty | `faster-whisper` model failed to load — check `WHISPER_DEVICE`/`WHISPER_COMPUTE_TYPE`, and that the container has enough VRAM/RAM |
| 401 errors immediately after login | `SECRET_KEY` differs between API restarts (don't regenerate it on every deploy) |
| Videos render but have no background music | No files present under `assets/music/<mood>/` for the dominant scene mood |
