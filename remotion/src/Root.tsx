import {Composition, staticFile} from "remotion";
import {Hooks, hooksLength} from "./hooks/Hooks";
import type {HooksProps} from "./hooks/Hooks";
import {Doc} from "./Doc";
import type {DocProps} from "./types";

const demo: DocProps = {
  fps: 30, width: 1920, height: 1080, duration: 6, title: "Demo", channel: "HOW IT MAKES MONEY",
  hookEnd: 6, noCaptions: [], cuts: [], words: [],
  scenes: [{start: 0, end: 6, type: "text", lines: ["IT ISN'T."], words: []}],
};

// Props come from the Python pipeline: `remotion render src/index.ts Doc out.mp4 --props=props.json`.
const hookComp = (id: string, which: string[]) => (
  <Composition
    id={id}
    component={Hooks}
    defaultProps={{meta: null, which} as HooksProps}
    fps={30}
    width={1920}
    height={1080}
    durationInFrames={300}
    calculateMetadata={async ({props}) => {
      // Built by tools/hook_build.py (deep round 2 hook test).
      const meta = await fetch(staticFile("hooks/hooks.json")).then((r) => r.json());
      return {props: {...props, meta}, durationInFrames: Math.round(hooksLength(meta, props.which) * 30)};
    }}
  />
);

export const Root = () => (
  <>
  {hookComp("McdHooks", ["A", "B", "C"])}
  {hookComp("McdHookA", ["A"])}
  {hookComp("McdHookB", ["B"])}
  {hookComp("McdHookC", ["C"])}
  <Composition
    id="Doc"
    component={Doc}
    defaultProps={demo}
    fps={30}
    width={1920}
    height={1080}
    durationInFrames={180}
    calculateMetadata={({props}) => ({
      fps: props.fps,
      width: props.width,
      height: props.height,
      durationInFrames: Math.max(1, Math.round(props.duration * props.fps)),
    })}
  />

  </>
);
