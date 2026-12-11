# Timeline and export

Write `timeline.json` in the job directory. Use file paths relative to that directory.

```json
{
  "ratio": "9:16",
  "scenes": [
    {"file": "opening.jpg", "seconds": 4.5, "title": "A better morning", "fit": "cover"},
    {"file": "product.mp4", "seconds": 6, "fit": "contain"},
    {"file": "closing.png", "seconds": 4, "title": "Discover the collection", "motion": false}
  ],
  "narration": "voice.wav",
  "music": "bed.mp3"
}
```

- `ratio` accepts `16:9`, `9:16`, or `1:1`. All masters use 24 frames per second and 720p along the shorter side.
- Each scene needs an image or video and a positive duration in seconds. The renderer rounds timings to the nearest frame, trims longer clips, and holds the final frame of shorter clips. Stills have a gentle zoom by default. Set `motion` to `false` for text-heavy frames, logos, and shots that should hold still.
- `contain` keeps the full frame and may add neutral gutters. `cover` fills the frame with a centered crop. Set it shot by shot after checking subject placement. Titles accept plain text and explicit line breaks. Design more complex title cards as assets.
- Clip audio is muted. For speech, supplied sound effects, or important source audio, prepare a timed audio track and supply it as `narration`. Both audio fields are optional. When both are present, music is mixed underneath speech.

```bash
python3 /opt/data/skills/creative/velnara-video-production/scripts/render.py \
  /opt/data/workspace/example/timeline.json \
  /opt/data/workspace/example/video.mp4 \
  --max-mib 9 --contact-sheet
```

`--max-mib` sets a conservative attachment budget in MiB. Use the configured upload limit if you know it. The script keeps the master and makes a separate smaller copy only when necessary. Publish the path reported under `discord_file`. The optional contact sheet samples nine points across the timeline. Keep previews, intermediate files, and media from unrelated threads out of the final reply.
