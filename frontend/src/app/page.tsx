import Link from "next/link";
import {
  ArrowRight,
  Captions,
  Film,
  Languages,
  Mic2,
  Sparkles,
  Wand2,
} from "lucide-react";

const PIPELINE_STEPS = [
  { n: "01", label: "Script in", detail: "Any language, pasted in" },
  { n: "02", label: "Scenes out", detail: "AI splits into visual beats" },
  { n: "03", label: "Footage matched", detail: "Pexels · Pixabay · Mixkit" },
  { n: "04", label: "Voice generated", detail: "XTTS-v2 · Piper" },
  { n: "05", label: "Captions aligned", detail: "Word-by-word, burned in" },
  { n: "06", label: "MP4 rendered", detail: "1080p, ready to publish" },
];

const LANGUAGES = ["English", "اردو", "हिंदी", "العربية", "Español", "Français", "Deutsch", "Tiếng Việt", "한국어", "বাংলা"];

export default function HomePage() {
  return (
    <main className="min-h-screen bg-surface">
      {/* ---- Nav ---- */}
      <nav className="mx-auto flex max-w-7xl items-center justify-between px-6 py-6">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600">
            <Film className="h-4.5 w-4.5 text-white" strokeWidth={2.5} />
          </div>
          <span className="text-[15px] font-semibold tracking-tight text-white">
            Auto Video Creator AI
          </span>
        </div>
        <div className="flex items-center gap-3">
          <Link href="/login" className="text-sm font-medium text-zinc-400 hover:text-zinc-200">
            Log in
          </Link>
          <Link href="/register" className="btn-primary">
            Start creating
          </Link>
        </div>
      </nav>

      {/* ---- Hero ---- */}
      <section className="mx-auto max-w-7xl px-6 pb-20 pt-12 md:pt-20">
        <div className="grid items-center gap-16 lg:grid-cols-[1.1fr,1fr]">
          <div>
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-surface-border bg-white/5 px-3 py-1 text-xs font-medium text-zinc-400">
              <Sparkles className="h-3.5 w-3.5 text-brand-400" />
              100% free & open-source pipeline · self-hosted
            </div>
            <h1 className="text-5xl font-extrabold leading-[1.05] tracking-tight text-white md:text-6xl">
              Paste a script.
              <br />
              <span className="bg-gradient-to-r from-brand-400 to-brand-200 bg-clip-text text-transparent">
                Get a finished video.
              </span>
            </h1>
            <p className="mt-6 max-w-lg text-lg leading-relaxed text-zinc-400">
              Drop in a script in any language. The pipeline detects scenes, sources
              matching stock footage, generates voiceover, aligns word-by-word
              captions, and renders an HD MP4 — no editing required.
            </p>
            <div className="mt-9 flex flex-wrap items-center gap-4">
              <Link href="/register" className="btn-primary px-6 py-3 text-[15px] shadow-glow">
                Create your first video
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link href="/login" className="btn-secondary px-6 py-3 text-[15px]">
                Log in
              </Link>
            </div>

            <div className="mt-10 flex flex-wrap items-center gap-x-2 gap-y-2 text-sm text-zinc-500">
              <Languages className="h-4 w-4 text-zinc-600" />
              {LANGUAGES.map((lang, i) => (
                <span key={lang} className="font-mono text-xs text-zinc-500">
                  {lang}
                  {i < LANGUAGES.length - 1 && <span className="mx-2 text-zinc-700">·</span>}
                </span>
              ))}
            </div>
          </div>

          {/* ---- Signature element: the pipeline as a filmstrip ---- */}
          <div className="relative">
            <div className="card overflow-hidden">
              <div className="h-2 bg-sprocket-row" />
              <div className="divide-y divide-surface-border">
                {PIPELINE_STEPS.map((step) => (
                  <div key={step.n} className="flex items-center gap-4 px-5 py-4">
                    <span className="font-mono text-xs text-brand-400">{step.n}</span>
                    <div className="flex-1">
                      <div className="text-sm font-medium text-zinc-100">{step.label}</div>
                      <div className="text-xs text-zinc-500">{step.detail}</div>
                    </div>
                  </div>
                ))}
              </div>
              <div className="h-2 bg-sprocket-row" />
            </div>
            <div className="absolute -bottom-4 -right-4 -z-10 h-full w-full rounded-2xl bg-brand-600/20 blur-2xl" />
          </div>
        </div>
      </section>

      {/* ---- Feature grid ---- */}
      <section className="mx-auto max-w-7xl px-6 pb-24">
        <div className="grid gap-5 md:grid-cols-3">
          <FeatureCard
            icon={<Wand2 className="h-5 w-5" />}
            title="Scene-aware editing"
            description="Each beat of the script gets its own matched clip, Ken Burns motion, and timing — automatically."
          />
          <FeatureCard
            icon={<Mic2 className="h-5 w-5" />}
            title="Multilingual voiceover"
            description="XTTS-v2 voice cloning across Urdu, Korean, Hindi, Arabic, Vietnamese, Bengali, and more."
          />
          <FeatureCard
            icon={<Captions className="h-5 w-5" />}
            title="Word-by-word captions"
            description="Whisper-aligned, burned-in subtitles in your choice of style — landscape, vertical, or square."
          />
        </div>
      </section>

      <footer className="border-t border-surface-border px-6 py-8 text-center text-xs text-zinc-600">
        Auto Video Creator AI — self-hosted, open-source video production.
      </footer>
    </main>
  );
}

function FeatureCard({
  icon,
  title,
  description,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
}) {
  return (
    <div className="card p-6">
      <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg bg-brand-600/15 text-brand-400">
        {icon}
      </div>
      <h3 className="mb-1.5 text-[15px] font-semibold text-white">{title}</h3>
      <p className="text-sm leading-relaxed text-zinc-500">{description}</p>
    </div>
  );
}
