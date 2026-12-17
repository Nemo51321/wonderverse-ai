"""Cinematic narrated video rendering with animated scenes and English subtitles."""
from __future__ import annotations

import math
import os
import shutil
import subprocess
import wave
from pathlib import Path

from .art import create_scene


def _stamp(seconds):
    ms = int(seconds * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1_000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def _write_srt(path, lines, duration):
    weights = [max(1, len(line.split())) for line in lines]
    total_words = sum(weights)
    cursor = 0.0
    with path.open("w", encoding="utf-8") as handle:
        for i, (line, weight) in enumerate(zip(lines, weights)):
            end = duration if i == len(lines) - 1 else cursor + duration * weight / total_words
            handle.write(f"{i + 1}\n{_stamp(cursor)} --> {_stamp(end)}\n{line}\n\n")
            cursor = end


def _run(command, *, cwd=None, input_text=None):
    subprocess.run(
        command,
        input=input_text,
        text=input_text is not None,
        check=True,
        capture_output=True,
        cwd=cwd,
    )


def render_video(script, output_dir, video_format="shorts"):
    """Render each illustrated scene as its own moving 30-fps video clip."""
    ffmpeg = shutil.which("ffmpeg")
    piper = shutil.which("piper")
    model = Path(os.getenv("PIPER_MODEL", "models/en_US-lessac-medium.onnx"))
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required; install it before rendering.")
    if not piper or not model.is_file():
        raise RuntimeError(
            "Natural narration unavailable: Piper and its English voice model "
            "are required. No robotic fallback will be used."
        )
    if video_format not in {"shorts", "long"}:
        raise ValueError("Unsupported video format")

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    work = out / f"{script['topic_id']}_{video_format}_assets"
    work.mkdir(exist_ok=True)
    width, height = (1080, 1920) if video_format == "shorts" else (1920, 1080)
    scenes = script["scenes"]
    if not scenes:
        raise RuntimeError("Narration scenes are required.")

    narration = work / "narration.wav"
    _run(
        [piper, "--model", str(model), "--output_file", str(narration)],
        input_text=script["narration"],
    )
    with wave.open(str(narration), "rb") as audio:
        spoken_seconds = audio.getnframes() / float(audio.getframerate())

    duration = (
        max(15, math.ceil(spoken_seconds + 1))
        if video_format == "shorts"
        else max(61, math.ceil(spoken_seconds + 2))
    )
    if video_format == "shorts" and duration > 60:
        raise RuntimeError("Narration exceeds the 60-second Shorts limit.")
    if video_format == "long" and duration > 900:
        raise RuntimeError("Narration exceeds the 15-minute limit.")

    total_frames = duration * 30
    weights = [max(1, len(line.split())) for line in scenes]
    total_weight = sum(weights)
    frame_counts = [total_frames * weight // total_weight for weight in weights]
    frame_counts[-1] += total_frames - sum(frame_counts)
    clip_names = []

    for index, scene_text in enumerate(scenes):
        frame = create_scene(
            script.get("visual_id", script["topic_id"]),
            scene_text,
            index,
            width,
            height,
        )
        image_name = f"scene_{index:02d}.png"
        clip_name = f"clip_{index:02d}.mp4"
        frame.save(work / image_name, optimize=True)

        frame_count = frame_counts[index]
        # Each scene gets a distinct, slow camera path rather than a static hold.
        direction = 1 if index % 2 == 0 else -1
        horizontal = (
            f"(iw-iw/zoom)*0.5+{direction}*sin(on/105)*iw*0.018"
        )
        vertical = (
            f"(ih-ih/zoom)*0.5+{(-direction)}*sin(on/135)*ih*0.012"
        )
        zoom = "min(1+on*0.00010,1.10)"
        filters = (
            f"zoompan=z='{zoom}':x='{horizontal}':y='{vertical}':"
            f"d=1:s={width}x{height}:fps=30,format=yuv420p"
        )
        _run(
            [
                ffmpeg, "-y", "-loop", "1", "-framerate", "30",
                "-i", image_name, "-frames:v", str(frame_count),
                "-vf", filters, "-an", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "20",
                "-pix_fmt", "yuv420p", clip_name,
            ],
            cwd=work,
        )
        clip_names.append(clip_name)

    concat = work / "clips.txt"
    with concat.open("w", encoding="utf-8") as handle:
        for name in clip_names:
            handle.write(f"file '{name}'\n")

    video = out / f"{script['topic_id']}_{video_format}.mp4"
    _run(
        [
            ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", "clips.txt",
            "-i", str(narration.resolve()), "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            "-af", "apad", "-t", str(duration), "-movflags", "+faststart",
            str(video.resolve()),
        ],
        cwd=work,
    )

    en_srt = out / f"{script['topic_id']}_{video_format}.en.srt"
    _write_srt(en_srt, scenes, spoken_seconds)
    return video, en_srt
