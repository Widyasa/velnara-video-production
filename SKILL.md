---
name: velnara-video-production
description: "Plan and render finished Velnara videos in Discord using Python and FFmpeg. Use for storyboard, motion graphics, editing footage, image montages, and 2–3 minute MP4 requests in hermes-video-ai."
---

# Velnara Video Production

Use the brief, target platform, and supplied assets to choose the story and visual system. In Discord, keep delivery and revisions in the current thread. If the user asks for a brief or storyboard, deliver that in text. If they ask for a finished video, create a shot plan and render it.

## Plan the edit

- Work backward from the target duration. Give each shot a role in the story and a timed duration. For 2–3 minutes, organize shots into sections with an opening hook, development, and a clear ending. Use narration or meaningful imagery to bridge sections.
- Match the requested ratio. Use 9:16 for short-form mobile and 16:9 for landscape if the platform implies it. Keep essential type and faces away from the edges and app overlays.
- Use supplied footage and brand assets first. For missing stills, call Hermes `image_generate` through OpenAI Codex if the brief calls for illustrations. Specify the framing, palette, lighting, and consistent character or product references across shots. For videos made from stills, alternate wide views and details and use restrained camera movement.
- Use a consistent type system, high contrast, and short readable titles. Keep essential on-screen lines visible long enough to read. Let cuts follow the story and narration. Keep speech intelligible and use music the user supplies or permits. For requested voice-over, use an available speech tool or a supplied narration track. If a narration track is unavailable, design a readable silent version and say so.
- Choose footage for actions and close-ups that need actual motion. Describe a still-based render as motion graphics or an animated montage. Keep factual claims, logos, likenesses, and asset permissions aligned with the brief.

## Render

Create a job directory under `/opt/data/workspace`. Copy or stage its final media assets there and create a timeline JSON. Read [references/timeline.md](references/timeline.md) for the schema and export options. Run the bundled `scripts/render.py` with Python through the Hermes `terminal` tool. It uses local FFmpeg and FFprobe and accepts stills and video clips, optional titles, and supplied narration and music.

For a longer brief, render a short representative proof first to check cropping, motion and text. Start the full render with `terminal` in background mode when it may exceed the command timeout. Use `process_manage` to wait and read the result before sending the file. Keep a 720p master and request a size-limited Discord copy when necessary. Use the returned duration, dimensions, codecs and byte size to verify the export. Inspect the contact sheet when vision is available, play or inspect representative sections, and check the end card, gutters, audio, and narration cues against the brief.

Send the verified Discord-compatible MP4 in the thread with `MEDIA:/absolute/path/to/video.mp4`. Mention the duration, ratio, and whether the clip has audio. If the upload fails, report the actual outcome and keep the master in the workspace.
