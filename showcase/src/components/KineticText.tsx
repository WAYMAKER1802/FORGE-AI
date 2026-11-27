import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { SPRINGS } from "../styles/theme";

export interface KineticTextProps {
  text: string;
  startFrame?: number;
  staggerFrames?: number;
  style?: React.CSSProperties;
  wordStyle?: React.CSSProperties;
}

export const KineticText: React.FC<KineticTextProps> = ({
  text,
  startFrame = 0,
  staggerFrames = 4,
  style,
  wordStyle
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = text.split(" ");

  return (
    <div
      style={{
        display: "flex",
        flexWrap: "wrap",
        justifyContent: "center",
        columnGap: "0.32em",
        rowGap: "0.14em",
        ...style
      }}
    >
      {words.map((word, index) => {
        const progress = spring({
          frame: frame - (startFrame + index * staggerFrames),
          fps,
          config: SPRINGS.hero
        });

        const translateY = interpolate(progress, [0, 1], [26, 0]);
        const opacity = interpolate(progress, [0, 0.7], [0, 1], {
          extrapolateRight: "clamp"
        });

        return (
          <span
            key={`${word}-${index}`}
            style={{
              display: "inline-block",
              transform: `translateY(${translateY}px)`,
              opacity,
              ...wordStyle
            }}
          >
            {word}
          </span>
        );
      })}
    </div>
  );
};
