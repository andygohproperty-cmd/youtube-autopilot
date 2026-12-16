"""Audio mix: narration + ducked music bed + sound effects, all built in numpy.

Sound effects come from assets/sfx (licence-checked Pixabay samples, see kit_fx and SFX_PLAN), with the
older synthesised set as a fallback. Music: tracks no earlier video used, from assets/music/<mood>/*.mp3 or the
Pixabay pool (assets/music/pixabay.json, none Content ID registered); generated music only if all are used up.
"""
import json
import os
import random
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from .config import ASSETS_DIR

SR = 48000


def _load(path: Path) -> np.ndarray:
    """Any audio file as mono float32 at SR."""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0


def _fade(x: np.ndarray, fin: float, fout: float) -> np.ndarray:
    x = x.copy()
    a, b = int(fin * SR), int(fout * SR)
    if a:
        x[:a] *= np.linspace(0, 1, min(a, len(x)))[: len(x[:a])]
    if b:
        x[-b:] *= np.linspace(1, 0, min(b, len(x)))[-len(x[-b:]):]
    return x


# --- sound effects ---------------------------------------------------------------

def whoosh(length: float = 0.55) -> np.ndarray:
    n = int(length * SR)
    noise = np.random.default_rng(1).standard_normal(n).astype(np.float32)
    # Sweep a one-pole low-pass up then down for the "air rushing past" feel.
    cutoff = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    alpha = 0.02 + 0.5 * cutoff
    out = np.empty(n, dtype=np.float32)
    y = 0.0
    for i in range(n):
        y += alpha[i] * (noise[i] - y)
        out[i] = y
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return (out * env / (np.abs(out).max() + 1e-9) * 0.5).astype(np.float32)


def pop(length: float = 0.12) -> np.ndarray:
    t = np.arange(int(length * SR)) / SR
    freq = 900 * np.exp(-t * 25) + 300
    tone = np.sin(2 * np.pi * np.cumsum(freq) / SR)
    return (tone * np.exp(-t * 40) * 0.45).astype(np.float32)


def impact(length: float = 1.2) -> np.ndarray:
    t = np.arange(int(length * SR)) / SR
    freq = 70 * np.exp(-t * 3) + 38
    boom = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 3.5)
    click = np.random.default_rng(2).standard_normal(len(t)) * np.exp(-t * 60) * 0.3
    return ((boom + click) * 0.7).astype(np.float32)


def riser(length: float = 1.6) -> np.ndarray:
    t = np.arange(int(length * SR)) / SR
    freq = 200 * (8 ** (t / length))
    tone = np.sin(2 * np.pi * np.cumsum(freq) / SR) * 0.3
    noise = np.random.default_rng(3).standard_normal(len(t)) * 0.15
    return ((tone + noise) * (t / length) ** 2 * 0.5).astype(np.float32)


def flick(length: float = 0.05) -> np.ndarray:
    """A page riffling past: a tiny bright noise burst."""
    n = int(length * SR)
    noise = np.random.default_rng(4).standard_normal(n).astype(np.float32)
    noise = np.diff(noise, prepend=0.0)          # brighter, papery
    return (noise * np.exp(-np.arange(n) / SR * 90) * 0.18).astype(np.float32)


def thud(length: float = 0.45) -> np.ndarray:
    """A rubber stamp hitting the desk: a short low knock plus a papery slap."""
    t = np.arange(int(length * SR)) / SR
    knock = np.sin(2 * np.pi * np.cumsum(110 * np.exp(-t * 8) + 55) / SR) * np.exp(-t * 14)
    slap = np.random.default_rng(5).standard_normal(len(t)) * np.exp(-t * 45) * 0.35
    return ((knock + slap) * 0.5).astype(np.float32)


def paper(length: float = 0.3) -> np.ndarray:
    """A sheet of paper sliding onto the desk: soft band-passed noise."""
    n = int(length * SR)
    noise = np.random.default_rng(6).standard_normal(n).astype(np.float32)
    hp = np.diff(noise, prepend=0.0)
    lp = np.convolve(hp, np.ones(6) / 6, mode="same")
    env = np.sin(np.linspace(0, np.pi, n)) ** 0.8 * np.linspace(1, 0.4, n)
    return (lp * env / (np.abs(lp).max() + 1e-9) * 0.22).astype(np.float32)


