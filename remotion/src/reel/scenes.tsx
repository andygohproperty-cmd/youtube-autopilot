// The 12 scenes of the McDonald's motion-kit demo reel. Each one shows one technique family from the
// deep round 2 study; the comment above each names where it was seen and how it is built.
import {geoAlbersUsa, geoPath} from "d3-geo";
import {feature} from "topojson-client";
import us from "us-atlas/states-10m.json";
import {AbsoluteFill, Img, interpolate} from "remotion";
import {Cam, Chip, Count, Cut, Dust, FONT, Grain, Halftone, K, Mark, Paper, R, Stamp, Type, Vignette, inOut, lerp, outBack, outExpo, p, rnd, useSpring, useT, wiggle} from "./kit";

export type SceneArgs = {cue: (word: string, fallback: number) => number; dur: number};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

/* A. 2.5D PARALLAX HOOK. Seen: Johnny Harris (jet over clouds, neon date between layers), Vox/Chris Moran
   tutorial (split photo into fg/mid/bg, patch the hole, space layers in Z, dolly), SonduckFilm (focus pull,
   wiggle null, CC Force Motion Blur). Built: rembg cut-out of the sign + inpainted sky plate; each layer moves
   by 1/depth; the word sits BETWEEN the sky and the sign; foreground burger passes near camera, blurred. */
export const Parallax = ({cue, dur}: SceneArgs) => {
  const {t} = useT();
  const k = interpolate(t, [0, dur], [0, 1], {...clamp, easing: inOut});
  const focus = interpolate(t, [0, 0.9], [14, 0], {...clamp, easing: outExpo});
  const rentAt = cue("rent", dur - 0.8);
  const rent = useSpring(rentAt, {damping: 12, stiffness: 180});
  const burgerAt = cue("Big", 0.9);
  const bk = p(t, burgerAt - 0.2, 1.6, inOut);
  return (
    <AbsoluteFill style={{backgroundColor: "#04050a", overflow: "hidden"}}>
      <Cam drift={5} blur={focus} shakeAt={[rentAt]}>
        {/* far: sky plate + glow */}
        <AbsoluteFill style={{transform: `scale(${1.12 + k * 0.03}) translateX(${-k * 14}px)`}}>
          <Img src={R("sign_plate.jpg")} style={{width: "100%", height: "100%", objectFit: "cover", filter: "brightness(1.6) saturate(1.2)"}} />
          <AbsoluteFill style={{background: "radial-gradient(ellipse at 52% 62%, rgba(255,120,40,0.35) 0%, rgba(120,20,10,0.18) 30%, transparent 60%), linear-gradient(180deg, #0a1022 0%, transparent 60%)"}} />
          <Halftone color="rgba(255,255,255,0.05)" size={7} dot={1.1} />
        </AbsoluteFill>
        {/* mid: the word, between sky and sign */}
        <AbsoluteFill style={{justifyContent: "center", alignItems: "center", transform: `scale(${1 + k * 0.07}) translate(${-k * 30}px, -40px)`}}>
          <div
            style={{
              fontFamily: FONT.slam, fontSize: 470, lineHeight: 1, color: K.gold, letterSpacing: 8,
              opacity: interpolate(rent, [0, 0.2], [0, 1], clamp), transform: `scale(${interpolate(rent, [0, 1], [1.35, 1])})`,
              textShadow: "0 0 40px rgba(255,180,0,0.55), 0 0 120px rgba(255,90,0,0.35)",
            }}
          >
            RENT
          </div>
        </AbsoluteFill>
        {/* near: the sign cut-out */}
        <AbsoluteFill style={{transform: `scale(${1.0 + k * 0.16}) translate(${k * 40}px, ${k * -6}px)`}}>
          <Img src={R("sign_cut.png")} style={{position: "absolute", width: 640, left: 640, top: 170, filter: "drop-shadow(0 0 30px rgba(255,200,80,0.45)) drop-shadow(0 40px 50px rgba(0,0,0,0.8))"}} />
        </AbsoluteFill>
        {/* nearest: burger flying past the lens */}
        <Cut src="burger_cut.png" w={880} x={lerp(2300, 1600, bk)} y={lerp(1300, 960, bk)} rot={lerp(18, -6, bk)} blur={lerp(14, 7, bk)} />
      </Cam>
      <Chip text="WHERE YOUR MONEY GOES" at={0.35} x={90} y={86} />
      <Vignette strength={0.7} />
    </AbsoluteFill>
  );
};

/* B. COUNTER + PARTICLE LAYER + TEXT ON A 3D PLANE. Seen: Magnates (falling banknotes in front of the subject,
   caption skewed onto the scene plane, dive-through-cash wipe), Economics Explained (number typed on).
   Built: seeded bill sprites in three depth bands (far small/soft, near big/blurred), CSS 3D plane. */
