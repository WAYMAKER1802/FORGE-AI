import React from "react";
import { Easing, interpolate, spring, useVideoConfig } from "remotion";
import { COLORS, FONTS, REPO_META, SPRINGS } from "../styles/theme";

interface Point {
  x: number;
  y: number;
}

function cubicBezier(p0: Point, p1: Point, p2: Point, p3: Point, t: number): Point {
  const u = 1 - t;
  return {
    x:
      u * u * u * p0.x +
      3 * u * u * t * p1.x +
      3 * u * t * t * p2.x +
      t * t * t * p3.x,
    y:
      u * u * u * p0.y +
      3 * u * u * t * p1.y +
      3 * u * t * t * p2.y +
      t * t * t * p3.y
  };
}

export interface ArchitectureFlowProps {
  localFrame: number;
}

const NODE_POSITIONS = [
  { x: 140, y: 170 },
  { x: 640, y: 170 },
  { x: 1140, y: 170 }
] as const;

const EDGE_1_POINTS: [Point, Point, Point, Point] = [
  { x: 470, y: 295 },
  { x: 525, y: 205 },
  { x: 585, y: 385 },
  { x: 640, y: 295 }
];

const EDGE_2_POINTS: [Point, Point, Point, Point] = [
  { x: 970, y: 295 },
  { x: 1025, y: 205 },
  { x: 1085, y: 385 },
  { x: 1140, y: 295 }
];

