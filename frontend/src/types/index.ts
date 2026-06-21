export type ProjectStatus =
  | "draft"
  | "analyzing"
  | "scenes_ready"
  | "fetching_footage"
  | "generating_voiceover"
  | "generating_subtitles"
  | "rendering"
  | "completed"
  | "failed";

export type VideoFormat = "landscape_16_9" | "vertical_9_16" | "square_1_1";

export type RenderJobStatus = "queued" | "running" | "success" | "failed";

export type RenderStage =
  | "script_analysis"
  | "scene_detection"
  | "footage_search"
  | "voiceover_generation"
  | "subtitle_generation"
  | "video_render"
  | "thumbnail_generation"
  | "metadata_generation"
  | "done";

export interface User {
  id: string;
  email: string;
  full_name: string | null;
  plan: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Voice {
  id: string;
  name: string;
  engine: "xtts" | "piper";
  language_code: string;
  gender: "male" | "female";
}

export interface Scene {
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

export interface Project {
  id: string;
  title: string;
  raw_script: string;
  detected_language: string | null;
  status: ProjectStatus;
  video_format: VideoFormat;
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

export interface ProjectDetail extends Project {
  scenes: Scene[];
}

export interface ProjectListResponse {
  items: Project[];
  total: number;
  page: number;
  page_size: number;
}

export interface RenderJob {
  id: string;
  project_id: string;
  status: RenderJobStatus;
  current_stage: RenderStage;
  progress_percent: number;
  error_message: string | null;
  started_at: string;
  finished_at: string | null;
  duration_seconds: number | null;
}

export interface CreateProjectPayload {
  title?: string;
  script: string;
  video_format: VideoFormat;
  voice_id?: string | null;
  tts_engine: "xtts" | "piper";
  subtitle_style: string;
  burn_subtitles: boolean;
  add_background_music: boolean;
  bgm_track?: string | null;
}
