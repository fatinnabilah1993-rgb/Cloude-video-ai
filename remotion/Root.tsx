import React from "react";
import { Composition } from "remotion";
import { HelloWorld } from "./HelloWorld";
import { LiftUpMuka, LIFT_TOTAL_FRAMES } from "./LiftUpMuka";
import { VideoFinal, FINAL_TOTAL_FRAMES } from "./VideoFinal";

export const RemotionRoot: React.FC = () => (
  <>
  <Composition
    id="HelloWorld"
    component={HelloWorld}
    durationInFrames={90}
    fps={30}
    width={1280}
    height={720}
  />
  <Composition
    id="LiftUpMuka"
    component={LiftUpMuka}
    durationInFrames={LIFT_TOTAL_FRAMES}
    fps={30}
    width={1080}
    height={1920}
  />
  <Composition
    id="VideoFinal"
    component={VideoFinal}
    durationInFrames={FINAL_TOTAL_FRAMES}
    fps={30}
    width={1080}
    height={1920}
  />
  </>
);
