"""Automatic QA gate: checks a rendered video and says "upload" or "needs changes", with reasons.

  python -m autopilot.qa check review/<name>                 # writes review/<name>/qa.json + qa.md
  python -m autopilot.qa check review/<name> --no-claude     # measured checks only (no API call)
  python -m autopilot.qa feedback --name <name> --verdict approve|changes --notes "music too loud"
  python -m autopilot.qa status                              # QA vs owner agreement per channel

It never uploads. Until the owner says "automatic" (repo var REVIEW_FIRST=false) every video still waits for
his OK; the QA verdict rides along with the preview so the review is quick. Each owner verdict is logged
(data/taste/) and turned into taste rules the next QA run applies, and once QA has agreed with the owner on
enough videos in a row it says the channel is ready for automatic mode (the owner still decides).

A render dir holds upload.json, plan.json, the video and thumbnail(s); remotion-props.json when it has one.
"""
import argparse
import base64
import io
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import taste
from .config import DATA_DIR, load_channel

FAIL, WARN, PASS = "fail", "warn", "pass"


@dataclass
class Check:
    id: str
    status: str          # pass / warn / fail
    detail: str
    fix: str = ""        # what the pipeline (or a person) should change
    autofix: str = ""    # machine-applied fix code, see autofix()
    at: list = field(default_factory=list)   # timestamps (s) worth looking at


# ---------------------------------------------------------------- media reading

def _ffprobe(path: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def _frames(path: Path, fps: float, w: int, h: int, gray: bool) -> np.ndarray:
    fmt, ch = ("gray", 1) if gray else ("rgb24", 3)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps={fps},scale={w}:{h}:flags=area",
                          "-f", "rawvideo", "-pix_fmt", fmt, "-"], capture_output=True, check=True).stdout
    shape = (h, w) if gray else (h, w, ch)
    return np.frombuffer(raw, np.uint8).reshape(-1, *shape)


def _audio(path: Path, sr: int = 16000) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def _loudness(path: Path) -> tuple[float | None, float | None]:
    """Integrated loudness (LUFS) and true peak (dBTP), from ffmpeg's ebur128 filter."""
    err = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    summary = err[err.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", summary)
    p = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary)
    return (float(i.group(1)) if i else None,
            float(p.group(1)) if p and p.group(1) != "-inf" else None)