export const CashCounter = ({cue, dur}: SceneArgs) => {
  const {t} = useT();
  const at = cue("ten", 0.9);
  const r = rnd(42);
  const bills = Array.from({length: 22}, (_, i) => {
    const depth = i < 9 ? 0 : i < 17 ? 1 : 2;
    const edge = r() < 0.5 ? r() * 380 - 260 : 1480 + r() * 420;
    return {depth, x: depth === 2 ? edge : r() * 2100 - 90, y0: -300 - r() * 900, speed: [160, 260, 420][depth] * (0.8 + r() * 0.4), rot: r() * 360, spin: (r() - 0.5) * 120, src: r() > 0.5 ? "cash1.png" : "cash2.png", w: [170, 300, 640][depth] * (0.8 + r() * 0.4)};
  });
  const wipe = p(t, dur - 0.42, 0.42, inOut);
  const plane = p(t, 0.1, 0.8);
  return (
    <AbsoluteFill style={{backgroundColor: "#0a0907", overflow: "hidden"}}>
      <Halftone color="rgba(255,194,26,0.09)" size={10} dot={1.8} />
      <AbsoluteFill style={{background: "radial-gradient(ellipse at 50% 55%, rgba(255,170,30,0.22), transparent 60%)"}} />
      {bills.filter((b) => b.depth < 2).map((b, i) => (
        <Img key={i} src={R(b.src)} style={{position: "absolute", width: b.w, left: b.x, top: b.y0 + t * b.speed, transform: `rotate(${b.rot + t * b.spin}deg)`, opacity: b.depth ? 0.85 : 0.45, filter: `blur(${b.depth ? 1 : 2.5}px) brightness(${b.depth ? 0.9 : 0.6})`}} />
      ))}
      <Cam drift={4} scale={1 + t * 0.012}>
        <AbsoluteFill style={{perspective: 1400, justifyContent: "center", alignItems: "center"}}>
          <div style={{transform: `rotateX(${lerp(24, 10, plane)}deg) rotateY(${lerp(-28, -12, plane)}deg) translateY(-20px)`, transformStyle: "preserve-3d", opacity: plane, textAlign: "center"}}>
            <div style={{fontFamily: FONT.sans, fontWeight: 800, fontSize: 38, letterSpacing: 8, color: K.ink}}>RENT COLLECTED BY McDONALD'S · 2025</div>
            <div style={{fontFamily: FONT.num, fontWeight: 800, fontSize: 330, lineHeight: 1, color: K.gold, textShadow: "0 0 50px rgba(255,170,0,0.45)"}}>
              <Count from={0} to={10.4} at={at} dur={1.3} decimals={1} prefix="$" />
            </div>
            <div style={{fontFamily: FONT.slam, fontSize: 120, letterSpacing: 20, color: K.ink, opacity: p(t, at + 1.0, 0.4)}}>BILLION</div>
          </div>
        </AbsoluteFill>
      </Cam>
      {bills.filter((b) => b.depth === 2).map((b, i) => (
        <Img key={`n${i}`} src={R(b.src)} style={{position: "absolute", width: b.w, left: b.x, top: b.y0 + t * b.speed, transform: `rotate(${b.rot + t * b.spin}deg)`, filter: "blur(9px)"}} />
      ))}
      {/* dive-through-cash wipe */}
      {wipe > 0 && <Img src={R("cash1.png")} style={{position: "absolute", width: 4200, left: lerp(1900, -1200, wipe), top: -600, transform: "rotate(-12deg)", filter: "blur(6px)"}} />}
      <Vignette strength={0.65} />
    </AbsoluteFill>
  );
};

/* C. KINETIC COLUMNS. Seen: Logically Answered hook (phones in a row, a 3-part headline builds one column at a
   time, last word red), SonduckFilm kinetic type (word-by-word, colour swap on the finished block).
   Built: two picture cards, captions above each that build by word cue, a strike-through, a stamp. */
export const Columns = ({cue}: SceneArgs) => {
  const {t} = useT();
  const a = cue("Not", 0.1), b = cue("selling", 0.5), strike = cue("burgers.", 1.4) + 0.3;
  const c = cue("renting", 2.2), d = cue("buildings", 2.6), e = cue("people", 3.3);
  const cardL = useSpring(a, {damping: 15, stiffness: 140});
  const cardR = useSpring(c - 0.15, {damping: 15, stiffness: 140});
  const word = (txt: string, at: number, color = K.ink, size = 84) => (
    <div style={{fontFamily: FONT.slam, fontSize: size, lineHeight: 1.02, color, opacity: p(t, at, 0.2), transform: `translateY(${(1 - p(t, at, 0.35)) * 30}px)`}}>{txt}</div>
  );
  const sk = p(t, strike, 0.35, inOut);
  return (
    <AbsoluteFill style={{backgroundColor: "#060607", overflow: "hidden"}}>
      <AbsoluteFill style={{backgroundImage: "linear-gradient(rgba(255,255,255,0.04) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.04) 1px, transparent 1px)", backgroundSize: "80px 80px"}} />
      <Cam drift={5} scale={1.02 + t * 0.01}>
        <div style={{position: "absolute", left: 260, top: 150, width: 620, textAlign: "center"}}>
          {word("NOT FROM", a)}
          {word("SELLING BURGERS", b, K.ink, 84)}
        </div>
        <div style={{position: "absolute", left: 1040, top: 150, width: 620, textAlign: "center"}}>
          {word("FROM RENTING", c)}
          {word("BUILDINGS", d, K.red, 110)}
        </div>
        <div style={{position: "absolute", left: 300, top: 400, width: 540, height: 540, borderRadius: 26, overflow: "hidden", background: "radial-gradient(circle at 50% 60%, #6a1612, #250807)", transform: `translateY(${(1 - cardL) * 700}px) rotate(${(1 - cardL) * -8 - 1.5}deg)`, boxShadow: "0 40px 80px rgba(0,0,0,0.6)"}}>
          <Img src={R("burger2_cut.png")} style={{position: "absolute", width: 520, left: 10, top: 90, filter: `grayscale(${sk * 0.9}) brightness(${1 - sk * 0.35})`}} />
          <svg width={540} height={540} style={{position: "absolute"}}>
            <line x1={40} y1={500} x2={lerp(40, 500, sk)} y2={lerp(500, 40, sk)} stroke={K.red} strokeWidth={26} strokeLinecap="round" />
          </svg>
        </div>
        <div style={{position: "absolute", left: 1080, top: 400, width: 540, height: 540, borderRadius: 26, overflow: "hidden", transform: `translateY(${(1 - cardR) * 700}px) rotate(${(1 - cardR) * 8 + 1.5}deg)`, boxShadow: "0 40px 80px rgba(0,0,0,0.6)", border: `4px solid ${p(t, d, 0.3) > 0.5 ? K.red : "transparent"}`}}>
          <Img src={R("building.jpg")} style={{width: "100%", height: "100%", objectFit: "cover", transform: `scale(${1.08 + t * 0.02})`}} />
        </div>
      </Cam>
      <Stamp text="LANDLORD" at={e} x={1350} y={860} rot={-9} size={78} color="#ff3b30" />
      <Vignette />
    </AbsoluteFill>
  );
};

/* D. ERA CHART WITH A LIVE CAMERA. Seen: Mustard (sepia graph paper + halftone, axis range animates), Kurzgesagt
   (glowing playhead rides the line, camera follows it), EE/Modern MBA (value tags pop after the mark).
   Built: SVG on generated paper; y-axis domain tweens (labelled "axis zoomed"), playhead + counting tag. */
