# Velnara Video Production

A Hermes Agent skill for planning and editing videos with Python and FFmpeg. It assembles still images and footage into an MP4, with optional titles, narration, and music. The renderer can keep a 720p master, export a smaller Discord copy, and generate a contact sheet for review.

## Install in Hermes

Clone this repository into your Hermes profile's skills directory so Hermes can load the skill and its renderer together. For a Docker deployment, use the host directory mounted as the Hermes profile. [Hermes skills documentation](https://hermesagent.com/docs/user-guide/features/skills)

```sh
velnara_skills_dir="${HERMES_HOME:-$HOME/.hermes}/skills/creative"
mkdir -p "$velnara_skills_dir"
git clone https://github.com/Widyasa/velnara-video-production.git \
  "$velnara_skills_dir/velnara-video-production"
```

The renderer requires Python 3.9 or later, FFmpeg with `libx264` and `drawtext`, and FFprobe. For title overlays, install DejaVu Sans on the machine running Hermes.

## Render a video

Ask Hermes to use the `velnara-video-production` skill, or run the renderer directly. Put the timeline JSON, images, footage, and optional audio in one job directory. The example below assumes you run the command from that directory. [Timeline schema](references/timeline.md)

```sh
python3 "$velnara_skills_dir/velnara-video-production/scripts/render.py" \
  timeline.json video.mp4 --max-mib 9 --contact-sheet
```

The output report includes the video duration, dimensions, codecs, master path, and attachment path. The attachment budget can vary with your Discord setup.
