import React from "react";
import {AbsoluteFill, Img, OffthreadVideo, interpolate, spring} from "remotion";
import {C, F} from "../theme";
import {clamp, inOut, outExpo, seeded} from "../util";
import {GRADE, SceneProps, src, useScene} from "./common";

/**
 * "Evidence desk": one stage per video (visual study 2026-12-16). Photos, cut-outs, headline cards,
 * receipts, price stickers, stamps and keywords land on a dark desk as they are said, and a camera
 * glides from one to the next, so every shot moves and the picture is always the noun being said.
 *
 * Scene: {type: "desk", items: Item[], wide?: cue, surface?: "desk"|"cork"|"blueprint"}
 * Item: {kind, at (cue word) | t0 (seconds into the scene, set by autopilot/remotion.py), pos?: [x, y],
 *        h?: height, rot?, focus?: false, zoom?, ...kind fields}
 * Kinds: photo (photo, cutout?, label), clip (clip, label), headline (text, source, highlight, date),
 *        stamp (text, color), price (value, label), word (text, color), count (value, label),
 *        note (text), receipt (title, lines: [[name, amount]], total), string (from, to) and
 *        arrow (from, to): item indexes, card (title, lines), logo (text, color, sub).
 */

type Item = Record<string, any>;
const DEFAULT_H: Record<string, number> = {
  photo: 460, clip: 420, headline: 300, stamp: 150, price: 220, word: 190, count: 200, note: 260,
  receipt: 560, card: 380, logo: 220,
};
const SLOTS = [[0, 0], [620, -160], [-620, 140], [560, 330], [-560, -300], [40, -420], [-80, 420], [1100, 60], [-1150, -40]];

/** Rough world-space width of an item, for laying out strings and the wide shot. */
const widthOf = (it: Item, h: number) => {
  switch (it.kind) {
    case "photo":
    case "clip":
      return h * ((it.pw || 4) / (it.ph || 3));
    case "headline":
      return 860;
    case "word":
      return Math.max(300, String(it.text).length * h * 0.62);
    case "count":
      return 640;
    case "receipt":
      return 560;
    case "stamp":
      return Math.max(400, String(it.text).length * h * 0.6);
    case "card":
      return 620;
    case "logo":
      return Math.max(260, String(it.text).length * h * 0.55);
    default:
      return h;
  }
};

const parseValue = (v: string) => {
  const m = String(v).match(/^([^0-9-]*)(-?[\d,]*\.?\d+)(.*)$/);
  if (!m) return null;
  const num = parseFloat(m[2].replace(/,/g, ""));
  const decimals = (m[2].split(".")[1] || "").length;
  return {pre: m[1], num, decimals, post: m[3], commas: m[2].includes(",")};
};

const Surface = ({kind, cx, cy}: {kind: string; cx: number; cy: number}) => {
  // The desk surface lives in world space; a lamp glow follows the camera.
  const base =
    kind === "cork"
      ? {backgroundColor: "#4a3523", backgroundImage: "radial-gradient(rgba(0,0,0,0.25) 1.5px, transparent 1.6px), radial-gradient(rgba(255,220,170,0.08) 1px, transparent 1.2px)", backgroundSize: "9px 9px, 13px 13px"}
      : kind === "blueprint"
        ? {backgroundColor: "#0d2238", backgroundImage: "linear-gradient(rgba(140,190,255,0.16) 2px, transparent 2px), linear-gradient(90deg, rgba(140,190,255,0.16) 2px, transparent 2px), linear-gradient(rgba(140,190,255,0.07) 1px, transparent 1px), linear-gradient(90deg, rgba(140,190,255,0.07) 1px, transparent 1px)", backgroundSize: "200px 200px, 200px 200px, 40px 40px, 40px 40px"}
        : {backgroundColor: "#17120e", backgroundImage: "repeating-linear-gradient(92deg, rgba(255,255,255,0.025) 0px, rgba(255,255,255,0.025) 2px, transparent 3px, transparent 11px), repeating-linear-gradient(88deg, rgba(0,0,0,0.25) 0px, transparent 40px, rgba(0,0,0,0.18) 90px)"};
  return (
    <>
      <div style={{position: "absolute", left: -4000, top: -3000, width: 8000, height: 6000, ...base}} />
      <div
        style={{
          position: "absolute", left: cx - 2200, top: cy - 1500, width: 4400, height: 3000,
          background: "radial-gradient(ellipse at center, rgba(255,214,150,0.16) 0%, rgba(255,200,130,0.06) 30%, transparent 60%)",
        }}
      />
    </>
  );
};

