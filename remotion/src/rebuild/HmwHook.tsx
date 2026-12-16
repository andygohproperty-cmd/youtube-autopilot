// Deep round 2 proof: the first 60 s of How Money Works "The McRecession" rebuilt shot for shot
// (same timing, devices, motion, transitions and sound events) with our own script, voice,
// graphics and licence-safe stock. Spec: research/deep-round-2/3-howmoneyworks-mcrecession/shot-log.md
import React from "react";
import {
  AbsoluteFill, Audio, Easing, Img, OffthreadVideo, Sequence, interpolate, random,
  spring, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
import {F} from "../theme";

const FPS = 30;
const s = (sec: number) => Math.round(sec * FPS);

export type RebuildProps = {
  clips: Record<string, string>; // slot name -> file in public/rebuild/clips (empty = illustrated fallback)
  debugSubs: boolean;
  vo: {start: number; end: number; text: string}[];
};

const MAT = "#15201c";
const GOLD = "#f2c14e";
const PAPER = "#f4efe4";
const INK = "#16130f";
const HL = "#f5e94a";

// ---------- building blocks ----------

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

/** Every shot keeps moving: slow push (and optional drift) over its whole length. */
const Push: React.FC<{dur: number; from?: number; to?: number; x?: number; y?: number; children: React.ReactNode}> = ({dur, from = 1, to = 1.08, x = 0, y = 0, children}) => {
  const f = useCurrentFrame();
  const k = interpolate(f, [0, dur], [0, 1], clamp);
  return (
    <AbsoluteFill style={{transform: `scale(${from + (to - from) * k}) translate(${x * k}px, ${y * k}px)`}}>
      {children}
    </AbsoluteFill>
  );
};

/** Whip in: the shot arrives from the side with heavy horizontal motion blur (6-8 frames). */
const Whip: React.FC<{dir?: 1 | -1; children: React.ReactNode}> = ({dir = 1, children}) => {
  const f = useCurrentFrame();
  const p = interpolate(f, [0, 7], [1, 0], {...clamp, easing: Easing.out(Easing.cubic)});
  return (
    <AbsoluteFill style={{transform: `translateX(${dir * p * 1400}px) skewX(${-dir * p * 12}deg)`, filter: `blur(${p * 28}px)`}}>
      {children}
    </AbsoluteFill>
  );
};

/** Cutting-mat desk: our own colourway (deep green-black, gold grid), with vignette + grain. */
const Mat: React.FC = () => (
  <AbsoluteFill style={{
    backgroundColor: MAT,
    backgroundImage: `linear-gradient(rgba(242,193,78,.10) 2px, transparent 2px), linear-gradient(90deg, rgba(242,193,78,.10) 2px, transparent 2px),
      linear-gradient(rgba(242,193,78,.05) 1px, transparent 1px), linear-gradient(90deg, rgba(242,193,78,.05) 1px, transparent 1px)`,
    backgroundSize: "160px 160px, 160px 160px, 32px 32px, 32px 32px",
  }}>
    <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 45%, rgba(0,0,0,.65) 100%)"}} />
  </AbsoluteFill>
);

/** Jagged torn-paper clip path, stable per seed. */
const torn = (seed: number) => {
  const pts: string[] = [];
  const n = 22;
  for (let i = 0; i <= n; i++) pts.push(`${(i / n) * 100}% ${random(`t${seed}${i}`) * 7}%`);
  for (let i = n; i >= 0; i--) pts.push(`${(i / n) * 100}% ${93 + random(`b${seed}${i}`) * 7}%`);
  return `polygon(${pts.join(",")})`;
};

