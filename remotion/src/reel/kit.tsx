// Motion kit v2: the building blocks behind the techniques measured in the deep round 2 study
// (research/deep-round-2/visuals). Every block is driven by scene time, so a scene is never frozen.
import "@fontsource/courier-prime/400.css";
import "@fontsource/courier-prime/700.css";
import "@fontsource/barlow-condensed/700.css";
import "@fontsource/barlow-condensed/800.css";
import React from "react";
import {AbsoluteFill, Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from "remotion";

export const K = {
  bg: "#0b0b0d",
  ink: "#f3efe7",
  dark: "#16140f",
  gold: "#ffc21a",
  red: "#e5322d",
  cyan: "#5fe3ff",
  paperInk: "#1d1a16",
  hl: "rgba(255, 221, 0, 0.78)",
};
export const FONT = {
  slam: "Anton, Impact, sans-serif",
  sans: "Inter, Arial, sans-serif",
  serif: "'Playfair Display', Georgia, serif",
  num: "'Barlow Condensed', 'Arial Narrow', sans-serif",
  type: "'Courier Prime', 'Courier New', monospace",
};

export const R = (f: string) => staticFile(`reel/${f}`);
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
export const outExpo = Easing.bezier(0.16, 1, 0.3, 1);
export const inOut = Easing.bezier(0.65, 0, 0.35, 1);
export const outBack = Easing.bezier(0.34, 1.56, 0.64, 1);

/** 0 -> 1 between `at` and `at + dur` seconds. */
export const p = (t: number, at: number, dur = 0.6, ease = outExpo) => interpolate(t, [at, at + dur], [0, 1], {...clamp, easing: ease});
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;

/** Scene-relative seconds. Every scene is mounted in a <Sequence>, so frame 0 = scene start. */
export const useT = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return {t: frame / fps, frame, fps};
};

/** Spring that starts at `at` seconds. */
export const useSpring = (at: number, cfg = {damping: 13, stiffness: 160}) => {
  const {frame, fps} = useT();
  return spring({frame: frame - Math.round(at * fps), fps, config: cfg});
};

/** Smooth hand-held drift ("wiggle(0.8, 30)" on a null in AE): sum of sines, deterministic. */
export const wiggle = (t: number, freq = 0.8, amp = 10, seed = 1) =>
  amp * (0.6 * Math.sin(t * freq * 6.283 + seed * 1.7) + 0.3 * Math.sin(t * freq * 2.3 * 6.283 + seed * 4.1) + 0.1 * Math.sin(t * freq * 5.1 * 6.283 + seed));

