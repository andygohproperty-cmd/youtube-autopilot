"""Render a long video's picture with Remotion (React motion graphics, remotion/ folder).

Each segment's `visual` picks scenes from remotion/src/scenes (photo, collage, map, timeline, stat,
brands, empire, chain, ledger, bars, waffle, donut, line, quote, versus, text, clip). A visual is one
scene ({"type": ...}) or several ({"shots": [...]}, each later shot starting when its `cue` word is
said). Asset fields are fetched here: `image`/`bgImage` (Wikimedia Commons), `broll`/`bgBroll`
(stock footage). With no visual, a segment shows its `image`, its `on_screen` stat, or stock b-roll.
Captions are timed per word by aligning the script to the narration (align.py), else faster-whisper,
else an estimate. Small photos are upscaled with Real-ESRGAN (upscale.py).
"""
import json
import os
import re
import shutil
import subprocess
from difflib import SequenceMatcher
from pathlib import Path

from PIL import Image

from .config import ROOT, Channel
from .footage import commons_image, download, find_clips
from .plan import Segment
from .voice import PAUSE_S

RDIR = ROOT / "remotion"
FPS = 30
TITLE_CARD = 2.6
INTRO = 2.8          # flip-book cold open before the narration starts (long videos)
INTRO_PAGES = 16
CHAPTER_CARD = 1.8


# --- word timing ----------------------------------------------------------------------

def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


def _spread(words: list[str], a: float, b: float) -> list[tuple[float, float]]:
    """Estimate: share a speech window by word length."""
    weights = [len(x) + 1 for x in words]
    per = max(b - a, 0.1) / (sum(weights) or 1)
    out, t = [], a
    for wt in weights:
        out.append((t, t + wt * per * 0.9))
        t += wt * per
    return out


def _whisper_words(narration: Path) -> list[tuple[str, float, float]]:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return []
    try:
        model = WhisperModel(os.environ.get("WHISPER_MODEL", "base.en"), device="cpu", compute_type="int8")
        segs, _ = model.transcribe(str(narration), word_timestamps=True, beam_size=1, vad_filter=False)
        return [(w.word.strip(), w.start, w.end) for s in segs for w in (s.words or [])]
    except Exception as e:  # never fail a render over captions
        print(f"whisper failed, estimating word times: {e}")
        return []


def _fill(got: dict[int, tuple[float, float]], n: int, a: float, b: float) -> list[tuple[float, float]]:
    """Words without a time (numbers spelled differently, etc.) share the gaps between timed words."""
    idx = sorted(got)
    out = dict(got)
    for i in range(n):
        if i in got:
            continue
        prev = max([j for j in idx if j < i], default=None)
        nxt = min([j for j in idx if j > i], default=None)
        lo = got[prev][1] if prev is not None else a
        hi = got[nxt][0] if nxt is not None else b
        run = [j for j in range(n) if (prev is None or j > prev) and (nxt is None or j < nxt)]
        pos = run.index(i)
        step = max(hi - lo, 0.05) / len(run)
        out[i] = (lo + pos * step, lo + (pos + 1) * step)
    return [out[i] for i in range(n)]


def word_times(narration: Path, segments: list[Segment], durations: list[float],
               leads: list[float]) -> list[dict]:
    """Every script word with its start/end: forced alignment of the script (align.py), else whisper's
    timing matched to the script's spelling, else an estimate."""
    from .align import load_aligner

    aligner = load_aligner() if os.environ.get("FORCED_ALIGN", "1") != "0" else None
    wave = aligner.load(narration) if aligner else None
    heard = None
    out, t, aligned = [], 0.0, 0
    for seg, dur, lead in zip(segments, durations, leads):
        a, b = t + lead, t + dur - PAUSE_S
        words = seg.narration.split()
        times = _spread(words, a, b)
        got: dict[int, tuple[float, float]] = {}
        if aligner and words:
            try:
                got = {i: x for i, x in enumerate(aligner.align(wave, a, b, words)) if x}
            except Exception as e:   # never fail a render over captions
                print(f"alignment failed for a segment ({e}); using whisper there")
        if len(got) >= len(words) * 0.5:
            aligned += 1
        else:
            if heard is None:
                heard = _whisper_words(narration)
            got = {}
            near = [h for h in heard if a - 0.15 <= (h[1] + h[2]) / 2 <= b + 0.15]
            if near:
                sm = SequenceMatcher(None, [_norm(w) for w in words], [_norm(h[0]) for h in near], autojunk=False)
                for blk in sm.get_matching_blocks():
                    for k in range(blk.size):
                        got[blk.a + k] = (near[blk.b + k][1], near[blk.b + k][2])
        if words and len(got) >= len(words) * 0.5:
            times = _fill(got, len(words), a, b)
        out += [{"text": w, "start": round(s, 3), "end": round(e, 3)} for w, (s, e) in zip(words, times)]
        t += dur
    print(f"word timing: {aligned}/{len(segments)} segments force-aligned")
    return out


