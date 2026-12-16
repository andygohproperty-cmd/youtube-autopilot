"""Assets + narration for the McDonald's hook test (remotion/src/hooks).

Three rewritten hooks from the deep round 2 hook study
(research/deep-round-2/hooks/REPORT.md, scripts in mcd-hooks-scripts.md).

- photos / PNGs: Pixabay Content License (free commercial use), CDN _1280 size
- music: one Pixabay track per hook, from the measured pool (hasYoutubeContentId=false at pick time)
- SFX: the Pixabay SFX kit in the project files
- voice: Kokoro-82M (Apache-2.0) via kokoro-onnx, models from the kokoro-onnx GitHub release
- textures: generated here

Run:  python tools/hook_build.py --models /tmp/kokoro
Writes remotion/public/hooks/ (git-ignored; re-create with this script).
"""
from __future__ import annotations

import argparse
import io
import json
import re
import shutil
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "remotion" / "public" / "hooks"
CDN = "https://cdn.pixabay.com/photo/"
SR = 24000

PHOTOS = {
    "sign": "2014/07/08/13/43/donalds-387237.jpg",
    "street": "2019/10/25/09/09/city-4576420.jpg",
    
    "carhop": "2019/05/13/19/03/snack-4200689.jpg",
    "grill": "2016/11/19/12/44/burgers-1839090.jpg",
    "fries": "2013/03/01/18/04/french-fries-87385.jpg",
}
PNGS = {
    "milkshake": "2018/04/03/19/40/milkshake-3287788.png",
    "cash": "2017/11/08/22/27/dollar-2931882.png",
}
MUSIC = {  # one track per hook, never reused (andy's rule)
    "A": "https://cdn.pixabay.com/audio/2026/11/28/audio_1983b24d8d.mp3",
    "B": None,  # filled from the pool: dark_suspense[0]
    "C": None,  # filled from the pool: news_urgent[0]
}
POOL = Path("/mnt/project-files/research/master-study-2026-12-16/sound-kit/pixabay-music-pool-2026-12-16.json")
SFX = [  # category prefixes in the kit; the first file of each is copied as <category>.mp3
    "swoosh_soft", "whoosh", "impact_boom", "riser", "cash", "coin", "pop", "stamp", "click", "paper",
    "typing", "ding", "sub_drop", "tension_hit", "camera", "tick", "reverse_swell", "bass_boom",
]

# Narration, one entry per beat. Keys are cue names the scenes use.
HOOKS = {
    "A": [
        ("letter", "In May 2024, McDonald's did something big companies almost never do."),
        ("letter2", "It published its own prices, just to win an argument with the internet."),
        ("receipt", "A Big Mac meal costing eighteen dollars had gone viral."),
        ("reply", "And the company's answer was simple. We don't set the prices. Our owners do."),
        ("turn", "But here's what the letter left out."),
        ("cut", "Every time that price goes up, someone takes a cut of the extra money you pay."),
        ("notcook", "And it isn't the cook. It's usually not the owner, either."),
        ("gauges", "Owners say their profits are falling. The company's operating margin? Forty-six percent."),
        ("software", "That's software money, from burgers."),
        ("deal", "The reason is a deal from the 1950s, made by a man most people have never heard of."),
        ("promise", "So let's follow your dollar, and find out who really made McDonald's so expensive."),
    ],
    "B": [
        ("place", "San Bernardino, California. 1954."),
        ("order", "A fifty-two-year-old salesman gets an order he can't explain."),
        ("eight", "One tiny burger stand wants eight milkshake mixers. Eight."),
        ("nobody", "Nobody needs eight."),
        ("drive", "So Ray Kroc drives out to see it for himself."),
        ("line", "He finds two brothers selling fifteen-cent hamburgers so fast, the line never stops."),
        ("owns", "Seven years later, he owns the whole company."),
        ("turn", "But here's the strange part. Kroc didn't get rich selling burgers."),
        ("idea", "What saved him was an idea from a man most people have never heard of."),
        ("today", "Seventy years later, that idea is why a Big Mac meal can cost eighteen dollars,"),
        ("squeeze", "and why the people who run the restaurants say they're the ones getting squeezed."),
        ("question", "So who is really getting rich?"),
    ],
    "C": [
        ("pay", "You hand over five dollars and twenty-nine cents for a Big Mac."),
        ("before", "Five years ago, it was four thirty-nine."),
        ("watch", "Watch where that extra money goes."),
        ("cook", "Some of it pays the cook."),
        ("beef", "Some pays for beef, paper and power."),
        ("owner", "Some is left for the owner of the restaurant."),
        ("slide", "But a slice of every dollar slides somewhere else,"),
        ("company", "to a company most customers think just sells burgers."),
        ("margin", "Owners say their profits are shrinking. That company's operating margin is forty-six percent."),
        ("who", "So when your burger gets pricier, who actually wins?"),
        ("deal", "The answer is a deal from the 1950s."),
        ("arches", "And once you see it, you won't look at the golden arches the same way again."),
    ],
}
VOICE = {"A": "am_michael", "B": "am_michael", "C": "am_michael"}
GAP = 0.32


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def pix(path: str) -> Image.Image:
    stem, ext = path.rsplit(".", 1)
    return Image.open(io.BytesIO(fetch(f"{CDN}{stem}_1280.{ext}")))


