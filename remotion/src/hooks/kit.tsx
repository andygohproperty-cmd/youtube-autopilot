// Small motion kit for the hook test. Everything is driven by scene time so no frame is ever frozen
// (rule from research/deep-round-2/hooks/REPORT.md: a visual event every 0.5-2 s, every shot moves).
import "@fontsource/anton/400.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/800.css";
import "@fontsource/courier-prime/400.css";
import "@fontsource/courier-prime/700.css";
import "@fontsource/barlow-condensed/700.css";
import React from "react";
import {AbsoluteFill, Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from "remotion";

export const K = {bg: "#0b0b0d", ink: "#f3efe7", gold: "#ffc21a", red: "#e5322d", green: "#3ddc84", hl: "rgba(255,221,0,0.8)"};
export const FONT = {
  slam: "Anton, Impact, sans-serif",
  sans: "Inter, Arial, sans-serif",
  num: "'Barlow Condensed', 'Arial Narrow', sans-serif",
  type: "'Courier Prime', 'Courier New', monospace",
};
export const H = (f: string) => staticFile(`hooks/${f}`);
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
export const outExpo = Easing.bezier(0.16, 1, 0.3, 1);

/** 0 -> 1 between `at` and `at + dur` seconds (scene time). */
export const p = (t: number, at: number, dur = 0.6, ease = outExpo) => interpolate(t, [at, at + dur], [0, 1], {...clamp, easing: ease});

export const useT = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return {t: frame / fps, frame, fps};
};

export const useSpring = (at: number) => {
  const {frame, fps} = useT();
  return spring({frame: frame - Math.round(at * fps), fps, config: {damping: 13, stiffness: 160}});
};

const wig = (t: number, f: number, a: number, s: number) => a * (0.7 * Math.sin(t * f * 6.283 + s) + 0.3 * Math.sin(t * f * 2.3 * 6.283 + s * 3));

/** Camera on a whole scene: slow push from s0 to s1 plus hand-held drift; never static. */
export const Cam = ({children, s0 = 1, s1 = 1.08, len = 6, x = 0, y = 0, drift = 5, shakeAt = []}: {
  children: React.ReactNode; s0?: number; s1?: number; len?: number; x?: number; y?: number; drift?: number; shakeAt?: number[];
}) => {
  const {t} = useT();
  const s = interpolate(t, [0, len], [s0, s1], clamp);
  let sx = 0, sy = 0;
  for (const a of shakeAt) {
    const k = interpolate(t - a, [0, 0.05, 0.4], [0, 1, 0], clamp);
    sx += k * 16 * Math.sin((t - a) * 90);
    sy += k * 10 * Math.cos((t - a) * 77);
  }
  return (
    <AbsoluteFill style={{transform: `translate(${x + wig(t, 0.3, drift, 2) + sx}px, ${y + wig(t, 0.25, drift * 0.7, 5) + sy}px) scale(${s})`}}>
      {children}
    </AbsoluteFill>
  );
};

export const Grain = ({opacity = 0.14}: {opacity?: number}) => {
  const {frame} = useT();
  return (
    <AbsoluteFill style={{mixBlendMode: "overlay", opacity, pointerEvents: "none"}}>
      <Img src={H(`grain${frame % 6}.png`)} style={{width: "100%", height: "100%"}} />
    </AbsoluteFill>
  );
};

export const Vignette = ({k = 0.65}: {k?: number}) => (
  <AbsoluteFill style={{background: `radial-gradient(ellipse at center, rgba(0,0,0,0) 45%, rgba(0,0,0,${k}) 100%)`}} />
);

/** Full-bleed photo with Ken Burns push and optional look (sepia for the 1950s, blur for "behind" plates). */
export const Photo = ({src, from = 1.05, to = 1.18, len = 8, x0 = 0, x1 = 0, filter = "", opacity = 1}: {
  src: string; from?: number; to?: number; len?: number; x0?: number; x1?: number; filter?: string; opacity?: number;
}) => {
  const {t} = useT();
  const k = Math.min(1, t / len);
  return (
    <AbsoluteFill style={{overflow: "hidden", opacity}}>
      <Img src={H(src)} style={{width: "100%", height: "100%", objectFit: "cover", filter,
        transform: `translateX(${x0 + (x1 - x0) * k}px) scale(${from + (to - from) * k})`}} />
    </AbsoluteFill>
  );
};

