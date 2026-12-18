"""Measure licensed tracks once and write assets/music/index.json for musicplan.py.

Input: a JSON list of tracks [{"id", "mood", "name", "by", "url"}] (Pixabay, each checked NOT Content ID
registered and not AI-made). Each is downloaded to assets/music/.cache and analysed with
autopilot.musiclib (tempo, downbeats, sections, energy, ending, brightness, voice-band share).
Tracks already in the index are kept; new ones are added.

    python tools/music_index.py candidates.json
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from autopilot.config import ASSETS_DIR          # noqa: E402
from autopilot.musiclib import analyze, character  # noqa: E402
from autopilot.sound import _fetch_pixabay         # noqa: E402

INDEX = ASSETS_DIR / "music" / "index.json"
KEEP = ("dur", "bpm", "downbeats", "sections", "level_db", "intro_end", "ending", "centroid_hz",
        "voice_share", "percussive")


def one(t: dict) -> dict | None:
    path = _fetch_pixabay(t)
    if path is None:
        return None
    try:
        a = analyze(path)
    except Exception as e:     # noqa: BLE001
        print(f"{t['id']}: analysis failed: {e}")
        return None
    rec = {k: t[k] for k in ("id", "mood", "name", "by", "url") if k in t}
    rec.update({k: a[k] for k in KEEP})
    rec.update(character(a))
    return rec


def main(src: str) -> None:
    cands = json.loads(Path(src).read_text())
    index = json.loads(INDEX.read_text()) if INDEX.exists() else {"tracks": []}
    have = {t["id"] for t in index["tracks"]}
    todo = [t for t in cands if t["id"] not in have]
    print(f"{len(todo)} new tracks to measure")
    with ProcessPoolExecutor() as ex:
        for rec in ex.map(one, todo):
            if rec:
                index["tracks"].append(rec)
    index["_note"] = ("Pixabay Content License tracks, each checked hasYoutubeContentId=false and not AI-made "
                      "when added; measured by tools/music_index.py. musicplan.py picks from here; a track "
                      "is used by one video only, ever.")
    index["tracks"].sort(key=lambda t: (t["mood"], t["id"]))
    INDEX.write_text(json.dumps(index, separators=(",", ":")))
    print(f"index: {len(index['tracks'])} tracks")


if __name__ == "__main__":
    main(sys.argv[1])
