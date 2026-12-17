import {AbsoluteFill, Img, interpolate} from "remotion";
import {C, F} from "../theme";
import {clamp, outExpo} from "../util";
import {GRADE, SceneProps, src, useScene} from "./common";

// Flip-book cold open (andy 2026-12-15: "start each video with a flip book", "your start is too boring"):
// the video's own pictures riffle past like pages, speeding up, then the channel name slams in with the
// pictures still flipping inside its letters, and the hook cuts in.

/** Frame at which each page lands: slow first flips, then faster and faster. */
const schedule = (n: number, frames: number) => {
  const w = Array.from({length: n}, (_, i) => 1 / (1 + i * 0.22));    // later pages get less time
  const sum = w.reduce((a, b) => a + b, 0);
  let acc = 0;
  return w.map((x) => {
    const at = acc;
    acc += (x / sum) * frames;
    return Math.round(at);
  });
};

const Page = ({img, k, tilt}: {img: string; k: number; tilt: number}) => (
  // k: 0 = still turning in from the right, 1 = lying flat
  <AbsoluteFill
    style={{
      transformOrigin: "0% 50%",
      transform: `perspective(2200px) rotateY(${interpolate(k, [0, 1], [-78, 0])}deg) rotateZ(${tilt * (1 - k)}deg)`,
      boxShadow: `${interpolate(k, [0, 1], [-60, -10])}px 0 80px rgba(0,0,0,${interpolate(k, [0, 1], [0.8, 0.4])})`,
      overflow: "hidden",
      backgroundColor: C.bg,
    }}
  >
    <Img src={img} style={{width: "100%", height: "100%", objectFit: "cover", filter: `${GRADE} contrast(1.15)`, scale: 1.08 - 0.06 * k}} />
    {/* page-turn shading: darker while the page is still angled */}
    <AbsoluteFill style={{background: `linear-gradient(90deg, rgba(0,0,0,${0.55 * (1 - k)}) 0%, transparent 60%)`}} />
  </AbsoluteFill>
);

export const Intro = ({scene}: SceneProps) => {
  const {frame, fps, dur} = useScene(scene);
  const pages: string[] = (scene.pages || []).map(src);
  const total = Math.round(dur * fps);
  const revealAt = Math.round(total * (scene.reveal ?? 0.62));   // the name lands here
  if (!pages.length) return <AbsoluteFill style={{backgroundColor: C.bg}} />;

  // Pages keep flipping right to the end (behind and inside the name); the flips before the reveal set the pace.
  const starts = schedule(pages.length, revealAt);
  const step = Math.max(2, starts[starts.length - 1] - starts[starts.length - 2] || 2);
  let cur = 0;
  for (let i = 0; i < starts.length; i++) if (frame >= starts[i]) cur = i;
  let curStart = starts[cur];
  let flipLen = Math.max(2, (starts[cur + 1] ?? curStart + step) - curStart);
  if (frame >= revealAt) {                           // after the reveal: one page every `step` frames, looping
    const j = Math.floor((frame - revealAt) / step);
    cur = (pages.length - 1 + j) % pages.length;
    curStart = revealAt + j * step;
    flipLen = step;
  }
  const k = interpolate(frame - curStart, [0, Math.max(1, flipLen * 0.7)], [0, 1], {...clamp, easing: outExpo});
  const under = pages[(cur - 1 + pages.length) % pages.length];
  const tilt = cur % 2 ? 2.5 : -2;

  const r = interpolate(frame, [revealAt - 2, revealAt + 5], [0, 1], clamp);       // name slam
  const out = interpolate(frame, [total - 4, total], [1, 0], clamp);
  const name: string = scene.channel || "";
  const words = name.split(" ");
  const half = Math.ceil(words.length / 2);
  const lines = words.length > 2 ? [words.slice(0, half).join(" "), words.slice(half).join(" ")] : [name];

  return (
    <AbsoluteFill style={{backgroundColor: C.bg, overflow: "hidden"}}>
      <AbsoluteFill style={{opacity: 1 - r * 0.55}}>
        <AbsoluteFill><Img src={under} style={{width: "100%", height: "100%", objectFit: "cover", filter: `${GRADE} brightness(0.7)`}} /></AbsoluteFill>
        <Page img={pages[cur]} k={k} tilt={tilt} />
      </AbsoluteFill>
      {/* the channel name, cut out of the flipping pictures */}
      {r > 0 && (
        <AbsoluteFill style={{justifyContent: "center", alignItems: "center", opacity: out}}>
          <div style={{scale: interpolate(r, [0, 1], [1.6, 1]) + (frame - revealAt) * 0.0025, textAlign: "center"}}>
            <div style={{position: "relative", fontFamily: F.display, fontSize: words.length > 2 ? 230 : 300, lineHeight: 0.92,
                         textTransform: "uppercase", filter: "drop-shadow(0 20px 50px rgba(0,0,0,0.85))"}}>
              <div style={{color: C.ink}}>{lines.map((l) => <div key={l}>{l}</div>)}</div>
            </div>
            <div style={{height: 12, backgroundColor: C.red, marginTop: 26, width: `${interpolate(r, [0, 1], [0, 100])}%`, marginLeft: "auto", marginRight: "auto"}} />
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
