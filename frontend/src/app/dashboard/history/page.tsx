"use client";

import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { ProjectCard } from "@/components/dashboard/project-card";
import { listProjects } from "@/lib/api";
import { useRequireAuth } from "@/lib/use-require-auth";
import type { Project } from "@/types";

const PAGE_SIZE = 12;

export default function HistoryPage() {
  const { isReady } = useRequireAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isReady) return;
    setLoading(true);
    listProjects(page, PAGE_SIZE)
      .then((res) => {
        setProjects(res.items);
        setTotal(res.total);
      })
      .finally(() => setLoading(false));
  }, [isReady, page]);

  if (!isReady) return null;

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <DashboardShell>
      <div className="mx-auto max-w-7xl px-8 py-10">
        <div className="mb-8">
          <h1 className="text-2xl font-semibold text-white">History</h1>
          <p className="mt-1 text-sm text-zinc-500">{total} project{total === 1 ? "" : "s"} total</p>
        </div>

        {loading ? (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="card aspect-[4/5] animate-pulse bg-white/[0.02]" />
            ))}
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {projects.map((project) => (
                <ProjectCard key={project.id} project={project} />
              ))}
            </div>

            {totalPages > 1 && (
              <div className="mt-8 flex items-center justify-center gap-3">
                <button
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={page === 1}
                  className="btn-secondary px-3 py-2"
                >
                  <ChevronLeft className="h-4 w-4" />
                </button>
                <span className="font-mono text-sm text-zinc-400">
                  {page} / {totalPages}
                </span>
                <button
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  disabled={page === totalPages}
                  className="btn-secondary px-3 py-2"
                >
                  <ChevronRight className="h-4 w-4" />
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </DashboardShell>
  );
}
