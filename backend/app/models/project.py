import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class ProjectStatus(str, enum.Enum):
    DRAFT = "draft"
    ANALYZING = "analyzing"
    SCENES_READY = "scenes_ready"
    FETCHING_FOOTAGE = "fetching_footage"
    GENERATING_VOICEOVER = "generating_voiceover"
    GENERATING_SUBTITLES = "generating_subtitles"
    RENDERING = "rendering"
    COMPLETED = "completed"
    FAILED = "failed"


class VideoFormat(str, enum.Enum):
    LANDSCAPE_16_9 = "landscape_16_9"
    VERTICAL_9_16 = "vertical_9_16"
    SQUARE_1_1 = "square_1_1"


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))

    title: Mapped[str] = mapped_column(String(255), nullable=False, default="Untitled Project")
    raw_script: Mapped[str] = mapped_column(Text, nullable=False)
    detected_language: Mapped[str] = mapped_column(String(10), nullable=True)  # ISO 639-1, e.g. "ur", "en", "hi"

    status: Mapped[ProjectStatus] = mapped_column(
        Enum(ProjectStatus, name="project_status"), default=ProjectStatus.DRAFT
    )
    video_format: Mapped[VideoFormat] = mapped_column(
        Enum(VideoFormat, name="video_format"), default=VideoFormat.LANDSCAPE_16_9
    )

    voice_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("voices.id"), nullable=True)
    tts_engine: Mapped[str] = mapped_column(String(20), default="xtts")  # xtts | piper
    subtitle_style: Mapped[str] = mapped_column(String(30), default="word_by_word_bold")
    burn_subtitles: Mapped[bool] = mapped_column(default=True)
    add_background_music: Mapped[bool] = mapped_column(default=True)
    bgm_track: Mapped[str] = mapped_column(String(255), nullable=True)

    # AI-generated metadata
    ai_title_suggestions: Mapped[list] = mapped_column(JSONB, default=list)
    ai_description: Mapped[str] = mapped_column(Text, nullable=True)
    ai_hashtags: Mapped[list] = mapped_column(JSONB, default=list)
    thumbnail_url: Mapped[str] = mapped_column(String(500), nullable=True)

    duration_seconds: Mapped[float] = mapped_column(default=0.0)
    final_video_url: Mapped[str] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    owner: Mapped["User"] = relationship("User", back_populates="projects")
    scenes: Mapped[list["Scene"]] = relationship(
        "Scene", back_populates="project", cascade="all, delete-orphan", order_by="Scene.scene_index"
    )
    render_jobs: Mapped[list["RenderJob"]] = relationship(
        "RenderJob", back_populates="project", cascade="all, delete-orphan"
    )
