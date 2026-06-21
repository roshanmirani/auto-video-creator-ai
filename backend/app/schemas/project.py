import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.project import ProjectStatus, VideoFormat


class ProjectCreate(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    script: str = Field(min_length=10, description="Raw script in any supported language")
    video_format: VideoFormat = VideoFormat.LANDSCAPE_16_9
    voice_id: uuid.UUID | None = None
    tts_engine: str = Field(default="xtts", pattern="^(xtts|piper)$")
    subtitle_style: str = "word_by_word_bold"
    burn_subtitles: bool = True
    add_background_music: bool = True
    bgm_track: str | None = None


class SceneOut(BaseModel):
    id: uuid.UUID
    scene_index: int
    text: str
    keywords: list[str]
    visual_concept: str | None
    mood: str | None
    suggested_effect: str | None
    voiceover_duration_seconds: float | None
    timeline_start: float | None
    timeline_end: float | None

    model_config = {"from_attributes": True}


class ProjectOut(BaseModel):
    id: uuid.UUID
    title: str
    raw_script: str
    detected_language: str | None
    status: ProjectStatus
    video_format: VideoFormat
    tts_engine: str
    subtitle_style: str
    burn_subtitles: bool
    add_background_music: bool
    ai_title_suggestions: list[str]
    ai_description: str | None
    ai_hashtags: list[str]
    thumbnail_url: str | None
    duration_seconds: float
    final_video_url: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectDetailOut(ProjectOut):
    scenes: list[SceneOut] = []


class ProjectListOut(BaseModel):
    items: list[ProjectOut]
    total: int
    page: int
    page_size: int
