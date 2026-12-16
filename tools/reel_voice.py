"""Narration + word timings for the McDonald's motion-kit demo reel.

Voice: Kokoro-82M (Apache-2.0) via kokoro-onnx, voice af_heart (in the biz channel's voice pool).
Model files come from the kokoro-onnx GitHub release:
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin

Word times are spread over each sentence by length (no aligner model is reachable from the build box);
good enough for scene cues and caption pages, not for karaoke-style word highlighting.

Run:  python tools/reel_voice.py --models /tmp/kokoro
Writes remotion/public/reel/vo.wav and remotion/public/reel/words.json.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "remotion" / "public" / "reel"
PLAN = ROOT / "queue" / "review" / "biz_explainers-20261102.json"
SR = 24000
GAP = 0.35  # silence between segments


def word_times(text: str, start: float, end: float) -> list[dict]:
    """Spread words over [start, end] by character weight; punctuation adds a small pause."""
    words = text.split()
    weights = []
    for w in words:
        core = re.sub(r"[^\w$%']", "", w)
        weights.append(max(2, len(core)) + (4 if re.search(r"[.,;:?!]$", w) else 0))
    total = sum(weights)
    out, t = [], start
    for w, k in zip(words, weights):
        d = (end - start) * k / total
        pause = (end - start) * 4 / total if re.search(r"[.,;:?!]$", w) else 0
        out.append({"text": w, "start": round(t, 3), "end": round(t + d - pause * 0.8, 3)})
        t += d
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="/tmp/kokoro")
    ap.add_argument("--segments", type=int, default=12)
    args = ap.parse_args()
    from kokoro_onnx import Kokoro

    k = Kokoro(f"{args.models}/kokoro-v1.0.onnx", f"{args.models}/voices-v1.0.bin")
    segs = json.loads(PLAN.read_text())["plan"]["segments"][: args.segments]
    OUT.mkdir(parents=True, exist_ok=True)
    chunks, words, seg_times, t = [], [], [], 0.0
    for i, g in enumerate(segs):
        a, sr = k.create(g["narration"], voice="af_heart", speed=1.1, lang="en-us")
        assert sr == SR
        idx = np.where(np.abs(a) > 0.01)[0]
        a = a[max(0, idx[0] - 240) : idx[-1] + 480]
        dur = len(a) / SR
        chunks += [a, np.zeros(int(GAP * SR), dtype=a.dtype)]
        words += word_times(g["narration"], t + 0.03, t + dur - 0.05)
        seg_times.append({"i": i, "start": round(t, 3), "end": round(t + dur, 3), "text": g["narration"]})
        t += dur + GAP
    sf.write(OUT / "vo.wav", np.concatenate(chunks), SR)
    (OUT / "words.json").write_text(json.dumps({"duration": round(t + 0.6, 2), "segments": seg_times, "words": words}, indent=1))
    print(f"{t:.2f}s, {len(words)} words -> {OUT}")


if __name__ == "__main__":
    main()
