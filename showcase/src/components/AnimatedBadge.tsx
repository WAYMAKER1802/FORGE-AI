import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, FONTS, SPRINGS } from "../styles/theme";

export type BadgeIconKind = "star" | "fork" | "shield" | "check";

export interface AnimatedBadgeProps {
  label: string;
  value: string;
  kind: BadgeIconKind;
  accent: string;
  startFrame: number;
}

const BadgeGlyph: React.FC<{ kind: BadgeIconKind; color: string }> = ({ kind, color }) => {
  if (kind === "star") {
    return (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
        <path
          d="M12 2.75l2.85 5.77 6.37.93-4.61 4.49 1.09 6.34L12 17.28l-5.7 3 1.09-6.34L2.78 9.45l6.37-.93L12 2.75z"
          stroke={color}
          strokeWidth="2"
          strokeLinejoin="round"
        />
      </svg>
    );
  }
  if (kind === "fork") {
    return (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
        <circle cx="7" cy="6" r="2.5" stroke={color} strokeWidth="2" />
        <circle cx="17" cy="6" r="2.5" stroke={color} strokeWidth="2" />
        <circle cx="12" cy="18" r="2.5" stroke={color} strokeWidth="2" />
        <path
          d="M7 8.5v2.2a2.5 2.5 0 002.5 2.5h5A2.5 2.5 0 0017 10.7V8.5M12 13.2v2.3"
          stroke={color}
          strokeWidth="2"
          strokeLinecap="round"
        />
      </svg>
    );
  }
  if (kind === "shield") {
    return (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
        <path
          d="M12 3l7.5 3.2v5.4c0 4.6-3.2 8.7-7.5 9.9-4.3-1.2-7.5-5.3-7.5-9.9V6.2L12 3z"
          stroke={color}
          strokeWidth="2"
          strokeLinejoin="round"
        />
      </svg>
    );
  }
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
      <circle cx="12" cy="12" r="9" stroke={color} strokeWidth="2" />
      <path
        d="M8.5 12.4l2.4 2.4 4.8-5.1"
        stroke={color}
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
};

export const AnimatedBadge: React.FC<AnimatedBadgeProps> = ({
  label,
  value,
  kind,
  accent,
  startFrame
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const progress = spring({
    frame: frame - startFrame,
    fps,
    config: SPRINGS.snappy
  });

  const translateY = interpolate(progress, [0, 1], [24, 0]);
  const scale = interpolate(progress, [0, 1], [0.9, 1]);
  const opacity = interpolate(progress, [0, 0.6], [0, 1], {
    extrapolateRight: "clamp"
  });

  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: 14,
        padding: "14px 22px",
        borderRadius: 14,
        backgroundColor: "rgba(17, 24, 39, 0.88)",
        border: `1.5px solid ${COLORS.borderBright}`,
        boxShadow: `0 12px 32px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255,255,255,0.05)`,
        transform: `translateY(${translateY}px) scale(${scale})`,
        opacity,
        fontFamily: FONTS.sans
      }}
    >
      <div
        style={{
          width: 38,
          height: 38,
          borderRadius: 10,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          backgroundColor: `${accent}18`,
          border: `1px solid ${accent}44`
        }}
      >
        <BadgeGlyph kind={kind} color={accent} />
      </div>
      <div style={{ display: "flex", flexDirection: "column", textAlign: "left" }}>
        <span
          style={{
            fontSize: 13,
            fontWeight: 600,
            letterSpacing: "0.06em",
            textTransform: "uppercase",
            color: COLORS.textMuted
          }}
        >
          {label}
        </span>
        <span
          style={{
            fontSize: 22,
            fontWeight: 700,
            color: COLORS.textPrimary,
            fontFamily: FONTS.mono
          }}
        >
          {value}
        </span>
      </div>
    </div>
  );
};
