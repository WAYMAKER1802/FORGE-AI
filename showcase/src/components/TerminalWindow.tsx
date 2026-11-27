import React from "react";
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, FONTS, REPO_META, SPRINGS } from "../styles/theme";

export interface CliLine {
  stage: string;
  detail: string;
  accent: string;
  revealOffset: number;
}

const CLI_LINES: CliLine[] = [
  {
    stage: "[1/9] Intake",
    detail: "Scope: ship-spares procurement assistant · 9 topics extracted",
    accent: COLORS.sky,
    revealOffset: 225
  },
  {
    stage: "[2/9] Groundability",
    detail: "9/9 topics supported across catalogue.csv & supplier PDFs",
    accent: COLORS.emerald,
    revealOffset: 265
  },
  {
    stage: "[3/9] Agent Generator",
    detail: "Authorized tools: csv_lookup + calculator (literal brief quotes)",
    accent: COLORS.indigo,
    revealOffset: 305
  },
  {
    stage: "[4/9] EvalGen",
    detail: "Isolated schema-validated cases across answerable & refusal checks",
    accent: COLORS.cyan,
    revealOffset: 345
  },
  {
    stage: "[Runner Live]",
    detail: "3x BW-101 mechanical seals -> USD 144 (catalogue.csv row 2)",
    accent: COLORS.emerald,
    revealOffset: 385
  }
];

export interface TerminalWindowProps {
  localFrame: number;
  morphOutProgress: number;
}

export const TerminalWindow: React.FC<TerminalWindowProps> = ({
  localFrame,
  morphOutProgress
}) => {
  const { fps } = useVideoConfig();
  const globalFrame = useCurrentFrame();

  const enterProgress = spring({
    frame: localFrame,
    fps,
    config: SPRINGS.gentle
  });

  const translateY = interpolate(enterProgress, [0, 1], [90, 0]);
  const enterOpacity = interpolate(enterProgress, [0, 0.55], [0, 1], {
    extrapolateRight: "clamp"
  });

  const scale = interpolate(morphOutProgress, [0, 1], [1, 0.86]);
  const exitOpacity = interpolate(morphOutProgress, [0, 0.85], [1, 0], {
    extrapolateRight: "clamp"
  });

  // Realistic eased typing progress (frames 40..205)
  const typingProgress = interpolate(localFrame, [40, 205], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.25, 0.1, 0.25, 1)
  });

  const command = REPO_META.installCommand;
  const typedLength = Math.floor(typingProgress * command.length);
  const typedText = command.slice(0, typedLength);
  const cursorVisible = Math.floor(globalFrame / 18) % 2 === 0;

  return (
    <div
      style={{
        width: 1460,
        borderRadius: 20,
        backgroundColor: "#0D1117",
        border: `1.5px solid ${COLORS.borderBright}`,
        boxShadow:
          "0 36px 90px rgba(0, 0, 0, 0.65), 0 0 80px rgba(56, 189, 248, 0.12)",
        overflow: "hidden",
        transform: `translateY(${translateY}px) scale(${scale})`,
        opacity: enterOpacity * exitOpacity
      }}
    >
      {/* macOS titlebar */}
      <div
        style={{
          height: 54,
          padding: "0 22px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          backgroundColor: "#161B22",
          borderBottom: `1px solid ${COLORS.border}`
        }}
      >
        <div style={{ display: "flex", gap: 10 }}>
          <span style={{ width: 14, height: 14, borderRadius: 999, backgroundColor: "#FF5F56" }} />
          <span style={{ width: 14, height: 14, borderRadius: 999, backgroundColor: "#FFBD2E" }} />
          <span style={{ width: 14, height: 14, borderRadius: 999, backgroundColor: "#27C93F" }} />
        </div>
        <span
          style={{
            fontFamily: FONTS.mono,
            fontSize: 15,
            color: COLORS.textMuted
          }}
        >
          waymaker1802 — ~/FORGE-AI — powershell
        </span>
        <span
          style={{
            fontFamily: FONTS.mono,
            fontSize: 13,
            color: COLORS.sky,
            padding: "4px 10px",
            borderRadius: 6,
            backgroundColor: "rgba(56, 189, 248, 0.12)"
          }}
        >
          Ollama Local
        </span>
      </div>

      {/* Terminal body */}
      <div
        style={{
          padding: "36px 42px 44px",
          fontFamily: FONTS.mono,
          fontSize: 22,
          lineHeight: 1.65,
          minHeight: 490
        }}
      >
        <div style={{ display: "flex", flexWrap: "wrap", gap: 12, color: COLORS.textPrimary }}>
          <span style={{ color: COLORS.emerald, fontWeight: 700 }}>PS ~/FORGE-AI&gt;</span>
          <span style={{ wordBreak: "break-word", flex: 1 }}>
            {typedText}
            {typingProgress < 1 && (
              <span
                style={{
                  display: "inline-block",
                  width: 12,
                  height: 24,
                  marginLeft: 4,
                  verticalAlign: "text-bottom",
                  backgroundColor: cursorVisible ? COLORS.sky : "transparent"
                }}
              />
            )}
          </span>
        </div>

        <div style={{ marginTop: 30, display: "flex", flexDirection: "column", gap: 16 }}>
          {CLI_LINES.map((line) => {
            const lineProgress = spring({
              frame: localFrame - line.revealOffset,
              fps,
              config: SPRINGS.snappy
            });
            const y = interpolate(lineProgress, [0, 1], [14, 0]);
            const opacity = interpolate(lineProgress, [0, 0.55], [0, 1], {
              extrapolateRight: "clamp"
            });

            return (
              <div
                key={line.stage}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 18,
                  padding: "12px 18px",
                  borderRadius: 10,
                  backgroundColor: "rgba(22, 32, 50, 0.72)",
                  borderLeft: `4px solid ${line.accent}`,
                  transform: `translateY(${y}px)`,
                  opacity
                }}
              >
                <span
                  style={{
                    color: line.accent,
                    fontWeight: 700,
                    minWidth: 245,
                    fontSize: 20
                  }}
                >
                  {line.stage}
                </span>
                <span style={{ color: COLORS.textSecondary, fontSize: 20 }}>
                  {line.detail}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
