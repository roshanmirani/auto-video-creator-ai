"""
The master pipeline task. One Celery task drives all 8 AI workflow steps for
a project, updating the RenderJob row's stage/progress as it goes so the
frontend dashboard can show live status. Each stage is wrapped so a failure
anywhere produces a clear, stage-attributed error message on the project
rather than a generic traceback.

Steps (per the spec):
  1. User enters script        -> already done by the API route that created Project
  2. AI analyzes script        -> _stage_script_analysis
  3. AI creates scenes         -> _stage_scene_detection
  4. AI finds stock footage    -> _stage_footage_search (+ download/cache)
  5. AI creates voiceover      -> _stage_voiceover
  6. AI generates subtitles    -> _stage_subtitles
  7. AI renders video          -> _stage_render (clip prep, transitions, audio mix, burn-in)
  8. User downloads MP4        -> final_video_url is set; frontend exposes Download button
     (+ thumbnail / title / description / hashtags generated alongside step 7-8)
"""
import asyncio
import os
import traceback
import uuid
from datetime import datetime, timezone

from loguru import logger
from sqlalchemy import select

from app.core.config import settings
from app.db.session_sync import get_sync_db
from app.models.project import Project, ProjectStatus
from app.models.render_job import RenderJob, RenderJobStatus, RenderStage
from app.models.scene import Scene
from app.models.voice import Voice
from app.services.ai.metadata_generation import generate_video_metadata
from app.services.ai.scene_detection import DetectedScene, detect_scenes
from app.services.ai.script_analysis import analyze_script
from app.services.footage.downloader import download_and_cache_footage
from app.services.footage.matcher import find_footage_for_all_scenes
from app.services.render.audio_mix import mix_voiceover_with_bgm, pick_bgm_track
from app.services.render.final_assembly import assemble_final_video
from app.services.render.formats import get_dimensions
from app.services.render.scene_clip import prepare_scene_clip
from app.services.render.thumbnail import generate_thumbnail
from app.services.render.timeline import (
    compute_timeline_offsets,
    concat_video_with_transitions,
    concat_voiceover_audio,
)
from app.services.subtitles.builder import write_subtitle_files
from app.services.subtitles.whisper_align import build_scene_subtitle_words
from app.services.tts.orchestrator import generate_scene_voiceover
from app.workers.celery_app import celery_app