def word_times(text: str, start: float, end: float) -> list[dict]:
    words = text.split()
    w8 = [max(2, len(re.sub(r"[^\w$%']", "", w))) + (4 if re.search(r"[.,;:?!]$", w) else 0) for w in words]
    tot, t, out = sum(w8), start, []
    for w, k in zip(words, w8):
        d = (end - start) * k / tot
        out.append({"text": w, "start": round(t, 3), "end": round(t + d * 0.85, 3)})
        t += d
    return out


def assets(sfx_dir: Path) -> None:
    for k, v in PHOTOS.items():
        pix(v).convert("RGB").save(OUT / f"{k}.jpg", quality=88)
    for k, v in PNGS.items():
        im = pix(v)
        im.crop(im.getbbox()).save(OUT / f"{k}.png")
    pool = json.loads(POOL.read_text())["moods"]
    MUSIC["B"] = MUSIC["B"] or pool["dark_suspense"][0]["url"]
    MUSIC["C"] = MUSIC["C"] or pool["news_urgent"][0]["url"]
    for k, url in MUSIC.items():
        (OUT / f"music_{k}.mp3").write_bytes(fetch(url))
    for s in SFX:
        hits = sorted(sfx_dir.glob(f"{s}-*.mp3"))
        if hits:
            shutil.copy(hits[0], OUT / f"{s}.mp3")
    rng = np.random.default_rng(11)
    for i in range(6):
        g = rng.normal(128, 38, (540, 960)).clip(0, 255).astype(np.uint8)
        Image.fromarray(g, "L").save(OUT / f"grain{i}.png")
    lo = np.array(Image.fromarray(rng.normal(0, 1, (34, 60)).astype(np.float32)).resize((1920, 1080), Image.BICUBIC))
    fib = np.array(Image.fromarray((rng.random((1080, 1920)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)))
    paper = 236 + lo * 6 + (fib.astype(np.float32) / 255.0 - 0.5) * 10
    Image.fromarray(np.stack([paper, paper - 4, paper - 12], -1).clip(0, 255).astype(np.uint8)).save(OUT / "paper.jpg", quality=90)


def voices(models: str) -> None:
    import soundfile as sf
    from kokoro_onnx import Kokoro

    k = Kokoro(f"{models}/kokoro-v1.0.onnx", f"{models}/voices-v1.0.bin")
    meta = {}
    for hook, beats in HOOKS.items():
        chunks, words, cues, t = [np.zeros(int(0.25 * SR), dtype=np.float32)], [], {}, 0.25
        for name, text in beats:
            a, sr = k.create(text, voice=VOICE[hook], speed=1.08, lang="en-us")
            assert sr == SR
            idx = np.where(np.abs(a) > 0.01)[0]
            a = a[max(0, idx[0] - 240): idx[-1] + 480].astype(np.float32)
            dur = len(a) / SR
            gap = GAP + (0.25 if text.endswith((".", "?")) else 0)
            chunks += [a, np.zeros(int(gap * SR), dtype=np.float32)]
            words += word_times(text, t + 0.03, t + dur - 0.05)
            cues[name] = [round(t, 3), round(t + dur, 3)]
            t += dur + gap
        sf.write(OUT / f"vo_{hook}.wav", np.concatenate(chunks), SR)
        meta[hook] = {"duration": round(t + 0.8, 2), "cues": cues, "words": words}
        print(hook, f"{t:.1f}s")
    (OUT / "hooks.json").write_text(json.dumps(meta, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="/tmp/kokoro")
    ap.add_argument("--sfx-dir", default="/mnt/project-files/research/master-study-2026-12-16/sound-kit/sfx")
    ap.add_argument("--skip-assets", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not args.skip_assets:
        assets(Path(args.sfx_dir))
    voices(args.models)
    print("->", OUT)


if __name__ == "__main__":
    main()