def drop(length: float = 0.2) -> np.ndarray:
    """A photo landing on the desk: a soft low tap with a flick on top."""
    t = np.arange(int(length * SR)) / SR
    tap = np.sin(2 * np.pi * 160 * t) * np.exp(-t * 35) * 0.45
    f = flick()
    tap[: len(f)] += f * 0.5
    return (tap * 0.7).astype(np.float32)


def tick(length: float = 1.2) -> np.ndarray:
    """A counter rolling up: clicks that slow down."""
    n = int(length * SR)
    out = np.zeros(n, dtype=np.float32)
    k = 0.0
    while k < length * 0.95:
        i = int(k * SR)
        c = np.random.default_rng(int(k * 1000)).standard_normal(160).astype(np.float32) * np.exp(-np.arange(160) / 25)
        out[i:i + 160] += c[: n - i] * 0.12
        k += 0.035 + (k / length) ** 2 * 0.15
    return out


def swell(length: float = 1.74) -> np.ndarray:
    """Cinematic build into the flip-book title (andy 2026-12-16: "a more cinematic music entry"):
    a sub drone and a reversed-cymbal swell that peak at the end."""
    t = np.arange(int(length * SR)) / SR
    k = t / length
    drone = (np.sin(2 * np.pi * 41 * t) + 0.5 * np.sin(2 * np.pi * 61.5 * t)) * k ** 2.2 * 0.35
    air = np.diff(np.random.default_rng(7).standard_normal(len(t)), prepend=0.0) * np.clip((t - 0.4) / (length - 0.4), 0, 1) ** 3 * 0.18
    return np.tanh((drone + air) * 1.3).astype(np.float32) / 1.3


def braam(length: float = 4.0) -> np.ndarray:
    """The hit when the channel name lands: detuned low saws + sub boom, long tail."""
    t = np.arange(int(length * SR)) / SR
    saw = sum(a * (2 * ((f * t) % 1.0) - 1) for f, a in ((55, 1.0), (55.6, 0.8), (110, 0.6), (82.4, 0.5), (164.8, 0.25)))
    y, out = 0.0, np.empty(len(t), dtype=np.float32)
    for i, v in enumerate(saw):      # one-pole low-pass: dark, cinematic
        y += 0.06 * (v - y)
        out[i] = y
    out *= (1 - np.exp(-t * 60)) * np.exp(-t * 0.9) * 0.32
    boom = np.sin(2 * np.pi * np.cumsum(60 * np.exp(-t * 4) + 32) / SR) * np.exp(-t * 2.2) * 0.7
    click = np.random.default_rng(8).standard_normal(len(t)) * np.exp(-t * 80) * 0.2
    return (np.tanh((out + boom + click) * 1.3) / 1.3).astype(np.float32)


SFX = {"whoosh": whoosh, "swell": swell, "braam": braam, "flick": flick, "pop": pop, "impact": impact, "riser": riser,
       "swish": lambda: whoosh(0.35) * 0.45,   # soft, for ordinary scene changes
       "thud": thud, "paper": paper, "drop": drop, "tick": tick,
       "rise": lambda: whoosh(0.3) * 0.55, "cash": pop}     # evidence desk (remotion/src/scenes/desk.tsx)


# --- sample-based effects (deep study 2026-12-16, research/deep-round-2/sfx) ---------------
#
# What the measured channels and editor tutorials agree on, as rules:
#  * one sound per visual event, literal to what moves (paper for paper, shutter for a photo, cash for a price);
#  * the sample's PEAK lands on the visual's peak frame (risers/swells end exactly on their hit);
#  * big moments are layered low + mid (boom + sub drop, stamp + low knock); small ones are one quiet layer;
#  * whooshes ~10-16 dB under the voice, small UI/paper sounds ~16-20 dB under, hits up to voice level in gaps;
#  * effects under speech sit lower than effects in pauses; the hook is a little louder and denser than the body;
#  * never the same sample twice in a row (variants + +-1 semitone + +-1 dB jitter), and no pile-ups:
#    small sounds keep 0.45 s apart.

