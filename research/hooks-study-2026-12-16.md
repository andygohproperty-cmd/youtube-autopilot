# Hooks, deep round 2 (16 Dec 2026)

**What was done:** watched the first 90 s of **41 videos** (29 long-form, 12 Shorts; business, finance, true crime, history, science, mystery, news) as video, not transcripts. Each one was sampled every 40 ms for cuts, motion, brightness and three sound bands, plus timed captions, plus 3 frame sheets (0-7.5 s at 4 fps, 8-37 s at 1 fps, 38-90 s every 2 s). Then 17 expert teardowns (Paddy Galloway, Jake Thomas, Film Booth, Kallaway, George Blackman, Ames Create's 1,239-video data, YouTube's own Creator Insider) were merged in.

Files: `hook-logs.md` (second-by-second log of every video), `data/` (per-second tables), `sheets/` (frame sheets), `expert-teardowns.md`, this report. Remotion proof: `mcd-hooks.mp4` (3 rewritten McDonald's hooks).

---

## For andy (short)

- **A hook is not the first 5 seconds. It is the first 40-90 seconds**, built as 5-7 beats. Median: title promise said at ~40 s, real story starts at ~65 s.
- **The first 5-7 s must confirm the click**: picture = the thumbnail subject, line 1 = the title's promise in new words. YouTube's own "Intro" number is % still watching at 30 s; aim 65%+.
- **Hold back the answer.** Top videos hide the name or the number for 25-50 s even when the title gives it away (Saddam's name at 49 s, the spy's name at 42 s, "$1 billion" at 88 s).
- **A small strange detail beats a big number.** A cake hiding a pop-up dummy, a broken printer, a stained sneaker, eight milkshake mixers. Big numbers come after, as proof.
- **Cuts are not the secret. Constant motion is.** Half of the top hooks hold their first shot 7-20 s with a moving camera. But something new happens on screen every 0.5-2 s.
- **Shorts are different:** a command, a "you" situation or "This man..." in word 1, a puzzle or question by 4-8 s, the answer in the last 3 s, and the last line runs back into the first.
- **Our old McDonald's hook breaks 4 of these rules** (gives the answer in 10 s, no character, no small detail, list of numbers). Three new versions are rendered in `mcd-hooks.mp4`. My pick: **Hook B (the 1954 scene)**.

---

## 1. Timing (measured, 29 long-form)

| Moment | Median | Range | Notes |
|---|---|---|---|
| First words | 0.3 s | 0-34 s | Only LEMMiNO waits (34 s): works only on a topic people already know |
| First hard cut | ~7 s | 0.2-40 s | Two camps: 11/28 cut within 3 s (montage, stat style); 14/28 hold the first shot 7-20 s with a moving camera (story style) |
| Hard cuts in 0-15 s | 2 | 0-11 | Aperture (11) and Logically Answered (9) are the fast end |
| Visual events (anything new) | every 0.5-2 s | | counts, labels, arrows, camera moves, morphs. Never a frozen frame |
| First "but / however / until" turn | ~14 s | 4-42 s | James Jani holds the hype for 34 s, then "This is not one of those stories." |
| Viewer's question planted | ~25 s | 4-60 s | Usually said out loud ("So what really happened?") or made obvious (who is he meeting?) |
| Title promise said | ~40 s | 17-80 s | Often word for word with the title |
| Story / chapter 1 starts | ~65 s | 17-90 s | Credits, title cards or sponsor sit here, never before 28 s (except Kento Bento) |

Shorts (12): first frame already moving or a text card (4/12 show the title as text on frame 0); subject named by 2 s; problem or claim by 4-7 s; question or puzzle by 4-13 s; twist at 60-75% of length; payoff in the last 3-5 s; 2 of 12 loop the last sentence into the first.

## 2. The hook types that worked (ranked by how often they appear in the strongest videos)

1. **Scene cold open** (10 of 29): date + place card, a named person doing something risky right now, present tense. fern FBI agent, Newsthink CIA spy, Kento Bento x2, Magnates Saddam, HAI Rolex, LEMMiNO MH370. The scene is the most dangerous or strangest moment of the story, told first.
2. **Paradox stack** (8 of 29): scale numbers -> "but" -> the thing that doesn't add up -> withheld secret. Magnates McDonald's/IKEA/WeWork, Moon Adobe, HMW car market, Logically Answered AI.
3. **Character riddle / reversal** (4): describe someone without naming them, or build the myth then break it. Business Casual JP Morgan, Newsthink Karpathy and Bill Gates, James Jani SBF.
4. **"You" moment** (4): an everyday experience in second person, slowed down. Aperture dreams, Business Casual recycling, ModernMBA self-checkout, Kurzgesagt ("You probably think you know human history, but you don't").
5. **Real spectacle** (1, but strongest-looking): let real footage play uncut (RealLifeLore flood CCTV, 20 s with no cut). Only when we own or can license the clip.
6. **Avoid:** logo sting first (Wall Street Millennial), rules/context preamble (Sideprojects, 60 s), sponsor before the hook. Expert data agrees: direct question openings -14%, controversy -30%, visual spectacle +33% (Ames Create, 1,239 videos).

## 3. The beat template (long-form, 45-75 s)

Every strong hook used the same skeleton, whatever the type:

1. **0-5 s Picture + line 1.** The thumbnail subject on screen, already moving. 6-14 words that restate the title's promise in new words. No greeting, no channel name, no "in this video".
2. **5-15 s One strange concrete detail.** Something the viewer can see and didn't expect (styrofoam over the hole, the printer that stopped, 8 mixers for one tiny restaurant).
3. **10-20 s The turn.** "But..." / "Yet..." / "Until..." The fact that breaks the picture. Music change or a hit here.
4. **15-35 s The question.** Say it (or make it unavoidable). One question that the whole video answers.
5. **25-50 s Stakes + withheld answer.** Why it matters (money, death, betrayal), plus what we will not tell you yet ("a deal most people have never heard of").
6. **35-60 s Promise.** The title in words. Optionally 2-3 named loops ("the fraud, the mafia, and the secret").
7. **45-75 s Bridge to chapter 1.** One line, then a title card or chapter card. 3-10 s of breathing room with music is normal here.

## 4. Visuals, text, sound in the hook

- **Motion:** every shot moves (push, drift, parallax, follow). Hard cut count doesn't matter; frozen frames do.
- **One picture per spoken noun** in fast parts (Sideprojects' noun montage: 1 image per object, ~0.6 s each).
- **Labels, not subtitles, for key facts:** date/place cards (Kento Bento "AOMORI / 1936"), name tags beside characters (fern), source boxes on footage (RealLifeLore). Big text only on 1-3 key words.
- **Colour pop:** one thing in colour on a grey/white world (Saddam in red among white silhouettes).
- **Sound:** drone or pulse bed, a hit on every card/label, music drops to near-silence on the key line (fern "Isn't that right, Joe?", James Jani "This is not one of those stories"), then a hit. Spectacle videos run almost no music.
- **Shorts text:** 1-3 word captions changing every 0.4-0.6 s, centre-low; a yellow box on the key word.

## 5. Shorts template (30-60 s)

1. **Word 1:** a command ("Order a bowl"), a "you" situation ("You want to send a note to your crush"), or "This is [person]" / "So, you're Richard Branson in the 1980s". Never "Did you know".
2. **By 4-8 s:** the puzzle or claim with numbers the viewer can check ("1 bottle $1, 5 bottles $7").
3. **Middle:** steps, each a small reward. A twist line at 60-75% ("But there is one flaw").
4. **Last 3 s:** the punchline or the name of the thing. No outro; if possible the last sentence leads back into the first.
- Our rule stands: a channel is Shorts-only or long-form-only.

## 6. Rules for our WRITER / check-plan (to build)

1. Line 1 restates the title promise; banned openers: "In this video", "Today", "Welcome", "Have you ever wondered", logo sting.
2. Beat 2 must be a concrete, visual, specific detail (a thing, not a statistic).
3. A turn word (but / yet / until / however) by 20 s.
4. The central question in words by 35 s.
5. The answer word (the thing the title hints at) is not said in the hook; the main reveal comes after 50% of the video.
6. Title promise said by 60 s; chapter 1 by 90 s.
7. Max 3 numbers in the hook; each number paired with a picture of what it measures.
8. Every 2 s of hook needs a visual event in the plan (motion, label, count, cut).
9. One named person or a labelled example character by 30 s.
10. Music drop or hit planned on the turn line.

## 7. Caveats

- Sound was measured (band energies and onsets), not listened to; bass hits are often music beats, not SFX.
- Auto cut detection misses dissolves and morphs and counts some flashes; counts are within about ±20%.
- Outlier scores (e.g. 23.9x) are views vs that channel's median, from round 1; some newer videos have no score.
- Kento Bento's sponsor-first opening and LEMMiNO's silent 34 s only work for channels with loyal audiences.

## 8. Our McDonald's: three new hooks (rendered)

See `mcd-hooks-scripts.md` for full scripts with timing, and `mcd-hooks.mp4` for the Remotion render (each ~40-50 s, vertical safe, 1080p).

- **A. Paradox receipt** (Magnates/Moon pattern): the $18 Big Mac meal receipt -> McDonald's open letter "we don't set the prices" -> "someone takes a cut of the extra money, and it isn't the cook" -> owners down, company at 46% margin -> a 1950s deal (withheld) -> promise.
- **B. Scene cold open** (fern/Kento Bento pattern, my pick): "San Bernardino, 1954." A 52-year-old milkshake-mixer salesman gets an order for 8 mixers from one tiny restaurant -> he drives out -> 15-cent burgers, a line that never stops -> "he didn't get rich from burgers" (withheld) -> jump cut to today's $18 meal -> question.
- **C. Follow your dollar** (Neo plastic / Business Casual pattern): "You hand over $5.29 for a Big Mac." The coin rolls and splits; part goes to the owner, part to wages, part slides out of frame to "someone you've never met" -> who? -> 46% vs owners' falling profits -> promise.