export const PaperChart = ({cue, dur}: SceneArgs) => {
  const {t} = useT();
  const a = cue("four", 3.2), b = cue("five", 6.0), own = cue("own", 8.6);
  const X0 = 380, X1 = 1600, Y0 = 790, Y1 = 300;
  const years = [2019, 2020, 2021, 2022, 2023, 2024];
  const xOf = (yr: number) => X0 + ((yr - 2019) / 5) * (X1 - X0);
  const z = p(t, b + 0.9, 1.1, inOut); // axis zoom
  const lo = lerp(0, 4, z), hi = lerp(6, 5.5, z);
  const yOf = (v: number) => Y0 - ((v - lo) / (hi - lo)) * (Y0 - Y1);
  const draw = p(t, a + 0.2, Math.max(0.6, b - a), inOut);
  const px = lerp(xOf(2019), xOf(2024), draw), pv = lerp(4.39, 5.29, draw), py = yOf(pv);
  const ticks = z < 0.5 ? [0, 1, 2, 3, 4, 5, 6] : [4, 4.25, 4.5, 4.75, 5, 5.25, 5.5];
  const camX = interpolate(px, [X0, X1], [60, -60]);
  return (
    <AbsoluteFill style={{overflow: "hidden", backgroundColor: "#d9cdb0"}}>
      <Cam drift={4} scale={1.04 + t * 0.008} x={camX} rot={lerp(-1.2, 0.4, t / dur)}>
        <Paper tint={0.55} />
        <Halftone color="rgba(60,40,10,0.16)" size={6} dot={1} />
        <AbsoluteFill style={{backgroundImage: "linear-gradient(rgba(80,60,20,0.12) 1px, transparent 1px), linear-gradient(90deg, rgba(80,60,20,0.12) 1px, transparent 1px)", backgroundSize: "40px 40px"}} />
        <div style={{position: "absolute", left: X0, top: 140, fontFamily: FONT.type, fontWeight: 700, fontSize: 52, color: K.paperInk, letterSpacing: 2}}>
          <Type text="AVERAGE US BIG MAC PRICE" at={0.2} cps={26} />
        </div>
        <svg width={1920} height={1080} style={{position: "absolute"}}>
          {ticks.map((v) => (
            <g key={`${v}-${z < 0.5}`} opacity={0.9}>
              <line x1={X0} x2={X1} y1={yOf(v)} y2={yOf(v)} stroke="rgba(40,30,10,0.25)" strokeDasharray="4 8" />
              <text x={X0 - 24} y={yOf(v) + 10} textAnchor="end" fontFamily="Courier Prime" fontSize={28} fill={K.paperInk}>${v.toFixed(2)}</text>
            </g>
          ))}
          <line x1={X0} x2={X1} y1={Y0} y2={Y0} stroke={K.paperInk} strokeWidth={3} />
          {years.map((y) => (
            <text key={y} x={xOf(y)} y={Y0 + 46} textAnchor="middle" fontFamily="Courier Prime" fontWeight={700} fontSize={30} fill={K.paperInk}>{y}</text>
          ))}
          {t > a && (
            <>
              <line x1={xOf(2019)} y1={yOf(4.39)} x2={px} y2={py} stroke={K.paperInk} strokeWidth={6} strokeDasharray="14 10" />
              <circle cx={xOf(2019)} cy={yOf(4.39)} r={14} fill={K.paperInk} />
              <circle cx={px} cy={py} r={30 + 6 * Math.sin(t * 8)} fill="rgba(229,50,45,0.25)" />
              <circle cx={px} cy={py} r={13} fill={K.red} />
            </>
          )}
        </svg>
        {t > a && (
          <div style={{position: "absolute", left: xOf(2019) - 60, top: yOf(4.39) - 92, fontFamily: FONT.num, fontWeight: 800, fontSize: 60, color: K.paperInk}}>$4.39</div>
        )}
        {t > a + 0.2 && (
          <div style={{position: "absolute", left: px + 26, top: py - 96, background: draw >= 1 ? K.red : K.paperInk, color: "#fff", fontFamily: FONT.num, fontWeight: 800, fontSize: 64, padding: "2px 16px"}}>
            ${pv.toFixed(2)}
          </div>
        )}
        {z > 0.02 && z < 0.999 && <div style={{position: "absolute", left: X0, top: 220, fontFamily: FONT.type, fontSize: 26, color: "#7a2a10"}}>axis zoomed: $4.00 – $5.50</div>}
        {z >= 0.999 && <div style={{position: "absolute", left: X0, top: 220, fontFamily: FONT.type, fontSize: 26, color: "#7a2a10"}}>axis: $4.00 – $5.50</div>}
      </Cam>
      <Stamp text="+21%" at={b + 0.6} x={1150} y={250} rot={-12} size={110} color={K.red} />
      <div style={{position: "absolute", right: 80, bottom: 110, transform: `rotate(3deg) translateY(${(1 - p(t, own, 0.5)) * 300}px)`, background: "#fff3a8", padding: "18px 26px", boxShadow: "0 16px 30px rgba(0,0,0,0.3)", fontFamily: FONT.type, fontSize: 30, color: K.paperInk, opacity: p(t, own, 0.2)}}>
        Source: McDonald's USA, 2024
      </div>
      <Grain opacity={0.12} />
      <Vignette strength={0.35} />
    </AbsoluteFill>
  );
};

/* E. CUT-OUT PRODUCT STAGE + STARBURST. Seen: Logically Answered (product cut-outs on a colour blob with a red
   starburst price badge), Business Casual (props float in on the spoken noun). Built: rembg cut-outs with
   contact shadows and an idle bob, spring pop-ins, an SVG starburst. */
