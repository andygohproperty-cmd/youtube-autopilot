// Three rewritten McDonald's hooks (deep round 2 hook study). Narration + cue times come from
// public/hooks/hooks.json, written by tools/hook_build.py. Each cue = one beat = one scene.
import {Audio} from "@remotion/media";
import React from "react";
import {AbsoluteFill, Img, interpolate, Sequence, useVideoConfig} from "remotion";
import {Cam, Chip, Count, FONT, Grain, H, K, Mark, p, Photo, Pop, Slam, Stamp, Type, useSpring, useT, Vignette} from "./kit";

type Word = {text: string; start: number; end: number};
export type HookMeta = {duration: number; cues: Record<string, [number, number]>; words: Word[]};
export type HooksProps = {meta: Record<string, HookMeta> | null; which: string[]};
type Scene = React.FC<{len: number}>;

const SLATE = 2.2; // seconds of label card before each hook
const NAMES: Record<string, string> = {A: "HOOK A · PARADOX RECEIPT", B: "HOOK B · 1954 SCENE COLD OPEN", C: "HOOK C · FOLLOW YOUR DOLLAR"};

// ---------- shared pieces ----------
const Dark = ({c = K.bg}: {c?: string}) => <AbsoluteFill style={{background: c}} />;
const Paper = ({tint = 0}: {tint?: number}) => (
  <AbsoluteFill><Img src={H("paper.jpg")} style={{width: "100%", height: "100%", filter: `sepia(${tint})`}} /></AbsoluteFill>
);

/** Phone with a letter typing on it. */
const Phone = ({lines, at = 0}: {lines: string; at?: number}) => (
  <div style={{position: "absolute", left: 960 - 230, top: 90, width: 460, height: 900, borderRadius: 56, background: "#111", border: "10px solid #2a2a2e",
    boxShadow: "0 40px 90px rgba(0,0,0,0.7)", overflow: "hidden"}}>
    <div style={{position: "absolute", inset: 22, borderRadius: 34, background: "#f7f4ee", padding: 34}}>
      <div style={{fontFamily: FONT.sans, fontWeight: 800, fontSize: 20, color: K.red, letterSpacing: 2}}>OPEN LETTER</div>
      <Type text={lines} at={at} cps={30} style={{fontSize: 27, color: "#1d1a16", marginTop: 18, lineHeight: 1.35}} />
    </div>
  </div>
);

const Receipt = ({total, at = 0}: {total: string; at?: number}) => {
  const s = useSpring(at);
  const items = [["BIG MAC MEAL", ""], ["  + FRIES, DRINK", ""]];
  return (
    <div style={{position: "absolute", left: 960 - 210, top: 120, width: 420, padding: "36px 34px 46px", background: "#fbfaf6",
      transform: `translateY(${(1 - s) * 700}px) rotate(${-3 + 3 * s}deg)`, boxShadow: "0 30px 70px rgba(0,0,0,0.55)", fontFamily: FONT.type, color: "#222"}}>
      <div style={{textAlign: "center", fontWeight: 700, fontSize: 30}}>REST STOP · CT</div>
      <div style={{borderTop: "3px dashed #999", margin: "16px 0"}} />
      {items.map(([a, b]) => (
        <div key={a} style={{display: "flex", justifyContent: "space-between", fontSize: 26, margin: "8px 0"}}><span>{a}</span><span>{b}</span></div>
      ))}
      <div style={{borderTop: "3px dashed #999", margin: "16px 0"}} />
      <div style={{display: "flex", justifyContent: "space-between", fontSize: 44, fontWeight: 700}}><span>TOTAL</span><span>{total}</span></div>
    </div>
  );
};

/** A dollar bill that splits; the right part slides out of frame. */
const SplitBill = ({at, keep = 0.62}: {at: number; keep?: number}) => {
  const {t} = useT();
  const k = p(t, at, 1.1);
  const w = 900;
  return (
    <div style={{position: "absolute", left: 960 - w / 2, top: 300, width: w, height: 440}}>
      <Img src={H("cash.png")} style={{position: "absolute", width: w, clipPath: `inset(0 ${100 - keep * 100}% 0 0)`}} />
      <Img src={H("cash.png")} style={{position: "absolute", width: w, clipPath: `inset(0 0 0 ${keep * 100}%)`,
        transform: `translate(${k * 900}px, ${k * -60}px) rotate(${k * 14}deg)`, opacity: 1 - k * 0.2}} />
      <div style={{position: "absolute", left: keep * w - 2, top: -20, height: 480, width: 4, background: K.gold, opacity: t > at - 0.4 ? 1 - k : 0}} />
    </div>
  );
};