# --- assets ---------------------------------------------------------------------------

class Assets:
    def __init__(self, channel: Channel, workdir: Path):
        self.channel = channel
        self.dir = RDIR / "public" / "run"
        shutil.rmtree(self.dir, ignore_errors=True)
        self.dir.mkdir(parents=True)
        self.raw = workdir / "clips"
        self.raw.mkdir(parents=True, exist_ok=True)
        self.photos_used: set[str] = set()
        self.clips_used: set[str] = set()
        self.credits: list[str] = []
        self.photos: dict[str, dict] = {}
        self.n = 0
        # Patch renders (andy, 2026-12-19: "only render the parts that are bad"): reuse the pictures and
        # footage the previous render of this video fetched, so only changed shots search and download.
        self.manifest: dict = {"photo": {}, "clip": {}}
        self.asked: dict[str, int] = {}
        prev = os.environ.get("PATCH_ASSETS")
        self.prev_dir = Path(prev) if prev else None
        self.prev: dict = {"photo": {}, "clip": {}}
        if self.prev_dir and (self.prev_dir / "assets.json").exists():
            self.prev = json.loads((self.prev_dir / "assets.json").read_text())
            self.clips_used |= {c["id"] for c in self.prev["clip"].values() if c.get("id")}
            self.photos_used |= {e["used"] for e in self.prev["photo"].values() if e.get("used")}
            print(f"patch: {len(self.prev['photo'])} photos and {len(self.prev['clip'])} clips from the last render")

    def _reuse(self, rel: str, stem: str) -> str:
        """Copy a previous render's file into this run under a fresh name; '' if it's gone."""
        src = self.prev_dir / Path(rel).name if self.prev_dir else None
        if not src or not src.exists():
            return ""
        self.n += 1
        dest = self.dir / f"{stem}_{self.n}{src.suffix}"
        shutil.copy2(src, dest)
        return f"run/{dest.name}"

    @staticmethod
    def _redo(key: str) -> bool:
        """PATCH_REFETCH="worker bee search, teapot": searches containing any of these are fetched again
        (the old pick stays excluded, so the bad clip can't come back)."""
        bad = [x.strip().lower() for x in os.environ.get("PATCH_REFETCH", "").split(",") if x.strip()]
        return any(b in key.lower() for b in bad)

    def save(self) -> None:
        (self.dir / "assets.json").write_text(json.dumps(self.manifest, indent=1))

    def photo(self, query: str) -> dict:
        if query in self.photos:              # the same photo can return later in the video
            return self.photos[query]
        old = self.prev["photo"].get(query)
        if old is not None and not self._redo(query):
            if not old:                       # it had no photo last time either
                self.photos[query] = {}
                return {}
            rel = self._reuse(old["photo"], "img")
            if rel:
                self.credits.append(old["full_credit"])
                self.photos[query] = dict(old["entry"], photo=rel)
                self.manifest["photo"][query] = dict(old, photo=rel)
                return self.photos[query]
        self.n += 1
        before = set(self.photos_used)
        got = commons_image(query, self.dir / f"img_{self.n}.jpg", self.photos_used)
        new_used = sorted(self.photos_used - before)
        if not got:
            print(f"no photo for {query!r}")
            self.photos[query] = {}
            self.manifest["photo"][query] = {}
            return {}
        path, credit = got
        self.credits.append(credit)
        if os.environ.get("UPSCALE", "1") != "0":
            from .upscale import upscale
            upscale(path)
        with Image.open(path) as im:
            w, h = im.size
        self.photos[query] = {"photo": f"run/{path.name}", "pw": w, "ph": h,
                              "credit": "Photo: " + credit.split(" (")[0][:90]}
        self.manifest["photo"][query] = {"photo": f"run/{path.name}", "entry": self.photos[query],
                                         "full_credit": credit, "used": new_used[-1] if new_used else ""}
        return self.photos[query]

    def clip(self, query: str, seconds: float, alt: list[str] = ()) -> str:
        """Footage for `query`; with `alt` (broader searches), a clip that really matches one of them beats a
        loose match for the first ("fast food worker" once gave a worker bee)."""
        base = "|".join([query, *alt])
        self.asked[base] = self.asked.get(base, 0) + 1
        key = f"{base}#{self.asked[base]}"     # the same search twice in a video = two different clips
        old = self.prev["clip"].get(key)
        if old and not self._redo(key) and old.get("seconds", 0) >= seconds - 0.05:
            rel = self._reuse(old["clip"], "clip")
            if rel:
                self.manifest["clip"][key] = dict(old, clip=rel)
                return rel
        self.n += 1
        found = []
        if alt:
            for q in [query, *alt]:
                found = find_clips(q, False, self.clips_used, 1, strict=True)
                if found:
                    break
        found = found or find_clips(query, False, self.clips_used, 1)
        src = download(found[0], self.raw / f"src_{self.n}.mp4") if found else None
        if not src:
            print(f"no clip for {query!r}")
            return ""
        dest = self.dir / f"clip_{self.n}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-t", f"{seconds + 0.5:.2f}",
                        "-vf", f"fps={FPS},scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080",
                        "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(dest)],
                       check=True)
        self.manifest["clip"][key] = {"clip": f"run/{dest.name}", "id": found[0]["id"],
                                                         "seconds": seconds}
        return f"run/{dest.name}"

    def cutout(self, info: dict) -> dict:
        """Cut the subject out of a photo (rembg, MIT) for the evidence desk; {} when it can't."""
        try:
            from rembg import new_session, remove
        except ImportError:
            print("rembg not installed: desk photos stay framed")
            return {}
        if not hasattr(self, "_rembg"):
            self._rembg = new_session("isnet-general-use")
        src = RDIR / "public" / info["photo"]
        dest = src.with_name(src.stem + "_cut.png")
        try:
            with Image.open(src) as im:
                out = remove(im.convert("RGB"), session=self._rembg)
            alpha = out.getchannel("A")
            box = alpha.point(lambda v: 255 if v > 40 else 0).getbbox()
            share = sum(1 for v in alpha.getdata() if v > 40) / (out.width * out.height)
            if not box or not 0.04 < share < 0.9:   # nothing found, or the "subject" is the whole picture
                return {}
            out = out.crop(box)
            out.save(dest)
            return {"photo": f"run/{dest.name}", "pw": out.width, "ph": out.height}
        except Exception as e:
            print(f"cut-out failed for {src.name}: {e}")
            return {}

    def desk_items(self, items: list[dict], seconds: float) -> list[dict]:
        out = []
        for it in items:
            it = dict(it)
            if it.get("image"):
                query = it.pop("image")
                got = self.photo(query)
                if got and it.get("cutout"):
                    cut = self.cutout(got)
                    if cut:
                        got = {**got, **cut}
                    else:
                        it["cutout"] = False
                it.update(got)
                if not got.get("photo") and it.get("broll"):
                    it["kind"] = "clip"
            if it.get("broll"):
                b = it.pop("broll")
                if it.get("kind") == "clip" or not it.get("photo"):
                    it["clip"] = self.clip(b, seconds)
                    it["kind"] = "clip" if it["clip"] else it.get("kind", "photo")
                    it.setdefault("pw", 16)
                    it.setdefault("ph", 9)
            out.append(it)
        return out

    def resolve(self, spec: dict, seconds: float) -> dict:
        """Fetch the files a scene names and swap the names for paths."""
        s = dict(spec)
        if s.get("image"):
            query = s.pop("image")
            s.update(self.photo(query))
            if not s.get("photo") and s.get("type") == "photo" and not query.startswith("File:"):
                s["broll"] = query      # no usable photo: show moving stock footage of the same subject, never a blank card
        if s.get("bgImage"):
            query = s.pop("bgImage")
            s["bgPhoto"] = self.photo(query).get("photo", "")
            if not s["bgPhoto"] and not s.get("bgBroll") and not query.startswith("File:"):
                s["bgBroll"] = query
        if s.get("broll"):
            s["clip"] = self.clip(s.pop("broll"), seconds, s.pop("brollAlt", []))
        if s.get("bgBroll"):
            s["bgClip"] = self.clip(s.pop("bgBroll"), seconds)
        if s.get("items") and s.get("type") == "desk":
            s["items"] = self.desk_items(s["items"], seconds)
        if s.get("items") and s.get("type") == "collage":
            items = []
            for it in s["items"]:
                it = dict(it)
                if it.get("image"):
                    it.update(self.photo(it.pop("image")))
                items.append(it)
            s["items"] = items
        # Never an empty screen (andy, 2026-12-15): when the asked-for footage can't be found, fall back to
        # generic stock footage, and only then to a text card with the scene's tag.
        if s.get("type") in ("clip", "photo") and not s.get("clip") and not s.get("photo"):
            for q in FALLBACK_BROLL:
                s["clip"] = self.clip(q, seconds)
                if s["clip"]:
                    s["type"] = "clip"
                    break
        if s.get("type") == "photo" and not s.get("photo"):
            s["type"] = "clip" if s.get("clip") else "text"
            s.setdefault("lines", [{"text": s.get("tag") or ""}])
        if s.get("type") == "clip" and not s.get("clip") and s.get("photo"):
            s["type"] = "photo"
        return s