# event -> layers: (family, dB vs voice loudness, minor?). Families are folders of assets/sfx.
SFX_PLAN = {
    "impact": [("impact_boom", -4.0, False), ("sub_drop", -12.0, False)],
    "braam":  [("bass_boom", -3.0, False), ("impact_boom", -10.0, False)],
    "thud":   [("stamp", -5.0, False), ("impact_boom", -15.0, False)],
    "whoosh": [("whoosh", -9.0, False)],
    "swish":  [("swoosh_soft", -15.0, True)],
    "rise":   [("swipe_ui", -17.0, True)],
    "swell":  [("reverse_swell", -7.0, False)],
    "riser":  [("riser", -9.0, False)],
    "paper":  [("paper", -14.0, True)],
    "flick":  [("paper", -19.0, False)],
    "drop":   [("camera", -18.0, True)],
    "pop":    [("pop", -17.0, True)],
    "cash":   [("cash", -15.0, True)],
    "coin":   [("coin", -16.0, True)],
    "tick":   [("typing", -21.0, False)],
    "click":  [("click", -18.0, True)],
    "ding":   [("notification", -17.0, True)],
    "glitch": [("glitch", -14.0, False)],
    "gasp":   [("crowd_gasp", -16.0, False)],
}
SFX_LEN = {"tick": 1.2, "flick": 0.3}          # sounds cut to the visual's length
SFX_LANDS = {"swell": 1.74}                    # cue = where the build starts; its peak lands this much later
UNDER_SPEECH_DB = -3.0
HOOK_DB = 2.0
MINOR_GAP = 0.45
BIG = ("impact", "braam", "thud")
HIT_PEAK = 0.8                                 # no single layer peaks over the voice (0.85)


def _kit() -> dict[str, list[dict]]:
    f = ASSETS_DIR / "sfx" / "index.json"
    if not f.exists():
        return {}
    fams: dict[str, list[dict]] = {}
    for s in json.loads(f.read_text())["sounds"]:
        if s.get("use", True):
            fams.setdefault(s["family"], []).append(s)
    return fams