/** A headline strip slams onto the mat at local frame `at` (scale 1.35 -> 1, rotation, shadow). */
const Strip: React.FC<{at: number; x: number; y: number; w: number; rot: number; text: string; dark?: boolean; size?: number; seed: number; kicker?: string}> = ({at, x, y, w, rot, text, dark, size = 40, seed, kicker}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (f < at) return null;
  const sp = spring({frame: f - at, fps, config: {damping: 18, stiffness: 260, mass: 0.6}});
  const sc = interpolate(sp, [0, 1], [1.35, 1]);
  return (
    <div style={{position: "absolute", left: x, top: y, width: w, transform: `rotate(${rot}deg) scale(${sc})`, opacity: Math.min(1, sp * 3),
      filter: `drop-shadow(0 ${14 * sp}px ${18 * sp}px rgba(0,0,0,.55))`}}>
      <div style={{clipPath: torn(seed), background: dark ? "#1c1c1c" : PAPER, padding: "26px 30px", color: dark ? "#f4f4f4" : INK}}>
        {kicker && <div style={{fontFamily: F.sans, fontWeight: 800, fontSize: size * 0.45, letterSpacing: 2, color: dark ? GOLD : "#8a1c12", marginBottom: 6}}>{kicker}</div>}
        <div style={{fontFamily: F.serif, fontWeight: 700, fontSize: size, lineHeight: 1.12}}>{text}</div>
      </div>
    </div>
  );
};

/** Framed paper chart; the line draws on from `at` over `drawDur` frames. */
const PaperChart: React.FC<{at: number; drawDur: number; title: string; sub: string; data: number[]; pulseAt?: number}> = ({at, drawDur, title, sub, data, pulseAt}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const land = spring({frame: f - at, fps, config: {damping: 16, stiffness: 220}});
  const W = 1000, H = 520;
  const max = Math.max(...data), min = Math.min(...data);
  const pts = data.map((v, i) => [60 + (i / (data.length - 1)) * (W - 100), H - 50 - ((v - min) / (max - min)) * (H - 120)]);
  const d = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");
  const draw = interpolate(f, [at + 6, at + 6 + drawDur], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});
  const last = pts[pts.length - 1];
  const pulse = pulseAt === undefined ? 0 : interpolate(f, [pulseAt, pulseAt + 8, pulseAt + 30], [0, 1, 0.6], clamp);
  return (
    <AbsoluteFill style={{alignItems: "center", justifyContent: "center"}}>
      <div style={{transform: `scale(${interpolate(land, [0, 1], [1.2, 1])}) rotate(${interpolate(land, [0, 1], [-4, -1.2])}deg)`, opacity: land,
        background: "#fff", padding: "36px 44px 28px", boxShadow: "0 30px 60px rgba(0,0,0,.6)", border: "10px solid #2b2b2b"}}>
        <div style={{fontFamily: F.sans, fontWeight: 800, fontSize: 38, color: INK}}>{title}</div>
        <div style={{fontFamily: F.sans, fontWeight: 500, fontSize: 22, color: "#666", marginBottom: 10}}>{sub}</div>
        <svg width={W} height={H}>
          {[0, 1, 2, 3, 4].map((i) => <line key={i} x1={60} x2={W - 40} y1={70 + i * ((H - 120) / 4)} y2={70 + i * ((H - 120) / 4)} stroke="#e3e3e3" strokeWidth={2} />)}
          <path d={d} fill="none" stroke="#1f5fbf" strokeWidth={6} strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} />
          {draw > 0.98 && <circle cx={last[0]} cy={last[1]} r={10 + pulse * 18} fill={`rgba(229,50,45,${0.25 + pulse * 0.5})`} />}
          {draw > 0.98 && <circle cx={last[0]} cy={last[1]} r={9} fill="#e5322d" />}
        </svg>
        <div style={{fontFamily: F.sans, fontSize: 18, color: "#888"}}>Illustrative data · source line goes here in the real pipeline</div>
      </div>
    </AbsoluteFill>
  );
};