def _run_async(coro):
    """Helper to run an async coroutine (e.g. httpx-based footage search) from
    inside a synchronous Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def _update_job(db, job: RenderJob, *, stage: RenderStage = None, progress: int = None,
                 status: RenderJobStatus = None, error: str = None):
    if stage is not None:
        job.current_stage = stage
    if progress is not None:
        job.progress_percent = progress
    if status is not None:
        job.status = status
    if error is not None:
        job.error_message = error
    db.add(job)
    db.flush()


def _set_project_status(db, project: Project, status: ProjectStatus, error: str = None):
    project.status = status
    if error is not None:
        project.error_message = error
    db.add(project)
    db.flush()


@celery_app.task(bind=True, name="pipeline.generate_video")
def generate_video_task(self, project_id: str, render_job_id: str):
    with get_sync_db() as db:
        project = db.execute(select(Project).where(Project.id == uuid.UUID(project_id))).scalar_one()
        job = db.execute(select(RenderJob).where(RenderJob.id == uuid.UUID(render_job_id))).scalar_one()
        job.celery_task_id = self.request.id
        _update_job(db, job, status=RenderJobStatus.RUNNING)

    try:
        _execute_pipeline(project_id, render_job_id)
    except Exception as exc:
        logger.exception(f"Pipeline failed for project {project_id}")
        with get_sync_db() as db:
            project = db.execute(select(Project).where(Project.id == uuid.UUID(project_id))).scalar_one()
            job = db.execute(select(RenderJob).where(RenderJob.id == uuid.UUID(render_job_id))).scalar_one()
            error_text = f"{exc}\n{traceback.format_exc()[-1500:]}"
            _set_project_status(db, project, ProjectStatus.FAILED, error=str(exc))
            _update_job(db, job, status=RenderJobStatus.FAILED, error=error_text)
        raise


def _execute_pipeline(project_id: str, render_job_id: str):
    project_dir = os.path.join(settings.STORAGE_ROOT, "projects", project_id)
    os.makedirs(project_dir, exist_ok=True)

    # ---------- Stage: Script Analysis ----------
    with get_sync_db() as db:
        project = db.execute(select(Project).where(Project.id == uuid.UUID(project_id))).scalar_one()
        job = db.execute(select(RenderJob).where(RenderJob.id == uuid.UUID(render_job_id))).scalar_one()
        _set_project_status(db, project, ProjectStatus.ANALYZING)
        _update_job(db, job, stage=RenderStage.SCRIPT_ANALYSIS, progress=5)

        analysis = analyze_script(project.raw_script)
        project.detected_language = analysis["language_code"]
        db.add(project)
        db.flush()
        raw_script_cleaned = analysis["cleaned_script"]
        language_code = analysis["language_code"]
        video_format = project.video_format.value
        tts_engine = project.tts_engine
        subtitle_style = project.subtitle_style
        burn_subtitles = project.burn_subtitles
        add_bgm = project.add_background_music
        bgm_track_choice = project.bgm_track
        voice_id = project.voice_id

    # ---------- Stage: Scene Detection ----------
    detected_scenes: list[DetectedScene] = detect_scenes(raw_script_cleaned, language_code)
    if not detected_scenes:
        raise ValueError("Scene detection produced zero scenes — script may be empty after cleaning")

    with get_sync_db() as db:
        project = db.execute(select(Project).where(Project.id == uuid.UUID(project_id))).scalar_one()
        job = db.execute(select(RenderJob).where(RenderJob.id == uuid.UUID(render_job_id))).scalar_one()
        _set_project_status(db, project, ProjectStatus.SCENES_READY)
        _update_job(db, job, stage=RenderStage.SCENE_DETECTION, progress=15)

        scene_rows = []
        for ds in detected_scenes:
            scene_row = Scene(
                project_id=project.id,
                scene_index=ds.index,
                text=ds.text,
                keywords=ds.keywords,
                visual_concept=ds.visual_concept,
                mood=ds.mood,
                suggested_effect=ds.suggested_effect,
            )
            db.add(scene_row)
            scene_rows.append(scene_row)
        db.flush()
        scene_ids = [str(s.id) for s in scene_rows]

    # ---------- Stage: Stock Footage Search ----------
    with get_sync_db() as db:
        project = db.execute(select(Project).where(Project.id == uuid.UUID(project_id))).scalar_one()
        job = db.execute(select(RenderJob).where(RenderJob.id == uuid.UUID(render_job_id))).scalar_one()
        _set_project_status(db, project, ProjectStatus.FETCHING_FOOTAGE)
        _update_job(db, job, stage=RenderStage.FOOTAGE_SEARCH, progress=25)

    footage_by_index = _run_async(find_footage_for_all_scenes(detected_scenes))

    local_clip_paths: dict[int, str] = {}
    with get_sync_db() as db:
        for ds in detected_scenes:
            candidates = footage_by_index.get(ds.index, [])
            scene_row = db.execute(
                select(Scene).where(Scene.id == uuid.UUID(scene_ids[ds.index]))
            ).scalar_one()
            scene_row.footage_candidates = candidates
            if candidates:
                best = candidates[0]
                local_path = _run_async(
                    download_and_cache_footage(best["provider"], best["provider_asset_id"], best["download_url"])
                )
                local_clip_paths[ds.index] = local_path
            db.add(scene_row)
        db.flush()

    if not local_clip_paths:
        raise RuntimeError(
            "No stock footage could be found/downloaded for any scene. "
            "Check PEXELS_API_KEY / PIXABAY_API_KEY configuration and network access."
        )

    # ---------- Stage: Voiceover Generation ----------
    with get_sync_db() as db:
        project = db.execute(select(Project).where(Project.id == uuid.UUID(project_id))).scalar_one()
        job = db.execute(select(RenderJob).where(RenderJob.id == uuid.UUID(render_job_id))).scalar_one()
        _set_project_status(db, project, ProjectStatus.GENERATING_VOICEOVER)
        _update_job(db, job, stage=RenderStage.VOICEOVER_GENERATION, progress=40)

        voice_reference = None
        if voice_id:
            voice = db.execute(select(Voice).where(Voice.id == voice_id)).scalar_one_or_none()
            if voice:
                voice_reference = voice.model_reference
        if not voice_reference:
            # Fallback to a default reference speaker/voice for the engine if no voice was selected
            voice_reference = (
                os.path.join(settings.XTTS_SPEAKERS_DIR, "default_female.wav")
                if tts_engine == "xtts"
                else os.path.join(settings.PIPER_VOICES_DIR, "default.onnx")
            )

    scene_audio_paths: dict[int, str] = {}
    scene_durations: dict[int, float] = {}
    with get_sync_db() as db:
        for ds in detected_scenes:
            voiceover_result = generate_scene_voiceover(
                project_id=project_id,
                scene_index=ds.index,
                text=ds.text,
                language_code=language_code,
                engine=tts_engine,
                voice_model_reference=voice_reference,
            )
            scene_audio_paths[ds.index] = voiceover_result["output_path"]
            scene_durations[ds.index] = voiceover_result["duration_seconds"]

            scene_row = db.execute(
                select(Scene).where(Scene.id == uuid.UUID(scene_ids[ds.index]))
            ).scalar_one()
            scene_row.voiceover_audio_path = voiceover_result["output_path"]
            scene_row.voiceover_duration_seconds = voiceover_result["duration_seconds"]
            db.add(scene_row)
        db.flush()

    # ---------- Stage: Subtitle Generation ----------
    with get_sync_db() as db:
        project = db.execute(select(Project).where(Project.id == uuid.UUID(project_id))).scalar_one()
        job = db.execute(select(RenderJob).where(RenderJob.id == uuid.UUID(render_job_id))).scalar_one()
        _set_project_status(db, project, ProjectStatus.GENERATING_SUBTITLES)
        _update_job(db, job, stage=RenderStage.SUBTITLE_GENERATION, progress=60)

    ordered_indices = [ds.index for ds in detected_scenes]
    duration_list = [scene_durations[i] for i in ordered_indices]
    timeline_offsets = compute_timeline_offsets(duration_list)

    all_words_global = []
    with get_sync_db() as db:
        for ds, (start_offset, end_offset) in zip(detected_scenes, timeline_offsets):
            scene_words = build_scene_subtitle_words(
                scene_audio_paths[ds.index], ds.text, language_code
            )
            for w in scene_words:
                all_words_global.append({
                    "word": w["word"],
                    "start": round(w["start"] + start_offset, 3),
                    "end": round(w["end"] + start_offset, 3),
                })

            scene_row = db.execute(
                select(Scene).where(Scene.id == uuid.UUID(scene_ids[ds.index]))
            ).scalar_one()
            scene_row.word_timestamps = scene_words
            scene_row.timeline_start = start_offset
            scene_row.timeline_end = end_offset
            db.add(scene_row)
        db.flush()

    total_duration = timeline_offsets[-1][1] if timeline_offsets else sum(duration_list)
    width, height = get_dimensions(video_format)

    subtitle_files = write_subtitle_files(
        all_words_global, subtitle_style, width, height,
        output_dir=os.path.join(project_dir, "subtitles"),
        basename="captions",
    )

    # ---------- Stage: Video Render ----------
    with get_sync_db() as db:
        project = db.execute(select(Project).where(Project.id == uuid.UUID(project_id))).scalar_one()
        job = db.execute(select(RenderJob).where(RenderJob.id == uuid.UUID(render_job_id))).scalar_one()
        _set_project_status(db, project, ProjectStatus.RENDERING)
        _update_job(db, job, stage=RenderStage.VIDEO_RENDER, progress=70)

    clips_dir = os.path.join(project_dir, "clips")
    prepared_clip_paths = []
    for idx, ds in enumerate(detected_scenes):
        clip_out = os.path.join(clips_dir, f"scene_{ds.index:03d}.mp4")
        prepare_scene_clip(
            source_clip_path=local_clip_paths.get(ds.index) or local_clip_paths[next(iter(local_clip_paths))],
            target_duration=scene_durations[ds.index],
            video_format=video_format,
            effect=ds.suggested_effect,
            output_path=clip_out,
        )
        prepared_clip_paths.append(clip_out)

    silent_video_path = os.path.join(project_dir, "silent_timeline.mp4")
    concat_video_with_transitions(prepared_clip_paths, duration_list, silent_video_path)

    narration_path = os.path.join(project_dir, "narration.wav")
    concat_voiceover_audio([scene_audio_paths[i] for i in ordered_indices], narration_path)

    bgm_path = pick_bgm_track([ds.mood for ds in detected_scenes], bgm_track_choice) if add_bgm else None
    mixed_audio_path = os.path.join(project_dir, "mixed_audio.aac")
    mix_voiceover_with_bgm(narration_path, bgm_path, mixed_audio_path, total_duration)

    final_video_path = os.path.join(settings.RENDERS_DIR, f"{project_id}.mp4")
    assemble_final_video(
        silent_video_path,
        mixed_audio_path,
        final_video_path,
        ass_subtitle_path=subtitle_files["ass_path"],
        burn_subtitles=burn_subtitles,
    )

    # ---------- Stage: Thumbnail + Metadata ----------
    with get_sync_db() as db:
        job = db.execute(select(RenderJob).where(RenderJob.id == uuid.UUID(render_job_id))).scalar_one()
        _update_job(db, job, stage=RenderStage.THUMBNAIL_GENERATION, progress=90)

    metadata = generate_video_metadata(
        detected_scenes, total_duration,
        language_label=language_code.upper(), language_code=language_code,
    )
    thumbnail_path = os.path.join(settings.THUMBNAILS_DIR, f"{project_id}.jpg")
    title_for_thumb = metadata["title_suggestions"][0] if metadata["title_suggestions"] else "Untitled"
    generate_thumbnail(final_video_path, title_for_thumb, thumbnail_path)

    # ---------- Finalize ----------
    with get_sync_db() as db:
        project = db.execute(select(Project).where(Project.id == uuid.UUID(project_id))).scalar_one()
        job = db.execute(select(RenderJob).where(RenderJob.id == uuid.UUID(render_job_id))).scalar_one()

        project.duration_seconds = total_duration
        project.final_video_url = f"{settings.PUBLIC_BASE_URL}/media/renders/{project_id}.mp4"
        project.thumbnail_url = f"{settings.PUBLIC_BASE_URL}/media/thumbnails/{project_id}.jpg"
        project.ai_title_suggestions = metadata["title_suggestions"]
        project.ai_description = metadata["description"]
        project.ai_hashtags = metadata["hashtags"]
        if not project.title or project.title == "Untitled Project":
            project.title = metadata["title_suggestions"][0] if metadata["title_suggestions"] else project.title

        _set_project_status(db, project, ProjectStatus.COMPLETED)
        _update_job(
            db, job,
            stage=RenderStage.DONE, progress=100, status=RenderJobStatus.SUCCESS,
        )
        job.finished_at = datetime.now(timezone.utc)
        if job.started_at:
            job.duration_seconds = (job.finished_at - job.started_at).total_seconds()
        db.add(job)
