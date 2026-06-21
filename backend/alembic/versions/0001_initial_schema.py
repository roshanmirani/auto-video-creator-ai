"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-20 00:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---- Enums ----
    project_status = postgresql.ENUM(
        "draft", "analyzing", "scenes_ready", "fetching_footage", "generating_voiceover",
        "generating_subtitles", "rendering", "completed", "failed",
        name="project_status",
    )
    video_format = postgresql.ENUM(
        "landscape_16_9", "vertical_9_16", "square_1_1",
        name="video_format",
    )
    render_job_status = postgresql.ENUM(
        "queued", "running", "success", "failed",
        name="render_job_status",
    )
    render_stage = postgresql.ENUM(
        "script_analysis", "scene_detection", "footage_search", "voiceover_generation",
        "subtitle_generation", "video_render", "thumbnail_generation", "metadata_generation", "done",
        name="render_stage",
    )

    bind = op.get_bind()
    project_status.create(bind, checkfirst=True)
    video_format.create(bind, checkfirst=True)
    render_job_status.create(bind, checkfirst=True)
    render_stage.create(bind, checkfirst=True)

    # ---- users ----
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=True),
        sa.Column("plan", sa.String(50), nullable=False, server_default="free"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_superuser", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # ---- voices ----
    op.create_table(
        "voices",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("engine", sa.String(20), nullable=False),
        sa.Column("language_code", sa.String(10), nullable=False),
        sa.Column("gender", sa.String(10), nullable=False),
        sa.Column("model_reference", sa.String(500), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_voices_language_code", "voices", ["language_code"])

    # ---- projects ----
    op.create_table(
        "projects",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False, server_default="Untitled Project"),
        sa.Column("raw_script", sa.Text(), nullable=False),
        sa.Column("detected_language", sa.String(10), nullable=True),
        sa.Column("status", project_status, nullable=False, server_default="draft"),
        sa.Column("video_format", video_format, nullable=False, server_default="landscape_16_9"),
        sa.Column("voice_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("voices.id"), nullable=True),
        sa.Column("tts_engine", sa.String(20), nullable=False, server_default="xtts"),
        sa.Column("subtitle_style", sa.String(30), nullable=False, server_default="word_by_word_bold"),
        sa.Column("burn_subtitles", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("add_background_music", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("bgm_track", sa.String(255), nullable=True),
        sa.Column("ai_title_suggestions", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("ai_description", sa.Text(), nullable=True),
        sa.Column("ai_hashtags", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("thumbnail_url", sa.String(500), nullable=True),
        sa.Column("duration_seconds", sa.Float(), nullable=False, server_default="0"),
        sa.Column("final_video_url", sa.String(500), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_projects_owner_id", "projects", ["owner_id"])
    op.create_index("ix_projects_status", "projects", ["status"])
    op.create_index("ix_projects_created_at", "projects", ["created_at"])

    # ---- footage_assets ----
    op.create_table(
        "footage_assets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("provider_asset_id", sa.String(100), nullable=False),
        sa.Column("source_url", sa.String(1000), nullable=False),
        sa.Column("download_url", sa.String(1000), nullable=False),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("tags", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("thumbnail_url", sa.String(1000), nullable=True),
        sa.Column("local_cache_path", sa.String(500), nullable=True),
        sa.Column("relevance_score", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(
        "ix_footage_assets_provider_asset", "footage_assets", ["provider", "provider_asset_id"], unique=True
    )

    # ---- scenes ----
    op.create_table(
        "scenes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scene_index", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("keywords", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("visual_concept", sa.String(500), nullable=True),
        sa.Column("mood", sa.String(50), nullable=True),
        sa.Column("suggested_effect", sa.String(50), nullable=True),
        sa.Column("selected_footage_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("footage_assets.id"), nullable=True),
        sa.Column("footage_candidates", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("voiceover_audio_path", sa.String(500), nullable=True),
        sa.Column("voiceover_duration_seconds", sa.Float(), nullable=True),
        sa.Column("word_timestamps", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("timeline_start", sa.Float(), nullable=True),
        sa.Column("timeline_end", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_scenes_project_id", "scenes", ["project_id"])
    op.create_index("ix_scenes_project_scene_index", "scenes", ["project_id", "scene_index"], unique=True)

    # ---- render_jobs ----
    op.create_table(
        "render_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("celery_task_id", sa.String(155), nullable=True),
        sa.Column("status", render_job_status, nullable=False, server_default="queued"),
        sa.Column("current_stage", render_stage, nullable=False, server_default="script_analysis"),
        sa.Column("progress_percent", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("log", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
    )
    op.create_index("ix_render_jobs_project_id", "render_jobs", ["project_id"])
    op.create_index("ix_render_jobs_status", "render_jobs", ["status"])


def downgrade() -> None:
    op.drop_table("render_jobs")
    op.drop_table("scenes")
    op.drop_table("footage_assets")
    op.drop_table("projects")
    op.drop_table("voices")
    op.drop_table("users")

    bind = op.get_bind()
    postgresql.ENUM(name="render_stage").drop(bind, checkfirst=True)
    postgresql.ENUM(name="render_job_status").drop(bind, checkfirst=True)
    postgresql.ENUM(name="video_format").drop(bind, checkfirst=True)
    postgresql.ENUM(name="project_status").drop(bind, checkfirst=True)
