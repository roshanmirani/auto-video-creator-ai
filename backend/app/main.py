"""
FastAPI application entrypoint.
Run locally with: uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
In Docker, this is the command run inside the `backend` (api) container.
"""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from loguru import logger

from app.api.router import api_router
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered script-to-video generation platform — paste a script, get a finished MP4.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve rendered videos / thumbnails directly (in production, prefer fronting
# this with nginx or a CDN — see docker/nginx.conf).
os.makedirs(settings.RENDERS_DIR, exist_ok=True)
os.makedirs(settings.THUMBNAILS_DIR, exist_ok=True)
app.mount("/media/renders", StaticFiles(directory=settings.RENDERS_DIR), name="renders")
app.mount("/media/thumbnails", StaticFiles(directory=settings.THUMBNAILS_DIR), name="thumbnails")

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.on_event("startup")
async def on_startup():
    logger.info(f"{settings.APP_NAME} backend starting in {settings.ENV} mode")
    for path in (settings.UPLOADS_DIR, settings.FOOTAGE_CACHE_DIR, settings.TTS_CACHE_DIR,
                 settings.RENDERS_DIR, settings.THUMBNAILS_DIR):
        os.makedirs(path, exist_ok=True)


@app.get("/")
async def root():
    return {"app": settings.APP_NAME, "status": "running", "docs": "/docs"}
