import Link from "next/link";
import { Clock, Globe } from "lucide-react";
import { format } from "date-fns";
import { StatusBadge } from "@/components/dashboard/status-badge";
import type { Project } from "@/types";

const FORMAT_LABELS: Record<string, string> = {
  landscape_16_9: "16:9",
  vertical_9_16: "9:16",
  square_1_1: "1:1",
};

export function ProjectCard({ project }: { project: Project }) {
  return (
    <Link
      href={`/projects/${project.id}`}
      className="card group flex flex-col overflow-hidden transition hover:border-brand-600/50"
    >
      <div className="relative aspect-video bg-black/40">
        {project.thumbnail_url ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={project.thumbnail_url}
            alt={project.title}
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-surface-card to-black/60">
            <span className="font-mono text-xs text-zinc-600">No preview yet</span>
          </div>
        )}
        <span className="absolute right-2 top-2 rounded-md bg-black/70 px-2 py-0.5 font-mono text-[10px] text-zinc-300">
          {FORMAT_LABELS[project.video_format] || project.video_format}
        </span>
      </div>

      <div className="flex flex-1 flex-col gap-2.5 p-4">
        <h3 className="line-clamp-1 text-sm font-semibold text-zinc-100 group-hover:text-white">
          {project.title}
        </h3>

        <StatusBadge status={project.status} />

        <div className="mt-auto flex items-center gap-3 pt-2 text-xs text-zinc-500">
          <span className="flex items-center gap-1">
            <Clock className="h-3 w-3" />
            {format(new Date(project.created_at), "MMM d, yyyy")}
          </span>
          {project.detected_language && (
            <span className="flex items-center gap-1">
              <Globe className="h-3 w-3" />
              {project.detected_language.toUpperCase()}
            </span>
          )}
        </div>
      </div>
    </Link>
  );
}
