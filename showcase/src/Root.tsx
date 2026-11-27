import React from "react";
import { Composition } from "remotion";
import { ShowcaseComposition } from "./compositions/ShowcaseComposition";
import {
  VIDEO_DURATION_FRAMES,
  VIDEO_FPS,
  VIDEO_HEIGHT,
  VIDEO_WIDTH
} from "./styles/theme";
import "./styles/global.css";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="ForgeAIShowcase"
      component={ShowcaseComposition}
      durationInFrames={VIDEO_DURATION_FRAMES}
      fps={VIDEO_FPS}
      width={VIDEO_WIDTH}
      height={VIDEO_HEIGHT}
    />
  );
};
