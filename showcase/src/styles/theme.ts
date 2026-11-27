import type { SpringConfig } from "remotion";

export const VIDEO_FPS = 60;
export const VIDEO_DURATION_FRAMES = 1800;
export const VIDEO_WIDTH = 1920;
export const VIDEO_HEIGHT = 1080;

export const SCENES = {
  hook: { start: 0, end: 300 },
  terminal: { start: 300, end: 780 },
  architecture: { start: 780, end: 1380 },
  cta: { start: 1380, end: 1800 }
} as const;

export const COLORS = {
  bg: "#0B0F17",
  surface: "#111827",
  surfaceElevated: "#162032",
  border: "#1E293B",
  borderBright: "#334155",
  textPrimary: "#F8FAFC",
  textSecondary: "#CBD5E1",
  textMuted: "#94A3B8",
  sky: "#38BDF8",
  indigo: "#818CF8",
  cyan: "#22D3EE",
  emerald: "#34D399",
  amber: "#FBBF24",
  rose: "#FB7185"
} as const;

export const FONTS = {
  sans: '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif',
  mono: '"JetBrains Mono", ui-monospace, SFMono-Regular, Consolas, monospace'
} as const;

export const SPRINGS: Record<"hero" | "snappy" | "gentle", SpringConfig> = {
  hero: { damping: 14, stiffness: 120, mass: 0.8, overshootClamping: false },
  snappy: { damping: 16, stiffness: 170, mass: 0.7, overshootClamping: false },
  gentle: { damping: 20, stiffness: 95, mass: 1.0, overshootClamping: false }
};

export const REPO_META = {
  name: "FORGE-AI",
  subtitle: "Autonomous Agent Factory",
  url: "https://github.com/WAYMAKER1802/FORGE-AI",
  cloneCommand: "git clone https://github.com/WAYMAKER1802/FORGE-AI.git",
  tagline: "Autonomous document-grounded agent factory powered by local Ollama models",
  installCommand:
    "python -m forgeai.cli build --brief-file demos/procurement/brief.txt --docs demos/procurement/documents --auto",
  streamlitCommand: "streamlit run app.py",
  badges: [
    { label: "Stars", value: "0", kind: "star" as const, accent: COLORS.amber },
    { label: "Forks", value: "0", kind: "fork" as const, accent: COLORS.sky },
    { label: "License / Visibility", value: "Public", kind: "shield" as const, accent: COLORS.indigo },
    { label: "Pytest Suite", value: "58 Passed", kind: "check" as const, accent: COLORS.emerald }
  ],
  steps: [
    {
      index: "01",
      title: "Intake & Groundability",
      shortDesc: "Clarifies brief and halts ungroundable requests (3/3 trap caught)",
      accent: COLORS.sky,
      tag: "BM25 + Embeddings"
    },
    {
      index: "02",
      title: "Generator & Auto-Eval",
      shortDesc: "Synthesizes Pydantic agent configs + isolated >=20-case evals",
      accent: COLORS.indigo,
      tag: "Strict Tool Quotes"
    },
    {
      index: "03",
      title: "Dual Judge & Optimizer",
      shortDesc: "Scores deterministic + LLM verdicts with targeted rollback loop",
      accent: COLORS.emerald,
      tag: "Max 3 Patches"
    }
  ]
} as const;