/** Two bars: owners' profit falling vs company margin counting to 46%. */
const Gauges = ({at = 0, at2 = 1.4}: {at?: number; at2?: number}) => {
  const {t} = useT();
  const a = p(t, at, 1.4), b = p(t, at2, 1.6);
  const bar = (label: string, v: number, color: string, txt: React.ReactNode, x: number, arrow: string) => (
    <div style={{position: "absolute", left: x, bottom: 230, width: 300, textAlign: "center"}}>
      <div style={{fontFamily: FONT.num, fontSize: 96, color}}>{txt}</div>
      <div style={{margin: "0 auto", width: 170, height: 420 * v, background: color, borderRadius: 6, boxShadow: `0 0 40px ${color}55`}} />
      <div style={{fontFamily: FONT.sans, fontWeight: 800, fontSize: 30, color: K.ink, marginTop: 18, textTransform: "uppercase"}}>{label} {arrow}</div>
    </div>
  );
  return (
    <>
      {bar("Owners' profits", 0.55 - 0.3 * a, K.red, <span>{a > 0.2 ? "FALLING" : ""}</span>, 480, "↓")}
      {t > at2 ? bar("McDonald's margin", 0.1 + 0.5 * b, K.gold, <Count from={0} to={46} at={at2} dur={1.6} suffix="%" style={{fontSize: 110, color: K.gold}} />, 1140, "↑") : null}
    </>
  );
};

/** 1950s contract with the signature and the last digit of the year hidden. */
const Contract = ({at = 0}: {at?: number}) => {
  const s = useSpring(at);
  return (
    <div style={{position: "absolute", left: 960 - 380, top: 110, width: 760, height: 860, transform: `translateY(${(1 - s) * 500}px) rotate(${2 - 2 * s}deg)`,
      boxShadow: "0 30px 80px rgba(0,0,0,0.6)", overflow: "hidden"}}>
      <Img src={H("paper.jpg")} style={{position: "absolute", width: "100%", height: "100%", objectFit: "cover", filter: "sepia(0.7) contrast(1.05)"}} />
      <div style={{position: "absolute", inset: 60, fontFamily: FONT.type, color: "#3a2c1a"}}>
        <div style={{fontSize: 40, fontWeight: 700, textAlign: "center"}}>AGREEMENT</div>
        <div style={{fontSize: 30, textAlign: "center", marginTop: 8}}>Dated ____ , 195<span style={{background: "#3a2c1a", color: "transparent"}}>6</span></div>
        {[0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => (
          <div key={i} style={{height: 14, background: "rgba(58,44,26,0.28)", margin: "26px 0", width: `${88 - (i % 3) * 14}%`, filter: "blur(2px)"}} />
        ))}
        <div style={{position: "absolute", bottom: 40, left: 0, fontSize: 26}}>Signed:</div>
        <div style={{position: "absolute", bottom: 30, left: 130, width: 380, height: 60, background: "rgba(40,30,20,0.9)", filter: "blur(10px)"}} />
      </div>
    </div>
  );
};

const Question = ({text, at = 0}: {text: string; at?: number}) => (
  <>
    <Dark />
    <Cam s0={1} s1={1.06} len={5}><Slam text={text} at={at} size={128} color={K.ink} /></Cam>
  </>
);

