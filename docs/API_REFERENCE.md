# API Reference

Base URL: `{PUBLIC_BASE_URL}/api/v1` (e.g. `http://localhost:8000/api/v1`)

Full interactive docs (auto-generated from the FastAPI app, always
up-to-date with the running code): `{PUBLIC_BASE_URL}/docs`

All endpoints except `/auth/register`, `/auth/login`, and `/health` require
an `Authorization: Bearer <token>` header.

## Auth

### `POST /auth/register`
```json
// Request
{ "email": "user@example.com", "password": "min8chars", "full_name": "Optional Name" }

// Response 201
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "user": { "id": "uuid", "email": "user@example.com", "full_name": "...", "plan": "free" }
}
```

### `POST /auth/login`
```json
// Request
{ "email": "user@example.com", "password": "..." }

// Response 200 — same shape as register
```

## Projects

### `POST /projects`
Creates a project in `draft` status. Does **not** start generation — call
`/generate` separately (this split lets the frontend create-then-confirm,
and supports future "save as draft" flows).

```json
// Request
{
  "title": "Optional title",
  "script": "Your full script text, any supported language...",
  "video_format": "landscape_16_9",   // or vertical_9_16, square_1_1
  "voice_id": "uuid-or-null",
  "tts_engine": "xtts",                // or "piper"
  "subtitle_style": "word_by_word_bold", // or classic_clean, top_minimal
  "burn_subtitles": true,
  "add_background_music": true,
  "bgm_track": null
}

// Response 201 — Project object (see schema below)
```

### `POST /projects/{id}/generate`
Triggers the full async pipeline. Returns `202 Accepted` immediately; poll
`/projects/{id}/render-status` for progress. Returns `409 Conflict` if a
job is already running for this project.

```json
// Response 202
{
  "id": "render-job-uuid",
  "project_id": "project-uuid",
  "status": "queued",
  "current_stage": "script_analysis",
  "progress_percent": 0,
  "error_message": null,
  "started_at": "2026-06-21T10:00:00Z",
  "finished_at": null,
  "duration_seconds": null
}
```

### `GET /projects`
Query params: `page` (default 1), `page_size` (default 20, max 100),
`status` (optional filter, one of the project status enum values).

```json
// Response 200
{
  "items": [ /* Project[] */ ],
  "total": 42,
  "page": 1,
  "page_size": 20
}
```

### `GET /projects/{id}`
Returns the full project including its `scenes` array.

### `GET /projects/{id}/render-status`
Returns the most recent `RenderJob` for the project — what the frontend
polls during generation.

### `DELETE /projects/{id}`
Returns `204 No Content`. Cascades to delete scenes and render jobs (DB
foreign keys are `ON DELETE CASCADE`); does **not** automatically delete
rendered files from disk in this version — see note in DEPLOYMENT.md about
storage cleanup jobs.

## Voices

### `GET /voices`
Query param: `language_code` (optional filter).

```json
// Response 200
[
  { "id": "uuid", "name": "Ayesha (Urdu, Female)", "engine": "xtts", "language_code": "ur", "gender": "female" },
  ...
]
```

## Health

### `GET /health`
```json
{ "status": "ok", "service": "auto-video-creator-ai-backend" }
```

## Schema objects

### Project
```ts
{
  id: string;
  title: string;
  raw_script: string;
  detected_language: string | null;
  status: "draft" | "analyzing" | "scenes_ready" | "fetching_footage" |
          "generating_voiceover" | "generating_subtitles" | "rendering" |
          "completed" | "failed";
  video_format: "landscape_16_9" | "vertical_9_16" | "square_1_1";
  tts_engine: string;
  subtitle_style: string;
  burn_subtitles: boolean;
  add_background_music: boolean;
  ai_title_suggestions: string[];
  ai_description: string | null;
  ai_hashtags: string[];
  thumbnail_url: string | null;
  duration_seconds: number;
  final_video_url: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}
```

### Scene (included in project detail)
```ts
{
  id: string;
  scene_index: number;
  text: string;
  keywords: string[];
  visual_concept: string | null;
  mood: string | null;
  suggested_effect: string | null;
  voiceover_duration_seconds: number | null;
  timeline_start: number | null;
  timeline_end: number | null;
}
```

## Error format

Standard FastAPI/Pydantic error shape:
```json
{ "detail": "Human-readable error message" }
```
or, for validation errors:
```json
{ "detail": [ { "loc": ["body", "script"], "msg": "...", "type": "..." } ] }
```

Notable status codes:
- `401` — missing/invalid/expired token
- `402` — free plan monthly video quota exceeded
- `404` — project not found / not owned by the current user
- `409` — generation already in progress for this project
