"use client";

import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { Copy, Download, Hash, RefreshCcw } from "lucide-react";
import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { StatusBadge } from "@/components/dashboard/status-badge";
import { PipelineProgress } from "@/components/projects/pipeline-progress";
import { SceneList } from "@/components/projects/scene-list";
import { generateVideo, getProject, getRenderStatus } from "@/lib/api";
import { useRequireAuth } from "@/lib/use-require-auth";
import type { ProjectDetail, RenderJob } from "@/types";

const ACTIVE_STATUSES = new Set([
  "analyzing",
  "scenes_ready",
  "fetching_footage",
  "generating_voiceover",
  "generating_subtitles",
  "rendering",
]);

export default function ProjectDetailPage() {
  const { isReady } = useRequireAuth();
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [job, setJob] = useState<RenderJob | null>(null);
  const [loading, setLoading] = useState(true);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const refresh = useCallback(async () => {
    const [proj, renderJob] = await Promise.all([
      getProject(projectId),
      getRenderStatus(projectId).catch(() => null),
    ]);
    setProject(proj);
    if (renderJob) setJob(renderJob);
    return proj;
  }, [projectId]);

  useEffect(() => {
    if (!isReady) return;
    setLoading(true);
    refresh().finally(() => setLoading(false));
  }, [isReady, refresh]);

  useEffect(() => {
    if (!project) return;
    const isActive = ACTIVE_STATUSES.has(project.status);

    if (isActive && !pollRef.current) {
      pollRef.current = setInterval(() => {
        refresh();
      }, 3000);
    }
    if (!isActive && pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }

    return () => {
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    };
  }, [project, refresh]);

  async function handleRegenerate() {
    if (!project) return;
    await generateVideo(project.id);
    refresh();
  }

  if (!isReady || loading) {
    return (
      <DashboardShell>
        <div className="mx-auto max-w-5xl px-8 py-10">
          <div className="card h-96 animate-pulse bg-white/[0.02]" />
        </div>
      </DashboardShell>
    );
  }

  if (!project) {
    return (
      <DashboardShell>
        <div className="mx-auto max-w-5xl px-8 py-10 text-zinc-500">Project not found.</div>
      </DashboardShell>
    );
  }

  const isActive = ACTIVE_STATUSES.has(project.status);
  const isCompleted = project.status === "completed";
  const isFailed = project.status === "failed";

  return (
    <DashboardShell>
      <div className="mx-auto max-w-5xl px-8 py-10">
        <div className="mb-7 flex items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-semibold text-white">{project.title}</h1>
            <div className="mt-2 flex items-center gap-3">
              <StatusBadge status={project.status} />
              {project.detected_language && (
                <span className="font-mono text-xs text-zinc-500">
                  {project.detected_language.toUpperCase()}
                </span>
              )}
            </div>
          </div>

          {(isFailed || isCompleted) && (
            <button onClick={handleRegenerate} className="btn-secondary shrink-0">
              <RefreshCcw className="h-4 w-4" />
              Regenerate
            </button>
          )}
        </div>

        <div className="grid gap-6 lg:grid-cols-[1.4fr,1fr]">
          {/* ---- Left: video / progress ---- */}
          <div className="space-y-6">
            {isCompleted && project.final_video_url ? (
              <div className="card overflow-hidden">
                <video
                  src={project.final_video_url}
                  poster={project.thumbnail_url || undefined}
                  controls
                  className="w-full bg-black"
                />
                <div className="flex items-center justify-between p-4">
                  <span className="font-mono text-xs text-zinc-500">
                    {Math.round(project.duration_seconds)}s · 1080p MP4
                  </span>
                  <a href={project.final_video_url} download className="btn-primary">
                    <Download className="h-4 w-4" />
                    Download MP4
                  </a>
                </div>
              </div>
            ) : isActive && job ? (
              <PipelineProgress job={job} />
            ) : isFailed && job ? (
              <PipelineProgress job={job} />
            ) : (
              <div className="card flex h-72 items-center justify-center text-sm text-zinc-600">
                Generation hasn&apos;t started yet.
              </div>
            )}

            <div className="card p-6">
              <h3 className="mb-4 text-sm font-semibold text-white">Original script</h3>
              <p
                className="max-h-64 overflow-y-auto whitespace-pre-wrap text-sm leading-relaxed text-zinc-400"
                dir="auto"
              >
                {project.raw_script}
              </p>
            </div>
          </div>

          {/* ---- Right: scenes + metadata ---- */}
          <div className="space-y-6">
            <div className="card p-6">
              <h3 className="mb-4 text-sm font-semibold text-white">
                Scenes {project.scenes.length > 0 && `(${project.scenes.length})`}
              </h3>
              <SceneList scenes={project.scenes} />
            </div>

            {isCompleted && (
              <>
                {project.ai_title_suggestions.length > 0 && (
                  <MetadataCard title="Title suggestions">
                    <ul className="space-y-2">
                      {project.ai_title_suggestions.map((t, i) => (
                        <CopyableLine key={i} text={t} />
                      ))}
                    </ul>
                  </MetadataCard>
                )}

                {project.ai_description && (
                  <MetadataCard title="Description">
                    <p className="whitespace-pre-wrap text-sm text-zinc-400">{project.ai_description}</p>
                  </MetadataCard>
                )}

                {project.ai_hashtags.length > 0 && (
                  <MetadataCard title="Hashtags" icon={<Hash className="h-3.5 w-3.5" />}>
                    <div className="flex flex-wrap gap-1.5">
                      {project.ai_hashtags.map((tag) => (
                        <span
                          key={tag}
                          className="rounded-full bg-brand-600/15 px-2.5 py-1 text-xs text-brand-300"
                        >
                          {tag}
                        </span>
                      ))}
                    </div>
                  </MetadataCard>
                )}
              </>
            )}
          </div>
        </div>
      </div>
    </DashboardShell>
  );
}

function MetadataCard({
  title,
  icon,
  children,
}: {
  title: string;
  icon?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="card p-6">
      <h3 className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-white">
        {icon}
        {title}
      </h3>
      {children}
    </div>
  );
}

function CopyableLine({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);

  function handleCopy() {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <li className="flex items-center justify-between gap-2 rounded-lg border border-surface-border bg-black/20 px-3 py-2">
      <span className="text-sm text-zinc-300">{text}</span>
      <button
        onClick={handleCopy}
        className="shrink-0 text-zinc-500 hover:text-zinc-300"
        aria-label="Copy title"
      >
        {copied ? <span className="text-xs text-emerald-400">Copied</span> : <Copy className="h-3.5 w-3.5" />}
      </button>
    </li>
  );
}
