# Database Schema

PostgreSQL 16. All tables use UUID primary keys. Defined in
`backend/app/models/*.py`, migration in
`backend/alembic/versions/0001_initial_schema.py`.

## Entity-relationship overview

```
users ──1:N── projects ──1:N── scenes ──N:1── footage_assets
   │                │
   │                └──1:N── render_jobs
   │
   └── (voice_id FK on projects) ── voices
```

## Tables

### `users`
| Column | Type | Notes |
|---|---|---|
| id | UUID, PK | |
| email | varchar(255), unique | |
| hashed_password | varchar(255) | bcrypt |
| full_name | varchar(255), nullable | |
| plan | varchar(50) | `free` \| `pro` \| `enterprise` |
| is_active | boolean | |
| is_superuser | boolean | |
| created_at, updated_at | timestamptz | |

### `voices`
Catalog of installed TTS voices (both engines).

| Column | Type | Notes |
|---|---|---|
| id | UUID, PK | |
| name | varchar(100) | display name, e.g. "Ayesha (Urdu, Female)" |
| engine | varchar(20) | `xtts` \| `piper` |
| language_code | varchar(10) | ISO 639-1-ish, e.g. `ur`, `hi`, `en` |
| gender | varchar(10) | `male` \| `female` |
| model_reference | varchar(500) | path to reference `.wav` (XTTS) or `.onnx` (Piper) |
| is_active | boolean | |

### `projects`
One row per script-to-video job.

| Column | Type | Notes |
|---|---|---|
| id | UUID, PK | |
| owner_id | UUID, FK → users.id (CASCADE) | |
| title | varchar(255) | user-given or AI-suggested |
| raw_script | text | original pasted script |
| detected_language | varchar(10), nullable | set after script analysis |
| status | enum `project_status` | see below |
| video_format | enum `video_format` | `landscape_16_9` \| `vertical_9_16` \| `square_1_1` |
| voice_id | UUID, FK → voices.id, nullable | |
| tts_engine | varchar(20) | `xtts` \| `piper` |
| subtitle_style | varchar(30) | preset key, see `subtitles/builder.py` |
| burn_subtitles | boolean | |
| add_background_music | boolean | |
| bgm_track | varchar(255), nullable | explicit track override |
| ai_title_suggestions | jsonb | array of strings |
| ai_description | text, nullable | |
| ai_hashtags | jsonb | array of strings |
| thumbnail_url | varchar(500), nullable | |
| duration_seconds | float | final video duration |
| final_video_url | varchar(500), nullable | |
| error_message | text, nullable | set on failure |
| created_at, updated_at | timestamptz | |

`project_status` enum: `draft`, `analyzing`, `scenes_ready`,
`fetching_footage`, `generating_voiceover`, `generating_subtitles`,
`rendering`, `completed`, `failed`.

### `scenes`
One row per detected scene within a project.

| Column | Type | Notes |
|---|---|---|
| id | UUID, PK | |
| project_id | UUID, FK → projects.id (CASCADE) | |
| scene_index | integer | order within the project |
| text | text | the scene's script segment |
| keywords | jsonb | extracted search keywords |
| visual_concept | varchar(500), nullable | search query built from keywords+mood |
| mood | varchar(50), nullable | tense/dramatic/calm/informative/horror/emotional |
| suggested_effect | varchar(50), nullable | zoom_in/zoom_out/pan/static |
| selected_footage_id | UUID, FK → footage_assets.id, nullable | |
| footage_candidates | jsonb | cached top-N search results |
| voiceover_audio_path | varchar(500), nullable | |
| voiceover_duration_seconds | float, nullable | |
| word_timestamps | jsonb | `[{word, start, end}, ...]` |
| timeline_start, timeline_end | float, nullable | position on the global video timeline |
| created_at | timestamptz | |

Unique constraint on `(project_id, scene_index)`.

### `footage_assets`
Cache of stock footage clip metadata, deduplicated by provider+asset id.

| Column | Type | Notes |
|---|---|---|
| id | UUID, PK | |
| provider | varchar(20) | `pexels` \| `pixabay` \| `mixkit` |
| provider_asset_id | varchar(100) | provider's own ID |
| source_url | varchar(1000) | provider page URL |
| download_url | varchar(1000) | direct file URL |
| width, height | integer, nullable | |
| duration_seconds | float, nullable | |
| tags | jsonb | |
| thumbnail_url | varchar(1000), nullable | |
| local_cache_path | varchar(500), nullable | filesystem path once downloaded |
| relevance_score | float, nullable | last computed score (not authoritative — recomputed per search) |
| created_at | timestamptz | |

Unique constraint on `(provider, provider_asset_id)`.

### `render_jobs`
One row per pipeline execution attempt for a project (supports regeneration
— a project can have multiple render_jobs over time).

| Column | Type | Notes |
|---|---|---|
| id | UUID, PK | |
| project_id | UUID, FK → projects.id (CASCADE) | |
| celery_task_id | varchar(155), nullable | |
| status | enum `render_job_status` | `queued` \| `running` \| `success` \| `failed` |
| current_stage | enum `render_stage` | see ARCHITECTURE.md pipeline stages table |
| progress_percent | integer | 0–100 |
| log | text, nullable | |
| error_message | text, nullable | |
| started_at | timestamptz | |
| finished_at | timestamptz, nullable | |
| duration_seconds | float, nullable | wall-clock pipeline runtime |

## Indexes

- `users.email` (unique)
- `voices.language_code`
- `projects.owner_id`, `projects.status`, `projects.created_at`
- `footage_assets.(provider, provider_asset_id)` (unique)
- `scenes.project_id`, `scenes.(project_id, scene_index)` (unique)
- `render_jobs.project_id`, `render_jobs.status`

## Migrations

Managed with Alembic. Run `alembic upgrade head` (or `make migrate`) against
`DATABASE_URL_SYNC`. To generate a new migration after changing models:

```bash
docker compose exec api alembic revision --autogenerate -m "describe the change"
docker compose exec api alembic upgrade head
```