FALLBACK_BROLL = ("city skyline night timelapse", "busy city street", "money counting", "office workers")

SCENE_TYPES = {"photo", "clip", "collage", "title", "chapter", "text", "stat", "quote", "versus", "brands", "empire",
               "chain", "ledger", "bars", "waffle", "donut", "line", "timeline", "map", "intro", "desk"}   # remotion/src/scenes/index.tsx


def plan_problems(plan) -> list[str]:
    out = []
    for i, seg in enumerate(plan.segments):
        for sh in (seg.visual.get("shots") or [seg.visual]) if seg.visual else []:
            if sh.get("type") not in SCENE_TYPES:
                out.append(f"segment {i}: unknown scene type {sh.get('type')!r}")
    # motion, not a slideshow: ~1 in 3 shots is video, and never 3 still photos in a row
    shots = [(i, sh) for i, seg in enumerate(plan.segments)
             for sh in ((seg.visual.get("shots") or [seg.visual]) if seg.visual else [])]
    moving = sum(1 for _, sh in shots if sh.get("type") in ("clip", "desk") or sh.get("bgBroll"))   # the desk camera never stops
    if len(shots) >= 12 and moving < len(shots) * 0.45:
        out.append(f"only {moving} of {len(shots)} shots are video (clip or bgBroll); make about half of them move")
    # andy 2026-12-15: "the start has no images, bad hook" and "more wordy than graphics or images".
    pictured = lambda sh: (sh.get("type") in ("clip", "photo", "collage", "map") or sh.get("bgBroll") or sh.get("bgImage")
                           or any(it.get("image") or it.get("broll") for it in sh.get("items") or []))
    for i, sh in shots[:8]:
        if not pictured(sh):
            out.append(f"segment {i}: the hook (first 8 shots) needs pictures: use a clip/photo, or give this "
                       f"{sh.get('type')} card a bgBroll")
    texts = sum(1 for _, sh in shots if sh.get("type") == "text")
    if len(shots) >= 12 and texts > len(shots) * 0.08:
        out.append(f"{texts} text-only cards; keep them under 1 in 12 shots (show it with a clip, photo or chart instead)")
    run = 0
    for i, sh in shots:
        run = run + 1 if sh.get("type") in ("photo", "collage") else 0   # (desk shots move, so they don't count)
        if run == 3:
            out.append(f"segment {i}: 3 photo/collage shots in a row; swap one for a clip or a graphic")
    return out