/** Article card with a highlighter that sweeps the marked words in sync with the VO. */
const Article: React.FC<{at: number; kicker: string; head: string; body: string; hl?: [number, number]; rot?: number; x?: number; y?: number; w?: number; seed: number}> = ({at, kicker, head, body, hl, rot = -1.5, x = 380, y = 220, w = 1160, seed}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (f < at) return null;
  const land = spring({frame: f - at, fps, config: {damping: 17, stiffness: 240}});
  const sweep = hl ? interpolate(f, [hl[0], hl[1]], [0, 1], clamp) : 0;
  const parts = head.split("*");
  return (
    <div style={{position: "absolute", left: x, top: y, width: w, transform: `rotate(${rot}deg) scale(${interpolate(land, [0, 1], [1.25, 1])})`, opacity: Math.min(1, land * 3),
      filter: "drop-shadow(0 18px 24px rgba(0,0,0,.55))"}}>
      <div style={{clipPath: torn(seed), background: PAPER, padding: "34px 46px 40px"}}>
        <div style={{borderTop: "6px solid #8a1c12", paddingTop: 10, fontFamily: F.sans, fontWeight: 800, fontSize: 22, letterSpacing: 3, color: "#8a1c12"}}>{kicker}</div>
        <div style={{fontFamily: F.serif, fontWeight: 700, fontSize: 62, lineHeight: 1.08, color: INK, margin: "12px 0 16px"}}>
          {parts.map((p, i) => i % 2 === 1 ? (
            <span key={i} style={{backgroundImage: `linear-gradient(${HL}, ${HL})`, backgroundRepeat: "no-repeat", backgroundSize: `${sweep * 100}% 86%`, backgroundPosition: "0 70%"}}>{p}</span>
          ) : <span key={i}>{p}</span>)}
        </div>
        <div style={{fontFamily: F.serif, fontSize: 28, lineHeight: 1.4, color: "#3b3631"}}>{body}</div>
      </div>
    </div>
  );
};

