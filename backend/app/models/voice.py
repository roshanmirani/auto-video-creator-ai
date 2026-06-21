import uuid

from sqlalchemy import Boolean, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Voice(Base):
    """Catalog of available TTS voices (both XTTS speaker references and Piper voice models)."""

    __tablename__ = "voices"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)        # e.g. "Aisha (Urdu, Female)"
    engine: Mapped[str] = mapped_column(String(20), nullable=False)       # xtts | piper
    language_code: Mapped[str] = mapped_column(String(10), nullable=False)  # ur, hi, en, ar, es, fr, de...
    gender: Mapped[str] = mapped_column(String(10), nullable=False)       # male | female
    # For XTTS: path to a reference speaker .wav used for voice cloning/conditioning
    # For Piper: path to the .onnx voice model
    model_reference: Mapped[str] = mapped_column(String(500), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