# --- scenes ---------------------------------------------------------------------------

def _default_visual(seg: Segment) -> dict:
    if seg.image:
        return {"type": "photo", "image": seg.image}
    if seg.on_screen:
        return {"type": "stat", "value": seg.on_screen, "bgBroll": seg.broll_query}
    return {"type": "clip", "broll": seg.broll_query}


def _said(words: list[dict], key: str, after: float) -> float | None:
    parts = [_norm(p) for p in key.split()]
    for i, w in enumerate(words):
        if w["start"] < after:
            continue
        if all(i + j < len(words) and _norm(words[i + j]["text"]).startswith(p) for j, p in enumerate(parts)):
            return w["start"]
    return None


DESK_SFX = {"photo": "drop", "clip": "drop", "headline": "paper", "receipt": "paper", "note": "paper", "card": "paper",
            "stamp": "thud", "price": "cash", "word": "rise", "count": "tick", "string": "swish", "arrow": "swish",
            "logo": "pop"}


def _desk_times(spec: dict, a: float, b: float) -> list[tuple[float, str]]:
    """Give each desk item the moment its cue word is said (scene-relative `t0`) and a sound hit there,
    so picture and sound land together (visual study 2026-12-16: a sound on every visual event)."""
    items, words = spec.get("items") or [], spec.get("words") or []
    n, cues, last = len(items), [], -1.0
    for k, it in enumerate(items):
        at = None
        if isinstance(it.get("at"), (int, float)):
            at = a + float(it["at"])
        elif it.get("at"):
            at = _said(words, str(it["at"]), a - 0.05)
            if at is None:
                print(f"desk cue {it['at']!r} not heard; spacing it out")
        if at is None:
            at = a + (b - a) * 0.85 * k / max(1, n)
        if k == 0:
            at = a          # never an empty desk (andy 2026-12-15): the first item is there from the cut
        at = min(max(at, a), b - 0.3)
        it["t0"] = round(at - a, 3)
        sfx = it.get("sfx", DESK_SFX.get(it.get("kind", ""), "pop"))
        if sfx and at - last > 0.12:
            cues.append((at - (0.05 if sfx in ("rise", "swish") else 0.0), sfx))
            last = at
    if spec.get("wide") and isinstance(spec["wide"], str):
        w = _said(words, spec["wide"], a)
        spec["wide"] = round((w if w is not None else a + (b - a) * 0.7) - a, 3)
    return cues