/** Our own mascot: suited figure with a gold coin head stamped with a down-arrow. */
const Mascot: React.FC<{h?: number; arms?: "down" | "up"}> = ({h = 620, arms = "down"}) => (
  <svg viewBox="0 0 200 420" height={h} style={{overflow: "visible", filter: "drop-shadow(0 20px 20px rgba(0,0,0,.45))"}}>
    <rect x="62" y="300" width="30" height="110" rx="8" fill="#1d2433" />
    <rect x="108" y="300" width="30" height="110" rx="8" fill="#1d2433" />
    <rect x="54" y="398" width="42" height="16" rx="7" fill="#0c0c0c" /><rect x="104" y="398" width="42" height="16" rx="7" fill="#0c0c0c" />
    <path d="M50 150 Q100 125 150 150 L158 310 L42 310 Z" fill="#26304a" />
    <path d="M88 140 L100 205 L112 140 Z" fill="#f6f6f6" /><path d="M96 150 L100 200 L104 150 Z" fill="#b3261e" />
    {arms === "down" ? (<>
      <path d="M50 155 L30 285" stroke="#26304a" strokeWidth="26" strokeLinecap="round" />
      <path d="M150 155 L170 285" stroke="#26304a" strokeWidth="26" strokeLinecap="round" />
    </>) : (<>
      <path d="M52 160 L12 60" stroke="#26304a" strokeWidth="26" strokeLinecap="round" />
      <path d="M148 160 L188 60" stroke="#26304a" strokeWidth="26" strokeLinecap="round" />
    </>)}
    <circle cx="100" cy="88" r="56" fill={GOLD} stroke="#b8862b" strokeWidth="7" />
    <circle cx="100" cy="88" r="42" fill="none" stroke="#b8862b" strokeWidth="3" strokeDasharray="4 5" />
    <path d="M100 58 L100 108 M80 92 L100 116 L120 92" stroke="#5a3d0c" strokeWidth="10" fill="none" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

/** A footage slot: licence-safe stock clip if we have one, else an illustrated stand-in that still moves. */
const Slot: React.FC<{name: string; clips: Record<string, string>; label: string; hue: number; start?: number}> = ({name, clips, label, hue, start = 0}) => {
  const f = useCurrentFrame();
  if (clips[name]) {
    return <OffthreadVideo src={staticFile(`rebuild/clips/${clips[name]}`)} startFrom={s(start)} muted style={{width: "100%", height: "100%", objectFit: "cover"}} />;
  }
  return (
    <AbsoluteFill style={{background: `radial-gradient(circle at ${40 + f * 0.3}% 45%, hsl(${hue} 70% 55%), hsl(${hue} 60% 18%) 70%)`, alignItems: "center", justifyContent: "center"}}>
      <div style={{fontFamily: F.display, fontSize: 120, color: "rgba(255,255,255,.85)", letterSpacing: 4}}>{label}</div>
      <div style={{position: "absolute", bottom: 30, right: 40, fontFamily: F.sans, fontSize: 22, color: "rgba(255,255,255,.6)"}}>stock slot: {name}</div>
    </AbsoluteFill>
  );
};

/** The long satirical street pan: four generic chain storefronts, smoke, fires, a panicking mascot. */
const Street: React.FC<{dur: number}> = ({dur}) => {
  const f = useCurrentFrame();
  const pan = interpolate(f, [0, dur], [0, -2600], clamp);
  const shops = [
    {name: "BURGER BARN", col: "#c62828", acc: "#ffcc00"},
    {name: "PIZZA PALACE", col: "#1565c0", acc: "#ffffff"},
    {name: "TACO TOWN", col: "#6a1b9a", acc: "#ffd54f"},
    {name: "CLUCK CITY", col: "#b71c1c", acc: "#ffffff"},
    {name: "BURGER BARN", col: "#c62828", acc: "#ffcc00"},
  ];
  return (
    <AbsoluteFill style={{background: "linear-gradient(#7fa3c7, #cfd9e2 60%)", overflow: "hidden"}}>
      {/* far smoke layer (slower parallax) */}
      <div style={{position: "absolute", left: pan * 0.5, top: 0, width: 5000, height: 1080}}>
        {[300, 1100, 1900, 2700, 3500].map((x, i) => (
          <div key={i} style={{position: "absolute", left: x, top: 40 - ((f * 1.2 + i * 40) % 120), width: 380, height: 600,
            background: "radial-gradient(ellipse, rgba(60,60,60,.75), rgba(60,60,60,0) 65%)", filter: "blur(18px)"}} />
        ))}
      </div>
      {/* storefront layer */}
      <div style={{position: "absolute", left: pan, top: 0, width: 5200, height: 1080}}>
        {shops.map((sh, i) => (
          <div key={i} style={{position: "absolute", left: 120 + i * 980, top: 260, width: 900, height: 620, background: "#e8e1d6", border: "8px solid #6d5d4b"}}>
            <div style={{height: 150, background: sh.col, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: F.display, fontSize: 104, color: sh.acc, letterSpacing: 3}}>{sh.name}</div>
            <div style={{position: "absolute", top: 210, left: 60, width: 340, height: 300, background: "linear-gradient(#5d7486,#2d3a44)", border: "10px solid #444"}} />
            <div style={{position: "absolute", top: 210, left: 470, width: 160, height: 400, background: "#3b2a1e", border: "10px solid #444"}} />
            <div style={{position: "absolute", top: 230, left: 680, width: 170, height: 70, background: "#fff", transform: "rotate(-6deg)", fontFamily: F.sans, fontWeight: 900, fontSize: 30, color: "#b71c1c", textAlign: "center", lineHeight: "70px"}}>{i % 2 ? "CLOSED" : "$1 MENU"}</div>
          </div>
        ))}
        {/* street + fires */}
        <div style={{position: "absolute", left: 0, top: 880, width: 5200, height: 200, background: "#3a3a3d"}} />
        {[700, 1650, 2600, 3550].map((x, i) => {
          const fl = 0.8 + 0.2 * Math.sin(f * 0.9 + i);
          return <div key={i} style={{position: "absolute", left: x, top: 800 - 60 * fl, width: 120, height: 140 * fl, borderRadius: "50% 50% 20% 20%",
            background: "radial-gradient(circle at 50% 80%, #fff3b0, #ff9800 40%, rgba(244,67,54,.0) 75%)", filter: "blur(2px)"}} />;
        })}
      </div>
      {/* foreground mascot, faster parallax, throws arms up mid-pan */}
      <div style={{position: "absolute", left: 1500 + pan * 1.25, top: 420}}>
        <Mascot h={560} arms={f > dur * 0.35 ? "up" : "down"} />
      </div>
      <div style={{position: "absolute", left: 3700 + pan * 1.25, top: 470, transform: "scaleX(-1)"}}><Mascot h={500} arms={f % 20 < 10 ? "up" : "down"} /></div>
    </AbsoluteFill>
  );
};

/** Fake-broadcast frame for the proof montage: footage slot + our own neutral chyron. */
const News: React.FC<{clips: Record<string, string>; slot: string; hue: number; chyron: string; tag: string}> = ({clips, slot, hue, chyron, tag}) => (
  <AbsoluteFill>
    <Slot name={slot} clips={clips} label="" hue={hue} />
    <div style={{position: "absolute", left: 90, bottom: 110, display: "flex", alignItems: "stretch", boxShadow: "0 8px 20px rgba(0,0,0,.5)"}}>
      <div style={{background: "#b3261e", color: "#fff", fontFamily: F.sans, fontWeight: 900, fontSize: 30, padding: "14px 20px"}}>{tag}</div>
      <div style={{background: "#f5f5f5", color: "#111", fontFamily: F.sans, fontWeight: 800, fontSize: 40, padding: "10px 28px"}}>{chyron}</div>
    </div>
  </AbsoluteFill>
);

// ---------- the 60-second edit ----------

type Shot = {at: number; dur: number; whip?: 1 | -1; render: (dur: number) => React.ReactNode};

export const HmwHook: React.FC<RebuildProps> = ({clips, debugSubs, vo}) => {
  const shots: Shot[] = [
    // 0-9 s: food macros + "short on money" joke (orig cuts 2.7 / 4.8 / 6.3 / 8.7)
    {at: 0, dur: 2.3, render: (d) => <Push dur={d}><Slot name="food1" clips={clips} label="FRIES" hue={35} /></Push>},
    {at: 2.3, dur: 1.7, render: (d) => <Push dur={d} to={1.12}><Slot name="food2" clips={clips} label="BURGER" hue={20} /></Push>},
    {at: 4.0, dur: 1.4, render: (d) => <Push dur={d}><Slot name="food3" clips={clips} label="PIZZA" hue={8} /></Push>},
    {at: 5.4, dur: 0.9, render: (d) => <Push dur={d} to={1.1}><Slot name="food4" clips={clips} label="SLICE" hue={14} /></Push>},
    {at: 6.3, dur: 2.9, render: (d) => <Push dur={d} x={-40}><Slot name="car" clips={clips} label="LUNCH IN THE CAR" hue={210} /></Push>},
    // 9.2-17.6: the mat. Headline strips pile up on each worry, then a chart lands and draws (orig 13.4-19.0)
    {at: 9.2, dur: 4.0, render: (d) => (
      <Push dur={d} to={1.06}>
        <Mat />
        <Strip at={2} x={120} y={120} w={820} rot={-6} seed={1} kicker="ECONOMY" text="Big employers announce another round of layoffs" />
        <Strip at={14} x={980} y={90} w={780} rot={4} seed={2} kicker="JOBS" text="Hiring slows as job market cools" />
        <Strip at={34} x={260} y={430} w={900} rot={2.5} seed={3} dark kicker="STUDENT LOANS" text="Millions of borrowers fall behind as payments restart" />
        <Strip at={52} x={1000} y={520} w={760} rot={-3.5} seed={4} kicker="BUSINESS" text="Retailers warn of weaker spending" />
        <Strip at={74} x={380} y={760} w={1000} rot={-1} seed={5} kicker="MONEY" text="Household debt hits a new record" size={46} />
      </Push>
    )},
    {at: 13.2, dur: 4.6, render: (d) => (
      <Push dur={d} to={1.1}>
        <Mat />
        <PaperChart at={0} drawDur={50} title="Credit card balances" sub="US total, $ trillions" pulseAt={s(2.3)}
          data={[0.88, 0.86, 0.83, 0.79, 0.77, 0.82, 0.86, 0.93, 0.99, 0.92, 0.86, 0.98, 1.08, 1.13, 1.17, 1.21]} />
      </Push>
    )},
    // 17.8-25: whip into the restaurant; customers with little money (orig whip 19.0, shots 20.8 / 23.0)
    {at: 17.8, dur: 2.9, whip: 1, render: (d) => <Push dur={d}><Slot name="diner1" clips={clips} label="AT THE COUNTER" hue={0} /></Push>},
    {at: 20.7, dur: 4.3, render: (d) => <Push dur={d} x={30}><Slot name="diner2" clips={clips} label="TRAY OF FOOD" hue={355} /></Push>},
    // 25-33.6: one long parallax truck along a street of burning chain stores (orig 0:25-0:36, 11 s)
    {at: 25.0, dur: 8.6, render: (d) => <Street dur={d} />},
    // 33.6-35.7: whip via the mascot into a "per dollar" card (orig 0:39.4 "Per Calorie")
    {at: 33.6, dur: 2.1, whip: -1, render: (d) => (
      <Push dur={d} to={1.1}>
        <AbsoluteFill style={{background: "#f7f3ea", alignItems: "center", justifyContent: "center"}}>
          <div style={{fontFamily: F.sans, fontWeight: 900, fontSize: 150, color: INK, letterSpacing: -2}}>Calories per $1</div>
          <div style={{fontFamily: F.sans, fontWeight: 700, fontSize: 48, color: "#8a1c12", marginTop: 10}}>fast food used to win this, easily</div>
        </AbsoluteFill>
      </Push>
    )},
    // 35.7-45.2: "But that has changed": mascot walks past a store, then at the kiosk; whips on each beat
    {at: 35.7, dur: 2.9, render: (d) => <MascotWalk dur={d} clips={clips} />},
    {at: 38.6, dur: 2.4, whip: 1, render: (d) => <KioskScene dur={d} clips={clips} label="" />},
    {at: 41.0, dur: 2.0, render: (d) => <KioskScene dur={d} clips={clips} label="" zoom />},
    {at: 43.0, dur: 0.6, whip: -1, render: (d) => <KioskScene dur={d} clips={clips} label="PRICIER" zoom />},
    {at: 43.6, dur: 0.8, whip: 1, render: (d) => <KioskScene dur={d} clips={clips} label="SLOWER" />},
    {at: 44.4, dur: 1.4, render: (d) => <KioskScene dur={d} clips={clips} label="LESS RELIABLE" zoom />},
    // 45.8-49: stripe wipe to the mat, sales headline with highlighter (orig 0:52.4 flag wipe + 0:54.4 card)
    {at: 45.8, dur: 3.2, render: (d) => (
      <Push dur={d} to={1.08}>
        <Mat />
        <Article at={0} seed={11} kicker="MARKETS" head="Fast-food *sales slide* as diners pull back" body="Chains report fewer visits from lower-income customers as menu prices keep climbing." hl={[s(0.5), s(1.2)]} />
      </Push>
    )},
    // 49-54.6: red streak whip, two stacked cards; highlight "biggest employers" (orig 0:57.5 + 0:59.7)
    {at: 49.0, dur: 5.6, whip: -1, render: (d) => (
      <Push dur={d} to={1.07}>
        <Mat />
        <Article at={0} seed={12} x={160} y={90} w={1000} rot={-2.5} kicker="JOBS" head="Chains plan to hire *tens of thousands*" body="Seasonal hiring plans remain large despite the slowdown." hl={[s(3.1), s(3.7)]} />
        <Article at={s(1.2)} seed={13} x={760} y={520} w={1040} rot={1.8} kicker="CORPORATE" head="Burger giant plans *job cuts* in restructuring" body="Office roles are first to go as costs come under review." hl={[s(3.6), s(4.3)]} />
      </Push>
    )},
    // 54.6-60: proof montage, broadcast-style frames cut every ~1.1 s (orig 1:02-1:32)
    {at: 54.6, dur: 1.2, render: (d) => <Push dur={d}><News clips={clips} slot="news1" hue={220} tag="LIVE" chyron="RECESSION FEARS RETURN" /></Push>},
    {at: 55.8, dur: 1.1, render: (d) => <Push dur={d}><News clips={clips} slot="news2" hue={30} tag="MARKETS" chyron="FAST FOOD, HIGH PRICES" /></Push>},
    {at: 56.9, dur: 1.2, render: (d) => <Push dur={d}><News clips={clips} slot="news3" hue={0} tag="ECONOMY" chyron="SPENDING SLOWS" /></Push>},
    {at: 58.1, dur: 1.9, render: (d) => <Push dur={d} to={1.12}><News clips={clips} slot="news4" hue={45} tag="BUSINESS" chyron="CHAINS RETHINK THE VALUE MENU" /></Push>},
  ];

  // sound events placed on the visual events (whoosh on whips/slides, paper thud on drops, pop on text, click on the kiosk)
  const sfx: [number, string, number][] = [
    [2.3, "swoosh", 0.35], [4.0, "swoosh", 0.25], [6.3, "swoosh", 0.3],
    [9.1, "whoosh1", 0.55], [9.27, "paper1", 0.7], [9.67, "paper2", 0.7], [10.33, "paper1", 0.7], [10.93, "paper2", 0.7], [11.67, "paper1", 0.7],
    [13.15, "whoosh2", 0.4], [13.3, "thud", 0.6], [15.5, "pop", 0.4],
    [17.75, "whoosh1", 0.6], [25.0, "swoosh", 0.3], [33.55, "whoosh2", 0.55], [35.7, "thud", 0.45],
    [38.55, "whoosh1", 0.55], [41.0, "click", 0.5], [42.95, "whoosh1", 0.5], [43.55, "whoosh2", 0.45], [44.4, "glitch", 0.25],
    [45.75, "swipe", 0.6], [45.85, "paper1", 0.7], [48.95, "whoosh2", 0.55], [49.05, "paper2", 0.7], [50.2, "paper1", 0.7],
    [54.55, "whoosh1", 0.5], [55.8, "swoosh", 0.3], [56.9, "swoosh", 0.3], [58.1, "swoosh", 0.3],
  ];

  const f = useCurrentFrame();
  const sub = vo.find((l) => f / FPS >= l.start && f / FPS <= l.end);
  return (
    <AbsoluteFill style={{background: "#000"}}>
      {shots.map((sh, i) => (
        <Sequence key={i} from={s(sh.at)} durationInFrames={s(sh.dur)}>
          {sh.whip ? <Whip dir={sh.whip}>{sh.render(s(sh.dur))}</Whip> : sh.render(s(sh.dur))}
        </Sequence>
      ))}
      {/* light film grain over everything */}
      <AbsoluteFill style={{opacity: 0.06, backgroundImage: "repeating-radial-gradient(circle at 17% 32%, #fff 0 1px, transparent 1px 3px)", backgroundSize: `${300 + (f % 7)}px ${300 + (f % 5)}px`, mixBlendMode: "overlay"}} />
      <Audio src={staticFile("rebuild/vo.wav")} />
      {/* lo-fi bed ~20 dB under the voice; gone on the pivot into the proof montage like the original's hook->body drop */}
      <Audio src={staticFile("rebuild/music.mp3")} volume={(fr) => interpolate(fr, [0, 15, s(58.6), s(59.6)], [0, 0.11, 0.11, 0], clamp)} />
      {sfx.map(([t, n, v], i) => (
        <Sequence key={`s${i}`} from={s(t)} durationInFrames={s(2)}><Audio src={staticFile(`rebuild/${n}.mp3`)} volume={v} /></Sequence>
      ))}
      {debugSubs && sub && (
        <div style={{position: "absolute", left: 0, right: 0, bottom: 18, textAlign: "center"}}>
          <span style={{background: "rgba(0,0,0,.6)", color: "#fff", fontFamily: F.sans, fontSize: 24, padding: "4px 10px"}}>{sub.text}</span>
        </div>
      )}
    </AbsoluteFill>
  );
};

const MascotWalk: React.FC<{dur: number; clips: Record<string, string>}> = ({dur, clips}) => {
  const f = useCurrentFrame();
  const x = interpolate(f, [0, dur], [1500, 600], clamp);
  const bob = Math.abs(Math.sin(f * 0.45)) * 14;
  return (
    <Push dur={dur}>
      <Slot name="exterior" clips={clips} label="" hue={200} />
      {!clips.exterior && <StoreFront />}
      <div style={{position: "absolute", left: x, top: 330 - bob}}><Mascot h={700} /></div>
    </Push>
  );
};

const StoreFront: React.FC = () => (
  <AbsoluteFill style={{background: "linear-gradient(#8fb6dc, #d8e6f1 70%, #9aa0a6 70%)"}}>
    <div style={{position: "absolute", left: 260, top: 200, width: 1400, height: 560, background: "#e9e2d6", border: "10px solid #6d5d4b"}}>
      <div style={{height: 150, background: "#c62828", display: "flex", alignItems: "center", justifyContent: "center", fontFamily: F.display, fontSize: 120, color: "#ffcc00"}}>BURGER BARN</div>
      <div style={{position: "absolute", top: 200, left: 80, width: 600, height: 300, background: "linear-gradient(#5d7486,#2d3a44)"}} />
      <div style={{position: "absolute", top: 200, left: 760, width: 560, height: 300, background: "linear-gradient(#5d7486,#2d3a44)"}} />
    </div>
  </AbsoluteFill>
);

const KioskScene: React.FC<{dur: number; clips: Record<string, string>; label: string; zoom?: boolean}> = ({dur, clips, label, zoom}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const pop = spring({frame: f - 2, fps, config: {damping: 12, stiffness: 300}});
  return (
    <Push dur={dur} from={zoom ? 1.15 : 1} to={zoom ? 1.25 : 1.06}>
      {clips.kiosk ? <><Slot name="kiosk" clips={clips} label="" hue={0} start={4} /><AbsoluteFill style={{background: "linear-gradient(transparent 55%, rgba(0,0,0,.55))"}} /></> : (
        <AbsoluteFill style={{background: "linear-gradient(#3b2b2b, #1d1414)"}}>
          <div style={{position: "absolute", left: 180, top: 60, width: 1560, height: 260, background: "#111", border: "8px solid #333", display: "flex", gap: 20, padding: 24}}>
            {["COMBO 1  $11.49", "COMBO 2  $12.99", "COMBO 3  $13.79", "VALUE?  $9.99"].map((t) => (
              <div key={t} style={{flex: 1, background: "#c62828", color: "#ffe082", fontFamily: F.sans, fontWeight: 900, fontSize: 36, display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center"}}>{t}</div>
            ))}
          </div>
          <div style={{position: "absolute", left: 300, top: 420, width: 300, height: 560, background: "#222", border: "10px solid #555", borderRadius: 20}}>
            <div style={{margin: 20, height: 330, background: "linear-gradient(#ffffff,#e8eef5)", borderRadius: 8, fontFamily: F.sans, fontWeight: 800, fontSize: 30, color: "#333", padding: 16}}>ORDER HERE<br />Wait: 14 min</div>
          </div>
          <div style={{position: "absolute", left: 0, right: 0, top: 820, height: 260, background: "#5b4636"}} />
        </AbsoluteFill>
      )}
      <div style={{position: "absolute", left: 980, top: 300}}><Mascot h={720} /></div>
      {label && (
        <div style={{position: "absolute", left: 0, right: 0, top: 120, display: "flex", justifyContent: "center"}}>
          <div style={{transform: `scale(${pop})`, background: HL, color: INK, fontFamily: F.sans, fontWeight: 900, fontSize: 96, padding: "6px 30px"}}>{label}</div>
        </div>
      )}
    </Push>
  );
};
