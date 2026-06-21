"use client";

import type { VideoFormat } from "@/types";

const FORMATS: { value: VideoFormat; label: string; sublabel: string; ratio: string }[] = [
  { value: "landscape_16_9", label: "Landscape", sublabel: "YouTube", ratio: "aspect-video w-14" },
  { value: "vertical_9_16", label: "Vertical", sublabel: "Shorts / Reels / TikTok", ratio: "aspect-[9/16] w-8" },
  { value: "square_1_1", label: "Square", sublabel: "Feed posts", ratio: "aspect-square w-10" },
];

export function FormatSelector({
  value,
  onChange,
}: {
  value: VideoFormat;
  onChange: (v: VideoFormat) => void;
}) {
  return (
    <div className="grid grid-cols-3 gap-3">
      {FORMATS.map((f) => (
        <button
          key={f.value}
          type="button"
          onClick={() => onChange(f.value)}
          className={`flex flex-col items-center gap-2.5 rounded-xl border px-3 py-4 transition ${
            value === f.value
              ? "border-brand-500 bg-brand-600/10"
              : "border-surface-border bg-black/20 hover:border-zinc-600"
          }`}
        >
          <div className={`${f.ratio} rounded-sm border-2 border-zinc-500`} />
          <div className="text-center">
            <div className="text-xs font-medium text-zinc-200">{f.label}</div>
            <div className="text-[10px] text-zinc-500">{f.sublabel}</div>
          </div>
        </button>
      ))}
    </div>
  );
}