def _page(assets: Assets, scene: dict, k: int) -> str:
    """A flip-book page for this scene: its photo, or a frame from its clip."""
    if scene.get("photo"):
        return scene["photo"]
    clip = scene.get("clip") or scene.get("bgClip")
    if not clip:
        return ""
    dest = assets.dir / f"page_{k}.jpg"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.8", "-i", str(RDIR / "public" / clip),
                        "-frames:v", "1", "-vf", "scale=1280:-2", "-q:v", "3", str(dest)])
    return f"run/{dest.name}" if r.returncode == 0 and dest.exists() else ""


def _intro(assets: Assets, scenes: list[dict], channel: Channel, length: float) -> tuple[dict, list[tuple[float, str]]]:
    """Flip-book cold open: pictures from across the whole video, then the channel name."""
    # desk scenes keep their pictures on their items: a page per picture item
    flat = [s for sc in scenes for s in ([sc] + [it for it in sc.get("items") or [] if sc.get("type") == "desk"])]
    pictured = [s for s in flat if (s.get("photo") and not s.get("cutout")) or s.get("clip") or s.get("bgClip")]
    pick = [pictured[round(i * (len(pictured) - 1) / max(1, INTRO_PAGES - 1))] for i in range(INTRO_PAGES)] if pictured else []
    pages, seen = [], set()
    for k, sc in enumerate(pick):
        p = _page(assets, sc, k)
        if p and p not in seen:
            seen.add(p)
            pages.append(p)
    reveal = 0.62
    scene = {"type": "intro", "start": 0.0, "end": length, "pages": pages, "channel": channel.name.upper(),
             "reveal": reveal, "words": []}
    # same pacing as remotion/src/scenes/intro.tsx: a paper flick on every page, a riser into the name
    frames, n = round(length * reveal * FPS), len(pages)
    w = [1 / (1 + i * 0.22) for i in range(n)]
    acc, cues = 0.0, [(0.0, "impact")]   # open on a boom (andy 18 Dec), not a build
    for x in w:
        cues.append((acc / FPS, "flick"))
        acc += x / sum(w) * frames
    cues += [(length * reveal - 0.03, "braam")]
    return scene, cues


