"""
Central application configuration.
All values are overridable via environment variables / .env file.
See .env.example for the full list.
"""
from functools import lru_cache
from typing import List

from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # ---- App ----
    APP_NAME: str = "Auto Video Creator AI"
    ENV: str = "development"  # development | staging | production
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # ---- CORS ----
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def split_cors(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    # ---- Database ----
    DATABASE_URL: str = "postgresql+asyncpg://avc_user:avc_password@postgres:5432/auto_video_creator"
    DATABASE_URL_SYNC: str = "postgresql+psycopg2://avc_user:avc_password@postgres:5432/auto_video_creator"

    # ---- Redis / Celery ----
    REDIS_URL: str = "redis://redis:6379/0"
    CELERY_BROKER_URL: str = "redis://redis:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/2"

    # ---- Storage ----
    STORAGE_BACKEND: str = "local"  # local | s3
    STORAGE_ROOT: str = "/app/storage"
    UPLOADS_DIR: str = "/app/storage/uploads"
    FOOTAGE_CACHE_DIR: str = "/app/storage/footage_cache"
    TTS_CACHE_DIR: str = "/app/storage/tts_cache"
    RENDERS_DIR: str = "/app/storage/renders"
    THUMBNAILS_DIR: str = "/app/storage/thumbnails"
    PUBLIC_BASE_URL: str = "http://localhost:8000"

    # S3 / MinIO (optional, used when STORAGE_BACKEND=s3)
    S3_ENDPOINT_URL: str = ""
    S3_BUCKET: str = "auto-video-creator"
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_REGION: str = "us-east-1"

    # ---- Free stock footage APIs ----
    PEXELS_API_KEY: str = ""
    PIXABAY_API_KEY: str = ""
    MIXKIT_ENABLED: bool = True  # Mixkit has no official API; scraping-friendly catalog used as 3rd source

    STOCK_RESULTS_PER_SCENE: int = 6
    STOCK_MIN_DURATION_SECONDS: float = 3.0

    # ---- TTS ----
    TTS_DEFAULT_ENGINE: str = "xtts"  # xtts | piper
    XTTS_MODEL_NAME: str = "tts_models/multilingual/multi-dataset/xtts_v2"
    XTTS_DEVICE: str = "cuda"  # cuda | cpu
    PIPER_VOICES_DIR: str = "/app/tts_models/piper"
    XTTS_SPEAKERS_DIR: str = "/app/tts_models/xtts_speakers"

    # ---- Subtitles ----
    WHISPER_MODEL_SIZE: str = "small"  # tiny|base|small|medium|large-v3 (for word-level timestamps)
    WHISPER_DEVICE: str = "cuda"  # cuda | cpu
    WHISPER_COMPUTE_TYPE: str = "float16"  # float16 | int8

    # ---- Rendering ----
    FFMPEG_BINARY: str = "ffmpeg"
    FFPROBE_BINARY: str = "ffprobe"
    DEFAULT_FPS: int = 30
    BGM_LIBRARY_DIR: str = "/app/assets/music"
    BGM_DEFAULT_VOLUME_DB: float = -22.0

    # ---- Celery task limits ----
    RENDER_TASK_SOFT_TIME_LIMIT: int = 60 * 30  # 30 min
    RENDER_TASK_HARD_TIME_LIMIT: int = 60 * 40  # 40 min

    # ---- Plans / quotas (simple cost-control even though tools are free, GPU time isn't) ----
    FREE_PLAN_MONTHLY_VIDEO_LIMIT: int = 5
    FREE_PLAN_MAX_DURATION_SECONDS: int = 180


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