export const ArchitectureFlow: React.FC<ArchitectureFlowProps> = ({ localFrame }) => {
  const { fps } = useVideoConfig();

  const headerProgress = spring({
    frame: localFrame,
    fps,
    config: SPRINGS.hero
  });

  const edgeDraw = interpolate(localFrame, [65, 130], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.4, 0, 0.2, 1)
  });

  // Continuous loop across 140 frames once edges draw in
  const rawCycle = Math.max(0, localFrame - 110);
  const packet1T = Easing.bezier(0.45, 0, 0.55, 1)((rawCycle % 140) / 140);
  const packet2T = Easing.bezier(0.45, 0, 0.55, 1)(((rawCycle + 70) % 140) / 140);

  const p1Pos = cubicBezier(...EDGE_1_POINTS, packet1T);
  const p2Pos = cubicBezier(...EDGE_2_POINTS, packet2T);
  const packetOpacity = interpolate(localFrame, [110, 135], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp"
  });

  return (
    <div
      style={{
        width: 1620,
        height: 680,
        position: "relative",
        display: "flex",
        flexDirection: "column",
        alignItems: "center"
      }}
    >
      {/* Title strip */}
      <div
        style={{
          textAlign: "center",
          transform: `translateY(${interpolate(headerProgress, [0, 1], [24, 0])}px)`,
          opacity: interpolate(headerProgress, [0, 0.6], [0, 1], {
            extrapolateRight: "clamp"
          })
        }}
      >
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: 16,
            letterSpacing: "0.14em",
            textTransform: "uppercase",
            color: COLORS.sky,
            marginBottom: 8
          }}
        >
          Autonomous Architecture Choreography
        </div>
        <h2
          style={{
            margin: 0,
            fontFamily: FONTS.sans,
            fontSize: 44,
            fontWeight: 800,
            color: COLORS.textPrimary,
            letterSpacing: "-0.02em"
          }}
        >
          Brief + Corpus → Guarded Agent → Certified Output
        </h2>
      </div>

      {/* SVG Bezier connectors + glowing data packets */}
      <svg
        width={1620}
        height={560}
        viewBox="0 0 1620 560"
        style={{ position: "absolute", top: 110, left: 0, pointerEvents: "none" }}
      >
        <defs>
          <linearGradient id="edge-grad-1" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor={COLORS.sky} />
            <stop offset="100%" stopColor={COLORS.indigo} />
          </linearGradient>
          <linearGradient id="edge-grad-2" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor={COLORS.indigo} />
            <stop offset="100%" stopColor={COLORS.emerald} />
          </linearGradient>
          <filter id="packet-glow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="5" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        {/* Static faint rails */}
        <path
          d={`M ${EDGE_1_POINTS[0].x} ${EDGE_1_POINTS[0].y} C ${EDGE_1_POINTS[1].x} ${EDGE_1_POINTS[1].y}, ${EDGE_1_POINTS[2].x} ${EDGE_1_POINTS[2].y}, ${EDGE_1_POINTS[3].x} ${EDGE_1_POINTS[3].y}`}
          fill="none"
          stroke={COLORS.border}
          strokeWidth="4"
        />
        <path
          d={`M ${EDGE_2_POINTS[0].x} ${EDGE_2_POINTS[0].y} C ${EDGE_2_POINTS[1].x} ${EDGE_2_POINTS[1].y}, ${EDGE_2_POINTS[2].x} ${EDGE_2_POINTS[2].y}, ${EDGE_2_POINTS[3].x} ${EDGE_2_POINTS[3].y}`}
          fill="none"
          stroke={COLORS.border}
          strokeWidth="4"
        />

        {/* Animated drawn Bezier edges */}
        <path
          d={`M ${EDGE_1_POINTS[0].x} ${EDGE_1_POINTS[0].y} C ${EDGE_1_POINTS[1].x} ${EDGE_1_POINTS[1].y}, ${EDGE_1_POINTS[2].x} ${EDGE_1_POINTS[2].y}, ${EDGE_1_POINTS[3].x} ${EDGE_1_POINTS[3].y}`}
          fill="none"
          stroke="url(#edge-grad-1)"
          strokeWidth="3.5"
          strokeLinecap="round"
          strokeDasharray="240"
          strokeDashoffset={240 * (1 - edgeDraw)}
        />
        <path
          d={`M ${EDGE_2_POINTS[0].x} ${EDGE_2_POINTS[0].y} C ${EDGE_2_POINTS[1].x} ${EDGE_2_POINTS[1].y}, ${EDGE_2_POINTS[2].x} ${EDGE_2_POINTS[2].y}, ${EDGE_2_POINTS[3].x} ${EDGE_2_POINTS[3].y}`}
          fill="none"
          stroke="url(#edge-grad-2)"
          strokeWidth="3.5"
          strokeLinecap="round"
          strokeDasharray="240"
          strokeDashoffset={240 * (1 - edgeDraw)}
        />

        {/* Glowing packets traveling along Bezier trajectories */}
        <g opacity={packetOpacity} filter="url(#packet-glow)">
          <circle cx={p1Pos.x} cy={p1Pos.y} r="9" fill={COLORS.cyan} />
          <circle cx={p1Pos.x} cy={p1Pos.y} r="4" fill="#FFFFFF" />
          <circle cx={p2Pos.x} cy={p2Pos.y} r="9" fill={COLORS.emerald} />
          <circle cx={p2Pos.x} cy={p2Pos.y} r="4" fill="#FFFFFF" />
        </g>
      </svg>

      {/* 3 interactive architecture cards */}
      {REPO_META.steps.map((step, idx) => {
        const cardProgress = spring({
          frame: localFrame - (15 + idx * 18),
          fps,
          config: SPRINGS.hero
        });
        const y = interpolate(cardProgress, [0, 1], [48, 0]);
        const scale = interpolate(cardProgress, [0, 1], [0.92, 1]);
        const opacity = interpolate(cardProgress, [0, 0.55], [0, 1], {
          extrapolateRight: "clamp"
        });

        const pos = NODE_POSITIONS[idx];
        const activePulse =
          idx === 1
            ? Math.max(0, 1 - Math.abs(packet1T - 0.95) * 4)
            : idx === 2
              ? Math.max(0, 1 - Math.abs(packet2T - 0.95) * 4)
              : 0;

        return (
          <div
            key={step.index}
            style={{
              position: "absolute",
              left: pos.x,
              top: pos.y + 85,
              width: 330,
              padding: "28px 26px",
              borderRadius: 20,
              backgroundColor: "rgba(17, 24, 39, 0.94)",
              border: `1.5px solid ${activePulse > 0.2 ? step.accent : COLORS.borderBright}`,
              boxShadow: `0 24px 60px rgba(0,0,0,0.55), 0 0 ${24 + activePulse * 28}px ${step.accent}33`,
              transform: `translateY(${y}px) scale(${scale})`,
              opacity,
              display: "flex",
              flexDirection: "column",
              gap: 14
            }}
          >
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
              <span
                style={{
                  fontFamily: FONTS.mono,
                  fontSize: 15,
                  fontWeight: 700,
                  color: step.accent,
                  padding: "4px 10px",
                  borderRadius: 8,
                  backgroundColor: `${step.accent}1A`
                }}
              >
                STEP {step.index}
              </span>
              <span
                style={{
                  fontFamily: FONTS.mono,
                  fontSize: 13,
                  color: COLORS.textMuted
                }}
              >
                {step.tag}
              </span>
            </div>

            <h3
              style={{
                margin: 0,
                fontFamily: FONTS.sans,
                fontSize: 25,
                fontWeight: 700,
                color: COLORS.textPrimary,
                lineHeight: 1.25
              }}
            >
              {step.title}
            </h3>

            <p
              style={{
                margin: 0,
                fontFamily: FONTS.sans,
                fontSize: 17,
                lineHeight: 1.5,
                color: COLORS.textSecondary
              }}
            >
              {step.shortDesc}
            </p>
          </div>
        );
      })}
    </div>
  );
};