/** Text that types on (typewriter / letter). */
export const Type = ({text, at = 0, cps = 24, style}: {text: string; at?: number; cps?: number; style?: React.CSSProperties}) => {
  const {t} = useT();
  if (t < at) return null;
  const n = Math.min(text.length, Math.floor((t - at) * cps));
  const caret = n < text.length || Math.floor(t * 2.5) % 2 === 0;
  return <div style={{fontFamily: FONT.type, whiteSpace: "pre-wrap", ...style}}>{text.slice(0, n)}<span style={{opacity: caret ? 1 : 0}}>▌</span></div>;
};

/** Pops in with a spring, from `at` (scene seconds). */
export const Pop = ({at = 0, children, x, y, rot = 0, from = 0.4, style}: {
  at?: number; children: React.ReactNode; x: number; y: number; rot?: number; from?: number; style?: React.CSSProperties;
}) => {
  const s = useSpring(at);
  const {t} = useT();
  if (t < at) return null;
  return (
    <div style={{position: "absolute", left: x, top: y, transform: `translate(-50%, -50%) rotate(${rot}deg) scale(${from + (1 - from) * s})`, opacity: Math.min(1, s * 2), ...style}}>
      {children}
    </div>
  );
};

/** Label chip: dark box, small caps, slides in. Used for names, dates, sources. */
export const Chip = ({text, sub, at = 0, x, y, color = K.ink, bg = "rgba(10,10,12,0.88)"}: {
  text: string; sub?: string; at?: number; x: number; y: number; color?: string; bg?: string;
}) => {
  const {t} = useT();
  const k = p(t, at, 0.45);
  if (t < at) return null;
  return (
    <div style={{position: "absolute", left: x, top: y, transform: `translateX(${(1 - k) * -40}px)`, opacity: k,
      background: bg, padding: "12px 22px", borderLeft: `6px solid ${K.gold}`}}>
      <div style={{fontFamily: FONT.sans, fontWeight: 800, fontSize: 34, letterSpacing: 1.5, color, textTransform: "uppercase"}}>{text}</div>
      {sub ? <div style={{fontFamily: FONT.sans, fontWeight: 600, fontSize: 24, color: "#bdb6aa", marginTop: 4}}>{sub}</div> : null}
    </div>
  );
};

/** Rubber stamp that slams in. */
export const Stamp = ({text, at, x, y, rot = -8, color = K.red, size = 96}: {text: string; at: number; x: number; y: number; rot?: number; color?: string; size?: number}) => {
  const {t} = useT();
  if (t < at) return null;
  const k = p(t, at, 0.22, Easing.bezier(0.2, 0.9, 0.3, 1.2));
  return (
    <div style={{position: "absolute", left: x, top: y, transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${2.2 - 1.2 * k})`, opacity: k,
      border: `8px solid ${color}`, color, padding: "6px 26px", fontFamily: FONT.slam, fontSize: size, letterSpacing: 3, mixBlendMode: "multiply"}}>
      {text}
    </div>
  );
};

/** Number that counts from `from` to `to`. */
export const Count = ({from, to, at, dur = 1.2, prefix = "", suffix = "", decimals = 0, style}: {
  from: number; to: number; at: number; dur?: number; prefix?: string; suffix?: string; decimals?: number; style?: React.CSSProperties;
}) => {
  const {t} = useT();
  const v = from + (to - from) * p(t, at, dur, Easing.bezier(0.3, 0, 0.2, 1));
  return <div style={{fontFamily: FONT.num, fontWeight: 700, ...style}}>{prefix}{v.toFixed(decimals)}{suffix}</div>;
};

/** Highlighter sweep behind a phrase. */
export const Mark = ({children, at, dur = 0.45}: {children: React.ReactNode; at: number; dur?: number}) => {
  const {t} = useT();
  const k = p(t, at, dur);
  return (
    <span style={{backgroundImage: `linear-gradient(${K.hl}, ${K.hl})`, backgroundRepeat: "no-repeat", backgroundSize: `${k * 100}% 82%`, backgroundPosition: "0 70%", padding: "0 6px"}}>
      {children}
    </span>
  );
};

/** Big centred slam text (1-4 words) for the key line. */
export const Slam = ({text, at = 0, size = 150, color = K.ink, y = 540}: {text: string; at?: number; size?: number; color?: string; y?: number}) => {
  const s = useSpring(at);
  const {t} = useT();
  if (t < at) return null;
  return (
    <div style={{position: "absolute", left: 0, right: 0, top: y, transform: `translateY(-50%) scale(${1.25 - 0.25 * s})`, opacity: Math.min(1, s * 1.5),
      textAlign: "center", fontFamily: FONT.slam, fontSize: size, color, textShadow: "0 8px 30px rgba(0,0,0,0.6)", lineHeight: 1.02, padding: "0 120px"}}>
      {text}
    </div>
  );
};