def _runs(mask: np.ndarray, fps: float, min_s: float) -> list[tuple[float, float]]:
    """(start, length) in seconds of every run of True at least min_s long."""
    out, start = [], None
    for i, v in enumerate(list(mask) + [False]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            if (i - start) / fps >= min_s:
                out.append((round(start / fps, 1), round((i - start) / fps, 1)))
            start = None
    return out


def _fmt(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


# ---------------------------------------------------------------- measured checks

def plain_share(rgb: np.ndarray, block: int = 10) -> np.ndarray:
    """Per frame: share of the screen that is flat colour (no picture). ~1.0 = empty screen,
    high = text card or a small cut-out on a plain background, low = a full-screen picture."""
    n, h, w, _ = rgb.shape
    g = rgb.astype(np.int16).mean(axis=3)
    b = g[:, : h // block * block, : w // block * block].reshape(n, h // block, block, w // block, block)
    std = b.std(axis=(2, 4))
    return (std < 3.5).mean(axis=(1, 2))


def check_visuals(video: Path, seconds: float, is_short: bool, rules: dict) -> tuple[list[Check], dict]:
    checks, stats = [], {}
    w, h = (90, 160) if is_short else (160, 90)
    fps = 2.0
    rgb = _frames(video, fps, w, h, gray=False)
    share = plain_share(rgb)
    lum = rgb.mean(axis=(1, 2, 3))
    empty = (share > 0.96) | (lum < 6)
    runs = _runs(empty, fps, rules["empty_max_s"])
    stats["empty_seconds"] = round(float(empty.sum()) / fps, 1)
    if runs:
        checks.append(Check("never_empty", FAIL,
                            f"Empty or near-black screen {len(runs)}x (longest {max(r[1] for r in runs)} s) at "
                            + ", ".join(_fmt(s) for s, _ in runs[:8]),
                            "Every second needs a picture, graphic or words (owner rule). Re-pick the visual for "
                            "those segments.", "refill_empty", [s for s, _ in runs]))
    else:
        checks.append(Check("never_empty", PASS, "No blank or empty frames."))

    # Hook: pictures from the very first second.
    first = rgb[: int(fps * 1.5)]
    if len(first) and (plain_share(first) > 0.6).any():
        checks.append(Check("hook_visual_first_second", FAIL,
                            "The first second is a plain/empty screen, not a picture.",
                            "Open on a full-screen picture or footage (owner rule).", "hook_picture", [0]))
    else:
        checks.append(Check("hook_visual_first_second", PASS, "Picture on screen from the first second."))

    # Plain-background time: text-only cards and small cut-outs (owner prefers full-screen pictures).
    cards = (share > rules["card_share"]) & ~empty
    pct = 100 * float(cards.mean())
    long_cards = _runs(cards, fps, rules["card_max_s"])
    stats["plain_background_pct"] = round(pct, 1)
    status = FAIL if pct > rules["card_pct_fail"] else WARN if pct > rules["card_pct_warn"] or long_cards else PASS
    detail = f"{pct:.0f}% of the video is a plain background (text card or small picture)"
    if long_cards:
        detail += "; held over " + f"{rules['card_max_s']:g} s at " + ", ".join(_fmt(s) for s, _ in long_cards[:6])
    checks.append(Check("full_screen_pictures", status, detail + ".",
                        "" if status == PASS else "Swap text cards / cut-outs for full-screen photos or footage.",
                        "fewer_cards" if status == FAIL else "", [s for s, _ in long_cards]))

    # Visual change cadence (cuts, reveals, big motion), 4 fps grey.
    g = _frames(video, 4.0, w, h, gray=True).astype(np.int16)
    diff = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))
    events = np.flatnonzero(diff > rules["change_diff"]) / 4.0
    hook_end = min(30.0, seconds)
    gaps = np.diff(np.concatenate([[0.0], events, [seconds]]))
    starts = np.concatenate([[0.0], events])
    hook_gap = max((gp for s, gp in zip(starts, gaps) if s < hook_end), default=0)
    body = [(s, gp) for s, gp in zip(starts, gaps) if s >= hook_end]
    body_gap = max((gp for _, gp in body), default=0)
    per_min = 60 * len(events) / max(seconds, 1)
    stats.update(changes_per_min=round(per_min, 1), hook_longest_hold_s=round(float(hook_gap), 1),
                 body_longest_hold_s=round(float(body_gap), 1))
    st = FAIL if hook_gap > rules["hook_hold_fail"] else WARN if hook_gap > rules["hook_hold_warn"] else PASS
    checks.append(Check("hook_cadence", st, f"Hook (first 30 s): longest time without a visual change "
                        f"{hook_gap:.1f} s (target <= {rules['hook_hold_warn']:g} s).",
                        "" if st == PASS else "Cut to a new picture every 1-3 s in the hook.",
                        "hook_cuts" if st == FAIL else ""))
    slow = [(s, gp) for s, gp in body if gp > rules["body_hold_warn"]]
    st = FAIL if body_gap > rules["body_hold_fail"] else WARN if slow else PASS
    checks.append(Check("visual_cadence", st,
                        f"{per_min:.0f} visual changes/min; longest hold {body_gap:.1f} s"
                        + (" at " + ", ".join(_fmt(s) for s, _ in slow[:6]) if slow else "") + ".",
                        "" if st == PASS else f"Add a new picture/graphic at least every {rules['body_hold_warn']:g} s.",
                        "split_long_shots" if st == FAIL else "", [float(s) for s, _ in slow]))
    return checks, stats


def _db(x: np.ndarray, win: int) -> np.ndarray:
    n = len(x) // win
    return 20 * np.log10(np.sqrt((x[: n * win].reshape(n, win) ** 2).mean(1)) + 1e-9)


def check_hook_sound(video: Path, seconds: float, stems: Path | None) -> list[Check]:
    """andy (2026-12-18): the hook has music too, and the video starts with a boom."""
    sr, win = 16000, 800                         # 50 ms windows
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-ac", "1", "-ar", str(sr), "-af",
                          "lowpass=f=150,lowpass=f=150", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    low = _db(np.frombuffer(raw, np.float32), win)
    start = float(low[: 10].max())               # first 0.5 s
    ref = float(np.percentile(low, 99))
    boom = start >= ref - 6
    out = [Check("opening_boom", PASS if boom else FAIL,
                 f"Low-end hit at the start {start - ref:+.0f} dB vs the video's loudest bass moments."
                 + ("" if boom else " No boom at 0:00."),
                 "" if boom else "Start on a boom/impact (sub hit) at 0:00 (owner rule).", "" if boom else "opening_boom",
                 [0] if not boom else [])]
    hook = min(30.0, seconds)
    if stems and (stems / "music.wav").exists():
        m = _db(_audio(stems / "music.wav"), win)[: int(hook * 20)]
        present = float(np.median(m)) > -45
        how = f"music stem median {np.median(m):.0f} dBFS"
    else:
        full = _db(_audio(video), win)[: int(hook * 20)]
        k = 60
        floors = np.percentile(full[: len(full) // k * k].reshape(-1, k), 10, axis=1)
        present = float(np.median(floors)) > -45
        how = f"bed between words {np.median(floors):.0f} dBFS"
    out.append(Check("hook_music", PASS if present else FAIL,
                     f"Music under the hook: {'yes' if present else 'none'} ({how}).",
                     "" if present else "Run the music bed through the hook (owner rule).",
                     "" if present else "hook_music"))
    return out


def check_audio(video: Path, seconds: float, rules: dict, stems: Path | None) -> tuple[list[Check], dict]:
    checks, stats = [], {}
    sr = 16000
    win = sr // 20                       # 50 ms
    if stems and (stems / "voice.wav").exists() and (stems / "music.wav").exists():
        voice, music = _audio(stems / "voice.wav"), _audio(stems / "music.wav")
        n = min(len(voice), len(music)) // win
        vdb = 20 * np.log10(np.sqrt((voice[: n * win].reshape(n, win) ** 2).mean(1)) + 1e-9)
        mdb = 20 * np.log10(np.sqrt((music[: n * win].reshape(n, win) ** 2).mean(1)) + 1e-9)
        speech = vdb > vdb.max() - 30
        gap = float(np.percentile(vdb[speech], 95) - np.median(mdb[speech])) if speech.any() else None
        how = "measured on stems"
    else:
        a = _audio(video)
        n = len(a) // win
        db = 20 * np.log10(np.sqrt((a[: n * win].reshape(n, win) ** 2).mean(1)) + 1e-9)
        # Per 3 s block: loud end = voice, quiet end = the bed between words. Median over speech blocks.
        k = 60
        blocks = db[: len(db) // k * k].reshape(-1, k)
        peak, floor = np.percentile(blocks, 95, axis=1), np.percentile(blocks, 10, axis=1)
        speech = peak > np.percentile(peak, 50) - 6
        gap = float(np.median(peak[speech] - floor[speech])) if speech.any() else None
        how = "estimated from the mix"
        silent = db < -55
        dead = _runs(silent, 20, rules["silence_max_s"])
        dead = [(s, ln) for s, ln in dead if s + ln < seconds - 1]       # a hard stop at the end is fine
        stats["dead_air"] = dead
        checks.append(Check("no_dead_air", WARN if dead else PASS,
                            ("Silence over " + f"{rules['silence_max_s']:g} s at " + ", ".join(_fmt(s) for s, _ in dead[:6]))
                            if dead else "No long silences.", "Trim the pauses." if dead else "", "",
                            [s for s, _ in dead]))
    if gap is not None:
        lo, hi = rules["music_gap_db"]
        stats["voice_over_music_db"] = round(gap, 1)
        st = PASS if lo - 2 <= gap <= hi + 2 else FAIL if gap < lo - 5 or gap > hi + 5 else WARN
        checks.append(Check("music_under_voice", st,
                            f"Voice sits {gap:.0f} dB over the music ({how}; target {lo}-{hi} dB).",
                            "" if st == PASS else ("Turn the music down under the voice." if gap < lo
                                                   else "Music is barely there; bring it up a little."),
                            "music_down" if st == FAIL and gap < lo else "music_up" if st == FAIL else ""))
    checks += check_hook_sound(video, seconds, stems)
    lufs, peak = _loudness(video)
    stats.update(lufs=lufs, true_peak=peak)
    if lufs is not None:
        st = PASS if -16.5 <= lufs <= -12 else WARN
        checks.append(Check("loudness", st, f"Loudness {lufs:.1f} LUFS, peak {peak} dBFS (YouTube plays at -14).",
                            "" if st == PASS else "Normalise the final mix to about -14 LUFS."))
    return checks, stats


def check_meta(work: Path, m: dict, plan: dict, channel, seconds: float, rules: dict) -> list[Check]:
    checks = []
    # Length.
    if channel.is_short:
        st = PASS if seconds <= 60 else FAIL
        checks.append(Check("length", st, f"{seconds:.0f} s (Shorts: up to 60 s).",
                            "" if st == PASS else "Cut to under 60 s."))
    else:
        lo, hi = rules["long_minutes"]
        mins = seconds / 60
        st = PASS if lo <= mins <= hi else FAIL if mins < max(8, channel.min_minutes) else WARN
        checks.append(Check("length", st, f"{mins:.1f} min (target {lo:g}-{hi:g} min; 8+ for mid-roll ads).",
                            "" if st == PASS else ("Script is short: add a chapter/more depth."
                                                   if mins < lo else "Tighten the script."),
                            "lengthen" if mins < lo else ""))
    segs = plan.get("segments", [])
    narration = " ".join(s.get("narration", "") for s in segs)
    # CTA (like + subscribe) and an end pointer to the next video.
    props = work / "remotion-props.json"
    cta_props = props.exists() and '"cta"' in props.read_text()[:2_000_000]
    said = re.search(r"\bsubscrib", narration, re.I)
    has_cta = bool(m.get("subscribe_at") or cta_props or said)
    checks.append(Check("cta", PASS if has_cta else WARN,
                        "Like/subscribe nudge present." if has_cta else "No like/subscribe nudge found.",
                        "" if has_cta else "Add the subscribe nudge (~35% in) or one line in the script."))
    tail = " ".join(s.get("narration", "") for s in segs[-3:]).lower()
    nxt = any(k in tail for k in ("watch", "next video", "this video", "next"))
    checks.append(Check("end_pointer", PASS if nxt else WARN,
                        "Ending points to another video." if nxt else "Ending has no 'watch this next' line.",
                        "" if nxt else "Close with a new question + 'watch this next' (retention study)."))
    # Policy basics the upload depends on.
    pol = []
    if not m.get("sources") and not plan.get("sources"):
        pol.append("no sources")
    if len((m.get("originality_note") or plan.get("originality_note") or "").split()) < 8:
        pol.append("originality note missing/thin")
    if "synthetic" not in m:
        pol.append("AI-disclosure flag (synthetic) not set")
    checks.append(Check("policy_basics", FAIL if pol else PASS,
                        "; ".join(pol) if pol else "Sources, originality note and AI-disclosure flag set.",
                        "Fill these in the plan before upload." if pol else ""))
    # Repetitive / reused across our own channel (inauthentic-content risk).
    sim, other = _most_similar(narration, plan.get("title", ""), channel.id)
    st = FAIL if sim > 0.45 else WARN if sim > 0.3 else PASS
    checks.append(Check("not_repetitive", st,
                        f"Script overlap with our closest past video: {sim:.0%}" + (f" ({other})" if other else "") + ".",
                        "" if st == PASS else "Too close to a past video: new angle/script needed (YouTube "
                        "'inauthentic/repetitive' rule)."))
    # Music: never reuse a track.
    tracks = m.get("music") or []
    clash = []
    log = DATA_DIR / "music" / f"{channel.id}.jsonl"
    if log.exists() and tracks:
        for line in log.read_text().splitlines():
            rec = json.loads(line)
            if rec.get("title") != m.get("title"):
                clash += [t for t in tracks if t in rec.get("music", [])]
    checks.append(Check("music_not_reused", FAIL if clash else PASS,
                        ("Track(s) already used in another video: " + ", ".join(sorted(set(clash)))) if clash
                        else f"{len(tracks)} track(s), none used before.",
                        "Re-book new tracks and re-mix." if clash else "", "rebook_music" if clash else ""))
    # Title.
    title = m.get("title") or plan.get("title", "")
    t_issues = []
    if len(title) > 70:
        t_issues.append(f"title is {len(title)} chars (keep <= 60-70)")
    if sum(1 for wd in re.findall(r"[A-Za-z]+", title) if wd.isupper() and len(wd) > 3) > 2:
        t_issues.append("too many ALL-CAPS words")
    checks.append(Check("title", WARN if t_issues else PASS, "; ".join(t_issues) or f"\"{title}\"",
                        "Shorten / calm the title." if t_issues else ""))
    return checks


def check_thumbnails(work: Path, m: dict, is_short: bool) -> list[Check]:
    out = []
    for key in ("thumb", "thumb_b"):
        if not m.get(key):
            if key == "thumb":
                out.append(Check("thumbnail", FAIL, "No thumbnail.", "Make one.", "thumbnail"))
            continue
        p = work / m[key]
        if not p.exists():
            out.append(Check(f"{key}_file", FAIL, f"{m[key]} missing from the render.", "Re-make it.", "thumbnail"))
            continue
        im = Image.open(p)
        issues = []
        if not is_short and im.size != (1280, 720):
            issues.append(f"{im.size[0]}x{im.size[1]} (want 1280x720)")
        if p.stat().st_size > 2_000_000:
            issues.append("over 2 MB (YouTube limit)")
        g = np.asarray(im.convert("L").resize((160, 90)), dtype=np.float32)
        if g.std() < 35:
            issues.append(f"low contrast (std {g.std():.0f})")
        if g.mean() < 45:
            issues.append("very dark")
        out.append(Check(key, WARN if issues else PASS, f"{m[key]}: " + ("; ".join(issues) or "size/contrast OK"),
                         "Brighter, higher-contrast thumbnail." if issues else ""))
    return out


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z']{4,}", text.lower())}


def _shingles(text: str, n: int = 4) -> set[str]:
    w = re.findall(r"[a-z']+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def _most_similar(narration: str, title: str, channel_id: str) -> tuple[float, str]:
    """Highest 4-word-shingle overlap with another plan of this channel (queue/, queue/done, queue/review)."""
    from .config import ROOT
    mine = _shingles(narration)
    best, name = 0.0, ""
    if not mine:
        return 0.0, ""
    for f in list((ROOT / "queue").glob("*.json")) + list((ROOT / "queue").glob("*/*.json")):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        p = d.get("plan", {})
        if d.get("channel") != channel_id or p.get("title") == title:
            continue
        other = _shingles(" ".join(s.get("narration", "") for s in p.get("segments", [])))
        if other:
            sim = len(mine & other) / min(len(mine), len(other))
            if sim > best:
                best, name = sim, p.get("title", f.stem)
    return best, name


# ---------------------------------------------------------------- Claude review

def contact_sheets(video: Path, seconds: float, is_short: bool, n: int = 36, per: int = 12) -> list[bytes]:
    """JPEG sheets of n frames (first 30 s dense, then spread), timestamped, with the player's
    unsafe bottom band (controls/CC, bottom 13%) outlined in red."""
    times = [0.5, 1.5, 3, 5, 8, 12, 17, 23, 29]
    rest = n - len(times)
    times += [30 + (seconds - 32) * (i + 0.5) / rest for i in range(rest)]
    tw, th = (180, 320) if is_short else (384, 216)
    frames = []
    for t in times:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1",
                              "-vf", f"scale={tw}:{th}", "-f", "image2pipe", "-vcodec", "png", "-"],
                             capture_output=True).stdout
        if not raw:
            continue
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        d = ImageDraw.Draw(im)
        d.rectangle([0, int(th * 0.87), tw - 1, th - 1], outline=(255, 0, 0), width=1)
        d.rectangle([0, 0, 52, 14], fill=(0, 0, 0))
        d.text((3, 2), _fmt(t), fill=(255, 255, 0))
        frames.append(im)
    sheets = []
    cols = 4 if not is_short else 6
    for i in range(0, len(frames), per):
        chunk = frames[i: i + per]
        rows = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tw, rows * th), (40, 40, 40))
        for j, im in enumerate(chunk):
            sheet.paste(im, ((j % cols) * tw, (j // cols) * th))
        buf = io.BytesIO()
        sheet.save(buf, "JPEG", quality=82)
        sheets.append(buf.getvalue())
    return sheets


SCORE_KEYS = ["hook", "visuals", "pacing", "story", "captions_text", "thumbnail", "title", "policy", "owner_taste"]


def _schema() -> dict:
    item = {"type": "object", "additionalProperties": False, "required": ["score", "note"],
            "properties": {"score": {"type": "integer"}, "note": {"type": "string"}}}
    return {
        "type": "object", "additionalProperties": False,
        "required": ["scores", "verdict", "must_fix", "nice_to_fix", "policy_flags", "needs_ai_disclosure",
                     "captions_in_unsafe_zone", "thumbnail_matches_video", "taste_violations", "summary"],
        "properties": {
            "scores": {"type": "object", "additionalProperties": False, "required": SCORE_KEYS,
                       "properties": {k: item for k in SCORE_KEYS}},
            "verdict": {"type": "string", "enum": ["upload", "needs_changes"]},
            "must_fix": {"type": "array", "items": {"type": "string"}},
            "nice_to_fix": {"type": "array", "items": {"type": "string"}},
            "policy_flags": {"type": "array", "items": {"type": "string"}},
            "needs_ai_disclosure": {"type": "boolean"},
            "captions_in_unsafe_zone": {"type": "boolean"},
            "thumbnail_matches_video": {"type": "boolean"},
            "taste_violations": {"type": "array", "items": {"type": "string"}},
            "summary": {"type": "string"},
        },
    }


def review_request(work: Path, video: Path, m: dict, plan: dict, channel, seconds: float,
                   measured: list, profile: dict) -> tuple[str, list[dict]]:
    """The reviewer's system prompt and message content (frame sheets, thumbnails, script, measured checks)."""
    sheets = contact_sheets(video, seconds, channel.is_short)
    thumbs = [work / m[k] for k in ("thumb", "thumb_b") if m.get(k) and (work / m[k]).exists()]
    segs = plan.get("segments", [])
    script = "\n".join(f"[{i}] {s.get('narration', '')}" + (f"  (screen: {s['on_screen']})" if s.get("on_screen") else "")
                       for i, s in enumerate(segs))
    content = []
    for i, s in enumerate(sheets):
        content += [{"type": "text", "text": f"Frame sheet {i + 1} (timestamps top-left; red box = bottom 13% "
                     "where YouTube's player controls/CC sit):"},
                    {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                 "data": base64.standard_b64encode(s).decode()}}]
    for k, t in zip("AB", thumbs):
        im = Image.open(t).convert("RGB")
        im.thumbnail((640, 640))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=85)
        content += [{"type": "text", "text": f"Thumbnail {k}:"},
                    {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                 "data": base64.standard_b64encode(buf.getvalue()).decode()}}]
    measured_txt = "\n".join(f"- {c.id}: {c.status.upper()} - {c.detail}" for c in measured)
    content.append({"type": "text", "text": f"""Channel: {channel.name} ({'Short' if channel.is_short else 'long-form'})
Title: {m.get('title')}
Thumbnail text: {plan.get('thumbnail_text')} / B: {plan.get('alt_thumbnail_text')}
Length: {seconds / 60:.1f} min. Plan says realistic AI media: {m.get('synthetic')}
Sources: {len(m.get('sources') or [])}. Originality note: {m.get('originality_note', '')}

Measured checks (already computed, trust them):
{measured_txt}

Script (segment index, narration):
{script}"""})

    rules = "\n".join(f"- {r['rule']}" for r in profile.get("rules", []))
    system = f"""You are the final QA reviewer for a faceless YouTube channel. The owner watches videos before
upload; your scorecard tells him what to look at. Be strict but fair: say "upload" only if you would publish it
as is. Score each area 1-10 with a one-line note citing timestamps where you can.

YouTube policy to check: inauthentic content (generic/repetitive template videos with little variation; no real
insight), reused content without added value, misleading title/thumbnail vs what the video delivers, realistic AI
imagery of real people/places/events needing the 'altered or synthetic' disclosure, brand logos or political
imagery dominating a thumbnail, distressing or bait content, unsupported claims.

The owner's taste rules (learned from his past verdicts; treat as hard requirements):
{rules}

Return must_fix as short, concrete instructions (what + where), empty when the video can go up."""
    return system, content


def claude_review(system: str, content: list[dict]) -> dict:
    import anthropic
    from .llm import MODEL

    resp = anthropic.Anthropic().messages.create(
        model=MODEL, max_tokens=16000, system=system,
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": _schema()}},
        messages=[{"role": "user", "content": content}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("QA review refused")
    return json.loads(next(b.text for b in resp.content if b.type == "text"))


def write_review_bundle(work: Path, system: str, content: list[dict]) -> Path:
    """Without an API key the scorecard is done by a Claude session (the owner's Claude plan): save what the
    API call would have sent, as files it can read, plus the answer format. Answer with `qa merge-review`."""
    out = work / "qa-review"
    out.mkdir(exist_ok=True)
    text, n = [], 0
    for block in content:
        if block["type"] == "image":
            n += 1
            name = f"image-{n}.jpg"
            (out / name).write_bytes(base64.standard_b64decode(block["source"]["data"]))
            text.append(f"[{name}]")
        else:
            text.append(block["text"])
    (out / "request.md").write_text(
        "# QA review request\n\nRead every image named below, then write review.json matching schema.json and run\n"
        f"`python -m autopilot.qa merge-review <dir with qa.json> review.json`.\n\n## Instructions\n\n{system}\n\n"
        "## Material\n\n" + "\n\n".join(text) + "\n")
    (out / "schema.json").write_text(json.dumps(_schema(), indent=1))
    return out


def apply_review(result: dict, review: dict, synthetic: bool) -> dict:
    """Fold a Claude scorecard into a QA result and recompute the verdict."""
    checks = [Check(**c) for c in result["checks"] if c["id"] not in ("claude_review", "ai_disclosure",
                                                                     "thumbnail_honest")]
    if review.get("needs_ai_disclosure") and not synthetic:
        checks.append(Check("ai_disclosure", FAIL, "Reviewer sees realistic AI media but the "
                            "'altered or synthetic' flag is off.", "Set synthetic=true in upload.json."))
    if not review.get("thumbnail_matches_video", True):
        checks.append(Check("thumbnail_honest", FAIL, "Thumbnail promises something the video doesn't "
                            "deliver (misleading-thumbnail policy).", "Re-make the thumbnail.", "thumbnail"))
    v, reasons = verdict(checks, review)
    result.update(verdict=v, reasons=reasons, review=review, checks=[asdict(c) for c in checks],
                  score=round(10 * sum(review["scores"][k]["score"] for k in SCORE_KEYS) / len(SCORE_KEYS)),
                  autofix=sorted({c.autofix for c in checks if c.autofix and c.status == FAIL}))
    return result


# ---------------------------------------------------------------- verdict, report, auto-fix

def verdict(checks: list[Check], review: dict | None) -> tuple[str, list[str]]:
    reasons = [f"{c.id}: {c.detail}" for c in checks if c.status == FAIL]
    if review:
        reasons += [f"review: {x}" for x in review.get("must_fix", [])]
        reasons += [f"policy: {x}" for x in review.get("policy_flags", [])]
        reasons += [f"owner taste: {x}" for x in review.get("taste_violations", [])]
        if review.get("captions_in_unsafe_zone"):
            reasons.append("captions: text sits in the bottom 13% (player controls)")
        if review.get("verdict") == "needs_changes" and not reasons:
            reasons.append("review: " + review.get("summary", "reviewer says needs changes"))
    return ("needs_changes" if reasons else "upload"), reasons


AUTOFIX_NOTES = {
    "refill_empty": "re-render with fallback pictures for the empty stretches",
    "hook_picture": "re-render with a full-screen picture on the first shot",
    "fewer_cards": "re-write text-card segments to use photos/footage",
    "hook_cuts": "re-write hook segments into shorter shots",
    "split_long_shots": "split long segments so the picture changes more often",
    "music_down": "re-mix with the music lower under the voice",
    "opening_boom": "re-mix with a boom on the first frame",
    "hook_music": "re-mix with music under the hook",
    "music_up": "re-mix with the music louder (andy: too quiet = missing)",
    "rebook_music": "book unused tracks and re-mix",
    "lengthen": "re-write the script to the target length",
    "thumbnail": "re-make the thumbnail",
}


PLAN_FIXABLE = {"refill_empty", "hook_picture", "fewer_cards", "hook_cuts", "split_long_shots", "lengthen", "thumbnail"}


def segment_starts(work: Path, plan: dict, seconds: float) -> list[float]:
    """Start time of each plan segment: from the render's word timings when it has them, else by word share."""
    segs = plan.get("segments", [])
    counts = [len(s.get("narration", "").split()) for s in segs]
    total = sum(counts) or 1
    words = []
    props = work / "remotion-props.json"
    if props.exists():
        words = json.loads(props.read_text()).get("words") or []
    starts, n = [], 0
    for c in counts:
        if words and abs(len(words) - total) <= 0.1 * total:
            starts.append(float(words[min(int(n * len(words) / total), len(words) - 1)]["start"]))
        else:
            starts.append(seconds * n / total)
        n += c
    return starts


def autofix_plan(work: Path, result: dict) -> dict | None:
    """Ask Claude to rewrite the parts of the plan behind the failures; return the new plan (or None).
    Only plan-level problems are fixed this way; pipeline problems (music level, caption position) need a code
    change and are left to the report."""
    codes = set(result.get("autofix", [])) & PLAN_FIXABLE
    review_fixes = (result.get("review") or {}).get("must_fix", [])
    if not codes and not review_fixes:
        return None
    import anthropic
    from .llm import MODEL
    from .plan import VideoPlan

    plan = json.loads((work / "plan.json").read_text())
    starts = segment_starts(work, plan, result["seconds"])
    where = []
    for c in result["checks"]:
        if c["status"] == FAIL and c["at"]:
            idx = sorted({max(i for i, s in enumerate(starts) if s <= t) for t in c["at"]})
            where.append(f"{c['id']}: segments {idx}")
    timing = "\n".join(f"[{i}] {s:.0f}s" for i, s in enumerate(starts))
    prompt = f"""This video plan failed QA. Rewrite ONLY what is needed to fix the problems below, keep everything
else (facts, sources, title, voice, chapter structure) the same, and return the full corrected plan.

Problems:
{chr(10).join('- ' + r for r in result['reasons'])}
Fix hints: {'; '.join(AUTOFIX_NOTES[c] for c in sorted(codes)) or '-'}
Where: {'; '.join(where) or '-'}

How to fix in a plan: an empty/near-black stretch = give those segments a concrete, well-lit broll_query/image;
text cards or cut-outs = drop on_screen there and pick a full-screen photo/footage query; slow hook or long holds
= split the segment's narration into 2-3 shorter segments, each with its own visual; too short = add depth
(another sourced detail or a re-hook) without padding; thumbnail problems = change thumbnail_text/segment.

Segment start times in the render:
{timing}

Plan JSON:
{json.dumps(plan)}"""
    with anthropic.Anthropic().messages.stream(
            model=MODEL, max_tokens=64000, output_config={"effort": "high"},
            messages=[{"role": "user", "content": prompt + "\n\nReply with the plan JSON only."}]) as stream:
        resp = stream.get_final_message()
    if resp.stop_reason != "end_turn":
        return None
    text = next(b.text for b in resp.content if b.type == "text")
    text = text[text.find("{"): text.rfind("}") + 1]
    return VideoPlan.model_validate_json(text).model_dump()   # same schema check the renderer applies


def report_md(name: str, result: dict) -> str:
    icon = {PASS: "✅", WARN: "⚠️", FAIL: "❌"}
    v = result["verdict"]
    lines = [f"# QA: {name}", "",
             f"**Verdict: {'UPLOAD' if v == 'upload' else 'NEEDS CHANGES'}**"
             + (f" · score {result['score']}/100" if result.get("score") is not None else ""), ""]
    if result["reasons"]:
        lines += ["**Why:**"] + [f"- {r}" for r in result["reasons"]] + [""]
    if result.get("autofix"):
        lines += ["**Auto-fix:** " + "; ".join(AUTOFIX_NOTES.get(a, a) for a in result["autofix"]), ""]
    lines += ["| | Check | Result |", "|---|---|---|"]
    lines += [f"| {icon[c['status']]} | {c['id']} | {c['detail']} |" for c in result["checks"]]
    r = result.get("review")
    if r:
        lines += ["", "**Claude scorecard**", "", "| Area | Score | Note |", "|---|---|---|"]
        lines += [f"| {k} | {r['scores'][k]['score']}/10 | {r['scores'][k]['note']} |" for k in SCORE_KEYS]
        lines += ["", r.get("summary", "")]
        if r.get("nice_to_fix"):
            lines += ["", "Nice to fix:"] + [f"- {x}" for x in r["nice_to_fix"]]
    if result.get("graduation"):
        lines += ["", f"_{result['graduation']}_"]
    return "\n".join(lines) + "\n"


def run_check(work: Path, use_claude: bool = True) -> dict:
    work = Path(work)
    m = json.loads((work / "upload.json").read_text())
    plan_path = work / "plan.json"
    plan = json.loads(plan_path.read_text()) if plan_path.exists() else {}
    channel = load_channel(m["channel"])
    video = work / m["video"]
    seconds = float(_ffprobe(video)["format"]["duration"])
    profile = taste.load_profile(channel.id)
    rules = taste.thresholds(profile, channel.is_short)
    stems = work / "stems" if (work / "stems").is_dir() else None

    checks, stats = check_visuals(video, seconds, channel.is_short, rules)
    a_checks, a_stats = check_audio(video, seconds, rules, stems)
    checks += a_checks
    stats.update(a_stats)
    checks += check_meta(work, m, plan, channel, seconds, rules)
    checks += check_thumbnails(work, m, channel.is_short)

    result = {
        "name": work.name, "channel": channel.id, "title": m.get("title"), "seconds": round(seconds),
        "verdict": "", "score": None, "reasons": [], "stats": stats, "checks": [asdict(c) for c in checks],
        "review": None, "autofix": [], "graduation": taste.graduation_note(channel.id),
    }
    review, pending = None, ""
    if use_claude:
        try:
            system, content = review_request(work, video, m, plan, channel, seconds, checks, profile)
            if os.environ.get("ANTHROPIC_API_KEY"):
                review = claude_review(system, content)
            else:
                write_review_bundle(work, system, content)
                pending = "Claude scorecard pending: a Claude session reviews qa-review/ (no API key on this runner)."
        except Exception as e:   # the measured checks still stand; flag that the review is missing
            pending = f"Claude review not run: {e}"
    if review:
        apply_review(result, review, bool(m.get("synthetic")))
    else:
        if pending:
            checks.append(Check("claude_review", WARN, pending))
            result["checks"] = [asdict(c) for c in checks]
        v, reasons = verdict(checks, None)
        result.update(verdict=v, reasons=reasons,
                      autofix=sorted({c.autofix for c in checks if c.autofix and c.status == FAIL}))
    (work / "qa.json").write_text(json.dumps(result, indent=1))
    (work / "qa.md").write_text(report_md(work.name, result))
    taste.log_qa(channel.id, work.name, result)
    return result


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m autopilot.qa")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("dirs", nargs="+")
    c.add_argument("--no-claude", action="store_true")
    f = sub.add_parser("feedback")
    f.add_argument("--name", required=True)
    f.add_argument("--verdict", required=True, choices=["approve", "changes"])
    f.add_argument("--notes", default="")
    f.add_argument("--channel", default="")
    f.add_argument("--no-learn", action="store_true", help="log only, don't ask Claude to update taste rules")
    x = sub.add_parser("autofix", help="write a corrected plan for a failed render to queue/")
    x.add_argument("dir")
    x.add_argument("--max-attempts", type=int, default=1)
    mr = sub.add_parser("merge-review", help="fold a scorecard written by a Claude session into qa.json/qa.md")
    mr.add_argument("dir")
    mr.add_argument("review")
    f.add_argument("--rule", action="append", default=[], help="add a taste rule (written by the reviewing session)")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        bad = 0
        for d in a.dirs:
            r = run_check(Path(d), use_claude=not a.no_claude)
            print(report_md(Path(d).name, r))
            bad += r["verdict"] != "upload"
        sys.exit(0)   # a "needs changes" verdict is a result, not a job failure
    elif a.cmd == "feedback":
        print(taste.record_feedback(a.name, a.verdict, a.notes, a.channel, learn=not a.no_learn, rules=a.rule))
    elif a.cmd == "merge-review":
        work = Path(a.dir)
        result = json.loads((work / "qa.json").read_text())
        review = json.loads(Path(a.review).read_text())
        missing = [k for k in _schema()["required"] if k not in review]
        if missing or set(review["scores"]) != set(SCORE_KEYS):
            raise SystemExit(f"review.json does not match schema.json (missing {missing or 'score keys'})")
        synthetic = json.loads((work / "upload.json").read_text()).get("synthetic") if (work / "upload.json").exists() \
            else False
        apply_review(result, review, bool(synthetic))
        (work / "qa.json").write_text(json.dumps(result, indent=1))
        (work / "qa.md").write_text(report_md(result["name"], result))
        taste.log_qa(result["channel"], result["name"], result)
        print(report_md(result["name"], result))
    elif a.cmd == "autofix":
        work = Path(a.dir)
        result = json.loads((work / "qa.json").read_text())
        if result["verdict"] == "upload":
            return print("QA passed: nothing to fix.")
        base = re.sub(r"-fix\d+$", "", work.name)
        attempt = int(m.group(1)) + 1 if (m := re.search(r"-fix(\d+)$", work.name)) else 1
        if attempt > a.max_attempts:
            return print(f"{work.name}: already auto-fixed {attempt - 1}x; leaving it for the owner.")
        new = autofix_plan(work, result)
        if not new:
            return print("Nothing the plan can fix (pipeline issue); see qa.md.")
        from .config import ROOT
        src = json.loads((ROOT / "queue" / "review" / f"{base}.json").read_text()) \
            if (ROOT / "queue" / "review" / f"{base}.json").exists() else {"channel": result["channel"]}
        src["plan"] = new
        src.setdefault("qa_fix_of", work.name)
        out = ROOT / "queue" / f"{base}-fix{attempt}.json"
        out.write_text(json.dumps(src, indent=1, ensure_ascii=False))
        print(f"Wrote {out.relative_to(ROOT)}")
    elif a.cmd == "status":
        print(taste.status_text())


if __name__ == "__main__":
    main()