// ---------- HOOK A: paradox receipt ----------
const A: Record<string, Scene> = {
  letter: () => (
    <>
      <Dark />
      <Cam s0={1.12} s1={1.22} len={6} drift={8}><Photo src="sign.jpg" filter="blur(14px) brightness(0.45)" /></Cam>
      <Cam s0={0.98} s1={1.04} len={6}>
        <Phone at={0.6} lines={"To our customers:\n\nThe average price of a Big Mac..."} />
      </Cam>
      <Chip text="May 2024" sub="McDonald's USA, open letter" at={0.3} x={120} y={120} />
    </>
  ),
  letter2: () => (
    <>
      <Dark />
      <Cam s0={1.18} s1={1.3} len={5} drift={8}><Photo src="sign.jpg" filter="blur(14px) brightness(0.4)" /></Cam>
      <Cam s0={1.04} s1={1.12} len={5}>
        <Phone at={0} lines={"To our customers:\n\nThe average price of a Big Mac...\n\n2019: $4.39\n2024: $5.29\n\nThe $18 meal you saw is an outlier."} />
      </Cam>
      <Pop at={1.8} x={1450} y={520} rot={6}><div style={{fontFamily: FONT.slam, fontSize: 64, color: K.gold, whiteSpace: "nowrap"}}>THEIR OWN PRICES</div></Pop>
    </>
  ),
  receipt: () => (
    <>
      <Dark c="#141210" />
      <Cam s0={1} s1={1.1} len={4} shakeAt={[1.9]}>
        <Receipt total="$18" at={0.1} />
        <Stamp text="VIRAL" at={1.9} x={1290} y={650} rot={-12} />
      </Cam>
      <Chip text="One rest stop" sub="out of ~13,700 US restaurants" at={2.4} x={120} y={760} />
    </>
  ),
  reply: () => (
    <>
      <Paper />
      <Cam s0={1} s1={1.08} len={5}>
        <div style={{position: "absolute", left: 220, right: 220, top: 330, fontFamily: FONT.sans, fontWeight: 800, fontSize: 84, color: "#1d1a16", lineHeight: 1.2}}>
          "We don't set the prices. <Mark at={2.2}>Our owners do.</Mark>"
        </div>
        <div style={{position: "absolute", left: 220, top: 640, fontFamily: FONT.type, fontSize: 32, color: "#6a5f50"}}>(the company's answer, in effect)</div>
      </Cam>
    </>
  ),
  turn: () => {
    const {t} = useT();
    return (
      <>
        <Paper />
        <AbsoluteFill style={{background: `rgba(0,0,0,${0.2 + 0.7 * p(t, 0.1, 0.8)})`}} />
        <Cam s0={1.05} s1={1.12} len={3}><Slam text="WHAT THE LETTER LEFT OUT" at={0.5} size={110} /></Cam>
      </>
    );
  },
  cut: () => (
    <>
      <Dark />
      <Cam s0={1} s1={1.06} len={5}>
        <SplitBill at={2.6} />
        <Pop at={0.3} x={960} y={190}><div style={{fontFamily: FONT.slam, fontSize: 70, color: K.ink, whiteSpace: "nowrap"}}>THE EXTRA MONEY YOU PAY</div></Pop>
        <Pop at={3.4} x={1560} y={800}><div style={{fontFamily: FONT.slam, fontSize: 64, color: K.gold, whiteSpace: "nowrap"}}>→ SOMEONE ELSE</div></Pop>
      </Cam>
    </>
  ),
  notcook: () => (
    <>
      <Dark />
      <Cam s0={1.02} s1={1.1} len={4}><Photo src="grill.jpg" filter="brightness(0.5)" /></Cam>
      <Pop at={0.2} x={620} y={440}><div style={{fontFamily: FONT.slam, fontSize: 110, color: K.ink}}>THE COOK</div></Pop>
      <Stamp text="NOT HIM" at={1.0} x={620} y={560} size={70} />
      <Pop at={1.6} x={1300} y={640}><div style={{fontFamily: FONT.slam, fontSize: 110, color: K.ink}}>THE OWNER</div></Pop>
      <Stamp text="USUALLY NOT" at={2.3} x={1300} y={760} size={70} rot={6} />
    </>
  ),
  gauges: () => (
    <>
      <Dark c="#0e0d10" />
      <Cam s0={1} s1={1.05} len={6}><Gauges at={0.2} at2={2.6} /></Cam>
    </>
  ),
  software: () => (
    <>
      <Dark c="#0e0d10" />
      <Cam s0={1.05} s1={1.12} len={3}>
        <Count from={46} to={46} at={0} style={{position: "absolute", left: 0, right: 0, top: 240, textAlign: "center", fontSize: 300, color: K.gold}} suffix="%" />
        <Pop at={0.5} x={960} y={720}><div style={{fontFamily: FONT.slam, fontSize: 80, color: K.ink, whiteSpace: "nowrap"}}>SOFTWARE MONEY. FROM BURGERS.</div></Pop>
      </Cam>
    </>
  ),
  deal: () => (
    <>
      <Dark c="#1a140c" />
      <Cam s0={1} s1={1.08} len={6}><Contract at={0.1} /></Cam>
      <Chip text="A deal from the 1950s" sub="made by a man most people never heard of" at={2.2} x={90} y={780} />
    </>
  ),
  promise: () => (
    <>
      <Dark />
      <Cam s0={1.1} s1={1.25} len={6}><Photo src="street.jpg" filter="brightness(0.35) saturate(0.8)" /></Cam>
      <Slam text="WHO REALLY MADE McDONALD'S SO EXPENSIVE?" at={1.5} size={104} />
    </>
  ),
};

// ---------- HOOK B: 1954 scene cold open ----------
const Eight = ({n, at}: {n: number; at: number}) => {
  const {t} = useT();
  return (
    <>
      {Array.from({length: n}).map((_, i) => {
        const a = at + i * 0.32;
        const k = p(t, a, 0.4);
        const wob = i === n - 1 ? Math.sin(t * 9) * 6 * p(t, a + 0.5, 0.3) : 0;
        return t < a ? null : (
          <Img key={i} src={H("milkshake.png")} style={{position: "absolute", left: 200 + i * 195, top: 330 + (1 - k) * -200, height: 380, opacity: k, transform: `rotate(${wob}deg)`}} />
        );
      })}
    </>
  );
};
const B: Record<string, Scene> = {
  place: () => (
    <>
      <Cam s0={1.05} s1={1.18} len={5}><Photo src="carhop.jpg" filter="sepia(0.85) contrast(1.1) brightness(0.65)" /></Cam>
      <Grain opacity={0.22} />
      <Vignette />
      <Slam text="SAN BERNARDINO, CALIFORNIA" at={0.1} size={90} y={420} />
      <Slam text="1954" at={1.9} size={220} color={K.gold} y={620} />
    </>
  ),
  order: () => (
    <>
      <Paper tint={0.6} />
      <Cam s0={1} s1={1.08} len={5}>
        <div style={{position: "absolute", left: 560, top: 200, width: 800, padding: 50, background: "#efe4c8", boxShadow: "0 20px 60px rgba(0,0,0,0.35)", transform: "rotate(-2deg)"}}>
          <div style={{fontFamily: FONT.type, fontWeight: 700, fontSize: 40, color: "#3a2c1a"}}>ORDER FORM</div>
          <Type at={0.6} text={"Item: Multimixer\nQty:  "} cps={20} style={{fontSize: 46, color: "#3a2c1a", marginTop: 30}} />
        </div>
      </Cam>
      <Chip text="Milkshake-mixer salesman, 52" at={1.6} x={110} y={780} />
      <Grain opacity={0.16} />
    </>
  ),
  eight: () => (
    <>
      <Paper tint={0.6} />
      <Cam s0={1} s1={1.05} len={4}>
        <Eight n={8} at={0.2} />
        <Count from={0} to={8} at={0.2} dur={2.5} prefix="× " style={{position: "absolute", left: 0, right: 0, top: 90, textAlign: "center", fontSize: 160, color: K.red}} />
      </Cam>
      <Grain opacity={0.16} />
    </>
  ),
  nobody: () => (
    <>
      <Paper tint={0.6} />
      <Cam s0={1.05} s1={1.12} len={2} shakeAt={[0.2]}>
        <Eight n={8} at={-5} />
        <Stamp text="NOBODY NEEDS EIGHT" at={0.2} x={960} y={200} size={90} rot={-4} />
      </Cam>
      <Grain opacity={0.16} />
    </>
  ),
  drive: () => {
    const {t} = useT();
    const k = p(t, 0.3, 2.6);
    return (
      <>
        <Paper tint={0.5} />
        <Cam s0={1} s1={1.06} len={4}>
          <svg width={1920} height={1080} style={{position: "absolute"}}>
            <path d="M 260 760 C 700 640, 1000 900, 1640 380" stroke="#3a2c1a" strokeWidth={8} fill="none" strokeDasharray="22 18"
              strokeDashoffset={0} style={{clipPath: `inset(0 ${100 - k * 100}% 0 0)`}} />
            <circle cx={1640} cy={380} r={22} fill={K.red} opacity={k > 0.95 ? 1 : 0} />
          </svg>
          <Chip text="Ray Kroc" sub="drives out to see it" at={0.2} x={140} y={760} />
          <Pop at={2.6} x={1640} y={300}><div style={{fontFamily: FONT.slam, fontSize: 54, color: "#3a2c1a"}}>SAN BERNARDINO</div></Pop>
        </Cam>
        <Grain opacity={0.16} />
      </>
    );
  },
  line: () => {
    const {t} = useT();
    return (
      <>
        <Cam s0={1.05} s1={1.2} len={6}><Photo src="grill.jpg" filter="sepia(0.7) brightness(0.6)" /></Cam>
        <Grain opacity={0.2} />
        {/* the line that never stops: dots marching left to right */}
        {Array.from({length: 14}).map((_, i) => (
          <div key={i} style={{position: "absolute", top: 860, left: ((i * 150 + t * 220) % 2100) - 120, width: 60, height: 110, borderRadius: "30px 30px 8px 8px", background: "rgba(20,15,10,0.85)"}} />
        ))}
        <Pop at={0.6} x={1500} y={330} rot={-8}><div style={{background: K.gold, color: "#1a1208", fontFamily: FONT.slam, fontSize: 150, padding: "10px 40px", borderRadius: 18}}>15¢</div></Pop>
        <Chip text="The McDonald brothers" at={2.2} x={110} y={110} />
      </>
    );
  },
  owns: () => {
    const {t} = useT();
    const k = p(t, 0.2, 1.8);
    return (
      <>
        <Paper tint={0.5} />
        <Cam s0={1} s1={1.05} len={3}>
          <div style={{position: "absolute", left: 260, right: 260, top: 520, height: 10, background: "#3a2c1a"}} />
          <div style={{position: "absolute", left: 260, top: 500, width: (1400 * k), height: 50, background: K.red, opacity: 0.25}} />
          {["1954", "1961"].map((y, i) => (
            <div key={y} style={{position: "absolute", left: 230 + i * 1400, top: 570, fontFamily: FONT.num, fontSize: 90, color: "#3a2c1a"}}>{y}</div>
          ))}
          <Stamp text="HE OWNS IT ALL" at={2} x={960} y={330} color={K.red} size={88} />
        </Cam>
      </>
    );
  },
  turn: () => {
    const {t} = useT();
    return (
      <>
        <Dark c="#0a0908" />
        <Cam s0={1} s1={1.08} len={4}>
          <Img src={H("grill.jpg")} style={{position: "absolute", left: 960 - 400, top: 280, width: 800, height: 520, objectFit: "cover", borderRadius: 20, opacity: 0.85 * p(t, 0.2, 0.6), filter: "grayscale(0.6)"}} />
          <Stamp text="NOT FROM BURGERS" at={2.2} x={960} y={540} size={100} rot={-9} />
        </Cam>
        <Slam text="HE DIDN'T GET RICH SELLING BURGERS" at={1.2} size={70} y={170} />
      </>
    );
  },
  idea: () => (
    <>
      <Dark c="#1a140c" />
      <Cam s0={1} s1={1.07} len={5}><Contract at={0} /></Cam>
      <Chip text="An idea from a man" sub="most people have never heard of" at={1.2} x={90} y={780} />
    </>
  ),
  today: () => {
    const {t} = useT();
    const flip = t > 2.4;
    return (
      <>
        <Dark />
        {!flip ? (
          <Cam s0={1} s1={1.05} len={3}>
            <Count from={1954} to={2024} at={0.2} dur={2} style={{position: "absolute", left: 0, right: 0, top: 330, textAlign: "center", fontSize: 280, color: K.gold}} />
          </Cam>
        ) : (
          <Cam s0={1} s1={1.08} len={3} shakeAt={[2.45]}>
            <Receipt total="$18" at={2.4} />
          </Cam>
        )}
      </>
    );
  },
  squeeze: () => (
    <>
      <Cam s0={1.06} s1={1.2} len={5}><Photo src="street.jpg" filter="brightness(0.5)" /></Cam>
      <Vignette />
      <Chip text="The owners" sub={"say they're the ones getting squeezed"} at={0.5} x={110} y={740} />
    </>
  ),
  question: () => <Question text="SO WHO IS REALLY GETTING RICH?" at={0.1} />,
};

// ---------- HOOK C: follow your dollar ----------
const Pie = ({show, slideAt}: {show: number; slideAt?: number}) => {
  // slices: wages, food & paper, owner, "someone else"
  const {t} = useT();
  const sl = [
    {f: 0.3, c: "#4fa3ff", l: "THE COOK"},
    {f: 0.3, c: "#9a7cff", l: "BEEF · PAPER · POWER"},
    {f: 0.15, c: K.green, l: "THE OWNER"},
    {f: 0.25, c: K.gold, l: "?"},
  ];
  let a0 = -Math.PI / 2;
  const R = 250, cx = 960, cy = 470;
  return (
    <svg width={1920} height={1080} style={{position: "absolute"}}>
      {sl.map((s, i) => {
        const a1 = a0 + s.f * 2 * Math.PI;
        const mid = (a0 + a1) / 2;
        const vis = i < show;
        const slide = i === 3 && slideAt !== undefined ? p(t, slideAt, 1.2) : 0;
        const ox = Math.cos(mid) * 14 + slide * 1100, oy = Math.sin(mid) * 14 - slide * 200;
        const large = s.f > 0.5 ? 1 : 0;
        const path = `M ${cx} ${cy} L ${cx + R * Math.cos(a0)} ${cy + R * Math.sin(a0)} A ${R} ${R} 0 ${large} 1 ${cx + R * Math.cos(a1)} ${cy + R * Math.sin(a1)} Z`;
        const el = (
          <g key={i} transform={`translate(${ox},${oy})`} opacity={vis ? 1 : 0.12}>
            <path d={path} fill={s.c} stroke="#0b0b0d" strokeWidth={6} />
            {vis ? (
              <text x={cx + (R + 70) * Math.cos(mid)} y={cy + (R + 70) * Math.sin(mid)} fill={K.ink} fontFamily="Inter" fontWeight={800} fontSize={34}
                textAnchor={Math.cos(mid) > 0.2 ? "start" : Math.cos(mid) < -0.2 ? "end" : "middle"}>{s.l}</text>
            ) : null}
          </g>
        );
        a0 = a1;
        return el;
      })}
    </svg>
  );
};
const C: Record<string, Scene> = {
  pay: () => (
    <>
      <Dark />
      <Cam s0={1} s1={1.08} len={5}>
        <Img src={H("fries.jpg")} style={{position: "absolute", left: 160, top: 250, width: 760, height: 520, objectFit: "cover", borderRadius: 24}} />
        <Count from={0} to={5.29} at={0.4} dur={1.6} decimals={2} prefix="$" style={{position: "absolute", left: 1040, top: 330, fontSize: 260, color: K.gold}} />
        <Chip text="Big Mac, 2024" sub="US average, McDonald's own figure" at={1.4} x={1060} y={640} />
      </Cam>
    </>
  ),
  before: () => (
    <>
      <Dark />
      <Cam s0={1.02} s1={1.08} len={3}>
        <div style={{position: "absolute", left: 300, top: 320, fontFamily: FONT.num, fontSize: 200, color: "#8d8a84"}}>$4.39</div>
        <div style={{position: "absolute", left: 340, top: 560, fontFamily: FONT.sans, fontWeight: 800, fontSize: 40, color: "#8d8a84"}}>2019</div>
        <div style={{position: "absolute", left: 1100, top: 320, fontFamily: FONT.num, fontSize: 200, color: K.gold}}>$5.29</div>
        <div style={{position: "absolute", left: 1140, top: 560, fontFamily: FONT.sans, fontWeight: 800, fontSize: 40, color: K.gold}}>2024</div>
        <Pop at={1.2} x={960} y={780}><div style={{fontFamily: FONT.slam, fontSize: 110, color: K.red}}>+ 90¢</div></Pop>
      </Cam>
    </>
  ),
  watch: () => {
    const {t} = useT();
    const k = p(t, 0.1, 1.6);
    return (
      <>
        <Dark />
        <div style={{position: "absolute", left: -200 + k * 1060, top: 400, width: 280, height: 280, borderRadius: "50%", background: K.gold,
          transform: `rotate(${k * 540}deg)`, display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 0 60px rgba(255,194,26,0.45)"}}>
          <div style={{fontFamily: FONT.slam, fontSize: 130, color: "#2a1d05"}}>$</div>
        </div>
        <Slam text="FOLLOW IT" at={1.4} size={90} y={850} />
      </>
    );
  },
  cook: () => (<><Dark /><Cam s0={1} s1={1.04} len={3}><Pie show={1} /></Cam></>),
  beef: () => (<><Dark /><Cam s0={1.02} s1={1.06} len={3}><Pie show={2} /></Cam></>),
  owner: () => (<><Dark /><Cam s0={1.04} s1={1.08} len={3}><Pie show={3} /></Cam></>),
  slide: () => (<><Dark /><Cam s0={1.06} s1={1.1} len={3}><Pie show={4} slideAt={0.4} /></Cam></>),
  company: () => (
    <>
      <Dark />
      <Cam s0={1.3} s1={1.42} len={4}><Photo src="sign.jpg" filter="blur(22px) brightness(0.55)" /></Cam>
      <Pop at={0.2} x={960} y={470}><div style={{fontFamily: FONT.slam, fontSize: 300, color: K.gold}}>?</div></Pop>
      <Chip text="A company" sub="most customers think just sells burgers" at={0.8} x={110} y={760} />
    </>
  ),
  margin: () => (<><Dark c="#0e0d10" /><Cam s0={1} s1={1.05} len={6}><Gauges at={0.2} at2={2.4} /></Cam></>),
  who: () => <Question text="WHEN YOUR BURGER GETS PRICIER, WHO WINS?" at={0.1} />,
  deal: () => (<><Dark c="#1a140c" /><Cam s0={1} s1={1.08} len={4}><Contract at={0.1} /></Cam></>),
  arches: () => {
    const {t} = useT();
    return (
      <>
        <Cam s0={1.25} s1={1.05} len={5}><Photo src="sign.jpg" filter={`blur(${Math.max(0, 16 - t * 6)}px)`} /></Cam>
        <Vignette />
      </>
    );
  },
};

const SCENES: Record<string, Record<string, Scene>> = {A, B, C};

// Sound design: which SFX lands on which beat (relative to the cue start).
const SFX: Record<string, Record<string, [string, number, number?][]>> = {
  A: {letter: [["typing", 0.6, 0.5]], receipt: [["swoosh_soft", 0], ["stamp", 1.9]], reply: [["paper", 0]], turn: [["sub_drop", 0.1]],
    cut: [["whoosh", 2.6], ["cash", 0.3, 0.6]], notcook: [["stamp", 1.0], ["stamp", 2.3]], gauges: [["tick", 2.6, 0.6]], software: [["impact_boom", 0, 0.7]],
    deal: [["paper", 0.1], ["tension_hit", 2.2, 0.6]], promise: [["riser", 0, 0.5], ["impact_boom", 1.5]]},
  B: {place: [["impact_boom", 0.1, 0.6], ["impact_boom", 1.9, 0.8]], order: [["typing", 0.6, 0.5]], eight: [["pop", 0.2], ["pop", 0.84], ["pop", 1.48], ["pop", 2.12]],
    nobody: [["stamp", 0.2]], drive: [["swoosh_soft", 0.3]], line: [["cash", 0.6, 0.7]], owns: [["stamp", 2]], turn: [["sub_drop", 0], ["stamp", 2.2]],
    idea: [["paper", 0], ["tension_hit", 1.2, 0.6]], today: [["reverse_swell", 0, 0.6], ["impact_boom", 2.4]], question: [["impact_boom", 0.1]]},
  C: {pay: [["coin", 0.4], ["ding", 1.9, 0.6]], before: [["pop", 1.2]], watch: [["coin", 0.1], ["whoosh", 1.4, 0.6]], cook: [["pop", 0]], beef: [["pop", 0]], owner: [["pop", 0]],
    slide: [["whoosh", 0.4]], company: [["tension_hit", 0.2, 0.7]], margin: [["tick", 2.4, 0.6]], who: [["sub_drop", 0], ["impact_boom", 0.1, 0.6]], deal: [["paper", 0.1]], arches: [["riser", 0, 0.5]]},
};

// Captions: 1-3 word pages, bottom centre (andy likes changing captions; keep them small).
const Captions = ({words}: {words: Word[]}) => {
  const {t} = useT();
  const pages: Word[][] = [];
  let cur: Word[] = [];
  for (const w of words) {
    cur.push(w);
    if (cur.length >= 3 || /[.,?!;:]$/.test(w.text)) { pages.push(cur); cur = []; }
  }
  if (cur.length) pages.push(cur);
  const pg = pages.find((g, i) => t >= g[0].start - 0.05 && t < (pages[i + 1] ? pages[i + 1][0].start - 0.05 : g[g.length - 1].end + 0.4));
  if (!pg) return null;
  return (
    <div style={{position: "absolute", left: 0, right: 0, bottom: 70, textAlign: "center"}}>
      <span style={{background: "rgba(0,0,0,0.72)", padding: "8px 22px", borderRadius: 10, fontFamily: FONT.sans, fontWeight: 800, fontSize: 46, color: "#fff"}}>
        {pg.map((w) => w.text).join(" ")}
      </span>
    </div>
  );
};

const OneHook = ({id, meta}: {id: string; meta: HookMeta}) => {
  const {fps} = useVideoConfig();
  const names = Object.keys(meta.cues);
  const turnAt = meta.cues.turn ? meta.cues.turn[0] : meta.cues.who ? meta.cues.who[0] : -10;
  return (
    <AbsoluteFill style={{background: K.bg}}>
      {names.map((n, i) => {
        const st = i === 0 ? 0 : meta.cues[n][0] - 0.1;
        const en = i + 1 < names.length ? meta.cues[names[i + 1]][0] - 0.1 : meta.duration;
        const S = SCENES[id][n];
        return (
          <Sequence key={n} from={Math.round(st * fps)} durationInFrames={Math.max(1, Math.round((en - st) * fps))} name={n}>
            <S len={en - st} />
            {(SFX[id][n] || []).map(([f, at, vol], j) => (
              <Sequence key={j} from={Math.round(at * fps)}><Audio src={H(`${f}.mp3`)} volume={vol ?? 0.85} /></Sequence>
            ))}
          </Sequence>
        );
      })}
      <Captions words={meta.words} />
      <Audio src={H(`vo_${id}.wav`)} />
      {/* Music ~16 dB under the voice, a dip to near-silence on the turn line (fern / James Jani move). */}
      <Audio src={H(`music_${id}.mp3`)} volume={(f) => {
        const t = f / fps;
        const dip = interpolate(t, [turnAt - 0.2, turnAt, turnAt + 1.6, turnAt + 2.4], [1, 0.12, 0.12, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
        const out = interpolate(t, [meta.duration - 1.2, meta.duration], [1, 0], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
        return 0.16 * dip * out * interpolate(t, [0, 0.4], [0, 1], {extrapolateRight: "clamp"});
      }} />
      <Grain opacity={0.07} />
    </AbsoluteFill>
  );
};

const Slate = ({label}: {label: string}) => (
  <AbsoluteFill style={{background: "#111", alignItems: "center", justifyContent: "center"}}>
    <div style={{fontFamily: FONT.sans, fontWeight: 800, fontSize: 64, color: K.gold, letterSpacing: 4}}>{label}</div>
    <div style={{fontFamily: FONT.sans, fontWeight: 600, fontSize: 30, color: "#8d8a84", marginTop: 20}}>McDonald's · hook test · deep round 2</div>
  </AbsoluteFill>
);

export const Hooks = ({meta, which}: HooksProps) => {
  const {fps} = useVideoConfig();
  if (!meta) return <Slate label="run tools/hook_build.py first" />;
  let at = 0;
  return (
    <AbsoluteFill>
      {which.map((id) => {
        const s = at;
        at += SLATE + meta[id].duration;
        return (
          <React.Fragment key={id}>
            <Sequence from={Math.round(s * fps)} durationInFrames={Math.round(SLATE * fps)}><Slate label={NAMES[id]} /></Sequence>
            <Sequence from={Math.round((s + SLATE) * fps)} durationInFrames={Math.round(meta[id].duration * fps)}><OneHook id={id} meta={meta[id]} /></Sequence>
          </React.Fragment>
        );
      })}
    </AbsoluteFill>
  );
};

export const hooksLength = (meta: Record<string, HookMeta>, which: string[]) => which.reduce((a, id) => a + SLATE + meta[id].duration, 0);