export const MenuStage = ({cue}: SceneArgs) => {
  const {t} = useT();
  const forty = cue("forty", 2.2);
  const items = [
    {src: "burger_cut.png", w: 520, x: 420, y: 600, at: 0.15},
    {src: "fries_round.png", w: 380, x: 960, y: 640, at: cue("menu", 0.9)},
    {src: "milkshake.png", w: 300, x: 1500, y: 560, at: cue("average", 1.4)},
  ];
  const star = useSpring(forty, {damping: 10, stiffness: 220});
  const pts = Array.from({length: 32}, (_, i) => {
    const ang = (i / 32) * Math.PI * 2, rr = i % 2 ? 150 : 205;
    return `${200 + rr * Math.cos(ang)},${200 + rr * Math.sin(ang)}`;
  }).join(" ");
  return (
    <AbsoluteFill style={{overflow: "hidden", background: "radial-gradient(ellipse at 50% 45%, #d2321f 0%, #8e1610 55%, #3d0806 100%)"}}>
      <Halftone color="rgba(255,255,255,0.10)" size={12} dot={2} />
      <Cam drift={5} scale={1.02 + t * 0.012}>
        {items.map((it, i) => {
          const s = useSpring(it.at, {damping: 11, stiffness: 170});
          const bob = Math.sin(t * 2 + i) * 8;
          return (
            <div key={i}>
              <div style={{position: "absolute", left: it.x - it.w * 0.42, top: it.y + it.w * 0.42, width: it.w * 0.84, height: 40, borderRadius: "50%", background: "rgba(0,0,0,0.35)", filter: "blur(12px)", transform: `scale(${s})`}} />
              <Cut src={it.src} w={it.w} x={it.x} y={it.y + bob} rot={(i - 1) * 6} style={{transform: `translateY(-50%) scale(${interpolate(s, [0, 1], [0.2, 1])}) rotate(${(i - 1) * 6 + (1 - s) * 30}deg)`, opacity: s > 0.02 ? 1 : 0}} />
            </div>
          );
        })}
      </Cam>
      <div style={{position: "absolute", left: 760, top: 90, width: 400, height: 400, transform: `scale(${interpolate(star, [0, 1], [0, 1])}) rotate(${t * 6}deg)`}}>
        <svg width={400} height={400}><polygon points={pts} fill={K.gold} stroke="#111" strokeWidth={6} /></svg>
      </div>
      <div style={{position: "absolute", left: 760, top: 90, width: 400, height: 400, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", transform: `scale(${star})`}}>
        <div style={{fontFamily: FONT.slam, fontSize: 132, lineHeight: 1, color: "#111"}}>~40%</div>
        <div style={{fontFamily: FONT.sans, fontWeight: 900, fontSize: 26, letterSpacing: 2, color: "#111"}}>VS 2019</div>
      </div>
      <Chip text="AVERAGE MENU ITEM" sub="price rise since 2019" at={0.3} x={90} y={86} />
      <Vignette strength={0.5} />
    </AbsoluteFill>
  );
};

/* F. EVIDENCE CARD + HIGHLIGHTER. Seen: Vox (shadowed document on grey paper, slow push, yellow highlighter
   wipes line by line), Logically Answered (one card held 10+ s, phrases highlighted on the spoken words, tiny
   text boil). Built: our own wording on a paper card (never a fake article), marks keyed to cue words. */
export const EvidenceCard = ({cue, dur}: SceneArgs) => {
  const {t, frame} = useT();
  const a = cue("angry", 0.9), b = cue("barely", 3.0), c = cue("profit", 5.6);
  const focusY = t < b - 0.3 ? 0 : t < c - 0.3 ? -70 : -150;
  const fy = interpolate(t, [0, b - 0.3, b + 0.3, c - 0.3, c + 0.3], [0, 0, -70, -70, -150], clamp);
  const boil = (frame % 6 < 3 ? 0.4 : -0.4);
  const line = (label: string, body: React.ReactNode) => (
    <div style={{display: "flex", gap: 24, marginTop: 34, alignItems: "baseline"}}>
      <div style={{fontFamily: FONT.type, fontWeight: 700, fontSize: 28, color: "#6b5d48", width: 250, flexShrink: 0, letterSpacing: 1}}>{label}</div>
      <div style={{fontFamily: FONT.sans, fontWeight: 500, fontSize: 44, lineHeight: 1.3, color: K.paperInk}}>{body}</div>
    </div>
  );
  void focusY;
  return (
    <AbsoluteFill style={{overflow: "hidden", backgroundColor: "#b9b6af"}}>
      <Paper opacity={0.55} />
      <Cam drift={3} scale={1.0 + t * 0.012} y={fy}>
        <div style={{position: "absolute", left: 330, top: 170, width: 1260, padding: "64px 80px 80px", background: "#fbfaf6", boxShadow: "0 30px 70px rgba(0,0,0,0.35), 0 2px 0 rgba(0,0,0,0.05)", transform: `rotate(-1.2deg) translate(${boil}px, ${-boil}px)`}}>
          <div style={{fontFamily: FONT.type, fontSize: 26, color: "#8a7b63", letterSpacing: 3}}>CASE NOTES · 2024–2025</div>
          <div style={{fontFamily: FONT.serif, fontWeight: 700, fontSize: 68, lineHeight: 1.1, color: K.paperInk, marginTop: 14}}>Who is paying for the price rises?</div>
          <div style={{height: 3, background: "#1d1a16", marginTop: 26, width: "100%"}} />
          {line("CUSTOMERS", <>Got <Mark at={a}>angry about menu prices.</Mark></>)}
          {line("FRANCHISEES", <>Owners say they are <Mark at={b}>barely making it.</Mark></>)}
          {line("THE COMPANY", <><Mark at={c}>More profit than ever</Mark>, from a percentage of every sale.</>)}
        </div>
      </Cam>
      <Grain opacity={0.1} />
      <Vignette strength={0.45} />
    </AbsoluteFill>
  );
};

/* G. TEXT ON A 3D PLANE WITH A FOREGROUND OCCLUDER. Seen: Magnates (LV logo/caption skewed onto the scene plane,
   model in the foreground), Logically Answered (title behind the subject). Built: CSS perspective plane over a
   darkened, blurred photo; a blurred cut-out crosses in front of it. */
export const DepthQuestion = ({cue, dur}: SceneArgs) => {
  const {t} = useT();
  const a = cue("Who", 1.2), e = cue("expensive?", 2.8);
  const pl = p(t, a - 0.1, 0.7);
  const occ = p(t, 0.2, dur - 0.2, inOut);
  const ul = p(t, e, 0.45, inOut);
  return (
    <AbsoluteFill style={{overflow: "hidden", backgroundColor: "#050505"}}>
      <AbsoluteFill style={{transform: `scale(${1.15 + t * 0.03})`}}>
        <Img src={R("street.jpg")} style={{width: "100%", height: "100%", objectFit: "cover", filter: "blur(7px) brightness(0.35) saturate(0.7)"}} />
      </AbsoluteFill>
      <Cam drift={6}>
        <AbsoluteFill style={{perspective: 1200, justifyContent: "center", alignItems: "center"}}>
          <div style={{transform: `rotateY(${lerp(-40, -16, pl)}deg) rotateX(6deg) translateX(${lerp(260, 0, pl)}px)`, opacity: pl, filter: `blur(${(1 - pl) * 12}px)`, textAlign: "left"}}>
            <div style={{fontFamily: FONT.sans, fontWeight: 900, fontSize: 64, letterSpacing: 10, color: K.ink}}>WHO ACTUALLY MADE</div>
            <div style={{fontFamily: FONT.slam, fontSize: 200, lineHeight: 0.95, color: K.ink}}>McDONALD'S</div>
            <div style={{position: "relative", display: "inline-block", fontFamily: FONT.slam, fontSize: 200, lineHeight: 0.95, color: K.gold}}>
              SO EXPENSIVE?
              <div style={{position: "absolute", left: 0, bottom: -18, height: 16, width: `${ul * 100}%`, background: K.red}} />
            </div>
          </div>
        </AbsoluteFill>
      </Cam>
      <Cut src="burger2_cut.png" w={1000} x={lerp(2400, -500, occ)} y={820} rot={-10} blur={12} />
      <Grain opacity={0.14} />
      <Vignette strength={0.7} />
    </AbsoluteFill>
  );
};

/* H. PROPERTY OUTLINE -> VHS REWIND -> ARCHIVE LOOK. Seen: Wendover (target building gets a yellow fill/outline),
   ColdFusion/Johnny Harris (VHS + CRT frame treatments, neon date), Mustard/Wendover (archive in a film gate,
   dust, weave), Johnny Harris (rogues-gallery ink frames on paper). Built: SVG outline draw-on, a rewind pass with
   RGB split + tracking bars + a rolling year counter, then sepia + gate + dust + an empty ink portrait frame. */
export const Rewind = ({cue, dur}: SceneArgs) => {
  const {t, frame} = useT();
  const rent = cue("rent.", 1.6), back = cue("back", 3.6), man = cue("finance", 6.4);
  const rw0 = back - 0.1, rw1 = rw0 + 1.4;
  const rewinding = t >= rw0 && t < rw1;
  const old = t >= rw1;
  const year = Math.round(interpolate(t, [rw0, rw1], [2025, 1957], {...clamp, easing: inOut}));
  const ol = p(t, rent, 0.9, inOut);
  const split = rewinding ? 10 + 8 * Math.sin(frame) : 0;
  const weave = old ? Math.sin(frame * 1.3) * 1.5 : 0;
  const frameK = p(t, man - 0.2, 0.5);
  return (
    <AbsoluteFill style={{backgroundColor: "#000", overflow: "hidden"}}>
      {!old && (
        <AbsoluteFill style={{transform: `scale(${1.06 + t * 0.02}) translateX(${rewinding ? Math.sin(frame * 2.1) * 14 : 0}px)`}}>
          <Img src={R("street.jpg")} style={{width: "100%", height: "100%", objectFit: "cover", filter: rewinding ? "saturate(1.6) contrast(1.3)" : "brightness(0.85)"}} />
          {rewinding && <Img src={R("street.jpg")} style={{position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", mixBlendMode: "screen", opacity: 0.55, transform: `translateX(${split}px)`, filter: "sepia(1) hue-rotate(-50deg) saturate(4)"}} />}
          <svg width={1920} height={1080} style={{position: "absolute", inset: 0}}>
            <rect x={600} y={70} width={720} height={860} fill={`rgba(255,194,26,${0.18 * ol})`} stroke={K.gold} strokeWidth={6} strokeDasharray={3160} strokeDashoffset={3160 * (1 - ol)} />
          </svg>
          <Chip text="THE REAL ASSET" sub="the building, and the land under it" at={rent + 0.3} x={1340} y={110} color={K.gold} />
        </AbsoluteFill>
      )}
      {rewinding && (
        <>
          {[0, 1, 2].map((i) => (
            <div key={i} style={{position: "absolute", left: 0, right: 0, top: ((frame * 47 + i * 360) % 1200) - 60, height: 36 + i * 10, background: "rgba(255,255,255,0.35)", mixBlendMode: "overlay", filter: "blur(3px)"}} />
          ))}
          <AbsoluteFill style={{justifyContent: "center", alignItems: "center"}}>
            <div style={{fontFamily: FONT.num, fontWeight: 800, fontSize: 320, color: "#fff", textShadow: `${split / 2}px 0 rgba(255,0,60,0.8), ${-split / 2}px 0 rgba(0,220,255,0.8)`}}>{year}</div>
            <div style={{position: "absolute", left: 80, top: 70, fontFamily: FONT.type, fontWeight: 700, fontSize: 48, color: "#fff"}}>◀◀ REWIND</div>
          </AbsoluteFill>
        </>
      )}
      {old && (
        <AbsoluteFill style={{transform: `translateY(${weave}px)`}}>
          <Paper tint={0.7} />
          <Halftone color="rgba(60,40,10,0.14)" size={6} dot={1} />
          <div style={{position: "absolute", left: 140, top: 120, fontFamily: FONT.num, fontWeight: 800, fontSize: 220, color: "#3b2a14", opacity: p(t, rw1, 0.3)}}>1957</div>
          <div style={{position: "absolute", left: 1060, top: 100, width: 520, height: 640, transform: `rotate(2deg) scale(${lerp(0.9, 1, frameK)})`, opacity: frameK, border: "10px solid #1a140c", background: "#e9dfc8", boxShadow: "6px 8px 0 #1a140c"}}>
            <svg width={500} height={620} viewBox="0 0 540 680">
              <circle cx={270} cy={250} r={110} fill="#2a2116" />
              <path d="M70,680 C80,470 170,400 270,400 C370,400 460,470 470,680 Z" fill="#2a2116" />
              <text x={270} y={300} textAnchor="middle" fontFamily="Anton" fontSize={170} fill="#e9dfc8">?</text>
            </svg>
          </div>
          <div style={{position: "absolute", left: 1060, top: 770, fontFamily: FONT.type, fontWeight: 700, fontSize: 44, color: "#1a140c"}}>
            <Type text="THE FINANCE MAN" at={man + 0.2} cps={20} />
          </div>
          <div style={{position: "absolute", left: 150, top: 420, width: 760, fontFamily: FONT.type, fontSize: 40, lineHeight: 1.4, color: "#2b2013"}}>
            <Type text="Most people have never heard of him." at={cue("most", man + 0.8)} cps={24} />
          </div>
          <Dust opacity={0.8} />
          <AbsoluteFill style={{boxShadow: "inset 0 0 160px 60px rgba(20,12,4,0.85)", borderRadius: 40}} />
        </AbsoluteFill>
      )}
      <Grain opacity={old ? 0.3 : 0.14} />
    </AbsoluteFill>
  );
};

/* ---------- maps (I, L) ---------- */
const states: any[] = (feature(us as any, (us as any).objects.states) as any).features;
const proj = geoAlbersUsa().scale(1500).translate([960, 540]);
const path = geoPath(proj);
const SB: [number, number] = [-117.289, 34.108];
const DP: [number, number] = [-87.883, 42.033];
const xy = (ll: [number, number]) => proj(ll) as [number, number];

/** Halftone US map with a camera (centre + zoom), cloud layers and a highlighted state. */
const UsMap = ({cx, cy, zoom, fill, fillK}: {cx: number; cy: number; zoom: number; fill: Record<string, number>; fillK?: number}) => {
  const {t} = useT();
  return (
    <AbsoluteFill style={{backgroundColor: "#0b1016", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `translate(${960 - cx * zoom}px, ${540 - cy * zoom}px) scale(${zoom})`, transformOrigin: "0 0"}}>
        <svg width={1920} height={1080} style={{overflow: "visible"}}>
          <defs>
            <pattern id="dots" width={6} height={6} patternUnits="userSpaceOnUse">
              <circle cx={3} cy={3} r={1.25} fill="#cfd6de" />
            </pattern>
          </defs>
          {states.map((s, i) => {
            const d = path(s) || "";
            const k = fill[s.properties.name] ?? 0;
            return (
              <g key={i}>
                <path d={d} fill="url(#dots)" opacity={0.55} />
                {k > 0 && <path d={d} fill={K.gold} opacity={0.85 * k} />}
                <path d={d} fill="none" stroke={k > 0 ? K.gold : "rgba(220,230,240,0.35)"} strokeWidth={(k > 0 ? 2.4 : 0.8) / zoom} />
              </g>
            );
          })}
        </svg>
      </AbsoluteFill>
      {/* two cloud layers drifting at different speeds = parallax over the map */}
      {[0, 1].map((l) => (
        <AbsoluteFill key={l} style={{opacity: 0.22 - l * 0.06, transform: `translateX(${((t * (30 + l * 25)) % 2400) - 600}px)`}}>
          {Array.from({length: 5}, (_, i) => (
            <div key={i} style={{position: "absolute", left: i * 520 - 300 + l * 200, top: 120 + ((i * 337 + l * 211) % 700), width: 700, height: 220, borderRadius: "50%", background: "radial-gradient(ellipse, #fff 0%, transparent 70%)", filter: "blur(30px)"}} />
          ))}
        </AbsoluteFill>
      ))}
      <Vignette strength={0.75} />
    </AbsoluteFill>
  );
};

const Pin = ({x, y, at, label, sub}: {x: number; y: number; at: number; label: string; sub?: string}) => {
  const {t} = useT();
  const s = useSpring(at, {damping: 9, stiffness: 220});
  if (t < at) return null;
  const pulse = ((t - at) % 1.2) / 1.2;
  return (
    <>
      <div style={{position: "absolute", left: x - 60 * pulse, top: y - 60 * pulse, width: 120 * pulse, height: 120 * pulse, borderRadius: "50%", border: `4px solid ${K.red}`, opacity: 1 - pulse}} />
      <div style={{position: "absolute", left: x - 16, top: y - 16, width: 32, height: 32, borderRadius: "50%", background: K.red, border: "5px solid #fff", transform: `scale(${s})`, boxShadow: "0 0 30px rgba(229,50,45,0.8)"}} />
      <Chip text={label} sub={sub} at={at + 0.15} x={x + 40} y={y - 30} />
    </>
  );
};

/* I. MAP ZOOM + STATE FILL + PIN + POLAROID. Seen: Economics Explained (halftone map, drifting clouds, target in
   the one accent colour, label types on), RealLifeLore (border draws on, label chip), Johnny Harris tutorials
   (null-parented camera, fill solid on overlay, texture + clouds on top). Built: d3-geo + us-atlas (public domain
   Census shapes), CSS camera on the SVG, pin with pulse, a photo dropped onto the map like a polaroid. */
export const MapSB = ({cue, dur}: SceneArgs) => {
  const {t} = useT();
  const y = cue("1940,", 0.6), drive = cue("drive-in", 3.6), san = cue("San", 5.0), cal = cue("California.", 6.3);
  const [sx, sy] = xy(SB);
  const z = p(t, 0.3, Math.max(1, san - 0.3), inOut);
  const cx = lerp(960, sx + 120, z), cy = lerp(540, sy - 30, z), zoom = lerp(1, 3.2, z);
  const pol = useSpring(drive, {damping: 13, stiffness: 150});
  const toScreen = (px: number, py: number) => [960 + (px - cx) * zoom, 540 + (py - cy) * zoom];
  const [pX, pY] = toScreen(sx, sy);
  return (
    <AbsoluteFill>
      <UsMap cx={cx} cy={cy} zoom={zoom} fill={{California: p(t, cal - 0.6, 0.8)}} />
      <Pin x={pX} y={pY} at={san} label="SAN BERNARDINO" sub="California" />
      <div style={{position: "absolute", left: 80, top: 80, fontFamily: FONT.num, fontWeight: 800, fontSize: 150, color: K.ink, opacity: p(t, y, 0.3)}}>1940</div>
      <div style={{position: "absolute", left: 1180, top: 480, width: 560, padding: "18px 18px 70px", background: "#f4efe4", transform: `rotate(${lerp(14, 4, pol)}deg) translateY(${(1 - pol) * 800}px)`, boxShadow: "0 30px 60px rgba(0,0,0,0.6)"}}>
        <Img src={R("carhop.jpg")} style={{width: "100%", height: 360, objectFit: "cover", filter: "sepia(0.35) contrast(1.05)"}} />
        <div style={{position: "absolute", left: 24, bottom: 16, fontFamily: FONT.type, fontWeight: 700, fontSize: 32, color: "#2a2116"}}>a drive-in</div>
      </div>
      <Grain opacity={0.12} />
    </AbsoluteFill>
  );
};

/* J. HUD TIMELINE WITH A TRUCKING CAMERA. Seen: Logically Answered ($2.7B hook: dark grid, cyan line draws on,
   glowing year nodes alternate above/below, key node red, camera trucks along). Built: SVG line + nodes keyed to
   cue words; the camera keeps the newest node near centre. */
export const HudTimeline = ({cue}: SceneArgs) => {
  const {t} = useT();
  const nodes = [
    {x: 300, year: "1940", label: "DRIVE-IN OPENS", at: 0.1},
    {x: 820, year: "1948", label: "MENU CUT RIGHT DOWN", at: cue("cut", 0.9)},
    {x: 1340, year: "1948", label: "SELF-SERVICE KITCHEN", at: cue("self-service", 2.6)},
    {x: 1860, year: "15¢", label: "HAMBURGER", at: cue("fifteen-cent", 3.6), burger: true},
    {x: 2380, year: "1948", label: "SPEEDEE SERVICE SYSTEM", at: cue("Speedee", 6.6), key: true},
  ];
  const active = nodes.filter((n) => t >= n.at).pop() || nodes[0];
  const prev = nodes[Math.max(0, nodes.indexOf(active) - 1)];
  const mv = p(t, active.at - 0.1, 0.8, inOut);
  const camX = 960 - lerp(prev.x, active.x, mv);
  const lineTo = lerp(prev.x, active.x, p(t, active.at - 0.2, 0.6, inOut));
  return (
    <AbsoluteFill style={{backgroundColor: "#04070b", overflow: "hidden"}}>
      <AbsoluteFill style={{backgroundImage: "linear-gradient(rgba(95,227,255,0.07) 1px, transparent 1px), linear-gradient(90deg, rgba(95,227,255,0.07) 1px, transparent 1px)", backgroundSize: "60px 60px", transform: `translateX(${(camX * 0.4) % 60}px)`}} />
      <AbsoluteFill style={{background: "repeating-linear-gradient(0deg, rgba(0,0,0,0.18) 0 2px, transparent 2px 4px)"}} />
      <Cam drift={4} x={Math.min(0, camX)}>
        <svg width={3000} height={1080} style={{position: "absolute", overflow: "visible"}}>
          <line x1={120} y1={560} x2={Math.max(300, lineTo)} y2={560} stroke={K.cyan} strokeWidth={4} style={{filter: "drop-shadow(0 0 8px #5fe3ff)"}} />
          {nodes.map((n, i) => {
            if (t < n.at) return null;
            const s = p(t, n.at, 0.4, outBack);
            const col = n.key ? K.red : K.cyan;
            const up = i % 2 === 0;
            return (
              <g key={i} opacity={Math.min(1, s * 1.5)}>
                <circle cx={n.x} cy={560} r={14 * s} fill={col} style={{filter: `drop-shadow(0 0 12px ${col})`}} />
                <circle cx={n.x} cy={560} r={30 * s} fill="none" stroke={col} strokeWidth={2} opacity={0.6} />
                <line x1={n.x} y1={up ? 540 : 580} x2={n.x} y2={up ? 430 : 690} stroke={col} strokeWidth={2} />
                <text x={n.x} y={up ? 330 : 770} textAnchor="middle" fontFamily="Barlow Condensed" fontWeight={800} fontSize={92} fill={col} style={{filter: `drop-shadow(0 0 10px ${col})`}}>{n.year}</text>
                <text x={n.x} y={up ? 400 : 830} textAnchor="middle" fontFamily="Inter" fontWeight={800} fontSize={34} letterSpacing={4} fill="#e8f7ff">{n.label}</text>
              </g>
            );
          })}
        </svg>
        {t > nodes[3].at && <Cut src="burger_cut.png" w={330} x={nodes[3].x + 250} y={600} rot={-6} style={{opacity: p(t, nodes[3].at, 0.3)}} />}
      </Cam>
      <Vignette strength={0.7} />
    </AbsoluteFill>
  );
};

/* K. MULTIPLYING CUT-OUTS + ID CARD. Seen: How Money Works (unit arrays of cut-out people), Logically Answered
   (1,400 icons, some turn red), Johnny Harris (memo cut-outs on film dust). Built: one sprite cloned into a grid
   that doubles on the cue, an ID card that types out over a blurred period photo. */
export const Multiply = ({cue}: SceneArgs) => {
  const {t} = useT();
  const ray = cue("Ray", 1.2), many = cue("many", 4.8), shake = cue("milkshake-machine", 0.9);
  const n = t < many ? 1 : Math.min(16, 2 ** (1 + Math.floor((t - many) / 0.28)));
  const card = useSpring(ray - 0.2, {damping: 14, stiffness: 140});
  return (
    <AbsoluteFill style={{overflow: "hidden", backgroundColor: "#1a120a"}}>
      <AbsoluteFill style={{transform: `scale(${1.2 + t * 0.02})`}}>
        <Img src={R("carhop.jpg")} style={{width: "100%", height: "100%", objectFit: "cover", filter: "blur(14px) brightness(0.45) sepia(0.4)"}} />
      </AbsoluteFill>
      <Halftone color="rgba(255,230,190,0.07)" size={8} dot={1.4} />
      <div style={{position: "absolute", left: 80, top: 70, fontFamily: FONT.num, fontWeight: 800, fontSize: 130, color: K.ink}}>1954</div>
      <Cam drift={5}>
        <div style={{position: "absolute", left: 140, top: 330, width: 640, padding: "34px 40px", background: "#efe6d2", transform: `rotate(-3deg) translateX(${(1 - card) * -900}px)`, boxShadow: "0 30px 60px rgba(0,0,0,0.5)"}}>
          <div style={{display: "flex", gap: 30}}>
            <svg width={170} height={210} viewBox="0 0 170 210" style={{background: "#cbbd9f", flexShrink: 0}}>
              <circle cx={85} cy={80} r={44} fill="#3a2d1d" />
              <path d="M10,210 C15,140 50,120 85,120 C120,120 155,140 160,210 Z" fill="#3a2d1d" />
            </svg>
            <div>
              <div style={{fontFamily: FONT.type, fontSize: 24, color: "#7a6a4e", letterSpacing: 2}}>SALESMAN</div>
              <div style={{fontFamily: FONT.type, fontWeight: 700, fontSize: 56, color: "#1d1a16", marginTop: 6}}><Type text="RAY KROC" at={ray} cps={16} /></div>
              <div style={{fontFamily: FONT.type, fontSize: 28, color: "#3b3124", marginTop: 14, lineHeight: 1.35}}><Type text="sold milkshake mixers" at={ray + 0.7} cps={26} cursor={false} /></div>
            </div>
          </div>
        </div>
        <div style={{position: "absolute", left: 900, top: 150, width: 900, height: 800, display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gridTemplateRows: "repeat(4, 1fr)", alignItems: "center", justifyItems: "center"}}>
          {Array.from({length: 16}, (_, i) => {
            const on = i < n;
            const born = i === 0 ? shake : many + Math.max(0, Math.floor(Math.log2(i + 1)) - 1) * 0.28;
            const s = on ? p(t, born, 0.35, outBack) : 0;
            return <Img key={i} src={R("milkshake.png")} style={{height: 185, transform: `scale(${s}) rotate(${(i % 3) - 1}deg)`, filter: "drop-shadow(0 14px 16px rgba(0,0,0,0.6))"}} />;
          })}
        </div>
      </Cam>
      <Chip text="WHY SO MANY MIXERS?" at={many + 0.2} x={1840} y={980} align="right" color={K.gold} />
      <Grain opacity={0.14} />
      <Vignette strength={0.6} />
    </AbsoluteFill>
  );
};

/* L. ROUTE ARC + CAMERA FOLLOW. Seen: Wendover/Johnny Harris (route lines draw across a map while the camera
   follows), RealLifeLore (label chips). Built: quadratic SVG arc drawn with dash offset, camera centre tweened
   along the same curve, the destination state fills, pin + typed date. */
export const MapRoute = ({cue, dur}: SceneArgs) => {
  const {t} = useT();
  const fr = cue("franchise", 1.2), opened = cue("opened", 4.4), april = cue("April", 2.6), des = cue("Des", 6.0);
  const [ax, ay] = xy(SB), [bx, by] = xy(DP);
  const mx = (ax + bx) / 2, my = Math.min(ay, by) - 260;
  const k = p(t, april - 0.3, Math.max(1.2, des - april + 0.2), inOut);
  const q = (u: number) => [(1 - u) ** 2 * ax + 2 * (1 - u) * u * mx + u * u * bx, (1 - u) ** 2 * ay + 2 * (1 - u) * u * my + u * u * by];
  const [qx, qy] = q(k);
  const zoom = lerp(2.4, 1.7, Math.sin(k * Math.PI)) + p(t, des, 1.2) * 0.6;
  const cx = lerp(ax, qx, 1), cy = qy + 40;
  const scr = (x: number, y: number) => [960 + (x - cx) * zoom, 540 + (y - cy) * zoom];
  const [sAx, sAy] = scr(ax, ay), [sBx, sBy] = scr(bx, by);
  const pts = Array.from({length: 61}, (_, i) => q((i / 60) * k)).map(([x, y]) => scr(x, y).join(",")).join(" ");
  return (
    <AbsoluteFill>
      <UsMap cx={cx} cy={cy} zoom={zoom} fill={{California: 0.5, Illinois: p(t, des - 0.2, 0.8)}} />
      <svg width={1920} height={1080} style={{position: "absolute"}}>
        <polyline points={pts} fill="none" stroke={K.gold} strokeWidth={7} strokeDasharray="4 14" strokeLinecap="round" style={{filter: "drop-shadow(0 0 8px rgba(255,194,26,0.8))"}} />
      </svg>
      <div style={{position: "absolute", left: sAx - 14, top: sAy - 14, width: 28, height: 28, borderRadius: "50%", background: K.gold, border: "4px solid #fff"}} />
      <Chip text="FRANCHISE AGENT" sub="Ray Kroc" at={fr} x={80} y={80} color={K.gold} />
      <Pin x={sBx} y={sBy} at={des} label="DES PLAINES, ILLINOIS" sub="April 15, 1955" />
      {t > opened && <Stamp text="KROC'S FIRST STORE" at={opened + 0.2} x={1400} y={900} rot={-6} size={50} color="#ffffff" />}
      <Grain opacity={0.12} />
    </AbsoluteFill>
  );
};

export const SCENES = [Parallax, CashCounter, Columns, PaperChart, MenuStage, EvidenceCard, DepthQuestion, Rewind, MapSB, HudTimeline, Multiply, MapRoute];
export const TRANS = ["focus", "whip", "flash", "push", "whip", "slip", "whip", "fade", "flash", "whip", "push", "whip"] as const;
