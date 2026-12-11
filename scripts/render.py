#!/usr/bin/env python3
"""Render a small Velnara scene manifest into a Discord-ready MP4."""

import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


FPS = 24
SIZES = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (720, 720)}
IMAGES = {".jpg", ".jpeg", ".png", ".webp"}
VIDEOS = {".mp4", ".mov", ".mkv", ".webm"}
AUDIO = {".aac", ".flac", ".m4a", ".mp3", ".ogg", ".opus", ".wav"}


def ffmpeg(directory, *arguments):
    subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
         "-filter_threads", "2", "-filter_complex_threads", "2", *map(str, arguments)],
        cwd=directory,
        check=True,
    )


def asset(root, value, extensions):
    if not isinstance(value, str) or not value:
        raise ValueError("Every asset needs a file path.")
    path = (root / value).resolve()
    if not path.is_relative_to(root) or not path.is_file() or path.suffix.lower() not in extensions:
        raise ValueError(f"Invalid or missing asset inside the job directory: {value}")
    return path


def render_scene(folder, index, scene, source, frames, width, height):
    seconds = frames / FPS
    is_still = source.suffix.lower() in IMAGES
    zoom = is_still and scene.get("motion", True)
    fit = scene.get("fit", "contain")
    if fit not in {"cover", "contain"}:
        raise ValueError(f"Unsupported fit for scene {index + 1}: {fit}")
    scale = 2 if zoom else 1
    canvas_w, canvas_h = scale * width, scale * height
    aspect = "increase" if fit == "cover" else "decrease"
    filters = [
        f"scale={canvas_w}:{canvas_h}:force_original_aspect_ratio={aspect}:force_divisible_by=2",
        (f"crop={canvas_w}:{canvas_h}" if fit == "cover"
         else f"pad={canvas_w}:{canvas_h}:(ow-iw)/2:(oh-ih)/2:color=0x131720"),
        "setsar=1",
    ]
    if zoom:
        progress = f"on/{max(1, frames - 1)}"
        filters.append(
            f"zoompan=z='1+0.055*(1-cos(PI*{progress}))/2':"
            f"x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d={frames}:s={width}x{height}:fps={FPS}"
        )
    else:
        filters.extend([f"fps={FPS}", f"tpad=stop_mode=clone:stop_duration={seconds:.6f}"])

    title = scene.get("title", "")
    if not isinstance(title, str):
        raise ValueError(f"The title of scene {index + 1} must be text.")
    if title:
        title_file = f"title-{index:04d}.txt"
        (folder / title_file).write_text(title, encoding="utf-8")
        filters.append(
            f"drawtext=font=DejaVu Sans:textfile={title_file}:expansion=none:"
            f"fontsize={round(width * 0.045)}:fontcolor=white:line_spacing=7:"
            "x=w*0.075:y=h*0.80-text_h:shadowcolor=black:shadowx=2:shadowy=2:"
            "box=1:boxcolor=0x10141D@0.76:boxborderw=12:fix_bounds=1"
        )
    name = f"scene-{index:04d}.mp4"
    ffmpeg(folder, "-protocol_whitelist", "file,pipe", "-i", source,
           "-map", "0:v:0", "-vf", ",".join(filters), "-frames:v", frames, "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
           "-threads", "2", "-video_track_timescale", "24000", name)
    return name


def combine(folder, names, narration, music, seconds):
    (folder / "concat.txt").write_text(
        "".join(f"file '{name}'\n" for name in names), encoding="utf-8"
    )
    inputs = []
    for source in (narration, music):
        if source:
            inputs.extend(["-protocol_whitelist", "file,pipe", "-i", source])
    if narration and music:
        audio = [
            "-filter_complex",
            "[1:a]loudnorm=I=-16:TP=-2:LRA=11,apad[voice];"
            "[2:a]loudnorm=I=-29:TP=-3:LRA=11,apad[bed];"
            "[voice][bed]amix=inputs=2:normalize=0,alimiter=limit=0.84:level=0[audio]",
            "-map", "[audio]",
        ]
    elif inputs:
        level = "-16" if narration else "-21"
        audio = ["-map", "1:a:0", "-af", f"loudnorm=I={level}:TP=-2:LRA=11,apad"]
    else:
        audio = ["-an"]
    ffmpeg(folder, "-f", "concat", "-safe", "1", "-i", "concat.txt", *inputs,
           "-map", "0:v:0", *audio, "-t", f"{seconds:.6f}", "-c:v", "copy",
           "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart",
           "master.mp4")


def probe(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        check=True, capture_output=True, text=True,
    )
    details = json.loads(result.stdout)
    video = next(stream for stream in details["streams"] if stream["codec_type"] == "video")
    audio = next((stream for stream in details["streams"] if stream["codec_type"] == "audio"), None)
    return {
        "seconds": float(details["format"]["duration"]),
        "width": video["width"], "height": video["height"],
        "video_codec": video["codec_name"], "pixel_format": video["pix_fmt"],
        "audio_codec": audio["codec_name"] if audio else None,
        "bytes": path.stat().st_size,
    }


