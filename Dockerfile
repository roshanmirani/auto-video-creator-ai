# ============================================================
# Auto Video Creator AI — Backend Dockerfile
# Base: CUDA-enabled image so XTTS / faster-whisper can use GPU acceleration.
# Falls back gracefully to CPU at runtime if no GPU is exposed to the container
# (see XTTS_DEVICE / WHISPER_DEVICE env vars).
# ============================================================
FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

# ---- System dependencies ----
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.11 python3.11-venv python3-pip \
    ffmpeg \
    fonts-dejavu fonts-noto fonts-noto-cjk \
    curl ca-certificates git build-essential \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

RUN ln -sf /usr/bin/python3.11 /usr/bin/python3 && \
    ln -sf /usr/bin/python3.11 /usr/bin/python

# ---- Piper TTS binary (CPU fallback engine) ----
RUN curl -L -o /tmp/piper.tar.gz \
    https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_amd64.tar.gz \
    && tar -xzf /tmp/piper.tar.gz -C /opt \
    && ln -s /opt/piper/piper /usr/local/bin/piper \
    && rm /tmp/piper.tar.gz

WORKDIR /app

# ---- Python dependencies (cached layer) ----
COPY requirements.txt .
RUN pip3 install --upgrade pip && \
    pip3 install --no-cache-dir -r requirements.txt

# ---- NLTK data needed by the lightweight NLP steps ----
RUN python3 -c "import nltk; nltk.download('punkt', quiet=True)" || true

# ---- Application code ----
COPY . .

# ---- Runtime directories ----
RUN mkdir -p /app/storage/uploads /app/storage/footage_cache /app/storage/tts_cache \
    /app/storage/renders /app/storage/thumbnails \
    /app/tts_models/piper /app/tts_models/xtts_speakers /app/assets/music

EXPOSE 8000

# Default command runs the API; docker-compose overrides this for worker/beat services.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
