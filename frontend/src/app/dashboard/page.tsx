"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Film, Plus } from "lucide-react";
import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { ProjectCard } from "@/components/dashboard/project-card";
import { listProjects } from "@/lib/api";
import { useRequireAuth } from "@/lib/use-require-auth";
import type { Project } from "@/types";

export default function DashboardPage() {
  const { isReady } = useRequireAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isReady) return;
    listProjects(1, 12)
      .then((res) => setProjects(res.items))
      .finally(() => setLoading(false));
  }, [isReady]);

  if (!isReady) return null;

  return (
    <DashboardShell>
      <div className="mx-auto max-w-7xl px-8 py-10">
        <div className="mb-8 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-semibold text-white">Your projects</h1>
            <p className="mt-1 text-sm text-zinc-500">
              Every script you&apos;ve turned into video, in one place.
            </p>
          </div>
          <Link href="/new-project" className="btn-primary">
            <Plus className="h-4 w-4" />
            New project
          </Link>
        </div>

        {loading ? (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="card aspect-[4/5] animate-pulse bg-white/[0.02]" />
            ))}
          </div>
        ) : projects.length === 0 ? (
          <EmptyState />
        ) : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {projects.map((project) => (
              <ProjectCard key={project.id} project={project} />
            ))}
          </div>
        )}
      </div>
    </DashboardShell>
  );
}

function EmptyState() {
  return (
    <div className="card flex flex-col items-center justify-center px-6 py-20 text-center">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-600/15">
        <Film className="h-6 w-6 text-brand-400" />
      </div>
      <h3 className="mb-1.5 text-base font-semibold text-white">No projects yet</h3>
      <p className="mb-6 max-w-xs text-sm text-zinc-500">
        Paste your first script and let the pipeline turn it into a finished video.
      </p>
      <Link href="/new-project" className="btn-primary">
        <Plus className="h-4 w-4" />
        Create your first video
      </Link>
    </div>
  );
}