const Shadowed = ({children, lift}: {children: React.ReactNode; lift: number}) => (
  <div style={{filter: `drop-shadow(0px ${10 + lift * 40}px ${16 + lift * 40}px rgba(0,0,0,${0.55 + lift * 0.1}))`}}>{children}</div>
);

const Label = ({text, color = C.red}: {text: string; color?: string}) => (
  <div style={{position: "absolute", left: -8, top: -30, backgroundColor: color, color: "#fff", fontFamily: F.sans, fontWeight: 900, fontSize: 34, padding: "6px 18px", letterSpacing: 1.5, textTransform: "uppercase", whiteSpace: "nowrap"}}>
    {text}
  </div>
);

const Highlight = ({text, mark, p}: {text: string; mark?: string; p: number}) => {
  if (!mark || !text.includes(mark)) return <>{text}</>;
  const [a, b] = [text.indexOf(mark), text.indexOf(mark) + mark.length];
  return (
    <>
      {text.slice(0, a)}
      <span style={{backgroundImage: "linear-gradient(transparent 12%, #ffd84a 12%, #ffd84a 88%, transparent 88%)", backgroundRepeat: "no-repeat", backgroundSize: `${p * 100}% 100%`, padding: "0 4px"}}>
        {text.slice(a, b)}
      </span>
      {text.slice(b)}
    </>
  );
};