def build_props(channel: Channel, segments: list[Segment], durations: list[float], leads: list[float],
                words: list[dict], title: str, workdir: Path,
                intro: float = 0.0) -> tuple[dict, list[tuple[float, str]], list[str]]:
    assets = Assets(channel, workdir)
    scenes, cues, cuts, quiet = [], [] if intro else [(0.0, "impact")], [], []
    t, chapter_no, hook_end, last_fx, n_trans = 0.0, 0, None, 0.0, 0
    for i, (seg, dur, lead) in enumerate(zip(segments, durations, leads)):
        start, end = t, t + dur
        if i == 0 and intro:
            start = intro            # the flip-book fills the silence before the first word
        if seg.chapter:
            chapter_no += 1
            if chapter_no == 1 and t > 0:
                hook_end = t
                scenes.append({"type": "title", "start": t, "end": t + TITLE_CARD, "channel": channel.name.upper(),
                               "lines": _title_lines(title)})
                # the one riser of the video: it peaks as the title slams in (Magnates/LA hook -> title)
                cues += [(t + 0.1, "riser"), (t - 0.2, "whoosh"), (t + 0.1, "impact")]
                quiet.append([t, t + TITLE_CARD])
                start = t + TITLE_CARD
            card_end = min(start + CHAPTER_CARD, end - 1.0)
            scenes.append({"type": "chapter", "start": start, "end": card_end, "number": chapter_no, "title": seg.chapter})
            cues += [(start - 0.2, "whoosh"), (start + 0.05, "impact")]
            last_fx = card_end
            cuts.append(start)
            quiet.append([start, card_end])
            start = card_end
        seg_words = [w for w in words if start - 0.05 <= w["start"] < end]
        vis = seg.visual or _default_visual(seg)
        shots = vis.get("shots") or [vis]
        # shot boundaries: when each shot's `from` word is said
        bounds, cursor = [start], start
        for sh in shots[1:]:
            at = _said(seg_words, sh["cue"], cursor + 0.6) if sh.get("cue") else None
            if at is None:
                at = cursor + (end - cursor) / (len(shots) - len(bounds) + 1)
            bounds.append(at)
            cursor = at
        bounds.append(end)
        shots, bounds = _cap_holds(shots, bounds, seg, seg_words, HOOK_MAX_HOLD if hook_end is None else MAX_HOLD)
        for k, sh in enumerate(shots):
            a, b = bounds[k], bounds[k + 1]
            spec = {key: v for key, v in sh.items() if key != "cue"}
            if spec.get("type") == "stat" and not spec.get("value"):
                spec["value"] = seg.on_screen
            spec = assets.resolve(spec, b - a)
            spec.update(start=round(a, 3), end=round(b, 3),
                        words=[w for w in seg_words if a - 0.05 <= w["start"] < b])
            scenes.append(spec)
            if a - last_fx > 3.5 and a > 0.5:   # a soft swish on scene changes, never back to back
                media = spec["type"] in ("photo", "clip", "collage") and len(scenes) > 1 and scenes[-2]["type"] in ("photo", "clip", "collage")
                if media and hook_end is not None:   # body cuts between pictures: a whip or push now and then
                    n_trans += 1
                    spec["enter"] = ("whip", "zoom", "push")[n_trans % 3]
                    cues.append((a - 0.08, "whoosh" if spec["enter"] == "whip" else "swish"))
                else:
                    cues.append((a - 0.12, "swish"))
                last_fx = a
            if spec["type"] == "text" and hook_end is None:
                quiet.append([a, b])        # hook: the big words are already on screen
            if spec["type"] in ("stat", "donut", "waffle"):
                cues.append((a + 0.15, "pop"))
            if spec["type"] == "desk":
                cues += _desk_times(spec, a, b)
        t = end
    total = t
    if intro:
        scene, fx = _intro(assets, scenes, channel, intro)
        scenes.insert(0, scene)
        cues += fx
        quiet.append([0.0, intro])
        cuts.append(intro)
    cta = _cta_times(words, total, hook_end, quiet) if not channel.is_short else []
    for c in cta:
        cues += [(c + 0.9, "click"), (c + 1.75, "click"), (c + 1.8, "pop")]
    props = {
        "fps": FPS, "width": channel.size[0], "height": channel.size[1], "duration": round(total, 3), "title": title,
        "channel": channel.name.upper(), "hookEnd": round(hook_end if hook_end is not None else min(30.0, total), 3),
        "noCaptions": quiet, "scenes": scenes, "words": words, "cuts": cuts, "cta": cta,
    }
    assets.save()
    return props, cues, assets.credits


# No still picture stays up too long (andy, 2026-12-19: "the first image lasted 6 secs, isn't that too
# long"; refs: hook event every 1.5-3 s, body every 3-5 s). Animated graphics (bars, waffle, desk, map...)
# keep their time: they change on word cues.
MAX_HOLD = 4.0
HOOK_MAX_HOLD = 3.0
STILL_TYPES = ("stat", "photo", "clip", "text", "quote")
# Animated graphics (versus, donut, bars, line...) build on word cues, but a 12 s "A vs B" card still drags
# (andy, 19 Dec). Past GRAPHIC_HOLD they alternate with footage and come back, ending on the graphic so a
# late reveal ("...and McDonald's") still lands on it.
GRAPHIC_HOLD = 6.0
NO_SPLIT = ("desk", "map", "intro", "chapter", "title", "timeline", "collage")


