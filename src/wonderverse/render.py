"""Narrated video rendering with topic-specific original illustrations."""
from __future__ import annotations
import math, shutil, subprocess, wave
from pathlib import Path
from .art import create_scene

def render_video(script,output_dir,video_format="shorts"):
    ffmpeg=shutil.which("ffmpeg"); speaker=shutil.which("espeak-ng") or shutil.which("espeak")
    if not ffmpeg: raise RuntimeError("FFmpeg is required; install it before rendering.")
    if not speaker: raise RuntimeError("espeak-ng is required for narration; refusing to create a silent upload.")
    if video_format not in {"shorts","long"}: raise ValueError("Unsupported video format")
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    work=out/f"{script['topic_id']}_{video_format}_assets"; work.mkdir(exist_ok=True)
    width,height=(1080,1920) if video_format=="shorts" else (1920,1080)
    scenes=script["scenes"]
    if not scenes: raise RuntimeError("A video must contain at least one scene.")
    narration=work/"narration.wav"
    subprocess.run([speaker,"-s","145","-w",str(narration),script["narration"]],check=True,capture_output=True)
    with wave.open(str(narration),"rb") as audio:
        spoken_seconds=audio.getnframes()/float(audio.getframerate())
    duration=max(45,math.ceil(spoken_seconds+2)) if video_format=="shorts" else max(61,math.ceil(spoken_seconds+2))
    if video_format=="shorts" and duration>60: raise RuntimeError("Narration exceeds the 60-second Shorts limit.")
    if video_format=="long" and duration>900: raise RuntimeError("Narration exceeds the 15-minute limit.")
    per_scene=duration/len(scenes)
    for index,text in enumerate(scenes):
        frame=create_scene(script["topic_id"],text,index,width,height)
        frame.save(work/f"scene_{index:02d}.png",optimize=True)
    concat=work/"scenes.txt"
    with concat.open("w",encoding="utf-8") as handle:
        for i in range(len(scenes)):
            handle.write(f"file 'scene_{i:02d}.png'\n")
            handle.write(f"duration {per_scene:.3f}\n")
        handle.write(f"file 'scene_{len(scenes)-1:02d}.png'\n")
    video=out/f"{script['topic_id']}_{video_format}.mp4"
    motion_filter=(f"zoompan=z='min(zoom+0.00015,1.08)':"
                   f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                   f"d=1:s={width}x{height}:fps=30,format=yuv420p")
    subprocess.run([ffmpeg,"-y","-f","concat","-safe","0","-i",str(concat),"-i",str(narration),
      "-vf",motion_filter,"-r","30","-c:v","libx264","-preset","veryfast",
      "-c:a","aac","-b:a","128k","-af","apad","-t",str(duration),"-movflags","+faststart",str(video)],
      check=True,capture_output=True,cwd=str(work))
    srt=out/f"{script['topic_id']}_{video_format}.srt"
    def stamp(seconds):
        ms=int(seconds*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    with srt.open("w",encoding="utf-8") as handle:
        for i,line in enumerate(scenes):
            handle.write(f"{i+1}\n{stamp(i*per_scene)} --> {stamp((i+1)*per_scene)}\n{line}\n\n")
    return video,srt
