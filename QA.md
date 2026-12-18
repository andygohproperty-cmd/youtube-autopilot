# QA gate

Every render waiting for review gets an automatic verdict: **UPLOAD** or **NEEDS CHANGES**, with reasons.
It never uploads. andy still approves every video until he says "automatic" (repo var `REVIEW_FIRST=false`).

## When it runs
`.github/workflows/qa.yml` runs after every render (workflow_run) or by hand (`run_id` of a render).
Report goes to branch `previews` as `<name>-qa.md` / `<name>-qa.json`, next to `<name>.mp4`.

## What it checks (`autopilot/qa.py`)
| Area | How |
|---|---|
| Never-empty screen | 2 fps frames: flat or near-black > 1 s fails |
| Pictures from second 1 | first 1.5 s must not be a plain screen |
| Full-screen pictures | share of time on plain backgrounds (text cards / small cut-outs) |
| Hook + visual cadence | longest hold without a visual change (hook <= 3 s, body <= 8 s) |
| Music under voice | dB gap voice vs bed (stems if saved, else estimated from mix), target 25-30 dB |
| Loudness / dead air | ebur128 (~-14 LUFS), silences > 3 s |
| Length | long-form 11-13 min, Shorts <= 60 s |
| CTA + ending | subscribe nudge (`subscribe_at` / props `cta` / narration), "watch next" close |
| Policy | sources, originality note, AI-disclosure flag, script overlap with our past videos, misleading thumbnail (Claude) |
| Music reuse | tracks booked by another video in `data/music/` |
| Thumbnails | 1280x720, < 2 MB, contrast; logos/politics/honesty via Claude |
| Claude scorecard | 36 frames (red box = unsafe caption zone) + thumbnails + script, 9 scores /10, must-fix list |

Thresholds and andy's taste rules: `data/taste/profile.json`.

## Auto-fix
A failed render gets one try: Claude rewrites only the weak segments of the plan, it goes back in `queue/` as
`<name>-fix1` and re-renders. Pipeline problems (music level, caption position) are reported, not auto-fixed.
Turn off with repo var `QA_AUTOFIX=false`.

## Learning andy's taste
After andy's verdict on a video:
```
python -m autopilot.qa feedback --name <name> --verdict approve|changes --notes "his words"
```
This logs it (`data/taste/owner-log.jsonl`), checks whether QA agreed, and turns his words into new taste rules
that every later QA run enforces. `python -m autopilot.qa status` shows the agreement streak; after
`graduate_after` (10) agreements in a row QA says the channel is ready for automatic mode. andy decides.