def _cap_holds(shots: list[dict], bounds: list[float], seg: Segment, seg_words: list[dict],
               cap: float) -> tuple[list[dict], list[float]]:
    """Split any still shot longer than `cap` (+0.5 s slack): it keeps its first part, then fresh footage of
    the same subject (a stat's own background, the photo's subject, a new clip of the same search, then the
    segment's b-roll) takes over, cut on a word start so the change lands with the voice."""
    out, cut = [], [bounds[0]]
    for k, sh in enumerate(shots):
        a, b = bounds[k], bounds[k + 1]
        kind = sh.get("type", "clip")
        queries = [q for q in (sh.get("bgBroll"), sh.get("broll"), sh.get("image"),
                               getattr(seg, "broll_query", "")) if q] or ["city street"]
        if kind not in STILL_TYPES and kind not in NO_SPLIT and b - a > GRAPHIC_HOLD + 0.5:
            n = max(3, int((b - a) // cap))
            n += 1 - n % 2                      # odd: graphic, footage, graphic (... ends on the graphic)
            step = (b - a) / n
            for j in range(n):
                if j:
                    t = a + j * step
                    starts = [w["start"] for w in seg_words if cut[-1] + 1.5 < w["start"] < b - 1.5]
                    cut.append(min(starts, key=lambda s: abs(s - t)) if starts else t)
                q = queries[(j // 2) % len(queries)]
                out.append(sh if j % 2 == 0 else {"type": "clip", "broll": q, "brollAlt": [x for x in queries if x != q]})
            cut.append(b)
            continue
        if kind not in STILL_TYPES or b - a <= cap + 0.5:
            out.append(sh)
            cut.append(b)
            continue
        n = -(-(b - a) // cap)  # ceil
        step = (b - a) / n
        out.append(sh)
        for j in range(1, int(n)):
            t = a + j * step
            starts = [w["start"] for w in seg_words if cut[-1] + 1.5 < w["start"] < b - 1.5]
            if starts:
                t = min(starts, key=lambda s: abs(s - t))
            cut.append(t)
            q = queries[(j - 1) % len(queries)]
            out.append({"type": "clip", "broll": q, "brollAlt": [x for x in queries if x != q]})
        cut.append(b)
    return out, cut


def _cta_times(words: list[dict], total: float, hook_end: float | None, quiet: list) -> list[float]:
    """When the like + subscribe nudge shows (andy, 2026-12-18: a CTA in every video). Where the narration
    says "subscribe" (WRITER.md: one short line about a third in, after a payoff), else about 35% in.
    Never in the hook, on a title/chapter card, or in the last 20 s (end screen)."""
    def free(t: float) -> bool:
        return (t > (hook_end or 30.0) + 5 and t + 3.6 < total - 20
                and not any(a - 0.5 < t + 3.6 and t < b + 0.5 for a, b in quiet))
    said = [w["start"] for w in words if _norm(w["text"]).startswith("subscri")]
    for t in said:
        if free(t - 0.6):
            return [round(t - 0.6, 3)]
    for k in range(0, 200):   # nearest free moment to 35%
        for t in (total * 0.35 + k * 0.5, total * 0.35 - k * 0.5):
            if free(t):
                return [round(t, 3)]
    return []


def _title_lines(title: str) -> list[str]:
    words = title.split()
    if len(words) <= 3:
        return [title]
    cut = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))))
    return [" ".join(words[:cut]), " ".join(words[cut:])]


def render_remotion(channel: Channel, segments: list[Segment], durations: list[float], leads: list[float],
                    narration: Path, workdir: Path, title: str, dest: Path,
                    intro: float = 0.0, draw: bool = True) -> tuple[list[tuple[float, str]], list[str]]:
    """Render the silent picture (captions burned in) to `dest`; return SFX cues and photo credits.
    With `intro`, the narration already starts `intro` seconds in (see render.add_intro).
    With draw=False only the props and assets are made; render_chunk then draws parts on other machines."""
    words = word_times(narration, segments, durations, leads) if channel.captions != "none" else []
    props, cues, credits = build_props(channel, segments, durations, leads, words, title, workdir, intro)
    props_file = workdir / "remotion-props.json"
    props_file.write_text(json.dumps(props))
    if draw:
        _draw(props_file, dest)
    return cues, credits


def _draw(props_file: Path, dest: Path, frames: str = "") -> None:
    if not (RDIR / "node_modules").exists():
        subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=RDIR, check=True)
    cmd = ["npx", "remotion", "render", "src/index.ts", "Doc", str(dest.resolve()), f"--props={props_file.resolve()}",
           f"--concurrency={os.cpu_count() or 2}", "--codec=h264", "--crf=16",
           "--muted", "--log=info"]
    if frames:
        cmd.append(f"--frames={frames}")
    if os.environ.get("REMOTION_BROWSER"):
        cmd.append(f"--browser-executable={os.environ['REMOTION_BROWSER']}")
    subprocess.run(cmd, cwd=RDIR, check=True)


