"""Build assets/sfx/ from the Pixabay SFX kit (all checked hasYoutubeContentId=false, not AI-generated,
Pixabay Content License: commercial use, no attribution needed).

Each file is trimmed of silence, capped in length, normalised to the same short-term peak loudness
(-14 LUFS momentary max, so a click and a boom start equal and the mix sets their level), and analysed:
`peak` = where its energy peaks (what lines up with the visual event), `lowness` = share of energy
under 200 Hz (big vs small). Run: python tools/sfx_kit.py <kit dir with sfx/*.mp3 + pixabay-sfx-kit.json>
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 48000
OUT = Path(__file__).resolve().parent.parent / "assets" / "sfx"
MAX_LEN = {"riser": 8.0, "reverse_swell": 6.0, "heartbeat": 4.0, "tick": 4.0, "typing": 4.0, "crowd_gasp": 3.0,
           "bass_boom": 4.0, "impact_boom": 4.0, "sub_drop": 4.0, "tension_hit": 4.0}


def load(p: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(p), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def k_weight(x: np.ndarray) -> np.ndarray:
    from scipy.signal import bilinear, lfilter
    # BS.1770 K-weighting (shelf + high-pass), good enough at 48 kHz
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
    return lfilter(b2, a2, lfilter(b1, a1, x, axis=0), axis=0)


def momentary_max(x: np.ndarray) -> float:
    y = k_weight(x)
    p = (y ** 2).sum(axis=1)
    w = int(0.4 * SR)
    if len(p) < w:
        p = np.pad(p, (0, w - len(p)))
    c = np.convolve(p, np.ones(w) / w, mode="valid")
    return float(-0.691 + 10 * np.log10(c.max() + 1e-12))


def main(kit: Path) -> None:
    meta = json.loads((kit / "pixabay-sfx-kit.json").read_text())
    ids = {str(t["id"]): (fam, t["url"]) for fam, v in meta.items() for t in v}
    index = []
    for f in sorted((kit / "sfx").glob("*.mp3")):
        fam, sid = f.stem.rsplit("-", 1)
        x = load(f)
        env = np.sqrt(np.convolve((x ** 2).mean(axis=1), np.ones(480) / 480, mode="same"))
        on = np.where(env > env.max() * 10 ** (-50 / 20))[0]
        if not len(on) or env.max() < 1e-4:
            print(f"skip {f.name}: silent")
            continue
        a = max(0, on[0] - 48)
        b = min(len(x), on[-1] + 480)
        x = x[a:b][: int(MAX_LEN.get(fam, 2.5) * SR)]
        fade = min(len(x) // 4, int(0.08 * SR))
        x[-fade:] *= np.linspace(1, 0, fade)[:, None]
        x[:24] *= np.linspace(0, 1, 24)[:, None]
        gain = 10 ** ((-14.0 - momentary_max(x)) / 20)
        x = x * gain
        pk = float(np.abs(x).max())
        if pk > 0.97:                       # keep true peaks under full scale
            x *= 0.97 / pk
        env = np.sqrt(np.convolve((x ** 2).mean(axis=1), np.ones(480) / 480, mode="same"))
        spec = np.abs(np.fft.rfft(x.mean(axis=1)))
        fr = np.fft.rfftfreq(len(x), 1 / SR)
        low = float((spec[fr < 200] ** 2).sum() / ((spec ** 2).sum() + 1e-12))
        dest = OUT / fam / f"{fam}-{sid}.mp3"
        dest.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                        "-c:a", "libmp3lame", "-b:a", "192k", str(dest)], input=x.astype(np.float32).tobytes(), check=True)
        index.append({"file": f"{fam}/{dest.name}", "family": fam, "len": round(len(x) / SR, 3),
                      "peak": round(int(env.argmax()) / SR, 3), "lowness": round(low, 3),
                      "source": f"pixabay:{sid}", "url": ids.get(sid, (fam, ""))[1]})
        print(f"{dest.name:28s} {len(x) / SR:5.2f}s peak {index[-1]['peak']:.2f}s low {low:.2f}")
    (OUT / "index.json").write_text(json.dumps({
        "_licence": "Pixabay Content License (free commercial use, no attribution). Every file checked "
                    "hasYoutubeContentId=false and isAiGenerated=false on 2026-12-16.",
        "_level": "each file normalised to -14 LUFS momentary max; sound.py sets the level per family",
        "sounds": index}, indent=1))
    print(len(index), "sounds")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
