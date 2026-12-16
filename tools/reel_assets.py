"""Build the asset pack for the McDonald's motion-kit demo reel (remotion/src/reel).

Everything is licence-safe for a monetised channel:
- photos: Pixabay Content License (free commercial use, no attribution needed); AI-generated images skipped
- cut-outs: made here with rembg (MIT) + isnet-general-use (Apache-2.0)
- textures (grain, paper, dust): generated here with numpy
- music: Pixabay track with hasYoutubeContentId=false (see research sound-kit pool)
- SFX: the Pixabay SFX kit in the project files

Run:  python tools/reel_assets.py [--sfx-dir DIR]
Writes remotion/public/reel/ (git-ignored; re-create with this script).
"""
from __future__ import annotations

import argparse
import io
import shutil
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

OUT = Path(__file__).resolve().parents[1] / "remotion" / "public" / "reel"
CDN = "https://cdn.pixabay.com/photo/"

PHOTOS = {  # name: pixabay CDN path (the _1280 size is fetched)
    "sign": "2014/07/08/13/43/donalds-387237.jpg",
    "street": "2019/10/25/09/09/city-4576420.jpg",
    "burger": "2017/04/04/16/26/hamburger-2201750.jpg",
    "burger2": "2016/07/29/10/48/hamburger-1552442.jpg",
    "carhop": "2019/05/13/19/03/snack-4200689.jpg",
    "fries": "2013/03/01/18/04/french-fries-87385.jpg",
    "grill": "2016/11/19/12/44/burgers-1839090.jpg",
}
PNGS = {  # already transparent on Pixabay
    "milkshake": "2018/04/03/19/40/milkshake-3287788.png",
    "cash1": "2017/11/08/22/27/dollar-2931882.png",
    "cash2": "2018/03/25/13/09/dollar-3259363.png",
}
MUSIC = "https://cdn.pixabay.com/audio/2026/11/28/audio_1983b24d8d.mp3"  # tension_pulse 643334, CloudSystem
SFX = [  # file stems from the sound kit
    "swoosh_soft-351043", "swoosh_soft-383768", "impact_boom-352465", "impact_boom-294435",
    "riser-130954", "cash-376867", "coin-229314", "pop-402323", "pop-328170", "stamp-44189",
    "click-290204", "paper-172688", "record_scratch-108233", "glitch-379465", "ding-126626",
    "sub_drop-240472", "tension_hit-454675", "swipe_ui-522217",
]


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def pix(path: str) -> Image.Image:
    stem, ext = path.rsplit(".", 1)
    return Image.open(io.BytesIO(fetch(f"{CDN}{stem}_1280.{ext}")))


def cutout(img: Image.Image) -> Image.Image:
    from rembg import new_session, remove

    global _SESSION
    try:
        _SESSION
    except NameError:
        _SESSION = new_session("isnet-general-use")
    out = remove(img.convert("RGB"), session=_SESSION, post_process_mask=True)
    return out.crop(out.getbbox())


def save_jpg(img: Image.Image, name: str, q: int = 88) -> None:
    img.convert("RGB").save(OUT / f"{name}.jpg", quality=q)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sfx-dir", default="/mnt/project-files/research/master-study-2026-12-16/sound-kit/sfx")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    import cv2

    raw = {k: pix(v) for k, v in PHOTOS.items()}
    for k, v in PNGS.items():
        im = pix(v)
        im.crop(im.getbbox()).save(OUT / f"{k}.png")

    # Hook plate: sign cut out, and the night sky with the sign painted out behind it (2.5D layers).
    sign = raw["sign"].convert("RGB")
    sign_cut = cutout(sign)
    sign_cut = sign_cut.crop((0, 0, sign_cut.width, int(sign_cut.height * 0.62)))  # drop pole junk
    sign_cut.save(OUT / "sign_cut.png")
    a = np.array(sign)
    from rembg import remove

    mask = np.array(remove(sign, session=_SESSION, only_mask=True))
    mask = cv2.dilate((mask > 20).astype(np.uint8) * 255, np.ones((25, 25), np.uint8))
    plate = cv2.inpaint(a, mask, 12, cv2.INPAINT_TELEA)
    Image.fromarray(plate).filter(ImageFilter.GaussianBlur(3)).save(OUT / "sign_plate.jpg", quality=90)

    cutout(raw["burger"]).save(OUT / "burger_cut.png")
    cutout(raw["burger2"]).save(OUT / "burger2_cut.png")
    save_jpg(raw["street"], "street")
    save_jpg(raw["carhop"], "carhop")
    save_jpg(raw["grill"], "grill")
    # Fries sticker: a round crop of the fries photo.
    f = raw["fries"].convert("RGB")
    s = min(f.size)
    f = f.crop(((f.width - s) // 2, (f.height - s) // 2, (f.width + s) // 2, (f.height + s) // 2)).resize((900, 900))
    m = Image.new("L", f.size, 0)
    from PIL import ImageDraw

    ImageDraw.Draw(m).ellipse((0, 0, 899, 899), fill=255)
    f.putalpha(m)
    f.save(OUT / "fries_round.png")
    # Building only (the storefront), for the "renting buildings" card.
    st = raw["street"].convert("RGB")
    save_jpg(st.crop((int(st.width * 0.22), 0, int(st.width * 0.78), int(st.height * 0.86))), "building")

    # Generated textures.
    rng = np.random.default_rng(7)
    for i in range(6):  # film grain tiles, swapped every frame
        g = rng.normal(128, 38, (540, 960)).clip(0, 255).astype(np.uint8)
        Image.fromarray(g, "L").save(OUT / f"grain{i}.png")
    # Paper: low-frequency blotches + fibres, very light.
    lo = Image.fromarray(rng.normal(0, 1, (34, 60)).astype(np.float32)).resize((1920, 1080), Image.BICUBIC)
    lo = np.array(lo)
    fib = Image.fromarray((rng.random((1080, 1920)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    fib = np.array(fib).astype(np.float32) / 255.0
    paper = 236 + lo * 6 + (fib - 0.5) * 10
    tint = np.stack([paper, paper - 4, paper - 12], -1).clip(0, 255).astype(np.uint8)
    Image.fromarray(tint).save(OUT / "paper.jpg", quality=90)
    # Dust specks + hairs on transparent, for the archive look.
    for i in range(4):
        d = Image.new("LA", (960, 540), (0, 0))
        dd = ImageDraw.Draw(d)
        for _ in range(26):
            x, y, r = rng.integers(0, 960), rng.integers(0, 540), rng.integers(1, 4)
            dd.ellipse((x, y, x + r, y + r), fill=(235, int(rng.integers(120, 255))))
        for _ in range(2):
            x, y = rng.integers(0, 960), rng.integers(0, 540)
            pts = [(x + k * 3, y + int(8 * np.sin(k / 3))) for k in range(int(rng.integers(8, 20)))]
            dd.line(pts, fill=(230, 170), width=1)
        d.save(OUT / f"dust{i}.png")

    (OUT / "music.mp3").write_bytes(fetch(MUSIC))
    sfx_dir = Path(args.sfx_dir)
    for s in SFX:
        shutil.copy(sfx_dir / f"{s}.mp3", OUT / f"{s}.mp3")
    print("assets in", OUT)


if __name__ == "__main__":
    main()
