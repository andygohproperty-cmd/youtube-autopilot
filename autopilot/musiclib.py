"""Music library analysis: tempo, beat grid, sections, energy and ending type for each licensed track.

Editors cut stock music on its own structure (intros, phrase/section changes, real endings, downbeats),
never at random points. This module measures that structure once per track (tools/music_index.py writes
assets/music/index.json) so the mixer can:
- start a chapter's track on a downbeat, or at the start of a section that suits the moment,
- cut or loop at section boundaries, not mid-phrase,
- end the video on the track's real ending (or ring out the last downbeat),
- pick tracks whose energy and brightness fit the chapter's mood and leave room for the voice.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

SR = 22050


def _load(path: Path, sr: int = SR) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", str(sr),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def analyze(path: Path) -> dict:
    """Structure and character of one track (times in seconds)."""
    import librosa

    y = _load(path)
    dur = len(y) / SR
    hop = 512
    tempo, beats = librosa.beat.beat_track(y=y, sr=SR, hop_length=hop, units="time")
    tempo = float(np.atleast_1d(tempo)[0])
    beats = np.asarray(beats, dtype=float)

    # Downbeats: of the 4 phases, the one whose beats carry the most low-end onset energy.
    onset = librosa.onset.onset_strength(y=y, sr=SR, hop_length=hop, fmax=200)
    if len(beats) >= 8:
        frames = librosa.time_to_frames(beats, sr=SR, hop_length=hop).clip(0, len(onset) - 1)
        phase = int(np.argmax([onset[frames[p::4]].mean() for p in range(4)]))
        downbeats = beats[phase::4]
    else:
        downbeats = beats

    # Loudness per second and the track's overall level.
    sec = int(dur)
    rms = np.array([np.sqrt(np.mean(y[i * SR:(i + 1) * SR] ** 2) + 1e-12) for i in range(max(sec, 1))])
    db = 20 * np.log10(rms + 1e-9)
    level = float(np.percentile(db, 75))
    energy = np.clip((db - level + 30) / 30, 0, 1)           # 0..1 per second, 1 = near the loud parts

    # Sections: novelty on MFCC + chroma, boundaries snapped to the nearest downbeat.
    mf = librosa.feature.mfcc(y=y, sr=SR, hop_length=hop * 4, n_mfcc=13)
    ch = librosa.feature.chroma_stft(y=y, sr=SR, hop_length=hop * 4)
    feat = np.vstack([librosa.util.normalize(mf, axis=1), ch])
    k = int(np.clip(round(dur / 20), 3, 12))
    bounds = librosa.segment.agglomerative(feat, k)
    btimes = librosa.frames_to_time(bounds, sr=SR, hop_length=hop * 4)
    if len(downbeats):
        btimes = np.array([downbeats[np.argmin(np.abs(downbeats - t))] for t in btimes])
    sections = sorted({round(float(t), 2) for t in btimes if 0 < t < dur - 4})

    # Spectral character: brightness and how much it sits in the voice band (300 Hz-3 kHz).
    S = np.abs(librosa.stft(y[: SR * 120], n_fft=2048, hop_length=1024)) ** 2
    freqs = librosa.fft_frequencies(sr=SR, n_fft=2048)
    total = S.sum() + 1e-12
    voice_share = float(S[(freqs >= 300) & (freqs <= 3000)].sum() / total)
    mag = np.sqrt(S).sum(axis=1)
    centroid = float((mag * freqs).sum() / (mag.sum() + 1e-12))
    harm, perc = librosa.effects.hpss(y[SR * 20: SR * 60])
    percussive = float(np.sum(perc ** 2) / (np.sum(harm ** 2) + np.sum(perc ** 2) + 1e-12))

    # Intro: time until the energy first reaches 80 % of the body; ending: fade-out or a hard/ringing stop.
    mid = energy[int(len(energy) * 0.2): int(len(energy) * 0.8)]
    body = float(np.median(mid)) if len(mid) else 1.0
    intro = next((i for i, e in enumerate(energy) if e >= 0.8 * body), 0)
    tail = energy[-8:] if len(energy) >= 8 else energy
    ending = "fade" if len(tail) > 3 and tail[0] > 0.5 and np.all(np.diff(tail[:-1]) <= 0.08) and tail[-2] < 0.35 else "stop"

    return {
        "dur": round(dur, 2), "bpm": round(tempo, 1), "downbeats": [round(float(t), 2) for t in downbeats],
        "sections": sections, "level_db": round(level, 1), "energy": [round(float(e), 2) for e in energy],
        "body_energy": round(body, 2), "intro_end": float(intro), "ending": ending,
        "centroid_hz": round(centroid), "voice_share": round(voice_share, 3), "percussive": round(percussive, 3),
    }


def character(a: dict) -> dict:
    """Plain labels the planner matches against a chapter's mood."""
    tempo = "slow" if a["bpm"] < 85 else "mid" if a["bpm"] < 118 else "fast"
    bright = "dark" if a["centroid_hz"] < 1100 else "bright" if a["centroid_hz"] > 2200 else "neutral"
    drive = "beat" if a["percussive"] > 0.18 else "pad"
    voice_clash = a["voice_share"] > 0.55          # busy mids fight the narration
    return {"tempo": tempo, "bright": bright, "drive": drive, "voice_clash": voice_clash}
