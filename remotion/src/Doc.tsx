import {AbsoluteFill, Sequence, interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import type React from "react";
import {C} from "./theme";
import type {DocProps} from "./types";
import {SceneView} from "./scenes";
import {Captions} from "./overlays/Captions";
import {Grain, Vignette, CutFlash} from "./overlays/Film";
import {Subscribe} from "./overlays/Subscribe";

const FADE = 4; // frames each scene overlaps the next, so cuts never show a black frame
const WHIP = 7;  // frames of a whip / push entrance

/** How a scene arrives (scene.enter, set in autopilot/remotion.py): "whip" = fast pan with motion blur
 *  (Johnny Harris / Magnates), "push" = the new picture pushes in from the right, "zoom" = punch-in from
 *  slightly too close. Anything else = the plain cut with the 4-frame overlap. */
const Enter = ({kind, children}: {kind?: string; children: React.ReactNode}) => {
  const f = useCurrentFrame();
  if (!kind || f >= WHIP) return <>{children}</>;
  const k = interpolate(f, [0, WHIP], [0, 1], {extrapolateRight: "clamp"});
  const e = 1 - Math.pow(1 - k, 3);
  let style: React.CSSProperties = {};
  if (kind === "whip") style = {transform: `translateX(${(1 - e) * 1920}px)`, filter: `blur(${(1 - e) * 28}px)`};
  else if (kind === "push") style = {transform: `translateX(${(1 - e) * 1920}px)`};
  else if (kind === "zoom") style = {transform: `scale(${1 + (1 - e) * 0.25})`, filter: `blur(${(1 - e) * 10}px)`};
  return <AbsoluteFill style={style}>{children}</AbsoluteFill>;
};

// Scenes are laid out on a 1920x1080 design canvas, scaled up to the output size (e.g. 2560x1440).
export const Doc = (props: DocProps) => {
  const {fps, width} = useVideoConfig();
  return (
    <AbsoluteFill style={{backgroundColor: C.bg}}>
      <div style={{position: "absolute", width: 1920, height: 1080, overflow: "hidden", scale: `${width / 1920}`, transformOrigin: "0 0"}}>
      {props.scenes.map((s, i) => {
        const from = Math.round(s.start * fps);
        const next = props.scenes[i + 1];
        const len = Math.max(1, Math.round(s.end * fps) - from) + (next ? (next.enter ? WHIP : FADE) : 0);
        return (
          <Sequence key={i} from={from} durationInFrames={len} name={`${i} ${s.type}`}>
            <Enter kind={s.enter}><SceneView scene={s} index={i} /></Enter>
          </Sequence>
        );
      })}
      <Vignette />
      <Grain />
      <CutFlash cuts={props.cuts} />
      <Captions words={props.words} hookEnd={props.hookEnd} hidden={props.noCaptions} />
      <Subscribe cta={props.cta ?? []} />
      </div>
    </AbsoluteFill>
  );
};
