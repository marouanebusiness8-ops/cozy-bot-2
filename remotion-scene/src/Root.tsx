import React from "react";
import { Composition } from "remotion";
import { CozyRoom } from "./CozyRoom";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="CozyRoom"
      component={CozyRoom}
      durationInFrames={180}
      fps={30}
      width={1920}
      height={1080}
      defaultProps={{ variant: 0 }}
    />
  );
};
