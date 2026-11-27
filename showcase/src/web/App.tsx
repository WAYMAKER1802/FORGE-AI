import React, { useRef, useState } from "react";
import { Player, type PlayerRef } from "@remotion/player";
import { ShowcaseComposition } from "../compositions/ShowcaseComposition";
import {
  REPO_META,
  SCENES,
  VIDEO_DURATION_FRAMES,
  VIDEO_FPS,
  VIDEO_HEIGHT,
  VIDEO_WIDTH
} from "../styles/theme";

const SCENE_TABS = [
  { id: "hook", label: "01 · Hook", frame: SCENES.hook.start + 165 },
  { id: "terminal", label: "02 · CLI Quickstart", frame: SCENES.terminal.start + 410 },
  { id: "architecture", label: "03 · Architecture", frame: SCENES.architecture.start + 180 },
  { id: "cta", label: "04 · Launch", frame: SCENES.cta.start + 100 }
] as const;

export const App: React.FC = () => {
  const playerRef = useRef<PlayerRef>(null);
  const [activeTab, setActiveTab] = useState<string>("hook");
  const [copied, setCopied] = useState(false);

  const jumpTo = (id: string, frame: number) => {
    setActiveTab(id);
    playerRef.current?.seekTo(frame);
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(REPO_META.cloneCommand);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0B0F17] text-slate-100 overflow-x-hidden">
      {/* Subtle top glow */}
      <div
        className="pointer-events-none fixed inset-0 opacity-60"
        style={{
          background:
            "radial-gradient(circle at 20% 10%, rgba(56,189,248,0.14), transparent 45%), radial-gradient(circle at 80% 90%, rgba(99,102,241,0.14), transparent 45%)"
        }}
      />

      <main className="relative mx-auto flex max-w-6xl flex-col gap-8 px-4 py-8 sm:px-6 lg:px-8">
        {/* Header bar */}
        <header className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="min-w-0">
            <span className="inline-flex items-center gap-2 rounded-full border border-sky-400/30 bg-sky-400/10 px-3 py-1 font-mono text-xs uppercase tracking-widest text-sky-300">
              {REPO_META.name} · 60fps Remotion Showcase
            </span>
            <h1 className="mt-3 text-2xl font-extrabold tracking-tight text-slate-50 sm:text-4xl">
              Autonomous Agent Factory
            </h1>
            <p className="mt-1 text-sm text-slate-300 sm:text-base">{REPO_META.tagline}</p>
          </div>

          <div className="flex flex-wrap gap-2">
            <a
              href={REPO_META.url}
              target="_blank"
              rel="noreferrer"
              className="rounded-xl bg-gradient-to-r from-sky-400 to-indigo-400 px-4 py-2.5 text-sm font-bold text-slate-950 shadow-lg shadow-sky-500/20 transition hover:brightness-110"
            >
              View on GitHub →
            </a>
            <button
              type="button"
              onClick={handleCopy}
              className="rounded-xl border border-slate-700 bg-slate-900/90 px-4 py-2.5 font-mono text-xs text-slate-200 transition hover:border-sky-400/60 sm:text-sm"
            >
              {copied ? "Copied git clone!" : "Copy git clone"}
            </button>
          </div>
        </header>

        {/* Scene scrubber controls */}
        <nav aria-label="Scene navigation" className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap">
          {SCENE_TABS.map((tab) => {
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => jumpTo(tab.id, tab.frame)}
                className={`rounded-lg border px-3 py-2 text-left font-mono text-xs transition sm:text-sm ${
                  active
                    ? "border-sky-400 bg-sky-400/15 text-sky-200"
                    : "border-slate-800 bg-slate-900/70 text-slate-300 hover:border-slate-700"
                }`}
              >
                {tab.label}
              </button>
            );
          })}
        </nav>

        {/* Interactive Remotion Player */}
        <section className="overflow-hidden rounded-2xl border border-slate-800 bg-[#0D1117] shadow-2xl shadow-black/60">
          <div className="aspect-video w-full">
            <Player
              ref={playerRef}
              component={ShowcaseComposition}
              durationInFrames={VIDEO_DURATION_FRAMES}
              fps={VIDEO_FPS}
              compositionWidth={VIDEO_WIDTH}
              compositionHeight={VIDEO_HEIGHT}
              controls
              loop
              style={{ width: "100%", height: "100%" }}
            />
          </div>
        </section>

        {/* Architecture cards mirror for responsive mobile/web skimming */}
        <section className="grid grid-cols-1 gap-4 md:grid-cols-3">
          {REPO_META.steps.map((step) => (
            <article
              key={step.index}
              className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 shadow-lg"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="rounded-md bg-sky-400/10 px-2.5 py-1 font-mono text-xs font-bold text-sky-300">
                  STEP {step.index}
                </span>
                <span className="font-mono text-xs text-slate-400">{step.tag}</span>
              </div>
              <h2 className="mt-3 text-lg font-bold text-slate-50">{step.title}</h2>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-300">{step.shortDesc}</p>
            </article>
          ))}
        </section>
      </main>
    </div>
  );
};
