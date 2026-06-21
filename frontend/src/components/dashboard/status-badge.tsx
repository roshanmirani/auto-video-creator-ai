import { CheckCircle2, Clock, Loader2, XCircle } from "lucide-react";
import type { ProjectStatus } from "@/types";

const STATUS_CONFIG: Record<
  ProjectStatus,
  { label: string; className: string; icon: React.ReactNode }
> = {
  draft: {
    label: "Draft",
    className: "bg-zinc-500/15 text-zinc-400",
    icon: <Clock className="h-3 w-3" />,
  },
  analyzing: {
    label: "Analyzing script",
    className: "bg-amber-500/15 text-amber-400",
    icon: <Loader2 className="h-3 w-3 animate-spin" />,
  },
  scenes_ready: {
    label: "Scenes ready",
    className: "bg-amber-500/15 text-amber-400",
    icon: <Loader2 className="h-3 w-3 animate-spin" />,
  },
  fetching_footage: {
    label: "Finding footage",
    className: "bg-amber-500/15 text-amber-400",
    icon: <Loader2 className="h-3 w-3 animate-spin" />,
  },
  generating_voiceover: {
    label: "Generating voiceover",
    className: "bg-amber-500/15 text-amber-400",
    icon: <Loader2 className="h-3 w-3 animate-spin" />,
  },
  generating_subtitles: {
    label: "Aligning captions",
    className: "bg-amber-500/15 text-amber-400",
    icon: <Loader2 className="h-3 w-3 animate-spin" />,
  },
  rendering: {
    label: "Rendering",
    className: "bg-amber-500/15 text-amber-400",
    icon: <Loader2 className="h-3 w-3 animate-spin" />,
  },
  completed: {
    label: "Completed",
    className: "bg-emerald-500/15 text-emerald-400",
    icon: <CheckCircle2 className="h-3 w-3" />,
  },
  failed: {
    label: "Failed",
    className: "bg-red-500/15 text-red-400",
    icon: <XCircle className="h-3 w-3" />,
  },
};

export function StatusBadge({ status }: { status: ProjectStatus }) {
  const config = STATUS_CONFIG[status] || STATUS_CONFIG.draft;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${config.className}`}
    >
      {config.icon}
      {config.label}
    </span>
  );
}