const Body = ({it, h, t, fps, p}: {it: Item; h: number; t: number; fps: number; p: number}) => {
  const local = t - it.t0;
  switch (it.kind) {
    case "photo":
    case "clip": {
      const w = widthOf(it, h);
      const media =
        it.kind === "clip" && it.clip ? (
          <OffthreadVideo muted src={src(it.clip)} style={{width: "100%", height: "100%", objectFit: "cover", filter: GRADE}} />
        ) : it.photo ? (
          <Img src={src(it.photo)} style={{width: "100%", height: "100%", objectFit: it.cutout ? "contain" : "cover", filter: it.cutout ? "contrast(1.05)" : GRADE, objectPosition: it.focus || "50% 50%", scale: it.cutout ? 1 : 1 + local * 0.012}} />
        ) : (
          // no picture found: a dossier card with the name, never an empty frame
          <div style={{width: "100%", height: "100%", backgroundColor: "#d9d2c3", display: "flex", alignItems: "center", justifyContent: "center", fontFamily: F.type, fontWeight: 700, fontSize: h / 7, color: "#222", textAlign: "center", padding: 20}}>
            {it.label || it.alt || "FILE"}
          </div>
        );
      if (it.cutout && it.photo) {
        // sticker-style cut-out: white outline + shadow, no frame
        return (
          <div style={{position: "relative", width: w, height: h}}>
            <div style={{width: "100%", height: "100%", filter: "drop-shadow(5px 0 0 #fff) drop-shadow(-5px 0 0 #fff) drop-shadow(0 5px 0 #fff) drop-shadow(0 -5px 0 #fff)"}}>{media}</div>
            {it.label && <Label text={it.label} />}
          </div>
        );
      }
      return (
        <div style={{position: "relative", width: w, height: h, border: "14px solid #f1ede4", borderBottomWidth: it.label ? 14 : 14, backgroundColor: "#111"}}>
          <div style={{width: "100%", height: "100%", overflow: "hidden"}}>{media}</div>
          {it.kind === "clip" && <div style={{position: "absolute", top: 14, left: 18, width: 18, height: 18, borderRadius: 9, backgroundColor: C.red, opacity: Math.floor(local * 2) % 2 ? 0.3 : 1}} />}
          {it.label && <Label text={it.label} />}
          <div style={{position: "absolute", top: -26, right: "12%", width: 120, height: 44, backgroundColor: "rgba(235,225,190,0.75)", rotate: "4deg"}} />
        </div>
      );
    }
    case "headline": {
      const hp = interpolate(local, [0.6, 1.4], [0, 1], {...clamp, easing: inOut});
      return (
        <div style={{width: 860, backgroundColor: "#f4f0e6", padding: "30px 40px 34px", color: "#141414", clipPath: "polygon(0 2%, 4% 0, 18% 1.5%, 33% 0, 52% 2%, 70% 0.5%, 86% 2%, 100% 0, 99% 97%, 92% 100%, 75% 98%, 55% 100%, 38% 98%, 20% 100%, 3% 98%, 0 100%)"}}>
          <div style={{display: "flex", justifyContent: "space-between", fontFamily: F.type, fontSize: 24, color: "#666", borderBottom: "2px solid #222", paddingBottom: 10, marginBottom: 18}}>
            <span>{it.source || ""}</span>
            <span>{it.date || ""}</span>
          </div>
          <div style={{fontFamily: F.serif, fontWeight: 700, fontSize: it.size || 60, lineHeight: 1.12}}>
            <Highlight text={it.text} mark={it.highlight} p={hp} />
          </div>
          {it.sub && <div style={{fontFamily: F.sans, fontWeight: 500, fontSize: 28, color: "#444", marginTop: 16, lineHeight: 1.3}}>{it.sub}</div>}
        </div>
      );
    }
    case "stamp": {
      const color = it.color === "green" ? "#1f9d55" : C.red;
      return (
        <div style={{fontFamily: F.display, fontSize: h, lineHeight: 1, color, border: `${h / 14}px solid ${color}`, padding: `${h * 0.08}px ${h * 0.22}px`, textTransform: "uppercase", whiteSpace: "nowrap", backgroundColor: "rgba(0,0,0,0.15)", WebkitMaskImage: "repeating-radial-gradient(circle at 30% 40%, black 0px, black 3px, rgba(0,0,0,0.75) 4px, black 6px)"}}>
          {it.text}
        </div>
      );
    }
    case "price": {
      return (
        <div style={{width: h, height: h, borderRadius: h / 2, backgroundColor: C.gold, color: "#111", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", border: "6px dashed rgba(0,0,0,0.25)", boxSizing: "border-box"}}>
          <div style={{fontFamily: F.display, fontSize: h * (String(it.value).length > 5 ? 0.26 : 0.34), lineHeight: 1}}>{it.value}</div>
          {it.label && <div style={{fontFamily: F.sans, fontWeight: 900, fontSize: h * 0.085, textTransform: "uppercase", marginTop: 6, textAlign: "center", maxWidth: h * 0.8}}>{it.label}</div>}
        </div>
      );
    }
    case "word": {
      const letters = String(it.text).split("");
      return (
        <div style={{fontFamily: F.heavy, fontWeight: 900, fontSize: h, lineHeight: 1, color: it.color === "red" ? C.red : it.color === "gold" ? C.gold : C.ink, whiteSpace: "nowrap", textTransform: "uppercase", letterSpacing: -2, opacity: it.ghost ? 0.22 : 1, display: "flex"}}>
          {letters.map((ch, i) => {
            const s = spring({frame: Math.round((local - i * 0.03) * fps), fps, config: {damping: 15, stiffness: 180}});
            return (
              <span key={i} style={{display: "inline-block", translate: `0px ${interpolate(s, [0, 1], [h * 0.5, 0])}px`, opacity: s, whiteSpace: "pre"}}>
                {ch}
              </span>
            );
          })}
        </div>
      );
    }
    case "count": {
      const v = parseValue(it.value);
      const k = interpolate(local, [0, it.spin || 1.4], [0, 1], {...clamp, easing: outExpo});
      let shown = String(it.value);
      if (v) {
        const n = v.num * k;
        let s = n.toFixed(v.decimals);
        if (v.commas) s = Number(s).toLocaleString("en-US", {minimumFractionDigits: v.decimals, maximumFractionDigits: v.decimals});
        shown = `${v.pre}${s}${v.post}`;
      }
      return (
        <div style={{textAlign: "center", padding: "10px 30px"}}>
          <div style={{fontFamily: F.display, fontSize: h, lineHeight: 1, color: it.color === "red" ? C.red : C.gold, textShadow: "0 10px 40px rgba(0,0,0,0.7)", fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap"}}>{shown}</div>
          {it.label && <div style={{fontFamily: F.sans, fontWeight: 800, fontSize: h * 0.2, color: C.ink, textTransform: "uppercase", letterSpacing: 3, marginTop: 8, whiteSpace: "nowrap"}}>{it.label}</div>}
        </div>
      );
    }
    case "note":
      return (
        <div style={{width: h * 1.05, minHeight: h, backgroundColor: "#ffe873", padding: "26px 26px", boxSizing: "border-box", fontFamily: F.hand, fontWeight: 700, fontSize: it.size || 58, lineHeight: 1.05, color: "#1d1d1d", boxShadow: "inset 0 -20px 30px rgba(0,0,0,0.06)"}}>
          {it.text}
        </div>
      );
    case "receipt": {
      const lines: [string, string][] = it.lines || [];
      const shownLines = Math.floor(interpolate(local, [0.2, 0.2 + lines.length * 0.35], [0, lines.length], clamp));
      return (
        <div style={{width: 560, backgroundColor: "#fbfaf6", padding: "34px 36px 50px", fontFamily: F.type, fontSize: 38, color: "#222", clipPath: "polygon(0 0, 100% 0, 100% 97%, 95% 100%, 90% 97%, 85% 100%, 80% 97%, 75% 100%, 70% 97%, 65% 100%, 60% 97%, 55% 100%, 50% 97%, 45% 100%, 40% 97%, 35% 100%, 30% 97%, 25% 100%, 20% 97%, 15% 100%, 10% 97%, 5% 100%, 0 97%)"}}>
          <div style={{textAlign: "center", fontWeight: 700, fontSize: 42, marginBottom: 14}}>{it.title || "RECEIPT"}</div>
          <div style={{borderTop: "2px dashed #999", marginBottom: 12}} />
          {lines.map(([a, b], i) => (
            <div key={i} style={{display: "flex", justifyContent: "space-between", opacity: i < shownLines ? 1 : 0, color: it.mark === i ? C.red : "#222", fontWeight: it.mark === i ? 700 : 400, marginBottom: 6}}>
              <span>{a}</span>
              <span>{b}</span>
            </div>
          ))}
          {it.total && (
            <>
              <div style={{borderTop: "2px dashed #999", margin: "10px 0"}} />
              <div style={{display: "flex", justifyContent: "space-between", fontWeight: 700, fontSize: 46, opacity: shownLines >= lines.length ? 1 : 0}}>
                <span>TOTAL</span>
                <span>{it.total}</span>
              </div>
            </>
          )}
        </div>
      );
    }
    case "card": {
      const lines: string[] = it.lines || [];
      return (
        <div style={{width: 620, backgroundColor: "#1c1c22", border: `3px solid ${C.line}`, borderTop: `10px solid ${it.color === "gold" ? C.gold : C.red}`, padding: "28px 34px"}}>
          <div style={{fontFamily: F.type, fontWeight: 700, fontSize: 30, color: C.muted, letterSpacing: 2, textTransform: "uppercase", marginBottom: 14}}>{it.title}</div>
          {lines.map((l, i) => {
            const lp = interpolate(local, [0.3 + i * 0.35, 0.6 + i * 0.35], [0, 1], clamp);
            return (
              <div key={i} style={{fontFamily: F.sans, fontWeight: 800, fontSize: 44, color: C.ink, lineHeight: 1.25, opacity: lp, translate: `${(1 - lp) * 30}px 0px`}}>
                {l}
              </div>
            );
          })}
        </div>
      );
    }
    case "logo":
      return (
        <div style={{textAlign: "center", padding: "20px 40px", backgroundColor: it.bg || "transparent", borderRadius: 18}}>
          <div style={{fontFamily: it.font === "serif" ? F.serif : F.heavy, fontWeight: 900, fontSize: h * 0.55, color: it.color || C.ink, whiteSpace: "nowrap", lineHeight: 1}}>{it.text}</div>
          {it.sub && <div style={{fontFamily: F.type, fontSize: h * 0.16, color: C.muted, marginTop: 10, whiteSpace: "nowrap"}}>{it.sub}</div>}
        </div>
      );
    default:
      return null;
  }
};

export const Desk = ({scene, index}: SceneProps) => {
  const {t, dur, at, fps} = useScene(scene);
  const rnd = seeded(index * 97 + 13);
  const raw: Item[] = scene.items || [];
  // timing and layout
  // layout: explicit pos, else stamps land on the item before them, price stickers stick to its corner,
  // keywords sit behind its top edge, and everything else takes the next free slot
  const items: Item[] = [];
  let slot = 0;
  raw.forEach((it, i) => {
    let h = it.h || (it.kind === "receipt" ? 170 + (it.lines || []).length * 58 + (it.total ? 80 : 0) : DEFAULT_H[it.kind] || 300);
    if (it.kind === "stamp") h = Math.min(h, (it.pos ? 1150 : 820) / (String(it.text).length * 0.6 + 0.6));
    const t0 = it.t0 ?? at(it.at, (i * dur) / Math.max(1, raw.length) * 0.8);
    const prev = [...items].reverse().find((p) => !["string", "arrow", "stamp", "price", "word"].includes(p.kind));
    let x: number, y: number;
    let focus = it.focus;
    if (it.pos) {
      [x, y] = it.pos;
    } else if (prev && it.kind === "stamp") {
      // lower-right corner of the item, so its words stay readable
      [x, y] = [prev.x + prev.w * 0.3, prev.y + prev.h * 0.42];
    } else if (prev && it.kind === "price") {
      [x, y] = [prev.x + prev.w / 2 - h * 0.25, prev.y - prev.h / 2 + h * 0.2];
      focus = focus ?? false;
    } else if (prev && it.kind === "word") {
      [x, y] = [prev.x, prev.y - prev.h / 2 - h * 0.25];
    } else {
      [x, y] = SLOTS[slot++ % SLOTS.length];
    }
    const rot = it.rot ?? (["word", "count", "logo"].includes(it.kind) ? 0 : it.kind === "stamp" ? -8 : (rnd() - 0.5) * 9);
    items.push({...it, h, t0, x, y, rot, focus, w: widthOf(it, h)});
  });
  // the camera visits each item as it lands
  type Key = {t: number; x: number; y: number; z: number};
  const keys: Key[] = [];
  items.forEach((it) => {
    if (it.focus === false || ["string", "arrow", "stamp"].includes(it.kind)) return;
    const z = it.zoom || Math.max(0.45, Math.min(1.8, 940 / (it.h + 90), 1700 / (it.w + 120)));
    keys.push({t: it.t0, x: it.x, y: it.y, z});
  });
  const placed = items.filter((it) => !["string", "arrow"].includes(it.kind));
  if (scene.wide !== undefined && placed.length) {
    const xs = placed.flatMap((it) => [it.x - it.w / 2, it.x + it.w / 2]);
    const ys = placed.flatMap((it) => [it.y - it.h / 2, it.y + it.h / 2]);
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    const z = Math.min(1.2, 1700 / (x1 - x0 + 200), 950 / (y1 - y0 + 200));
    keys.push({t: at(scene.wide, dur * 0.7), x: (x0 + x1) / 2, y: (y0 + y1) / 2, z});
  }
  keys.sort((a, b) => a.t - b.t);
  if (!keys.length) keys.push({t: 0, x: 0, y: 0, z: 1});
  const first = {...keys[0], t: 0, z: keys[0].z * 1.25};
  const ease = (base: Key, k: Key, time: number): Key => {
    const p = interpolate(time, [k.t, k.t + 0.75], [0, 1], {...clamp, easing: inOut});
    return {t: k.t, x: base.x + (k.x - base.x) * p, y: base.y + (k.y - base.y) * p, z: base.z + (k.z - base.z) * p};
  };
  let cam: Key = first;
  let base: Key = first;
  for (let j = 0; j < keys.length; j++) {
    if (t < keys[j].t) break;
    if (j > 0) base = ease(base, keys[j - 1], keys[j].t);
    cam = ease(base, keys[j], t);
  }
  // always moving: a slow push plus a handheld drift
  const drift = 1 + Math.min(0.06, t * 0.008);
  let cx = cam.x + Math.sin(t * 0.55 + index) * 16;
  let cy = cam.y + Math.cos(t * 0.41 + index) * 11;
  const z = cam.z * drift;
  // stamps shake the desk
  items.forEach((it) => {
    if (it.kind !== "stamp") return;
    const d = t - it.t0;
    if (d > 0.08 && d < 0.5) {
      const e = Math.exp(-(d - 0.08) * 10);
      cx += Math.sin(d * 70) * 14 * e;
      cy += Math.cos(d * 55) * 10 * e;
    }
  });
  const order = (it: Item) => (it.kind === "word" ? 0 : it.kind === "string" || it.kind === "arrow" ? 1 : it.kind === "stamp" ? 3 : 2);
  const sorted = items.map((it, i) => ({it, i})).sort((a, b) => order(a.it) - order(b.it) || a.i - b.i);

  return (
    <AbsoluteFill style={{backgroundColor: "#0c0a08", overflow: "hidden"}}>
      <div style={{position: "absolute", left: 0, top: 0, transformOrigin: "0 0", transform: `translate(960px, 540px) scale(${z}) translate(${-cx}px, ${-cy}px)`}}>
        <Surface kind={scene.surface || "desk"} cx={cx} cy={cy} />
        {sorted.map(({it, i}) => {
          const local = t - it.t0;
          if (local < 0) return null;
          if (it.kind === "string" || it.kind === "arrow") {
            const a = items[it.from];
            const b = items[it.to];
            if (!a || !b) return null;
            const p = interpolate(local, [0, 0.6], [0, 1], {...clamp, easing: inOut});
            const mx = (a.x + b.x) / 2;
            const my = (a.y + b.y) / 2 + (it.kind === "string" ? 80 : -120);
            const len = Math.hypot(b.x - a.x, b.y - a.y) * 1.2;
            const color = it.kind === "string" ? "#d62f2a" : C.gold;
            return (
              <svg key={i} style={{position: "absolute", left: -4000, top: -3000, overflow: "visible"}} width={8000} height={6000}>
                <g transform="translate(4000 3000)">
                  <path d={`M ${a.x} ${a.y} Q ${mx} ${my} ${b.x} ${b.y}`} fill="none" stroke={color} strokeWidth={it.kind === "string" ? 7 : 12} strokeLinecap="round" strokeDasharray={len} strokeDashoffset={len * (1 - p)} />
                  {it.kind === "string" && [a, b].map((e, j) => <circle key={j} cx={e.x} cy={e.y} r={14} fill="#b8211c" stroke="#5a0d0a" strokeWidth={3} opacity={p > j * 0.9 ? 1 : 0} />)}
                  {it.kind === "arrow" && p > 0.95 && (() => {
                    const ang = Math.atan2(b.y - my, b.x - mx);
                    const s = 34;
                    return <path d={`M ${b.x} ${b.y} L ${b.x - s * Math.cos(ang - 0.5)} ${b.y - s * Math.sin(ang - 0.5)} M ${b.x} ${b.y} L ${b.x - s * Math.cos(ang + 0.5)} ${b.y - s * Math.sin(ang + 0.5)}`} stroke={color} strokeWidth={12} strokeLinecap="round" />;
                  })()}
                  {it.label && <text x={mx} y={my + (it.kind === "string" ? 10 : -20)} fill={C.ink} fontFamily="Caveat" fontWeight={700} fontSize={56} textAnchor="middle">{it.label}</text>}
                </g>
              </svg>
            );
          }
          // landing: stamps slam, words rise, everything else drops onto the desk
          const s = spring({frame: Math.round(local * fps), fps, config: it.kind === "stamp" ? {damping: 11, stiffness: 260} : {damping: 15, stiffness: 140}});
          const lift = 1 - s;
          const scale = it.kind === "stamp" ? interpolate(s, [0, 1], [2.6, 1]) : it.kind === "word" ? 1 : interpolate(s, [0, 1], [1.25, 1]);
          const rot = it.kind === "word" ? 0 : it.rot + lift * (it.kind === "stamp" ? 0 : 10);
          const idle = it.kind === "word" || it.kind === "stamp" ? 0 : Math.sin(t * 0.8 + i) * 0.4;
          const opacity = it.kind === "word" ? 1 : interpolate(local, [0, 0.12], [0, 1], clamp);
          return (
            <div
              key={i}
              style={{
                position: "absolute", left: it.x, top: it.y, translate: "-50% -50%",
                scale, rotate: `${rot + idle}deg`, opacity, zIndex: order(it),
              }}
            >
              {it.kind === "word" || it.kind === "count" ? (
                <Body it={it} h={it.h} t={t} fps={fps} p={s} />
              ) : (
                <Shadowed lift={lift}>
                  <Body it={it} h={it.h} t={t} fps={fps} p={s} />
                </Shadowed>
              )}
            </div>
          );
        })}
      </div>
      {/* lens: vignette + warm falloff */}
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 45%, rgba(0,0,0,0.55) 100%)", pointerEvents: "none"}} />
    </AbsoluteFill>
  );
};
