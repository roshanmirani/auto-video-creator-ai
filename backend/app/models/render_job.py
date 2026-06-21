import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class RenderJobStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


class RenderStage(str, enum.Enum):
    SCRIPT_ANALYSIS = "script_analysis"
    SCENE_DETECTION = "scene_detection"
    FOOTAGE_SEARCH = "footage_search"
    VOICEOVER_GENERATION = "voiceover_generation"
    SUBTITLE_GENERATION = "subtitle_generation"
    VIDEO_RENDER = "video_render"
    THUMBNAIL_GENERATION = "thumbnail_generation"
    METADATA_GENERATION = "metadata_generation"
    DONE = "done"


class RenderJob(Base):
    """
    One row per pipeline run. The Celery chain updates `current_stage` and
    `progress_percent` as it moves through each step so the frontend can poll
    (or receive via websocket) live progress.
    """

    __tablename__ = "render_jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"))

    celery_task_id: Mapped[str] = mapped_column(String(155), nullable=True)
    status: Mapped[RenderJobStatus] = mapped_column(
        Enum(RenderJobStatus, name="render_job_status"), default=RenderJobStatus.QUEUED
    )
    current_stage: Mapped[RenderStage] = mapped_column(
        Enum(RenderStage, name="render_stage"), default=RenderStage.SCRIPT_ANALYSIS
    )
    progress_percent: Mapped[int] = mapped_column(Integer, default=0)
    log: Mapped[str] = mapped_column(Text, nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=True)

    project: Mapped["Project"] = relationship("Project", back_populates="render_jobs")
