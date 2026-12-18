import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";
import {C, F} from "../theme";
import {clamp, outExpo} from "../util";

const LEN = 3.6; // seconds on screen

const Thumb = ({fill}: {fill: string}) => (
  <svg width="46" height="46" viewBox="0 0 24 24">
    <path fill={fill} d="M2 21h4V9H2v12zm20-11a2 2 0 0 0-2-2h-6.3l1-4.6v-.3a1.5 1.5 0 0 0-.4-1L13.2 1 6.6 7.6A2 2 0 0 0 6 9v10a2 2 0 0 0 2 2h9a2 2 0 0 0 1.8-1.2l3-7.1c.1-.2.2-.5.2-.7v-2z" />
  </svg>
);

const Bell = ({ring}: {ring: number}) => (
  <svg width="44" height="44" viewBox="0 0 24 24" style={{transform: `rotate(${Math.sin(ring * 30) * 18 * (1 - ring)}deg)`, transformOrigin: "50% 10%"}}>
    <path fill={C.ink} d="M12 22a2 2 0 0 0 2-2h-4a2 2 0 0 0 2 2zm6-6v-5c0-3.1-1.6-5.6-4.5-6.3V4a1.5 1.5 0 0 0-3 0v.7C7.6 5.4 6 7.9 6 11v5l-2 2v1h16v-1l-2-2z" />
  </svg>
);

const Cursor = ({x, y, press}: {x: number; y: number; press: number}) => (
  <svg width="48" height="48" viewBox="0 0 24 24" style={{position: "absolute", left: x, top: y, transform: `scale(${1 - press * 0.18})`, filter: "drop-shadow(0 4px 8px rgba(0,0,0,0.6))"}}>
    <path fill="#fff" stroke="#000" strokeWidth="1.2" d="M5 2l14 11-6.2 1.1L16 21l-3 1.4-3.3-6.9L5 20z" />
  </svg>
);

/** Like + subscribe nudge (andy, 2026-12-18: "add a cta in all videos to like and subscribe").
 *  Lower-left, ~3.6 s: the pill slides in, a cursor clicks Like, then Subscribe (it turns grey), the bell rings.
 *  Times come from props.cta (seconds), set where the narration says "subscribe" or about 35% in. */
export const Subscribe = ({cta}: {cta: number[]}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const at = cta.find((c) => t >= c && t < c + LEN);
  if (at === undefined) return null;
  const s = t - at;
  const enter = spring({frame: Math.round(s * fps), fps, config: {damping: 14, stiffness: 170}});
  const exit = interpolate(s, [LEN - 0.45, LEN], [0, 1], {...clamp, easing: outExpo});
  const likeAt = 0.9, subAt = 1.75, bellAt = 2.35;
  const liked = s >= likeAt, subbed = s >= subAt;
  const pop = (when: number) => interpolate(s, [when, when + 0.12, when + 0.3], [1, 1.18, 1], clamp);
  // cursor path: in from bottom right, to Like, then to Subscribe
  const toLike = interpolate(s, [0.35, likeAt - 0.05], [0, 1], {...clamp, easing: outExpo});
  const toSub = interpolate(s, [likeAt + 0.15, subAt - 0.05], [0, 1], {...clamp, easing: outExpo});
  const cx = interpolate(toSub, [0, 1], [interpolate(toLike, [0, 1], [560, 42]), 240]);
  const cy = interpolate(toSub, [0, 1], [interpolate(toLike, [0, 1], [160, 48]), 50]);
  const press = Math.max(interpolate(s, [likeAt - 0.05, likeAt, likeAt + 0.12], [0, 1, 0], clamp),
                         interpolate(s, [subAt - 0.05, subAt, subAt + 0.12], [0, 1, 0], clamp));
  return (
    <AbsoluteFill style={{pointerEvents: "none"}}>
      <div style={{
        position: "absolute", left: 70, bottom: 150, display: "flex", alignItems: "center", gap: 18,
        padding: "16px 22px", borderRadius: 60, background: "rgba(15,15,18,0.88)", border: `2px solid ${C.line}`,
        boxShadow: "0 18px 50px rgba(0,0,0,0.55)",
        transform: `translateX(${interpolate(enter, [0, 1], [-560, 0]) - exit * 560}px)`, opacity: 1 - exit,
      }}>
        <div style={{transform: `scale(${pop(likeAt)})`, display: "flex"}}>
          <Thumb fill={liked ? "#3ea6ff" : C.ink} />
        </div>
        <div style={{
          fontFamily: F.sans, fontWeight: 800, fontSize: 30, letterSpacing: 1, padding: "12px 26px", borderRadius: 40,
          color: subbed ? C.ink : "#fff", background: subbed ? "#3a3a40" : "#ff0000", transform: `scale(${pop(subAt)})`,
        }}>
          {subbed ? "SUBSCRIBED" : "SUBSCRIBE"}
        </div>
        <div style={{opacity: subbed ? 1 : 0.35}}>
          <Bell ring={interpolate(s, [bellAt, bellAt + 0.8], [0, 1], clamp)} />
        </div>
        {s < subAt + 0.5 && <Cursor x={cx} y={cy} press={press} />}
      </div>
    </AbsoluteFill>
  );
};
