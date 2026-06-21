import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class FootageAsset(Base):
    """
    Caches metadata (and eventually the downloaded file) for a stock video clip
    pulled from a free footage provider, so repeated searches for similar
    keywords don't re-hit the provider API and re-download the same file.
    """

    __tablename__ = "footage_assets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    provider: Mapped[str] = mapped_column(String(20), nullable=False)  # pexels | pixabay | mixkit
    provider_asset_id: Mapped[str] = mapped_column(String(100), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    download_url: Mapped[str] = mapped_column(String(1000), nullable=False)

    width: Mapped[int] = mapped_column(Integer, nullable=True)
    height: Mapped[int] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=True)
    tags: Mapped[list] = mapped_column(JSONB, default=list)
    thumbnail_url: Mapped[str] = mapped_column(String(1000), nullable=True)

    local_cache_path: Mapped[str] = mapped_column(String(500), nullable=True)
    relevance_score: Mapped[float] = mapped_column(Float, nullable=True)  # set per-search, not persisted as truth

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = ()
