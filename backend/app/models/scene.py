import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Scene(Base):
    __tablename__ = "scenes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"))

    scene_index: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    # NLP analysis output
    keywords: Mapped[list] = mapped_column(JSONB, default=list)        # extracted search keywords
    visual_concept: Mapped[str] = mapped_column(String(500), nullable=True)  # short visual description
    mood: Mapped[str] = mapped_column(String(50), nullable=True)       # e.g. tense, calm, dramatic, informative
    suggested_effect: Mapped[str] = mapped_column(String(50), nullable=True)  # zoom_in | zoom_out | pan | static

    # Footage selection
    selected_footage_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("footage_assets.id"), nullable=True
    )
    footage_candidates: Mapped[list] = mapped_column(JSONB, default=list)  # cached search results (top N)

    # Voiceover
    voiceover_audio_path: Mapped[str] = mapped_column(String(500), nullable=True)
    voiceover_duration_seconds: Mapped[float] = mapped_column(Float, nullable=True)

    # Subtitle word timestamps for this scene: [{word, start, end}, ...]
    word_timestamps: Mapped[list] = mapped_column(JSONB, default=list)

    # Timeline placement (computed once all scene durations are known)
    timeline_start: Mapped[float] = mapped_column(Float, nullable=True)
    timeline_end: Mapped[float] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    project: Mapped["Project"] = relationship("Project", back_populates="scenes")
    selected_footage: Mapped["FootageAsset"] = relationship("FootageAsset", foreign_keys=[selected_footage_id])
