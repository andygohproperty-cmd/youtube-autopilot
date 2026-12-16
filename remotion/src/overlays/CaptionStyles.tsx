import "@fontsource/barlow-condensed/700.css";
import "@fontsource/poppins/700.css";
import "@fontsource/poppins/800.css";
import {useMemo} from "react";
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import {C, F} from "../theme";
import type {Scene, Word} from "../types";
import {clamp} from "../util";
import {isKeyword, normaliseNumbers, paginate} from "./captionText";

/**
 * Three caption styles from andy's round-2 caption study (16 Dec 2026, research/deep-round-2/captions/):
 *  - "clean":   one calm subtitle line, white Inter Bold, numbers in gold (DOAC / Veritasium / Kurzgesagt look)
 *  - "redbox":  2-3 condensed caps words, the word being said sits on a red box (Logically Answered Shorts)
 *  - "karaoke": words rise in one by one as they are said, numbers gold and a little bigger (CapCut "smooth" style)
 * All three: baseline at ~84% of the height (above YouTube's controls and CC box, nothing below y=940 of 1080),
 * at most ~68% of the width, digits instead of spelled numbers, hidden while a scene already shows big text.
 */
export type CaptionStyle = "clean" | "redbox" | "karaoke";

// Scenes whose own big text already says it: never show the same words twice.
const BIG_TEXT = new Set(["stat", "quote", "title", "chapter", "text", "donut", "waffle"]);

const BOTTOM = 1080 - 945;   // design px from the bottom of the 1920x1080 canvas to the text block's bottom
const MAX_W = 1300;

type Props = {words: Word[]; scenes: Scene[]; hidden: [number, number][]; style: CaptionStyle};

export const StyledCaptions = ({words, scenes, hidden, style}: Props) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const shown = useMemo(() => normaliseNumbers(words), [words]);
  const pages = useMemo(() => {
    if (style === "redbox") return paginate(shown, 3, 22, 0.4);
    if (style === "karaoke") return paginate(shown, 5, 30, 0.5);
    return paginate(shown, 7, 42, 0.6);
  }, [shown, style]);

  if (hidden.some(([a, b]) => t >= a && t < b)) return null;
  if (scenes.some((s) => BIG_TEXT.has(s.type) && t >= s.start && t < s.end)) return null;
  const page = pages.find((p) => t >= p.start && t < p.end);
  if (!page) return null;
  const local = frame - Math.round(page.start * fps);
  const out = Math.round(page.end * fps) - frame;   // frames left on this page

  const wrap = (children: React.ReactNode, extra: React.CSSProperties = {}) => (
    <AbsoluteFill style={{justifyContent: "flex-end", alignItems: "center", paddingBottom: BOTTOM}}>
      <div style={{display: "flex", flexWrap: "wrap", justifyContent: "center", alignItems: "baseline",
                   maxWidth: MAX_W, ...extra}}>
        {children}
      </div>
    </AbsoluteFill>
  );

  if (style === "clean") {
    // Whole line at once; 5-frame fade + 10 px rise in, 4-frame fade out. Gold only on figures.
    const a = Math.min(interpolate(local, [0, 5], [0, 1], clamp), interpolate(out, [0, 4], [0, 1], clamp));
    return wrap(
      page.words.map((w, i) => (
        <span key={i} style={{
          fontFamily: F.sans, fontWeight: 700, fontSize: 58, lineHeight: 1.15, letterSpacing: -0.5,
          color: isKeyword(w.text) ? C.gold : C.ink, margin: "0 7px",
          textShadow: "0 3px 2px rgba(0,0,0,0.55), 0 4px 22px rgba(0,0,0,0.85)",
        }}>{w.text}</span>
      )),
      {opacity: a, translate: `0px ${interpolate(a, [0, 1], [10, 0])}px`},
    );
  }

  if (style === "redbox") {
    // Hard page cuts (as the channel does); the word being said gets a red box, which fades in over 2 frames.
    return wrap(
      page.words.map((w, i) => {
        const next = page.words[i + 1];
        const on = t >= w.start - 0.03 && t < (next ? next.start - 0.03 : page.end);
        const box = on ? interpolate(frame - Math.round((w.start - 0.03) * fps), [0, 2], [0, 1], clamp) : 0;
        return (
          <span key={i} style={{
            fontFamily: "'Barlow Condensed', 'Arial Narrow', sans-serif", fontWeight: 700, fontSize: 80,
            lineHeight: 1.1, textTransform: "uppercase", letterSpacing: 0.5, color: "#ffffff",
            padding: "0 12px", margin: "0 2px", borderRadius: 12,
            backgroundColor: `rgba(229,50,45,${box})`,
            WebkitTextStroke: "2.5px rgba(0,0,0,0.85)", paintOrder: "stroke fill",
            textShadow: box > 0.5 ? "none" : "0 3px 10px rgba(0,0,0,0.8)",
          }}>{w.text}</span>
        );
      }),
    );
  }

  // karaoke: each word fades up 24 px with a quick blur-in as it is said (8 frames, ease-out cubic),
  // the page leaves with a 4-frame fade. Figures are gold and 12% bigger.
  const pageOut = interpolate(out, [0, 4], [0, 1], clamp);
  return wrap(
    page.words.map((w, i) => {
      const at = Math.round((w.start - page.start) * fps) - 2;
      const p = interpolate(local - at, [0, 8], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
      const key = isKeyword(w.text);
      return (
        <span key={i} style={{
          fontFamily: "Poppins, Inter, sans-serif", fontWeight: key ? 800 : 700, fontSize: key ? 68 : 60,
          lineHeight: 1.2, letterSpacing: -0.5, margin: "0 8px", color: key ? C.gold : "#ffffff",
          opacity: p * pageOut, translate: `0px ${interpolate(p, [0, 1], [24, 0])}px`,
          filter: `blur(${interpolate(p, [0, 1], [6, 0])}px)`,
          textShadow: "0 3px 2px rgba(0,0,0,0.5), 0 4px 20px rgba(0,0,0,0.85)",
        }}>{w.text}</span>
      );
    }),
  );
};
