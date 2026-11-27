import React from "react";
import {
  AbsoluteFill,
  Easing,
  Sequence,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig
} from "remotion";
import { AnimatedBadge } from "../components/AnimatedBadge";
import { ArchitectureFlow } from "../components/ArchitectureFlow";
import { GridBackground } from "../components/GridBackground";
import { KineticText } from "../components/KineticText";
import { TerminalWindow } from "../components/TerminalWindow";
import { COLORS, FONTS, REPO_META, SCENES, SPRINGS } from "../styles/theme";

const HookScene: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const titleSpring = spring({ frame, fps, config: SPRINGS.hero });
  const exitProgress = interpolate(frame, [268, 300], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.4, 0, 0.2, 1)
  });

  const sceneScale = interpolate(exitProgress, [0, 1], [1, 0.94]);
  const sceneOpacity = interpolate(exitProgress, [0, 1], [1, 0]);

  return (
    <AbsoluteFill
      style={{
        alignItems: "center",
        justifyContent: "center",
        padding: "0 120px",
        transform: `scale(${sceneScale})`,
        opacity: sceneOpacity
      }}
    >
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          textAlign: "center",
          gap: 28,
          maxWidth: 1320
        }}
      >
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: 18,
            fontWeight: 600,
            letterSpacing: "0.16em",
            textTransform: "uppercase",
            color: COLORS.sky,
            padding: "8px 18px",
            borderRadius: 999,
            border: `1px solid ${COLORS.sky}55`,
            backgroundColor: "rgba(56, 189, 248, 0.08)",
            transform: `translateY(${interpolate(titleSpring, [0, 1], [22, 0])}px)`,
            opacity: interpolate(titleSpring, [0, 0.6], [0, 1], { extrapolateRight: "clamp" })
          }}
        >
          WAYMAKER1802 / {REPO_META.name}
        </div>

        <h1
          style={{
            margin: 0,
            fontFamily: FONTS.sans,
            fontSize: 118,
            fontWeight: 800,
            letterSpacing: "-0.04em",
            lineHeight: 1.0,
            background: `linear-gradient(120deg, ${COLORS.textPrimary} 15%, ${COLORS.sky} 58%, ${COLORS.indigo} 100%)`,
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
            transform: `translateY(${interpolate(titleSpring, [0, 1], [36, 0])}px) scale(${interpolate(titleSpring, [0, 1], [0.94, 1])})`,
            opacity: interpolate(titleSpring, [0, 0.65], [0, 1], { extrapolateRight: "clamp" })
          }}
        >
          {REPO_META.name}
        </h1>

        <KineticText
          text={REPO_META.tagline}
          startFrame={26}
          staggerFrames={4}
          style={{
            fontFamily: FONTS.sans,
            fontSize: 34,
            fontWeight: 500,
            color: COLORS.textSecondary,
            lineHeight: 1.35,
            maxWidth: 1080
          }}
        />

        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: 20,
            marginTop: 18
          }}
        >
          {REPO_META.badges.map((badge, index) => (
            <AnimatedBadge
              key={badge.label}
              label={badge.label}
              value={badge.value}
              kind={badge.kind}
              accent={badge.accent}
              startFrame={72 + index * 12}
            />
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};

const TerminalScene: React.FC = () => {
  const frame = useCurrentFrame();
  const morphOutProgress = interpolate(frame, [446, 480], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.4, 0, 0.2, 1)
  });

  return (
    <AbsoluteFill
      style={{
        alignItems: "center",
        justifyContent: "center",
        flexDirection: "column",
        gap: 28
      }}
    >
      <div
        style={{
          fontFamily: FONTS.mono,
          fontSize: 17,
          letterSpacing: "0.14em",
          textTransform: "uppercase",
          color: COLORS.sky,
          opacity: interpolate(frame, [0, 24], [0, 1], { extrapolateRight: "clamp" }) * (1 - morphOutProgress)
        }}
      >
        Unattended CLI Factory Quickstart
      </div>
      <TerminalWindow localFrame={frame} morphOutProgress={morphOutProgress} />
    </AbsoluteFill>
  );
};

const ArchitectureScene: React.FC = () => {
  const frame = useCurrentFrame();
  const enterOpacity = interpolate(frame, [0, 26], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1)
  });
  const exitProgress = interpolate(frame, [568, 600], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.4, 0, 0.2, 1)
  });

  return (
    <AbsoluteFill
      style={{
        alignItems: "center",
        justifyContent: "center",
        opacity: enterOpacity * (1 - exitProgress),
        transform: `scale(${interpolate(exitProgress, [0, 1], [1, 0.95])})`
      }}
    >
      <ArchitectureFlow localFrame={frame} />
    </AbsoluteFill>
  );
};

