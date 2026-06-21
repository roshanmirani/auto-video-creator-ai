import { Loader2 } from "lucide-react";
import type { RenderJob, RenderStage } from "@/types";

const STAGE_LABELS: Record<RenderStage, string> = {
  script_analysis: "Analyzing script",
  scene_detection: "Detecting scenes",
  footage_search: "Finding stock footage",
  voiceover_generation: "Generating voiceover",
  subtitle_generation: "Aligning captions",
  video_render: "Rendering video",
  thumbnail_generation: "Generating thumbnail",
  metadata_generation: "Writing title & description",
  done: "Done",
};

const STAGE_ORDER: RenderStage[] = [
  "script_analysis",
  "scene_detection",
  "footage_search",
  "voiceover_generation",
  "subtitle_generation",
  "video_render",
  "thumbnail_generation",
  "done",
];

export function PipelineProgress({ job }: { job: RenderJob }) {
  const currentIdx = STAGE_ORDER.indexOf(job.current_stage);

  return (
    <div className="card p-6">
      <div className="mb-5 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-white">
          {job.status === "failed" ? "Generation failed" : "Generating your video"}
        </h3>
        <span className="font-mono text-xs text-zinc-500">{job.progress_percent}%</span>
      </div>

      <div className="mb-6 h-1.5 overflow-hidden rounded-full bg-white/5">
        <div
          className="h-full rounded-full bg-brand-500 transition-all duration-700"
          style={{ width: `${job.progress_percent}%` }}
        />
      </div>

      <div className="space-y-2.5">
        {STAGE_ORDER.filter((s) => s !== "done").map((stage, idx) => {
          const isActive = idx === currentIdx;
          const isComplete = idx < currentIdx || job.status === "success";
          return (
            <div key={stage} className="flex items-center gap-3">
              <div
                className={`flex h-5 w-5 items-center justify-center rounded-full text-[10px] ${
                  isComplete
                    ? "bg-emerald-500/20 text-emerald-400"
                    : isActive
                    ? "bg-brand-600/20 text-brand-400"
                    : "bg-white/5 text-zinc-600"
                }`}
              >
                {isActive && job.status === "running" ? (
                  <Loader2 className="h-3 w-3 animate-spin" />
                ) : isComplete ? (
                  "✓"
                ) : (
                  idx + 1
                )}
              </div>
              <span
                className={`text-sm ${
                  isActive ? "text-zinc-100" : isComplete ? "text-zinc-400" : "text-zinc-600"
                }`}
              >
                {STAGE_LABELS[stage]}
              </span>
            </div>
          );
        })}
      </div>

      {job.status === "failed" && job.error_message && (
        <p className="mt-5 rounded-lg bg-red-500/10 px-3 py-2 text-xs text-red-400">
          {job.error_message.split("\n")[0]}
        </p>
      )}
    </div>
  );
}