/** Camera: wraps a whole scene; push (scale), pan, roll, plus hand-held drift and an impact shake. */
export const Cam = ({
  children, scale = 1, x = 0, y = 0, rot = 0, drift = 6, shakeAt, origin = "50% 50%", blur = 0,
}: {children: React.ReactNode; scale?: number; x?: number; y?: number; rot?: number; drift?: number; shakeAt?: number[]; origin?: string; blur?: number}) => {
  const {t} = useT();
  let sx = 0, sy = 0;
  for (const s of shakeAt || []) {
    const k = interpolate(t - s, [0, 0.05, 0.45], [0, 1, 0], clamp);
    sx += k * 18 * Math.sin((t - s) * 90);
    sy += k * 12 * Math.cos((t - s) * 77);
  }
  return (
    <AbsoluteFill
      style={{
        transform: `translate(${x + wiggle(t, 0.35, drift, 2) + sx}px, ${y + wiggle(t, 0.3, drift * 0.7, 5) + sy}px) rotate(${rot + wiggle(t, 0.2, drift * 0.03, 9)}deg) scale(${scale})`,
        transformOrigin: origin,
        filter: blur > 0.05 ? `blur(${blur}px)` : undefined,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

/** Film grain from generated tiles (cheaper than feTurbulence), swapped every frame. */
export const Grain = ({opacity = 0.16}: {opacity?: number}) => {
  const {frame} = useT();
  return (
    <AbsoluteFill style={{mixBlendMode: "overlay", opacity, pointerEvents: "none"}}>
      <Img src={R(`grain${frame % 6}.png`)} style={{width: "100%", height: "100%", transform: `translate(${(frame * 37) % 9}px, ${(frame * 53) % 7}px) scale(1.02)`}} />
    </AbsoluteFill>
  );
};

/** Archive dust + hairs (screen blend), new set every 2 frames. */
export const Dust = ({opacity = 0.55}: {opacity?: number}) => {
  const {frame} = useT();
  return (
    <AbsoluteFill style={{mixBlendMode: "screen", opacity, pointerEvents: "none"}}>
      <Img src={R(`dust${Math.floor(frame / 2) % 4}.png`)} style={{width: "100%", height: "100%", transform: `scale(${frame % 4 < 2 ? 1 : -1}, 1)`}} />
    </AbsoluteFill>
  );
};

export const Vignette = ({strength = 0.6}: {strength?: number}) => (
  <AbsoluteFill style={{background: `radial-gradient(ellipse at center, rgba(0,0,0,0) 50%, rgba(0,0,0,${strength}) 100%)`, pointerEvents: "none"}} />
);

/** Print halftone: a dot screen as a CSS pattern (EE's map look, Mustard's era charts). */
export const Halftone = ({color = "rgba(255,255,255,0.08)", size = 9, dot = 1.6, style}: {color?: string; size?: number; dot?: number; style?: React.CSSProperties}) => (
  <AbsoluteFill style={{backgroundImage: `radial-gradient(${color} ${dot}px, transparent ${dot + 0.6}px)`, backgroundSize: `${size}px ${size}px`, ...style}} />
);

export const Paper = ({tint = 0, opacity = 1}: {tint?: number; opacity?: number}) => (
  <AbsoluteFill style={{opacity}}>
    <Img src={R("paper.jpg")} style={{width: "100%", height: "100%", objectFit: "cover", filter: `sepia(${tint}) contrast(0.92)`}} />
  </AbsoluteFill>
);

/** Text that types on, character by character, from `at` (cps characters per second). */
export const Type = ({text, at, cps = 22, style, cursor = true}: {text: string; at: number; cps?: number; style?: React.CSSProperties; cursor?: boolean}) => {
  const {t} = useT();
  const n = Math.max(0, Math.min(text.length, Math.floor((t - at) * cps)));
  if (t < at) return null;
  const blink = cursor && n < text.length + 8 && Math.floor(t * 3) % 2 === 0;
  return (
    <span style={style}>
      {text.slice(0, n)}
      <span style={{opacity: blink ? 1 : 0}}>▌</span>
    </span>
  );
};

/** A marker stroke that sweeps across a phrase (Vox / Logically Answered article cards). */
export const Mark = ({children, at, dur = 0.45, color = K.hl}: {children: React.ReactNode; at: number; dur?: number; color?: string}) => {
  const {t} = useT();
  const k = p(t, at, dur, inOut);
  return (
    <span
      style={{
        backgroundImage: `linear-gradient(${color}, ${color})`,
        backgroundRepeat: "no-repeat",
        backgroundSize: `${k * 100}% 78%`,
        backgroundPosition: "0 70%",
        padding: "0 4px",
        margin: "0 -4px",
        boxDecorationBreak: "clone",
        WebkitBoxDecorationBreak: "clone",
      }}
    >
      {children}
    </span>
  );
};

/** Dark label chip that types out (RealLifeLore / Wendover map labels). */
export const Chip = ({text, at, sub, x, y, align = "left", color = K.ink, bg = "rgba(10,10,12,0.86)"}: {text: string; at: number; sub?: string; x: number; y: number; align?: "left" | "right"; color?: string; bg?: string}) => {
  const {t} = useT();
  if (t < at) return null;
  const k = p(t, at, 0.35);
  return (
    <div style={{position: "absolute", left: x, top: y, transform: `translate(${align === "right" ? "-100%" : "0"}, ${(1 - k) * 14}px)`, opacity: k}}>
      <div style={{background: bg, color, fontFamily: FONT.sans, fontWeight: 800, fontSize: 30, letterSpacing: 3, padding: "8px 16px", border: `2px solid ${color}33`, whiteSpace: "nowrap"}}>
        <Type text={text} at={at} cps={30} cursor={false} />
      </div>
      {sub && (
        <div style={{marginTop: 6, background: bg, color: `${color}cc`, fontFamily: FONT.type, fontSize: 24, padding: "4px 12px", display: "inline-block", whiteSpace: "nowrap"}}>
          <Type text={sub} at={at + 0.35} cps={30} cursor={false} />
        </div>
      )}
    </div>
  );
};

/** Rubber stamp that slams down (scale 2.2 -> 1, slight rotation). */
export const Stamp = ({text, at, x, y, rot = -8, color = K.red, size = 92}: {text: string; at: number; x: number; y: number; rot?: number; color?: string; size?: number}) => {
  const s = useSpring(at, {damping: 11, stiffness: 260});
  const {t} = useT();
  if (t < at) return null;
  return (
    <div
      style={{
        position: "absolute", left: x, top: y, transform: `translate(-50%, -50%) rotate(${rot}deg) scale(${interpolate(s, [0, 1], [2.3, 1])})`,
        opacity: interpolate(s, [0, 0.25], [0, 0.92], clamp), border: `8px solid ${color}`, color, padding: "6px 28px",
        fontFamily: FONT.type, fontWeight: 700, fontSize: size, letterSpacing: 6, mixBlendMode: "multiply", whiteSpace: "nowrap",
      }}
    >
      {text}
    </div>
  );
};

/** A cut-out (transparent PNG) with a soft contact shadow; optional depth blur. */
export const Cut = ({src, w, x, y, rot = 0, blur = 0, shadow = true, style}: {src: string; w: number; x: number; y: number; rot?: number; blur?: number; shadow?: boolean; style?: React.CSSProperties}) => (
  <Img
    src={R(src)}
    style={{
      position: "absolute", width: w, left: x - w / 2, top: y, transform: `translateY(-50%) rotate(${rot}deg)`,
      filter: `${shadow ? "drop-shadow(0 30px 40px rgba(0,0,0,0.55))" : ""} ${blur > 0.1 ? `blur(${blur}px)` : ""}`.trim() || undefined,
      ...style,
    }}
  />
);

/** Count-up number (eases out, ticks land on the last digits). */
export const Count = ({from, to, at, dur = 1.2, decimals = 0, prefix = "", suffix = "", style}: {from: number; to: number; at: number; dur?: number; decimals?: number; prefix?: string; suffix?: string; style?: React.CSSProperties}) => {
  const {t} = useT();
  const v = lerp(from, to, p(t, at, dur, Easing.bezier(0.2, 0.8, 0.2, 1)));
  return <span style={style}>{prefix}{v.toFixed(decimals)}{suffix}</span>;
};

/** Seeded random. */
export const rnd = (seed: number) => {
  let s = seed % 2147483647 || 1;
  return () => (s = (s * 16807) % 2147483647) / 2147483647;
};

/** Entrance transitions measured in the study; applied by the timeline to each incoming scene. */
export type Trans = "cut" | "whip" | "flash" | "slip" | "fade" | "push" | "focus";
export const Enter = ({kind, children, len = 0.32}: {kind: Trans; children: React.ReactNode; len?: number}) => {
  const {t} = useT();
  const k = p(t, 0, len, inOut);
  if (kind === "cut" || k >= 1) return <AbsoluteFill>{children}</AbsoluteFill>;
  const st: React.CSSProperties = {};
  if (kind === "whip") {
    st.transform = `translateX(${(1 - k) * 55}%) scaleX(${1 + (1 - k) * 0.25})`;
    st.filter = `blur(${(1 - k) * 34}px)`;
  } else if (kind === "push") {
    st.transform = `translateX(${(1 - k) * 100}%)`;
  } else if (kind === "slip") {
    st.transform = `translateY(${-(1 - k) * 100}%)`;
    st.filter = `blur(${(1 - k) * 10}px) brightness(${1 + (1 - k)})`;
  } else if (kind === "fade" || kind === "focus") {
    st.opacity = k;
    if (kind === "focus") st.filter = `blur(${(1 - k) * 22}px)`;
  } else if (kind === "flash") {
    st.opacity = Math.min(1, k * 3);
  }
  return (
    <AbsoluteFill style={st}>
      {children}
      {kind === "flash" && <AbsoluteFill style={{backgroundColor: "#fff3d6", opacity: interpolate(k, [0, 0.15, 1], [0.9, 0.9, 0]), mixBlendMode: "screen"}} />}
    </AbsoluteFill>
  );
};
