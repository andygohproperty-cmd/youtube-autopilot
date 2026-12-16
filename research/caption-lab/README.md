# Caption lab (16 Dec 2026)

- `plan.json`: the first 7 segments (~35 s) of the McDonald's video. Pushing a change to it runs
  `.github/workflows/caption-lab.yml`, which renders it and commits `bundle/` (Remotion props, run assets, mixed audio).
- Render a caption style over the same picture and sound:
  `cp bundle/public/run/* ../../remotion/public/run/`, set `"captionStyle"` (clean / redbox / karaoke) and
  width/height 1920x1080 in a copy of `bundle/remotion-props.json`, then `npx remotion render src/index.ts Doc out.mp4 --props=...`
  and mux `bundle/audio.m4a`.
- Study, measurements and the three renders: project files `research/deep-round-2/captions/`.
