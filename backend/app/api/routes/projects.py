import math
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models.project import Project, ProjectStatus
from app.models.render_job import RenderJob, RenderJobStatus
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectDetailOut, ProjectListOut, ProjectOut
from app.schemas.render_job import RenderJobOut
from app.workers.pipeline_tasks import generate_video_task

router = APIRouter(prefix="/projects", tags=["projects"])


async def _check_quota(user: User, db: AsyncSession):
    """Free-plan monthly video cap — GPU/CPU compute isn't free even if the
    software stack is, so a basic quota keeps self-hosted costs predictable."""
    if user.plan != "free":
        return

    month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    result = await db.execute(
        select(func.count(Project.id)).where(
            Project.owner_id == user.id,
            Project.created_at >= month_start,
        )
    )
    count = result.scalar_one()
    if count >= settings.FREE_PLAN_MONTHLY_VIDEO_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Free plan limit reached ({settings.FREE_PLAN_MONTHLY_VIDEO_LIMIT} videos/month). "
                   f"Upgrade your plan to continue.",
        )


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    await _check_quota(user, db)

    project = Project(
        owner_id=user.id,
        title=payload.title or "Untitled Project",
        raw_script=payload.script,
        video_format=payload.video_format,
        voice_id=payload.voice_id,
        tts_engine=payload.tts_engine,
        subtitle_style=payload.subtitle_style,
        burn_subtitles=payload.burn_subtitles,
        add_background_music=payload.add_background_music,
        bgm_track=payload.bgm_track,
        status=ProjectStatus.DRAFT,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)

    return ProjectOut.model_validate(project)


@router.post("/{project_id}/generate", response_model=RenderJobOut, status_code=status.HTTP_202_ACCEPTED)
async def generate_video(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    One-click video generation: kicks off the full Celery pipeline
    (script analysis -> scenes -> footage -> voiceover -> subtitles -> render).
    """
    project = await _get_owned_project(project_id, db, user)

    if project.status in (
        ProjectStatus.ANALYZING, ProjectStatus.SCENES_READY, ProjectStatus.FETCHING_FOOTAGE,
        ProjectStatus.GENERATING_VOICEOVER, ProjectStatus.GENERATING_SUBTITLES, ProjectStatus.RENDERING,
    ):
        raise HTTPException(status_code=409, detail="A generation job is already in progress for this project")

    job = RenderJob(project_id=project.id, status=RenderJobStatus.QUEUED)
    db.add(job)
    await db.commit()
    await db.refresh(job)

    generate_video_task.delay(str(project.id), str(job.id))

    return RenderJobOut.model_validate(job)


@router.get("", response_model=ProjectListOut)
async def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: ProjectStatus | None = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = select(Project).where(Project.owner_id == user.id)
    count_query = select(func.count(Project.id)).where(Project.owner_id == user.id)

    if status_filter:
        query = query.where(Project.status == status_filter)
        count_query = count_query.where(Project.status == status_filter)

    total = (await db.execute(count_query)).scalar_one()

    query = query.order_by(Project.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    projects = result.scalars().all()

    return ProjectListOut(
        items=[ProjectOut.model_validate(p) for p in projects],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{project_id}", response_model=ProjectDetailOut)
async def get_project(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.scenes))
        .where(Project.id == project_id, Project.owner_id == user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    return ProjectDetailOut.model_validate(project)


@router.get("/{project_id}/render-status", response_model=RenderJobOut)
async def get_latest_render_status(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    await _get_owned_project(project_id, db, user)

    result = await db.execute(
        select(RenderJob)
        .where(RenderJob.project_id == project_id)
        .order_by(RenderJob.started_at.desc())
        .limit(1)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="No render job found for this project")

    return RenderJobOut.model_validate(job)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = await _get_owned_project(project_id, db, user)
    await db.delete(project)
    await db.commit()


async def _get_owned_project(project_id: uuid.UUID, db: AsyncSession, user: User) -> Project:
    result = await db.execute(select(Project).where(Project.id == project_id, Project.owner_id == user.id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project