def _loudness(x: np.ndarray) -> float:
    """Mean K-weighted loudness (LUFS-ish) of a mono signal's loud part."""
    from scipy.signal import lfilter
    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585], x)
    y = lfilter([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621], y)
    w = int(0.4 * SR)
    p = np.convolve(y ** 2, np.ones(w) / w, mode="valid")[::SR // 10] if len(y) > w else np.array([np.mean(y ** 2)])
    loud = p[p > p.max() * 0.01]
    return float(-0.691 + 10 * np.log10(np.mean(loud) + 1e-12))


def kit_fx(cues: list[tuple[float, str]], n: int, voice: np.ndarray, weight: np.ndarray,
           hook_end: float, seed: str) -> np.ndarray | None:
    """Stereo effects track from assets/sfx following SFX_PLAN; None when the kit is missing."""
    fams = _kit()
    if not fams:
        return None
    rng = random.Random(seed)
    voice_lufs = _loudness(voice[weight > 0.5]) if (weight > 0.5).any() else -20.0
    # levels are set against the voice's momentary max (~3 dB over its mean loudness)
    out = np.zeros((n, 2), dtype=np.float32)
    last_pick: dict[str, str] = {}
    last_minor = -9.0
    cache: dict[str, np.ndarray] = {}
    for t, name in sorted(cues):
        plan = SFX_PLAN.get(name)
        if not plan:
            continue
        if all(minor for _, _, minor in plan):
            if t - last_minor < MINOR_GAP:
                continue                                # no pile-ups of small sounds
            last_minor = t
        talking = weight[min(n - 1, max(0, int(t * SR)))] > 0.5
        for fam, db, _ in plan:
            pool = fams.get(fam) or []
            if not pool:
                continue
            choices = [s for s in pool if s["file"] != last_pick.get(fam)] or pool
            s = rng.choice(choices)
            last_pick[fam] = s["file"]
            if s["file"] not in cache:
                cache[s["file"]] = _load_stereo(ASSETS_DIR / "sfx" / s["file"])
            x = cache[s["file"]]
            semis = rng.uniform(-1, 1) if fam not in ("notification", "ding", "cash", "coin") else 0.0
            if abs(semis) > 0.05:                       # resample = pitch + speed, like a tape
                k = 2 ** (semis / 12)
                idx = np.arange(0, len(x) - 1, k)
                x = np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in (0, 1)], axis=1).astype(np.float32)
            else:
                k = 1.0
            peak = s["peak"] / k
            if name in SFX_LEN:
                m = int(SFX_LEN[name] * SR)
                x = x[:m].copy()
                f = min(len(x), int(0.15 * SR))
                x[-f:] *= np.linspace(1, 0, f)[:, None]
                peak = 0.0
            g_db = db + rng.uniform(-1, 1)
            if talking and name not in BIG:
                g_db += UNDER_SPEECH_DB
            if t < hook_end and name not in BIG:
                g_db += HOOK_DB
            gain = 10 ** ((voice_lufs + 3.0 + g_db + 14.0) / 20)      # kit files sit at -14 momentary max
            gain = min(gain, HIT_PEAK / (float(np.abs(x).max()) + 1e-9))
            pan = rng.uniform(-0.35, 0.35) if fam in ("whoosh", "swoosh_soft", "swipe_ui") else rng.uniform(-0.1, 0.1)
            lr = np.array([np.sqrt(0.5 - pan / 2), np.sqrt(0.5 + pan / 2)], dtype=np.float32) * np.sqrt(2)
            at = t
            if name in SFX_LANDS:                       # a build peaks on the next big hit, if there is one
                hits = [c for c, nm in cues if nm in ("braam", "impact") and t < c < t + 6]
                at = min(hits) if hits else t + SFX_LANDS[name]
            i = int((at - peak) * SR)
            if i < 0:
                x, i = x[-i:], 0
            x = x[: n - i]
            out[i:i + len(x)] += x * gain * lr
    return out


def legacy_fx(cues: list[tuple[float, str]], n: int) -> np.ndarray:
    """The synthesised effects this pipeline used before the sample kit (mono)."""
    fx = np.zeros(n, dtype=np.float32)
    for t, name in cues:
        if name not in SFX:
            continue
        s = SFX[name]()
        i = int(max(0.0, t) * SR)
        s = s[: n - i]
        fx[i:i + len(s)] += s * 0.6
    return fx


# --- music -----------------------------------------------------------------------

TRACKS_PER_VIDEO = 2      # alternated chapter by chapter; never used by another video


def pixabay_pool(prefer: str) -> list[dict]:
    """Pixabay tracks listed in assets/music/pixabay.json for this mood (none of them Content ID registered)."""
    import json
    f = ASSETS_DIR / "music" / "pixabay.json"
    if not f.exists():
        return []
    pool = json.loads(f.read_text())
    return pool.get(prefer) or [t for k, v in pool.items() if not k.startswith("_") for t in v]


def music_credit(stem: str) -> str | None:
    """Description credit for a Pixabay track ("pixabay-<id>")."""
    if not stem.startswith("pixabay-"):
        return None
    import json
    f = ASSETS_DIR / "music" / "pixabay.json"
    pool = json.loads(f.read_text()) if f.exists() else {}
    for k, v in pool.items():
        for t in v if not k.startswith("_") else []:
            if f"pixabay-{t['id']}" == stem:
                return f"{t['name']} by {t['by']} (Pixabay)"
    from .musicplan import credit, load_index
    for t in load_index():
        if f"pixabay-{t['id']}" == stem:
            return credit(t)
    return None


def _fetch_pixabay(t: dict) -> Path | None:
    import urllib.request
    dest = ASSETS_DIR / "music" / ".cache" / f"pixabay-{t['id']}.mp3"
    if dest.exists() and dest.stat().st_size > 100_000:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(t["url"], headers={"User-Agent": "Mozilla/5.0", "Referer": "https://pixabay.com/"})
        with urllib.request.urlopen(req, timeout=60) as r:
            dest.write_bytes(r.read())
        return dest
    except Exception as e:      # noqa: BLE001
        print(f"pixabay track {t['id']} download failed: {e}")
        return None


