// McDonald's motion-kit demo reel: 12 scenes, one per technique family, on the real script's first 12 lines.
// Props come from public/reel/words.json (tools/reel_voice.py); assets from tools/reel_assets.py.
import {AbsoluteFill, Audio, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {Enter, FONT, R} from "./kit";
import {SCENES, TRANS} from "./scenes";

type W = {text: string; start: number; end: number};
type Seg = {i: number; start: number; end: number; text: string};
export type ReelProps = {duration: number; segments: Seg[]; words: W[]};

const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9$%]/g, "");
const TAIL = 0.35; // each scene overlaps the next so transitions never show black

/** Scene-relative time of `word` inside the segment's narration. */
const cueFor = (words: W[], seg: Seg, sceneStart: number) => (word: string, fallback: number) => {
  const key = norm(word);
  const w = words.find((x) => x.start >= seg.start - 0.05 && x.start <= seg.end + 0.05 && norm(x.text).startsWith(key));
  return w ? w.start - sceneStart : fallback;
};

// Captions (R6 spec from the captions study): Inter Bold 52, one line, baseline ~905 px, pages of <= 6 words,
// hidden while a scene's own big text carries the words.
const CAPTIONS_OFF = new Set([0, 1, 2, 4, 5, 6]);
const pages = (words: W[]) => {
  const out: {text: string; start: number; end: number}[] = [];
  let cur: W[] = [];
  const flush = () => {
    if (cur.length) out.push({text: cur.map((w) => w.text).join(" "), start: cur[0].start, end: cur[cur.length - 1].end});
    cur = [];
  };
  for (const w of words) {
    cur.push(w);
    if (cur.length >= 6 || /[.,?!;:]$/.test(w.text)) flush();
  }
  flush();
  return out;
};

const Captions = ({words, segments}: {words: W[]; segments: Seg[]}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const seg = segments.find((s) => t >= s.start && t < s.end + 0.35);
  if (!seg || CAPTIONS_OFF.has(seg.i)) return null;
  const pg = pages(words).find((p) => t >= p.start - 0.05 && t < p.end + 0.25);
  if (!pg) return null;
  return (
    <AbsoluteFill style={{justifyContent: "flex-end", alignItems: "center", paddingBottom: 1080 - 905 - 14}}>
      <div style={{fontFamily: FONT.sans, fontWeight: 700, fontSize: 52, color: "#fff", textShadow: "0 3px 14px rgba(0,0,0,0.9), 0 0 4px rgba(0,0,0,0.9)", maxWidth: 1500, textAlign: "center"}}>{pg.text}</div>
    </AbsoluteFill>
  );
};

// Sound design: one hit per visual event (whoosh on entrances, boom on slams, ticks on counters).
const sfx = (segs: Seg[], cue: (i: number, w: string, fb: number) => number) => {
  const s = (i: number) => segs[i].start;
  return [
    {t: 0.0, f: "riser-130954", v: 0.35},
    {t: cue(0, "rent", 3), f: "impact_boom-352465", v: 0.8},
    {t: s(1) - 0.1, f: "swoosh_soft-351043", v: 0.6},
    {t: cue(1, "ten", 4.6), f: "cash-376867", v: 0.55},
    {t: s(2) - 0.1, f: "swoosh_soft-383768", v: 0.6},
    {t: cue(2, "burgers.", 9.5) + 0.3, f: "glitch-379465", v: 0.35},
    {t: cue(2, "buildings", 10), f: "pop-402323", v: 0.6},
    {t: cue(2, "people", 11), f: "stamp-44189", v: 0.8},
    {t: s(3) - 0.1, f: "paper-172688", v: 0.6},
    {t: cue(3, "four", 15), f: "click-290204", v: 0.5},
    {t: cue(3, "five", 18) + 0.6, f: "stamp-44189", v: 0.8},
    {t: s(4) - 0.1, f: "swoosh_soft-351043", v: 0.6},
    {t: cue(4, "forty", 26), f: "impact_boom-294435", v: 0.6},
    {t: s(5) - 0.1, f: "paper-172688", v: 0.55},
    {t: s(6) - 0.1, f: "swipe_ui-522217", v: 0.5},
    {t: cue(6, "expensive?", 40), f: "tension_hit-454675", v: 0.6},
    {t: cue(7, "back", 45) - 0.1, f: "record_scratch-108233", v: 0.7},
    {t: cue(7, "back", 45) + 0.2, f: "glitch-379465", v: 0.4},
    {t: cue(7, "finance", 48), f: "sub_drop-240472", v: 0.6},
    {t: s(8) - 0.1, f: "swoosh_soft-383768", v: 0.55},
    {t: cue(8, "San", 55), f: "pop-328170", v: 0.7},
    {t: s(9) - 0.1, f: "swipe_ui-522217", v: 0.5},
    {t: cue(9, "cut", 59.5), f: "ding-126626", v: 0.35},
    {t: cue(9, "fifteen-cent", 62), f: "coin-229314", v: 0.5},
    {t: cue(9, "Speedee", 65), f: "ding-126626", v: 0.45},
    {t: s(10) - 0.1, f: "swoosh_soft-351043", v: 0.55},
    {t: cue(10, "many", 73), f: "pop-402323", v: 0.5},
    {t: s(11) - 0.1, f: "swoosh_soft-383768", v: 0.55},
    {t: cue(11, "Des", 82), f: "pop-328170", v: 0.7},
  ];
};

export const Reel = ({duration, segments, words}: ReelProps) => {
  const {fps} = useVideoConfig();
  const frame = useCurrentFrame();
  const absCue = (i: number, w: string, fb: number) => {
    const c = cueFor(words, segments[i], 0)(w, -1);
    return c < 0 ? fb : c;
  };
  return (
    <AbsoluteFill style={{backgroundColor: "#000"}}>
      {segments.map((seg, i) => {
        const Scene = SCENES[i];
        const start = i === 0 ? 0 : seg.start - 0.12; // picture leads the voice slightly
        const end = i < segments.length - 1 ? segments[i + 1].start - 0.12 : duration;
        const from = Math.round(start * fps);
        const len = Math.round((end - start + (i < segments.length - 1 ? TAIL : 0)) * fps);
        return (
          <Sequence key={i} from={from} durationInFrames={len} name={`${i} ${Scene.name}`}>
            <Enter kind={TRANS[i]}>
              <Scene cue={cueFor(words, seg, start)} dur={end - start} />
            </Enter>
          </Sequence>
        );
      })}
      <Captions words={words} segments={segments} />
      <AbsoluteFill style={{backgroundColor: "#000", opacity: interpolate(frame / fps, [duration - 0.6, duration], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"})}} />
      <Audio src={R("vo.wav")} volume={1} />
      <Audio src={R("music.mp3")} volume={(f) => interpolate(f / fps, [0, 1, duration - 1.5, duration], [0, 0.11, 0.11, 0], {extrapolateLeft: "clamp", extrapolateRight: "clamp"})} />
      {sfx(segments, absCue).map((s, i) => (
        <Sequence key={`s${i}`} from={Math.max(0, Math.round(s.t * fps))} durationInFrames={Math.round(3 * fps)}>
          <Audio src={staticFile(`reel/${s.f}.mp3`)} volume={s.v * 0.5} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
