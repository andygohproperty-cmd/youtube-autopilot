"""Per-chapter music plan, the way documentary editors score a video (deep music study, 2026-12-16).

What the measured top faceless videos do, and what this module copies:
- A new piece of music for every chapter (refs change music every ~45-90 s; fern ~40 s, HMW ~35 s,
  Magnates every chapter). Never one bed for the whole video.
- The mood follows the story: tension for the cold open, light/curious for the set-up, driving for the
  mechanism, dark for the consequences, a build for the verdict.
- One thing stays the same as a theme: the tempo band (all tracks within ~12 %, half/double time counts).
- Chapter seams: the old track fades for ~2 s, ~0.5 s of silence, then the new track starts hard on a
  downbeat with the chapter card's hit (Magnates, Logically Answered).
- Tracks are cut on their own structure: start at a section start or downbeat, never mid-phrase; the
  last track is back-timed so its real ending lands on the video's last second.
- Each track is used by one video only, ever (andy 2026-12-15).

Tracks come from assets/music/index.json (tools/music_index.py), each with tempo, downbeats, sections,
energy per second and ending type.
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, field

from .config import ASSETS_DIR

INDEX = ASSETS_DIR / "music" / "index.json"

# Mood arc for long explainers when the plan gives none: hook, then chapters in order; the last chapter
# (verdict) gets a build. Each mood falls back to its neighbours when its pool runs out.
HOOK_MOOD = "tension_pulse"
CHAPTER_ARC = ["curious_light", "groove_beat", "dark_ambient", "tension_pulse", "curious_light", "groove_beat"]
FINAL_MOOD = "cinematic_build"
FALLBACK = {
    "tension_pulse": ["dark_ambient", "synth_retro"],
    "dark_ambient": ["tension_pulse", "synth_retro"],
    "curious_light": ["lofi_beat", "uplift_corporate", "groove_beat"],
    "groove_beat": ["hiphop_trap", "synth_retro", "lofi_beat", "curious_light"],
    "hiphop_trap": ["groove_beat", "lofi_beat"],
    "lofi_beat": ["curious_light", "groove_beat"],
    "synth_retro": ["groove_beat", "tension_pulse"],
    "uplift_corporate": ["cinematic_build", "curious_light"],
    "cinematic_build": ["uplift_corporate", "emotional_piano", "dark_ambient", "curious_light"],
    "emotional_piano": ["cinematic_build", "dark_ambient"],
    "quirky": ["curious_light", "lofi_beat"],
}

SEAM_FADE = 2.0       # old track fades out over this long ...
SEAM_GAP = 0.5        # ... and stops this long before the chapter starts
HOOK_BOOST_DB = 7.0   # refs ~3-5 dB; andy (18 Dec) wants the hook music clearly heard


@dataclass
class Cue:
    """One stretch of one track on the timeline."""
    track: dict
    at: float            # timeline start (s)
    end: float           # timeline end (s)
    src: float           # where in the track it starts (s)
    fade_in: float = 0.03
    fade_out: float = 0.0
    gain_db: float = 0.0
    loops: list[float] = field(default_factory=list)   # src times jumped back to when the track runs out


def load_index() -> list[dict]:
    if not INDEX.exists():
        return []
    return json.loads(INDEX.read_text()).get("tracks", [])


def stem(t: dict) -> str:
    return f"pixabay-{t['id']}"


def credit(t: dict) -> str:
    return f"{t.get('name') or ('Track ' + str(t['id']))} by {t['by']} (Pixabay)"


def chapter_moods(n_chapters: int) -> list[str]:
    """Default mood for the hook (index 0) and each chapter after it."""
    if n_chapters <= 0:
        return [HOOK_MOOD]
    body = [CHAPTER_ARC[i % len(CHAPTER_ARC)] for i in range(n_chapters - 1)] + [FINAL_MOOD]
    return [HOOK_MOOD] + body


def _family(t: dict) -> str:
    """Same artist + near-identical length and tempo = alternate versions of one piece."""
    return f"{t['by']}|{round(t['dur'] / 6)}|{round(t['bpm'] / 4)}"


def _tempo_ratio(a: float, b: float) -> float:
    """How far two tempos are apart (0 = same), counting half and double time as the same."""
    return min(abs(a * k - b) / b for k in (0.5, 1.0, 2.0))


def _snap(times: list[float], t: float) -> float:
    return min(times, key=lambda x: abs(x - t)) if times else t


def _start_point(t: dict, length: float, hook: bool) -> float:
    """Where in the track this stretch starts: a section start after the intro (the hook starts where
    the track is already moving), late enough that it does not run out if possible."""
    secs = [s for s in [0.0, *t["sections"]] if s <= t["dur"] - 8]
    fits = [s for s in secs if t["dur"] - s >= length]
    if hook:
        moving = [s for s in fits if s >= t["intro_end"] - 1]
        if moving:
            return moving[0]
    if fits:
        return fits[0]
    return secs[0] if secs else 0.0


def pick(index: list[dict], mood: str, used: set[str], families: set[str], length: float,
         theme_bpm: float | None, rng: random.Random) -> dict | None:
    """The best unused track for a mood: long enough, in the video's tempo band, not busy in the
    voice band; falls back to neighbouring moods."""
    for m in [mood, *FALLBACK.get(mood, [])]:
        cands = [t for t in index if (m == "*" or t["mood"] == m) and stem(t) not in used and _family(t) not in families
                 and not t.get("voice_clash")]
        if not cands:
            continue

        def score(t: dict) -> float:
            s = rng.random() * 0.6
            s += 1.0 if t["dur"] >= length + 10 else t["dur"] / (length + 10)
            if theme_bpm:
                s -= 4.0 * max(0.0, _tempo_ratio(t["bpm"], theme_bpm) - 0.06)
            s -= 2.0 * max(0.0, t["voice_share"] - 0.45)
            return s
        return max(cands, key=score)
    if mood != "*":                       # every neighbour used up: any unused track at all
        return pick(index, "*", used, families, length, theme_bpm, rng) if any(
            stem(t) not in used for t in index) else None
    return None


def plan(blocks: list[tuple[float, str]], total: float, avoid: set[str], seed: str = "",
         index: list[dict] | None = None) -> list[Cue]:
    """Cues for the whole video. `blocks` = [(start time, mood)] for the hook and each chapter, in order;
    music runs from the first block's start to `total`. `seed` (the video title) keeps a re-render of the
    same video on the same tracks."""
    index = load_index() if index is None else index
    if not index or not blocks:
        return []
    rng = random.Random(int(hashlib.sha1(seed.encode()).hexdigest()[:8], 16) if seed else None)
    used, families = set(avoid), set()
    theme: float | None = None
    cues: list[Cue] = []
    for k, (start, mood) in enumerate(blocks):
        end = blocks[k + 1][0] if k + 1 < len(blocks) else total
        last = k + 1 == len(blocks)
        play_end = end if last else end - SEAM_GAP
        length = play_end - start
        if length < 3:
            continue
        t = pick(index, mood, used, families, length, theme, rng)
        if t is None:
            print(f"music: no unused track left for {mood!r}; add more to the pool (tools/music_index.py)")
            continue
        used.add(stem(t))
        families.add(_family(t))
        theme = theme or t["bpm"]
        if last and t["dur"] >= length:
            src = _snap(t["downbeats"] or [0.0], t["dur"] - length)   # back-timed: its ending ends the video
            src = max(0.0, min(src, t["dur"] - length))
        else:
            src = _snap(t["downbeats"] or [0.0], _start_point(t, length, hook=k == 0))
        loops = []
        if t["dur"] - src < length:      # too short: jump back to a section start, on the beat
            secs = [s for s in t["sections"] if s < t["dur"] - 20] or [0.0]
            loops = [secs[len(secs) // 2]]
        cue = Cue(track=t, at=start, end=play_end, src=src, loops=loops,
                  fade_in=0.03,                                   # hard in on the downbeat
                  fade_out=(0.0 if (last and t["ending"] == "stop" and not loops) else
                            2.5 if last else SEAM_FADE),
                  gain_db=HOOK_BOOST_DB if k == 0 else 0.0)
        cues.append(cue)
    return cues


def describe(cues: list[Cue]) -> list[dict]:
    """Plain record of the plan (written next to the render for review)."""
    return [{"at": round(c.at, 2), "end": round(c.end, 2), "track": stem(c.track), "mood": c.track["mood"],
             "name": c.track.get("name"), "by": c.track["by"], "bpm": c.track["bpm"], "src": round(c.src, 2),
             "fade_out": c.fade_out, "gain_db": c.gain_db, "loops": c.loops} for c in cues]
