# FORGE-AI Animated Showcase — Implementation Plan

## 1. Objective & Deliverables
Build a deterministic **30-second, 60fps (`1920x1080`)** Remotion motion-graphics showcase and matching **interactive responsive web landing preview** (verified at both `1920x1080` desktop and `390x844` mobile) for **FORGE-AI** (`https://github.com/WAYMAKER1802/FORGE-AI`).

Workspace directory: `showcase/` inside the `FORGE-AI` repository.

## 2. Architecture & Component Tree

```text
showcase/
├── implementation_plan.md
├── package.json
├── tsconfig.json
├── tailwind.config.cjs
├── postcss.config.cjs
├── remotion.config.ts
├── index.html
└── src/
    ├── index.ts                      # Remotion CLI entry (registerRoot)
    ├── Root.tsx                      # Remotion Studio compositions (1920x1080 @ 60fps, 1800f)
    ├── styles/
    │   ├── theme.ts                  # Palette (#0B0F17), WCAG AA tokens, springs, copy constants
    │   └── global.css                # Tailwind v3/v4 directives + font families
    ├── components/
    │   ├── GridBackground.tsx        # Dark grid + ambient drifting particles (deterministic frame math)
    │   ├── KineticText.tsx           # Word/line staggered spring reveal (no linear easing)
    │   ├── AnimatedBadge.tsx         # GitHub stats / CI / test badge pills with inline SVG icons
    │   ├── TerminalWindow.tsx        # macOS terminal frame, realistic CLI typing, colorized output
    │   └── ArchitectureFlow.tsx      # 3-node card layout + SVG Bezier paths + glowing data packets
    ├── compositions/
    │   └── ShowcaseComposition.tsx   # Master 1800-frame timeline + smooth scene choreography
    └── web/
        ├── main.tsx                  # Interactive web preview entrypoint
        └── App.tsx                   # Responsive web wrapper (desktop + 390x844 mobile) w/ Remotion Player
```

## 3. Exact Timeline & Frame Timing Math (`60 fps`, `1800 frames = 30.0s`)

| Scene | Time | Frame Range | Duration | Choreography & Springs |
|---|---|---:|---:|---|
| **Scene 1: Hook & Identity** | `0.0s – 5.0s` | `0 – 300` | `300f` | Grid fade (`0–30f`); `FORGE-AI` title spring (`damping: 14, stiffness: 120, mass: 0.8`); tagline kinetic reveal (`30–95f`); staggered GitHub/CI/test badges (`75–180f`, 12f stagger); cubic-bezier exit (`270–300f`). |
| **Scene 2: Terminal & Quickstart** | `5.0s – 13.0s` | `300 – 780` | `480f` | macOS window spring rise (`300–345f`); variable-cadence typing of `python -m forgeai.cli build --brief-file demos/procurement/brief.txt --docs demos/procurement/documents --auto` (`345–515f`); staggered color-coded CLI outputs (`525–720f`); morph scale/dissolve (`748–780f`). |
| **Scene 3: Core Architecture** | `13.0s – 23.0s` | `780 – 1380` | `600f` | 3-node spring reveal (`780–860f`, 16f stagger): `1. Intake & Groundability Guard` → `2. Generator & Auto-EvalGen` → `3. Dual Judge & Critic-Optimizer`; SVG Bezier stroke draw (`845–915f`); continuous glowing packets evaluating exact cubic-Bezier `(1-t)^3 P0 + 3(1-t)^2 t P1 + 3(1-t) t^2 P2 + t^3 P3` trajectories (`900–1345f`); exit transition (`1350–1380f`). |
| **Scene 4: Call to Action** | `23.0s – 30.0s` | `1380 – 1800` | `420f` | Closing headline + `git clone https://github.com/WAYMAKER1802/FORGE-AI.git` pill (`1380–1460f`); Streamlit quickstart + repository card (`1445–1520f`); sinusoidal breathing CTA glow (`1480–1800f`). |

## 4. Verification Checklist
1. `npm install` + `npx tsc --noEmit` + `npx eslint .` pass with 0 errors.
2. Launch web preview server and inspect Playwright screenshots across desktop (`1920x1080`) and mobile (`390x844`) for zero clipped/overlapping text.
3. Render `out/showcase.mp4` via `npx remotion render ForgeAIShowcase out/showcase.mp4` and inspect duration/frame count/preview frame cleanly.
