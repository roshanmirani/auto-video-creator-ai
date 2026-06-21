import type { Scene } from "@/types";

export function SceneList({ scenes }: { scenes: Scene[] }) {
  if (scenes.length === 0) {
    return <p className="text-sm text-zinc-600">Scenes will appear here once analysis completes.</p>;
  }

  return (
    <div className="space-y-2">
      {scenes.map((scene) => (
        <div key={scene.id} className="flex gap-3 rounded-lg border border-surface-border bg-black/20 p-3">
          <span className="font-mono text-xs text-brand-400">
            {String(scene.scene_index + 1).padStart(2, "0")}
          </span>
          <div className="min-w-0 flex-1">
            <p className="line-clamp-2 text-sm text-zinc-300">{scene.text}</p>
            <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
              {scene.mood && (
                <span className="rounded-full bg-white/5 px-2 py-0.5 text-[10px] text-zinc-500">
                  {scene.mood}
                </span>
              )}
              {scene.keywords?.slice(0, 4).map((kw) => (
                <span key={kw} className="rounded-full bg-white/5 px-2 py-0.5 text-[10px] text-zinc-500">
                  {kw}
                </span>
              ))}
            </div>
          </div>
          {scene.voiceover_duration_seconds != null && (
            <span className="shrink-0 font-mono text-xs text-zinc-600">
              {scene.voiceover_duration_seconds.toFixed(1)}s
            </span>
          )}
        </div>
      ))}
    </div>
  );
}
