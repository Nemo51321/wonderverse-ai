"""Narrated video rendering with Piper TTS and aligned bilingual subtitles."""
from __future__ import annotations
import math, os, shutil, subprocess, wave
from pathlib import Path
from .art import create_scene

def _stamp(seconds):
    ms=int(seconds*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def _write_srt(path, lines, duration):
    per_scene=duration/len(lines)
    with path.open("w",encoding="utf-8") as handle:
        for i,line in enumerate(lines):
            handle.write(f"{i+1}\\n{_stamp(i*per_scene)} --> {_stamp((i+1)*per_scene)}\\n{line}\\n\\n")

def render_video(script,output_dir,video_format="shorts"):
    ffmpeg=shutil.which("ffmpeg")
    piper=shutil.which("piper")
    model=Path(os.getenv("PIPER_MODEL","models/en_US-lessac-medium.onnx"))
    if not ffmpeg: raise RuntimeError("FFmpeg is required; install it before rendering.")
    if not piper or not model.is_file(): raise RuntimeError("Natural narration unavailable: Piper and its English voice model are required. No robotic fallback will be used.")
    if video_format not in {"shorts","long"}: raise ValueError("Unsupported video format")
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    work=out/f"{script['topic_id']}_{video_format}_assets"; work.mkdir(exist_ok=True)
    width,height=(1080,1920) if video_format=="shorts" else (1920,1080)
    scenes=script["scenes"]; fa_scenes=script.get("fa_scenes",[])
    if not scenes or len(scenes)!=len(fa_scenes): raise RuntimeError("English and Persian subtitle scripts must both exist and align.")
    narration=work/"narration.wav"
    subprocess.run([piper,"--model",str(model),"--output_file",str(narration)],
                   input=script["narration"],text=True,check=True,capture_output=True)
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
            handle.write(f"file 'scene_{i:02d}.png'\\n")
            handle.write(f"duration {per_scene:.3f}\\n")
        handle.write(f"file 'scene_{len(scenes)-1:02d}.png'\\n")
    video=out/f"{script['topic_id']}_{video_format}.mp4"
    motion_filter=(f"zoompan=z='min(zoom+0.00015,1.08)':"
                   f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                   f"d=1:s={width}x{height}:fps=30,format=yuv420p")
    subprocess.run([ffmpeg,"-y","-f","concat","-safe","0","-i",str(concat),"-i",str(narration),
      "-vf",motion_filter,"-r","30","-c:v","libx264","-preset","veryfast",
      "-c:a","aac","-b:a","160k","-af","apad","-t",str(duration),"-movflags","+faststart",str(video)],
      check=True,capture_output=True,cwd=str(work))
    en_srt=out/f"{script['topic_id']}_{video_format}.en.srt"
    fa_srt=out/f"{script['topic_id']}_{video_format}.fa.srt"
    _write_srt(en_srt,scenes,duration)
    _write_srt(fa_srt,fa_scenes,duration)
    return video,fa_srt