def music_tracks(prefer: str, avoid: set[str] = frozenset(), n: int = TRACKS_PER_VIDEO) -> list[Path]:
    """Up to `n` tracks no earlier video used (andy 2026-12-15: every video gets different music):
    MP3s in assets/music/<mood>/, then the Pixabay pool. Empty when every track is used up."""
    base = ASSETS_DIR / "music"
    local = sorted((base / prefer).glob("*.mp3")) if prefer else []
    fresh = [p for p in local if p.stem not in avoid]
    random.shuffle(fresh)
    pool = [t for t in pixabay_pool(prefer) if f"pixabay-{t['id']}" not in avoid]
    random.shuffle(pool)
    for t in pool:
        if len(fresh) >= n:
            break
        got = _fetch_pixabay(t)
        if got:
            fresh.append(got)
    if len(pool) < 6:
        print(f"WARNING: only {len(pool)} unused Pixabay tracks left for {prefer!r}; add more to assets/music/pixabay.json")
    return fresh[:n]


def _generated(seconds: float, mood: str, seed: int, style: dict) -> np.ndarray:
    from . import musicgen
    raw = musicgen.section(seconds, mood or "documentary", seed, style)
    x = np.linspace(0, len(raw) - 1, int(len(raw) * SR / musicgen.SR))
    return np.interp(x, np.arange(len(raw)), raw).astype(np.float32)


def music_bed(total: float, sections: list[float], prefer: str,
              avoid: set[str] = frozenset()) -> tuple[np.ndarray, list[str]]:
    """One piece of music per section (chapter), crossfaded; returns audio and the music used: licensed
    track names, or "gen:<signature>" for original generated music.

    Uses tracks from assets/music when present (ones in `avoid`, used by recent videos, last), otherwise
    original generated music in a style no recent video used."""
    from . import musicgen

    tracks = music_tracks(prefer, avoid)
    style = None
    if not tracks:
        rng = np.random.default_rng()
        for _ in range(200):
            style = musicgen.pick_style(prefer or "documentary", rng)
            if f"gen:{style['signature']}" not in avoid:
                break
    n = int(total * SR)
    bed = np.zeros(n, dtype=np.float32)
    used: list[str] = []
    seed = random.randint(0, 10_000)
    bounds = [0.0, *sections, total]
    for k, (a, b) in enumerate(zip(bounds, bounds[1:])):
        if b - a < 0.5:
            continue
        need = int((b - a + 1.5) * SR)
        if tracks:
            track = tracks[k % len(tracks)]
            audio = _load(track)
            used.append(track.stem)
        else:
            audio = _generated(b - a + 1.5, prefer, seed + k, style)
        audio = audio / (_rms(audio) + 1e-9) * 0.1        # equal loudness across sections
        start = random.randint(0, len(audio) - need) if len(audio) > need else 0
        piece = np.resize(audio[start:], need) if len(audio) - start < need else audio[start:start + need]
        piece = _fade(piece, 1.0 if k else 0.3, 1.5)
        i = int(a * SR)
        piece = piece[: n - i]
        bed[i:i + len(piece)] += piece
    if style:
        used.append(f"gen:{style['signature']}")
    return bed, sorted(set(used))


# --- planned music (musicplan.py) ---------------------------------------------------

def _load_stereo(path: Path) -> np.ndarray:
    """Any audio file as (samples, 2) float32 at SR: music keeps its stereo width."""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "2", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def _ramp(x: np.ndarray, fin: float, fout: float) -> np.ndarray:
    a, b = min(int(fin * SR), len(x)), min(int(fout * SR), len(x))
    if a:
        x[:a] *= np.linspace(0, 1, a)[:, None]
    if b:
        x[-b:] *= np.linspace(1, 0, b)[:, None]
    return x


