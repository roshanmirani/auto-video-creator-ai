import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.render_job import RenderJobStatus, RenderStage


class RenderJobOut(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    status: RenderJobStatus
    current_stage: RenderStage
    progress_percent: int
    error_message: str | None
    started_at: datetime
    finished_at: datetime | None
    duration_seconds: float | None

    model_config = {"from_attributes": True}


class VoiceOut(BaseModel):
    id: uuid.UUID
    name: str
    engine: str
    language_code: str
    gender: str

    model_config = {"from_attributes": True}
