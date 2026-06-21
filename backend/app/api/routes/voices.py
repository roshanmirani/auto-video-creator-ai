from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.voice import Voice
from app.schemas.render_job import VoiceOut

router = APIRouter(prefix="/voices", tags=["voices"])


@router.get("", response_model=list[VoiceOut])
async def list_voices(
    language_code: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = select(Voice).where(Voice.is_active == True)  # noqa: E712
    if language_code:
        query = query.where(Voice.language_code == language_code)

    result = await db.execute(query.order_by(Voice.language_code, Voice.gender))
    voices = result.scalars().all()
    return [VoiceOut.model_validate(v) for v in voices]