def planned_bed(cues: list, total: float) -> tuple[np.ndarray, list[str]]:
    """Render musicplan cues: each track at equal loudness, cut where the plan says (downbeats, section
    starts), hard in, faded out at chapter seams, looped back to a section start only if it runs out."""
    from .musicplan import stem
    n = int(total * SR)
    bed = np.zeros((n, 2), dtype=np.float32)
    used: list[str] = []
    for c in cues:
        path = _fetch_pixabay({"id": c.track["id"], "url": c.track["url"]})
        if path is None:
            continue
        audio = _load_stereo(path)
        body = audio[int(len(audio) * 0.2): int(len(audio) * 0.8)]
        audio *= 0.1 / (float(np.sqrt(np.mean(body ** 2))) + 1e-9)        # equal loudness across tracks
        need = int((c.end - c.at) * SR)
        piece = audio[int(c.src * SR):]
        jump = int((c.loops[0] if c.loops else 0.0) * SR)
        xf = int(0.03 * SR)
        while len(piece) < need and len(audio) - jump > xf * 2:       # loop on a section start
            nxt = audio[jump:].copy()
            nxt[:xf] *= np.linspace(0, 1, xf)[:, None]
            piece[-xf:] *= np.linspace(1, 0, xf)[:, None]
            piece = np.concatenate([piece[:-xf], piece[-xf:] + nxt[:xf], nxt[xf:]])
        piece = _ramp(piece[:need].copy(), c.fade_in, c.fade_out) * (10 ** (c.gain_db / 20))
        i = int(c.at * SR)
        piece = piece[: n - i]
        bed[i:i + len(piece)] += piece
        used.append(stem(c.track))
    return bed, used