def discord_preview(folder, master, size_limit, details):
    audio_rate = 96 if details["audio_codec"] else 0
    seconds = details["seconds"]
    video_rate = int(size_limit * 8 * 0.93 / seconds / 1000) - audio_rate
    if video_rate < 160:
        raise ValueError("Attachment budget is too low for this duration. Split the export into parts.")
    horizontal = details["width"] > details["height"]
    vertical = details["width"] < details["height"]
    width, height = (854, 480) if horizontal else (480, 854) if vertical else (480, 480)
    encode = ["-i", master, "-vf", f"scale={width}:{height}", "-c:v", "libx264",
              "-preset", "veryfast", "-b:v", f"{video_rate}k", "-pix_fmt", "yuv420p",
              "-threads", "2", "-passlogfile", "discord-encode"]
    ffmpeg(folder, *encode, "-pass", "1", "-an", "-f", "null", os.devnull)
    ffmpeg(folder, *encode, "-pass", "2", "-c:a", "aac", "-b:a", "96k",
           "-movflags", "+faststart", "discord.mp4")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--max-mib", type=float)
    parser.add_argument("--contact-sheet", action="store_true")
    args = parser.parse_args()
    manifest, output = args.manifest.resolve(), args.output.resolve()
    root = manifest.parent
    if output.suffix.lower() != ".mp4" or output.parent != root:
        raise ValueError("Save the output as an MP4 in the manifest directory.")
    if args.max_mib is not None and (not math.isfinite(args.max_mib) or args.max_mib <= 0):
        raise ValueError("--max-mib must be a positive number.")
    for executable in ("ffmpeg", "ffprobe"):
        if shutil.which(executable) is None:
            raise ValueError(f"{executable} is required.")
    timeline = json.loads(manifest.read_text(encoding="utf-8"))
    width, height = SIZES[timeline.get("ratio", "16:9")]
    scenes = timeline["scenes"]
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("The timeline must contain at least one scene.")
    frame_counts = [round(float(scene["seconds"]) * FPS) for scene in scenes]
    if min(frame_counts) < 1:
        raise ValueError("Each scene must last at least one frame.")
    sources = [asset(root, scene["file"], IMAGES | VIDEOS) for scene in scenes]
    narration = asset(root, timeline["narration"], AUDIO) if timeline.get("narration") else None
    music = asset(root, timeline["music"], AUDIO) if timeline.get("music") else None
    possible_outputs = {output, output.with_suffix(".discord.mp4"), output.with_suffix(".contact.jpg")}
    if possible_outputs & {*sources, narration, music}:
        raise ValueError("The export paths must differ from the source files.")
    seconds = sum(frame_counts) / FPS
    with tempfile.TemporaryDirectory(prefix=".velnara-render-", dir=root) as temp:
        folder = Path(temp)
        names = [
            render_scene(folder, index, scene, source, frames, width, height)
            for index, (scene, source, frames) in enumerate(zip(scenes, sources, frame_counts))
        ]
        combine(folder, names, narration, music, seconds)
        master = folder / "master.mp4"
        details = probe(master)
        if (
            abs(details["seconds"] - seconds) > 2 / FPS
            or (details["width"], details["height"]) != (width, height)
            or details["video_codec"] != "h264" or details["pixel_format"] != "yuv420p"
            or details["audio_codec"] != ("aac" if narration or music else None)
        ):
            raise ValueError(f"Master verification failed: {details}")
        master.replace(output)
        delivered = output
        preview_error = None
        if args.max_mib is not None:
            size_limit = int(args.max_mib * 1024 * 1024)
            if details["bytes"] > size_limit:
                try:
                    discord_preview(folder, output, size_limit, details)
                    preview = folder / "discord.mp4"
                    if preview.stat().st_size > size_limit:
                        raise ValueError("Discord copy exceeds the attachment budget.")
                    delivered = output.with_suffix(".discord.mp4")
                    preview.replace(delivered)
                except (ValueError, subprocess.CalledProcessError) as error:
                    delivered, preview_error = None, str(error)
        contact = None
        if args.contact_sheet:
            ffmpeg(folder, "-i", output, "-vf",
                   f"fps={9 / seconds:.8f},scale=320:-2,tile=3x3:padding=5:margin=6:color=0x131720",
                   "-frames:v", "1", "-update", "1", "contact.jpg")
            contact = output.with_suffix(".contact.jpg")
            (folder / "contact.jpg").replace(contact)
        print(json.dumps({
            "master_file": str(output), "master": details, "scene_count": len(scenes),
            "discord_file": str(delivered) if delivered else None,
            "discord_bytes": delivered.stat().st_size if delivered else None,
            "discord_error": preview_error, "contact_sheet": str(contact) if contact else None,
        }))


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError, StopIteration, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
