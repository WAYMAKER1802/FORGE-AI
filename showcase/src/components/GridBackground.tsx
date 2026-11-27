import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { COLORS, VIDEO_HEIGHT, VIDEO_WIDTH } from "../styles/theme";

interface ParticleSpec {
  id: number;
  baseX: number;
  baseY: number;
  radius: number;
  speedX: number;
  speedY: number;
  phase: number;
  color: string;
}

const PARTICLES: ParticleSpec[] = Array.from({ length: 28 }, (_, i) => {
  const palette = [COLORS.sky, COLORS.indigo, COLORS.cyan, COLORS.emerald];
  return {
    id: i,
    baseX: ((i * 197 + 83) % 100) / 100,
    baseY: ((i * 313 + 47) % 100) / 100,
    radius: 1.6 + (i % 4) * 0.75,
    speedX: 0.008 + (i % 5) * 0.003,
    speedY: 0.006 + ((i + 2) % 4) * 0.003,
    phase: i * 0.7,
    color: palette[i % palette.length]
  };
});

export const GridBackground: React.FC = () => {
  const frame = useCurrentFrame();
  const introGlow = interpolate(frame, [0, 45], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1)
  });

  const panX = Math.sin(frame / 180) * 18;
  const panY = Math.cos(frame / 210) * 12;

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bg, overflow: "hidden" }}>
      {/* Radial ambient glow spots */}
      <div
        style={{
          position: "absolute",
          inset: -120,
          opacity: introGlow,
          background:
            "radial-gradient(circle at 24% 22%, rgba(56,189,248,0.16) 0%, transparent 48%), radial-gradient(circle at 78% 72%, rgba(99,102,241,0.14) 0%, transparent 50%)",
          transform: `translate(${panX * 0.5}px, ${panY * 0.5}px)`
        }}
      />

      {/* Crisp geometric grid */}
      <svg
        width={VIDEO_WIDTH}
        height={VIDEO_HEIGHT}
        viewBox={`0 0 ${VIDEO_WIDTH} ${VIDEO_HEIGHT}`}
        style={{ position: "absolute", inset: 0, opacity: 0.42 * introGlow }}
      >
        <defs>
          <pattern
            id="forgeai-grid"
            width="64"
            height="64"
            patternUnits="userSpaceOnUse"
            patternTransform={`translate(${panX}, ${panY})`}
          >
            <path
              d="M 64 0 L 0 0 0 64"
              fill="none"
              stroke={COLORS.border}
              strokeWidth="1.2"
            />
          </pattern>
          <radialGradient id="grid-fade" cx="50%" cy="50%" r="58%">
            <stop offset="0%" stopColor="white" stopOpacity="1" />
            <stop offset="100%" stopColor="white" stopOpacity="0.08" />
          </radialGradient>
          <mask id="grid-mask">
            <rect width={VIDEO_WIDTH} height={VIDEO_HEIGHT} fill="url(#grid-fade)" />
          </mask>
        </defs>
        <rect
          width={VIDEO_WIDTH}
          height={VIDEO_HEIGHT}
          fill="url(#forgeai-grid)"
          mask="url(#grid-mask)"
        />

        {/* Ambient floating particles */}
        {PARTICLES.map((p) => {
          const cx =
            ((p.baseX * VIDEO_WIDTH + Math.sin(frame * p.speedX + p.phase) * 44) %
              VIDEO_WIDTH +
              VIDEO_WIDTH) %
            VIDEO_WIDTH;
          const cy =
            ((p.baseY * VIDEO_HEIGHT + Math.cos(frame * p.speedY + p.phase) * 34) %
              VIDEO_HEIGHT +
              VIDEO_HEIGHT) %
            VIDEO_HEIGHT;
          const pulse = 0.25 + 0.45 * (0.5 + 0.5 * Math.sin(frame * 0.04 + p.phase));

          return (
            <circle
              key={p.id}
              cx={cx}
              cy={cy}
              r={p.radius}
              fill={p.color}
              opacity={pulse * introGlow}
            />
          );
        })}
      </svg>
    </AbsoluteFill>
  );
};