def _duck_gains(voice: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
    """Per-sample music gain and speech weight: down fast when the narrator talks (80 ms), back up slowly
    in pauses (400 ms), and held through gaps under 0.3 s so the bed doesn't pump between words."""
    hop = SR // 100                                     # 10 ms control rate
    frames = n // hop + 1
    v = np.zeros(frames * hop, dtype=np.float32)
    v[: len(voice)] = voice[: frames * hop]
    env = np.sqrt((v.reshape(frames, hop) ** 2).mean(axis=1))
    talk = env > 0.02
    hold = 30
    held = talk.copy()
    for k in range(1, hold + 1):
        held[k:] |= talk[:-k]
    target = held.astype(np.float32)
    w = np.zeros(frames, dtype=np.float32)
    a_dn, a_up = 1 - np.exp(-1 / 8), 1 - np.exp(-1 / 40)    # 80 ms attack, 400 ms release
    cur = 0.0
    for k in range(frames):
        t = target[k]
        cur += (t - cur) * (a_dn if t > cur else a_up)
        w[k] = cur
    weight = np.repeat(w, hop)[:n]
    return weight, env


# --- mix -------------------------------------------------------------------------

BODY_UNDER_VOICE_DB = -19.0   # music under speech vs the voice's speech RMS (refs: ~25-27 dB peak-to-bed gap)
GAP_LIFT_DB = 6.0             # how far the bed comes back up in pauses and chapter cards
MID_DIP_DB = 3.0              # extra cut of the music's 300 Hz-4 kHz band while the narrator talks


def mix(narration: Path, cues: list[tuple[float, str]], sections: list[float], prefer: str,
        dest: Path, music_level: float = 0.25, avoid: set[str] = frozenset(),
        blocks: list[tuple[float, str]] | None = None, seed: str = "") -> list[str]:
    """Write the final stereo mix; returns the music used (see music_bed / planned_bed).

    With `blocks` ([(start, mood)] for the hook and each chapter) and a measured library
    (assets/music/index.json), music follows musicplan.py: a new track per chapter, seams with a short
    silence, the last track back-timed to end the video. Otherwise the older one-track-per-section bed."""
    voice = _load(narration)
    total = len(voice) / SR + 1.0
    n = int(total * SR)
    out_voice = np.zeros(n, dtype=np.float32)
    out_voice[: len(voice)] = voice / (np.abs(voice).max() + 1e-9) * 0.85

    planned = []
    if blocks:
        from . import musicplan
        planned = musicplan.plan(blocks, total, set(avoid), seed)
        if planned:
            (dest.parent / "music-plan.json").write_text(json.dumps(musicplan.describe(planned), indent=1))
    if planned:
        bed, used = planned_bed(planned, total)
        weight, _ = _duck_gains(out_voice, n)
        spoken = out_voice[weight > 0.5]
        voice_rms = float(np.sqrt(np.mean(spoken ** 2))) if spoken.size else 0.1
        # Bed level: the body's music (no hook boost) sits BODY_UNDER_VOICE_DB under speech.
        body = bed[int(blocks[1][0] * SR):] if len(blocks) > 1 else bed
        body = body[np.abs(body).max(axis=1) > 1e-4]
        bed_rms = float(np.sqrt(np.mean(body ** 2))) if body.size else 0.1
        under = voice_rms / (bed_rms + 1e-9) * 10 ** (BODY_UNDER_VOICE_DB / 20)
        g = under * (1 + (10 ** (GAP_LIFT_DB / 20) - 1) * (1 - weight))
        from scipy.signal import butter, sosfiltfilt
        sos = butter(2, [300, 4000], btype="bandpass", fs=SR, output="sos")
        mid = sosfiltfilt(sos, bed, axis=0).astype(np.float32)
        dip = 1 - 10 ** (-MID_DIP_DB / 20)
        bed = (bed - mid * (dip * weight)[:, None]) * g[:, None]
    else:
        mono, used = music_bed(total, sections, prefer, avoid)
        win = int(0.05 * SR)
        env = np.sqrt(np.convolve(out_voice ** 2, np.ones(win) / win, mode="same"))
        talking = (env > 0.02).astype(np.float32)
        smooth = int(0.25 * SR)
        talking = np.convolve(talking, np.ones(smooth) / smooth, mode="same")
        spoken = out_voice[talking > 0.5]
        voice_rms = float(np.sqrt(np.mean(spoken ** 2))) if spoken.size else 0.1
        bed_rms = float(np.sqrt(np.mean(mono ** 2))) + 1e-9
        mono *= (voice_rms / bed_rms) * music_level * (1.0 - 0.7 * np.clip(talking, 0, 1))
        bed = np.stack([mono, mono], axis=1)

    hook_end = blocks[1][0] if blocks and len(blocks) > 1 else 30.0
    weight, _ = _duck_gains(out_voice, n)
    fx = kit_fx(cues, n, out_voice, weight, hook_end, seed or "fx")
    if fx is None:                                  # no assets/sfx: the older synthesised set
        fx = np.repeat(legacy_fx(cues, n)[:, None], 2, axis=1)

    stems = os.environ.get("SFX_STEMS")
    if stems:                                       # A/B listening: same voice and music, old vs new effects
        d = Path(stems)
        d.mkdir(parents=True, exist_ok=True)
        sf.write(d / "voice.flac", out_voice, SR)
        sf.write(d / "music.flac", bed, SR)
        sf.write(d / "fx.flac", fx, SR)
        sf.write(d / "fx-legacy.flac", legacy_fx(cues, n), SR)
        (d / "cues.json").write_text(json.dumps([[round(t, 3), name] for t, name in cues]))

    master = bed + out_voice[:, None] + fx
    peak = np.abs(master).max()
    if peak > 0.98:
        master *= 0.98 / peak
    sf.write(dest, master, SR)
    loudnorm(dest)
    return sorted(set(used))


def loudnorm(path: Path, target: float = -14.0) -> None:
    """Two-pass FFmpeg loudness normalisation to YouTube's -14 LUFS (true peak -1.5 dB), in place."""
    import json

    f = f"loudnorm=I={target}:TP=-1.5:LRA=11"
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f + ":print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True, check=True)
        m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
        tmp = path.with_name(path.stem + "-ln" + path.suffix)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(path), "-af",
                        f"{f}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                        f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
                        "-ar", str(SR), str(tmp)], check=True)
        tmp.replace(path)
    except (subprocess.CalledProcessError, OSError, ValueError, KeyError) as e:
        print(f"loudness normalisation skipped: {e}")
