"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Loader2, Sparkles } from "lucide-react";
import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { FormField } from "@/components/ui/form-field";
import { FormatSelector } from "@/components/projects/format-selector";
import { createProject, generateVideo, listVoices } from "@/lib/api";
import { useRequireAuth } from "@/lib/use-require-auth";
import type { Voice, VideoFormat } from "@/types";

const SUBTITLE_STYLES = [
  { value: "word_by_word_bold", label: "Word-by-word (bold highlight)" },
  { value: "classic_clean", label: "Classic clean" },
  { value: "top_minimal", label: "Top minimal" },
];

export default function NewProjectPage() {
  const { isReady } = useRequireAuth();
  const router = useRouter();

  const [script, setScript] = useState("");
  const [title, setTitle] = useState("");
  const [videoFormat, setVideoFormat] = useState<VideoFormat>("landscape_16_9");
  const [ttsEngine, setTtsEngine] = useState<"xtts" | "piper">("xtts");
  const [voiceId, setVoiceId] = useState<string>("");
  const [subtitleStyle, setSubtitleStyle] = useState("word_by_word_bold");
  const [burnSubtitles, setBurnSubtitles] = useState(true);
  const [addBgm, setAddBgm] = useState(true);

  const [voices, setVoices] = useState<Voice[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!isReady) return;
    listVoices().then(setVoices).catch(() => setVoices([]));
  }, [isReady]);

  const filteredVoices = voices.filter((v) => v.engine === ttsEngine);
  const wordCount = script.trim() ? script.trim().split(/\s+/).length : 0;
  const estDuration = Math.round((wordCount / 150) * 60); // ~150 wpm spoken estimate

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (script.trim().length < 10) {
      setError("Script needs to be at least a couple of sentences long.");
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const project = await createProject({
        title: title || undefined,
        script,
        video_format: videoFormat,
        tts_engine: ttsEngine,
        voice_id: voiceId || null,
        subtitle_style: subtitleStyle,
        burn_subtitles: burnSubtitles,
        add_background_music: addBgm,
      });
      await generateVideo(project.id);
      router.push(`/projects/${project.id}`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Could not start generation. Please try again.");
      setSubmitting(false);
    }
  }

  if (!isReady) return null;

  return (
    <DashboardShell>
      <div className="mx-auto max-w-3xl px-8 py-10">
        <h1 className="text-2xl font-semibold text-white">New project</h1>
        <p className="mt-1 text-sm text-zinc-500">
          Paste your script in any language. The pipeline handles the rest.
        </p>

        <form onSubmit={handleSubmit} className="mt-8 space-y-7">
          <FormField
            id="title"
            label="Title (optional)"
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="AI will suggest titles too — this is just for your dashboard"
          />

          <div>
            <label htmlFor="script" className="label-text">
              Script
            </label>
            <textarea
              id="script"
              required
              rows={12}
              value={script}
              onChange={(e) => setScript(e.target.value)}
              placeholder="Paste your script here — English, Urdu, Hindi, Arabic, Spanish, French, German, Vietnamese, Korean, Bengali, and more are all detected automatically..."
              className="input-field resize-none font-mono text-[13px] leading-relaxed"
              dir="auto"
            />
            <div className="mt-1.5 flex justify-between font-mono text-xs text-zinc-600">
              <span>{wordCount} words</span>
              {wordCount > 0 && <span>~{estDuration}s estimated runtime</span>}
            </div>
          </div>

          <div>
            <label className="label-text">Output format</label>
            <FormatSelector value={videoFormat} onChange={setVideoFormat} />
          </div>

          <div className="grid grid-cols-2 gap-5">
            <div>
              <label className="label-text">Voice engine</label>
              <select
                value={ttsEngine}
                onChange={(e) => setTtsEngine(e.target.value as "xtts" | "piper")}
                className="input-field"
              >
                <option value="xtts">XTTS-v2 (best quality, multilingual)</option>
                <option value="piper">Piper (fast, lightweight)</option>
              </select>
            </div>
            <div>
              <label className="label-text">Voice</label>
              <select
                value={voiceId}
                onChange={(e) => setVoiceId(e.target.value)}
                className="input-field"
              >
                <option value="">Auto-detect from script language</option>
                {filteredVoices.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="label-text">Subtitle style</label>
            <select
              value={subtitleStyle}
              onChange={(e) => setSubtitleStyle(e.target.value)}
              className="input-field"
            >
              {SUBTITLE_STYLES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-3">
            <ToggleRow
              label="Burn subtitles into video"
              checked={burnSubtitles}
              onChange={setBurnSubtitles}
            />
            <ToggleRow
              label="Add background music"
              checked={addBgm}
              onChange={setAddBgm}
            />
          </div>

          {error && (
            <p className="rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-400">{error}</p>
          )}

          <button type="submit" disabled={submitting} className="btn-primary w-full py-3 text-[15px]">
            {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            {submitting ? "Starting pipeline…" : "Generate video"}
          </button>
        </form>
      </div>
    </DashboardShell>
  );
}

function ToggleRow({
  label,
  checked,
  onChange,
}: {
  label: string;
  checked: boolean;
  onChange: (v: boolean) => void;
}) {
  return (
    <label className="flex cursor-pointer items-center justify-between rounded-xl border border-surface-border bg-black/20 px-4 py-3">
      <span className="text-sm text-zinc-300">{label}</span>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={() => onChange(!checked)}
        className={`relative h-5 w-9 rounded-full transition ${
          checked ? "bg-brand-600" : "bg-zinc-700"
        }`}
      >
        <span
          className={`absolute top-0.5 h-4 w-4 rounded-full bg-white transition ${
            checked ? "left-[18px]" : "left-0.5"
          }`}
        />
      </button>
    </label>
  );
}