const CallToActionScene: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const cardSpring = spring({ frame, fps, config: SPRINGS.hero });
  const cloneSpring = spring({ frame: frame - 22, fps, config: SPRINGS.snappy });
  const ctaSpring = spring({ frame: frame - 42, fps, config: SPRINGS.snappy });

  const breathe = 0.5 + 0.5 * Math.sin(frame / 18);

  return (
    <AbsoluteFill
      style={{
        alignItems: "center",
        justifyContent: "center",
        padding: "0 140px"
      }}
    >
      <div
        style={{
          width: 1220,
          padding: "64px 72px",
          borderRadius: 28,
          backgroundColor: "rgba(17, 24, 39, 0.92)",
          border: `1.5px solid ${COLORS.borderBright}`,
          boxShadow: `0 32px 90px rgba(0,0,0,0.6), 0 0 ${40 + breathe * 40}px rgba(56,189,248,${0.14 + breathe * 0.14})`,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          textAlign: "center",
          gap: 30,
          transform: `translateY(${interpolate(cardSpring, [0, 1], [40, 0])}px) scale(${interpolate(cardSpring, [0, 1], [0.95, 1])})`,
          opacity: interpolate(cardSpring, [0, 0.6], [0, 1], { extrapolateRight: "clamp" })
        }}
      >
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: 16,
            letterSpacing: "0.14em",
            textTransform: "uppercase",
            color: COLORS.emerald
          }}
        >
          100% Local · Schema-Guarded · Ready to Run
        </div>

        <h2
          style={{
            margin: 0,
            fontFamily: FONTS.sans,
            fontSize: 58,
            fontWeight: 800,
            letterSpacing: "-0.03em",
            color: COLORS.textPrimary
          }}
        >
          Ship Tested Agents From Any Document Folder
        </h2>

        <div
          style={{
            width: "100%",
            padding: "20px 28px",
            borderRadius: 14,
            backgroundColor: "#0D1117",
            border: `1px solid ${COLORS.borderBright}`,
            fontFamily: FONTS.mono,
            fontSize: 22,
            color: COLORS.sky,
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            transform: `translateY(${interpolate(cloneSpring, [0, 1], [20, 0])}px)`,
            opacity: interpolate(cloneSpring, [0, 0.6], [0, 1], { extrapolateRight: "clamp" })
          }}
        >
          <span>$ {REPO_META.cloneCommand}</span>
          <span style={{ color: COLORS.textMuted, fontSize: 16 }}>{REPO_META.streamlitCommand}</span>
        </div>

        <div
          style={{
            marginTop: 8,
            padding: "18px 40px",
            borderRadius: 14,
            background: `linear-gradient(120deg, ${COLORS.sky}, ${COLORS.indigo})`,
            color: "#06101D",
            fontFamily: FONTS.sans,
            fontSize: 24,
            fontWeight: 800,
            boxShadow: `0 0 ${24 + breathe * 34}px rgba(56, 189, 248, ${0.42 + breathe * 0.32})`,
            transform: `translateY(${interpolate(ctaSpring, [0, 1], [18, 0])}px) scale(${1 + breathe * 0.018})`,
            opacity: interpolate(ctaSpring, [0, 0.6], [0, 1], { extrapolateRight: "clamp" })
          }}
        >
          {REPO_META.url} →
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const ShowcaseComposition: React.FC = () => {
  return (
    <AbsoluteFill>
      <GridBackground />
      <Sequence from={SCENES.hook.start} durationInFrames={SCENES.hook.end - SCENES.hook.start}>
        <HookScene />
      </Sequence>
      <Sequence
        from={SCENES.terminal.start}
        durationInFrames={SCENES.terminal.end - SCENES.terminal.start}
      >
        <TerminalScene />
      </Sequence>
      <Sequence
        from={SCENES.architecture.start}
        durationInFrames={SCENES.architecture.end - SCENES.architecture.start}
      >
        <ArchitectureScene />
      </Sequence>
      <Sequence from={SCENES.cta.start} durationInFrames={SCENES.cta.end - SCENES.cta.start}>
        <CallToActionScene />
      </Sequence>
    </AbsoluteFill>
  );
};
