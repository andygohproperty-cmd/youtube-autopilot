# Thumbnails deep round 2 — what actually gets clicked (16 Dec 2026)

**Short version for andy**
- Studied 2,727 videos from 43 faceless explainer channels; blind-coded 373 thumbnails (223 outliers vs 150 flops from the SAME channels); measured colour/contrast on 2,586; tested titles on 2,380; read 40 designer/A-B/data sources.
- Biggest lesson: **inside a channel, the topic + angle decides the outlier, not the paint job.** Colour, brightness, saturation, faces, arrows, fire: none separated winners from flops. A few layout things did (below).
- What did separate winners (biz/money channels): **text in the top band** (47% vs 31%), **real busy photo scene or simple chart** behind it (wins), **flat light backgrounds and collages lose**, **some text beats no text**, 1-3 words.
- Titles: **"Why…" (+20%, 20 of 27 channels)**, **tension words** (+20%), **superlatives** (+28%), **famous person named** (+72%, 9/12).
- Built a 5-template generator (repo branch) + 6 finished thumbnails (3 McDonald's, 3 Ticketmaster), each a different concept for Test & Compare. All claims sourced.
- vidIQ score not possible: 0 credits until 29 Dec. Did a phone-feed test against real outliers instead.

**Files (this folder)**
- `final/all-6.jpg` + 6 JPGs (1280×720) · `phone-feed-test.jpg` (ours mixed with 9 real outliers at phone size)
- `designer-teardowns-and-ab.md` (40 sources: MrBeast/Galloway/Altizer processes, Test & Compare, data studies, policy, CTR benchmarks)
- `sample-sheets/blind-sheet-01..16.jpg` (all 373 coded thumbnails) · `codes.txt` + `meta.txt` (coding + outlier ratio per thumbnail)
- `specs.json` (the 6 thumbnail specs) · `assets/` (Pixabay hero photos + cut-outs)
- Generator: `autopilot/thumbkit.py` on branch `claude/project-thread-krog1b` of youtube-autopilot

---

## 1. Method
- **Channels (43):** Logically Answered, How Money Works, ModernMBA, Magnates, Company Man, Economics Explained, Business Casual, New Money, Money Macro, PolyMatter, Asianometry, Wendover, fern, ColdFusion, B1M, RealLifeLore, Kurzgesagt, Infographics Show, LEMMiNO, Barely Sociable, SunnyV2, Thoughty2, Sideprojects, Neo, Wall Street Millennial, Mustard, Newsthink, Simple History, Aperture, Alux, Biographics, VisualEconomik, TechAltar, Swedish Investor, Economy Media, Jake Tran, Half as Interesting, Real Engineering, Hoog, CaspianReport, Moon, The Hated One, The Plain Bagel.
- **Outlier ratio** = views ÷ channel median of its last 60 uploads (videos ≥14 days old). Outlier ≥2x, flop ≤0.6x. Comparing within the same channels removes subscriber size and channel style.
- **Pixel study (all 2,586 thumbs):** brightness, contrast, saturation, colourfulness, % dark/bright, hue shares, palette size, detail per 3×3 zone. Compared top 20% vs bottom 20% inside each channel.
- **Blind coding (373):** shuffled, outlier ratio hidden; coded words, text position, face type, number, effect, layout, logo, background, text-vs-title.
- **Titles (2,380):** median outlier ratio of titles with vs without a feature, per channel.
- **Limits:** one coder (me); 2x+ outliers include topic luck; observational, not A/B. Treat as strong hints, not laws.

## 2. Results — thumbnails

### 2a. Pixel features (2,586 thumbnails, 43 channels)
| Feature | Top 20% | Bottom 20% | Channels where top > bottom |
|---|---|---|---|
| Brightness | 107 | 109 | 19/43 |
| Contrast | 62 | 65 | 17/43 |
| Saturation | 0.40 | 0.40 | 20/43 |
| Colourfulness | 65 | 67 | 18/43 |
| Red / yellow share | same | same | 19 / 22 of 43 |
| Orange share | 3.7% | 3.9% | **11/43** (outliers slightly *less* orange) |
| Detail in top-centre zone | 0.277 | 0.255 | **32/43** (p≈0.002) |
- **Takeaway:** colour/brightness are hygiene only. Matches the two independent studies with real outcomes (Eden 507K videos, 10K-video academic study). The one pixel signal is **more detail (text/subject) in the top-centre**.

### 2b. Blind coding — biz/money/explainer channels (125 outliers vs 88 flops)
| Feature | Outliers | Flops | Odds | p |
|---|---|---|---|---|
| Text in **top band** | 47% | 31% | 2.0x | 0.02 |
| **Busy real photo** background | 30% | 17% | 2.1x | 0.03 |
| **Wide real scene** layout | 30% | 15% | 2.4x | 0.02 |
| **Chart/diagram** layout | 10% | 2% | 4.2x | 0.04 |
| **Collage** of many images | 6% | 17% | 0.3x | 0.01 |
| **Flat light/bright** background | 35% | 49% | 0.6x | 0.05 |
| No text at all | 8% | 16% | 0.5x | 0.08 |
| 1-3 words | 54% | 41% | 1.7x | 0.07 |
| Median words (when text) | 3 | 4 | | |
| Text adds to title (not repeat) | 70% | 66% | | ns |
| Real face present | 45% | 49% | | ns |
| Number/$ in image | 14% | 17% | | ns |
| Arrow/circle; fire/glow | 18%; 10% | 19%; 8% | | ns |
| Brand logo visible | 33% | 32% | | ns |
- All 43 channels (223 vs 150): top band text 48% vs 34% (p=0.01); collage 5% vs 13% (p=0.01); chart 6% vs 1% (p=0.04); everything else not significant.
- **Read it like a designer:** winners look like *a real place or a clear chart with a short headline across the top*. Losers look like *posters*: flat colour, cut-outs on white, many small pictures.

### 2c. Patterns seen in the outliers (clusters)
1. **Scene + top headline** (Wendover, B1M, EE, ModernMBA, Asianometry): full-bleed real photo, 2-4 words top band or tape label.
2. **Person + verdict word** (SunnyV2, New Money, HMW, VisualEconomik): real person, neutral/serious face, 1-2 word judgement ("IT'S CLOSE.", "OH.", "-91%").
3. **Hero object + one effect** (Logically Answered, Moon): product/building, fire or red glow, "...lowercase line".
4. **Big number layered** (LA -97%, B1M £102BN, EM $35BN): number 30-45% of height, top.
5. **Map + arrows** (RealLifeLore, Caspian, PolyMatter): one region highlighted, 1-3 words.
6. **Chart line + flags/word** (HMW, Plain Bagel, Money Macro): simple 1-3 line chart + "yet...".
7. **Versus/split** (Neo 1970 vs 2025, Minecraft 2009/2025): two halves, labels.

## 3. Results — titles (2,380 videos)
| Title feature | Share | Channels higher | Median lift |
|---|---|---|---|
| Names a famous person (Trump, Musk, Buffett…) | 4% | 9/12 | **x1.72** |
| Superlative (most, biggest, only, every) | 8% | 18/24 | **x1.28** |
| Starts with "Why" | 13% | 20/27 | **x1.20** |
| Tension word (secret, collapse, scam, worse, bubble…) | 17% | 24/40 | **x1.20** |
| ALL-CAPS word | 8% | 12/20 | x1.11 |
| "..." | 5% | 5/10 | x1.13 |
| Starts with "How" | 13% | 10/29 | x0.96 |
| Brand name in title | 5% | 6/17 | x0.84 |
| Length <45 or >60 chars | | | ~x0.95 (no effect) |
- Brand name alone is not enough; **brand + why + tension** is the formula ("Why Crumbl Cookies Can't Survive" 4.6x).

## 4. Pro process + A/B (from `designer-teardowns-and-ab.md`)
- Pros draft many concepts (MrBeast team ~50 title/thumb ideas, up to ~20 thumbs), check at 10-15% size, ~3 elements, payoff in first 5-10 s.
- **Test & Compare picks winners by watch-time share**, not CTR; up to 3 thumbs/titles, max 2 weeks. Title tests global since Dec 2025.
- **New: Dynamic Thumbnails (9 Dec 2026)** — 2-3 thumbs served per audience on Home/Watch Next; ~30K impressions needed; can't combine with A/B.
- Our traffic is small → test 3 **very different concepts**, not colour tweaks (10% lift needs ~31K impressions/variant).
- Number/money figure: strongest feature in a creator-vote dataset (75/100 head-to-heads) but **not** in our real-outcome data → use when the story has one, don't force.
- Faces: no lift; business did worse with faces (1of10). Neutral face > smile > shocked.
- Benchmarks: half of channels 2-10% CTR; target 4-7% Home/Suggested after ~10K impressions.

## 5. Honesty rules applied (YouTube policy)
- Every word/number in a thumbnail must be shown and sourced in the video, ideally first 2 min.
- No fake quotes, no AI photoreal images of real people, no implied sponsorship; logos only as the subject of commentary.
- Qualifiers kept: "?" on the breakup (not ordered), "big venues" (FTC/jury scope), source line on the chart.

## 6. Our 6 thumbnails (Test & Compare sets)
**McDonald's — title "Why McDonald's Got So Expensive (Follow the Rent)"**
| # | Concept | Text | Source |
|---|---|---|---|
| A | Scene + top headline (real McD sign) | THEY'RE THE **LANDLORD** | 10-K: rent from franchisees; owns ~56% land, ~80% buildings |
| B | Chart, giant vs tiny bar, burger on tiny bar | ...it's not the burgers · $13.9B RENT+FEES vs $1.4B OWN STORES | 10-K FY2025 franchised margins $13,930M vs company-operated margins $1,422M |
| C | Hero burger + price tag + glow | +21% since 2019 · $4.39 → $5.29 | McD USA president's open letter, 29 May 2024 (avg Big Mac price) |

**Ticketmaster — title "Ticketmaster Is a Monopoly. A Jury Just Agreed."**
| # | Concept | Text | Source |
|---|---|---|---|
| A | Concert scene + gavel + top headline | FANS **OVERCHARGED** | NY AG 15 Apr 2026: jury found fans overcharged ($1.72/ticket, NY) |
| B | Big number + pie | 80% · OF BIG VENUES | FTC Sep 2025 suit: 80%+ of major venues; jury: monopoly at major venues |
| C | Torn ticket + gavel | BREAK IT **UP?** | 21 May 2026: 34 AGs seek divestiture; no breakup ordered (hence "?") |

**Phone-feed test verdict** (`phone-feed-test.jpg`, ours among 9 real outliers at 168×94)
- Strong at phone size: TM-A, McD-C, TM-B, McD-A (read in <1 s, hold their own next to LA/ModernMBA).
- OK: McD-B (chart reads as "huge vs tiny"; labels small but numbers readable).
- Weakest: TM-C (torn ticket reads less clearly) → use as the 3rd test variant only.
- Recommended Test & Compare sets: McD **A / B / C**; Ticketmaster **A / B / C** (C last).

**My self-score vs study rubric (10 = matches every data-backed rule)**
| | Top text | 1-4 words add | Real scene/chart | 1 focal | ≤1 effect | Phone legible | Score |
|---|---|---|---|---|---|---|---|
| McD-A | ✓ | ✓ | ✓ | ✓ | ✓ glow | ✓ | 9 |
| McD-B | ✓ | ✓ | ✓ chart | ✓ | ✓ | ~ | 8 |
| McD-C | ✓ | ✓ +number | ~ blurred | ✓ | ✓ | ✓ | 8 |
| TM-A | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | 9 |
| TM-B | ✓ | ✓ +number | ✓ | ✓ | ✓ | ✓ | 9 |
| TM-C | ✓ | ✓ | ✓ | ~ two objects | ✓ | ~ | 7 |
(Not a CTR prediction. Real answer = Test & Compare after upload.)

## 7. Generator (`autopilot/thumbkit.py`)
- Templates: `scene_text`, `chart_bars`, `hero_glow`, `big_number`, `stamp_scene` + layers (arrow, stamp, ticket, cut-out), `phone_check` sheet.
- Run: `python -m autopilot.thumbkit specs.json out/` → JPGs + phone-check sheet. ~2 s for 6.
- Hero photos: Pixabay (cdn reachable) + `rembg` cut-out. No video frames.
- **Next step (needs OK):** writer outputs 3 `thumbnails` specs per video (3 different templates + hero query + source line), pipeline sources heroes from Pixabay automatically, uploads 3 thumbs to Test & Compare. Log results to `data/thumb_tests.jsonl`.
