# Music

andy 2026-12-15: every video gets different music, never reused; Pixabay is fine.

- **Pixabay pool**: `pixabay.json` lists tracks by mood (`music_mood`, e.g. `documentary`). Only tracks
  NOT marked "Content ID registered" on Pixabay (`hasYoutubeContentId: false`), and not AI-made. They are
  downloaded at render time (cdn.pixabay.com) into `.cache/` (not committed).
- Each video takes 2 unused tracks (alternating per chapter). Used tracks are booked in
  `data/music/<channel>.jsonl` at render time and in the upload history, and never picked again.
- MP3s dropped in a mood folder (`documentary/`) are used first, same rule. If a track needs credit, add it
  to `credits.json` keyed by file name without `.mp3`. Pixabay tracks are credited in the description automatically.
- When the pool runs low the render log warns; add more tracks to `pixabay.json`. If all are used, the video
  falls back to generated music (`autopilot/musicgen.py`).