def chunk_range(workdir: Path, index: int, of: int) -> tuple[int, int]:
    """Frames [a, b] (inclusive) of part `index` of `of`, split on whole seconds."""
    props = json.loads((workdir / "remotion-props.json").read_text())
    total = max(1, round(props["duration"] * props["fps"]))
    step = -(-total // of)
    step = -(-step // FPS) * FPS   # whole seconds, so every part starts on a fresh keyframe at a clean time
    a = index * step
    return a, min(total, a + step) - 1


def chunk_digest(workdir: Path, index: int, of: int) -> str:
    """Fingerprint of everything that decides how part `index` looks: its frames, the scenes, words and
    overlays near it (asset files by content, not name) and the Remotion code. Same fingerprint = the old
    drawing of that part can be reused."""
    import hashlib
    a, b = chunk_range(workdir, index, of)
    props = json.loads((workdir / "remotion-props.json").read_text())
    t0, t1 = a / FPS - 1.0, (b + 1) / FPS + 1.0
    files: dict[str, str] = {}

    def fh(v):
        if isinstance(v, dict):
            return {k: fh(x) for k, x in v.items()}
        if isinstance(v, list):
            return [fh(x) for x in v]
        if isinstance(v, str) and v.startswith("run/"):
            if v not in files:
                f = RDIR / "public" / v
                files[v] = hashlib.sha1(f.read_bytes()).hexdigest() if f.exists() else "missing"
            return files[v]
        return v

    near = lambda x: x["start"] < t1 and x["end"] > t0
    span = lambda x: x[0] < t1 and x[1] > t0
    code = hashlib.sha1()
    for f in sorted((RDIR / "src").rglob("*")) + [RDIR / "package-lock.json"]:
        if f.is_file():
            code.update(f.read_bytes())
    key = {"frames": [a, b], "code": code.hexdigest(),
           "props": {k: v for k, v in props.items() if k not in ("scenes", "words", "noCaptions", "cuts", "cta", "duration")},
           "scenes": fh([s for s in props["scenes"] if near(s)]),
           "words": [w for w in props.get("words", []) if t0 < w["start"] < t1],
           "quiet": [q for q in props.get("noCaptions", []) if span(q)],
           "cuts": [c for c in props.get("cuts", []) if t0 < c < t1],
           "cta": [c for c in props.get("cta", []) if t0 - 4 < c < t1]}
    return hashlib.sha1(json.dumps(key, sort_keys=True).encode()).hexdigest()


def render_chunk(workdir: Path, index: int, of: int, prev: Path | None = None) -> Path | None:
    """Draw part `index` of `of` of the prepared picture (one machine each) to workdir/chunks/.
    With `prev` (that part from the last render of this video, plus its .key), an unchanged part is
    copied instead of drawn again."""
    a, b = chunk_range(workdir, index, of)
    if a > b:
        return None
    dest = workdir / "chunks" / f"{index:03d}.mp4"
    dest.parent.mkdir(parents=True, exist_ok=True)
    digest = chunk_digest(workdir, index, of)
    old = prev / f"{index:03d}.mp4" if prev else None
    if old and old.exists() and (prev / f"{index:03d}.key").exists() \
            and (prev / f"{index:03d}.key").read_text().strip() == digest:
        shutil.copy2(old, dest)
        print(f"part {index}: unchanged since the last render, reused")
    else:
        _draw(workdir / "remotion-props.json", dest, f"{a}-{b}")
    dest.with_suffix(".key").write_text(digest)
    return dest


def join_chunks(workdir: Path, dest: Path) -> Path:
    """Join the drawn parts in order without re-encoding (each part starts on a keyframe)."""
    parts = sorted((workdir / "chunks").glob("*.mp4"))
    if not parts:
        raise SystemExit(f"no drawn parts in {workdir / 'chunks'}")
    lst = workdir / "chunks" / "list.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(dest)], check=True)
    return dest


def remotion_still(workdir: Path, at: float, dest: Path) -> Path:
    """A caption-free frame of the rendered picture (thumbnail background)."""
    props = json.loads((workdir / "remotion-props.json").read_text())
    props["words"] = []
    clean = workdir / "remotion-props-still.json"
    clean.write_text(json.dumps(props))
    cmd = ["npx", "remotion", "still", "src/index.ts", "Doc", str(dest.resolve()), f"--props={clean.resolve()}",
           f"--frame={int(at * FPS)}"]
    if os.environ.get("REMOTION_BROWSER"):
        cmd.append(f"--browser-executable={os.environ['REMOTION_BROWSER']}")
    subprocess.run(cmd, cwd=RDIR, check=True)
    return dest
