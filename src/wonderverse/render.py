"""Procedural video rendering using Pillow, FFmpeg and espeak-ng."""
from __future__ import annotations
import math, shutil, subprocess, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def _font(size,bold=False):
    candidate="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(candidate,size) if Path(candidate).exists() else ImageFont.load_default()

def _wrap(draw,text,font,max_width):
    words,lines,current=text.split(),[],""
    for word in words:
        trial=f"{current} {word}".strip()
        if draw.textbbox((0,0),trial,font=font)[2]<=max_width: current=trial
        else:
            if current: lines.append(current)
            current=word
    if current: lines.append(current)
    return lines

def render_video(script,output_dir,video_format="shorts"):
    ffmpeg=shutil.which("ffmpeg"); speaker=shutil.which("espeak-ng") or shutil.which("espeak")
    if not ffmpeg: raise RuntimeError("FFmpeg is required; install it before rendering.")
    if not speaker: raise RuntimeError("espeak-ng is required for narration; refusing to create a silent upload.")
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    work=out/f"{script['topic_id']}_{video_format}_assets"; work.mkdir(exist_ok=True)
    width,height=(1080,1920) if video_format=="shorts" else (1920,1080)
    scenes=script["scenes"]
    narration=work/"narration.wav"
    subprocess.run([speaker,"-s","145","-w",str(narration),script["narration"]],check=True,capture_output=True)
    with wave.open(str(narration),"rb") as audio:
        spoken_seconds=audio.getnframes()/float(audio.getframerate())
    duration=max(45,math.ceil(spoken_seconds+2)) if video_format=="shorts" else max(61,math.ceil(spoken_seconds+2))
    if video_format=="shorts" and duration>60: raise RuntimeError("Narration exceeds the 60-second Shorts limit.")
    if video_format=="long" and duration>900: raise RuntimeError("Long-form narration exceeds the configured 15-minute limit.")
    per_scene=duration/len(scenes)
    for index,text in enumerate(scenes):
        img=Image.new("RGB",(width,height),(13+index*4,18+index*3,42+index*5)); draw=ImageDraw.Draw(img)
        for ring in range(5):
            margin=80+ring*45
            draw.ellipse((margin,margin,width-margin,height-margin),outline=(55+ring*12,75+ring*8,130+ring*10),width=5)
        font=_font(64 if video_format=="shorts" else 72,True)
        lines=_wrap(draw,text,font,width-180); line_h=90 if video_format=="shorts" else 100
        y=(height-len(lines)*line_h)//2
        for line in lines:
            box=draw.textbbox((0,0),line,font=font); x=(width-(box[2]-box[0]))//2
            draw.text((x+3,y+3),line,font=font,fill=(0,0,0))
            draw.text((x,y),line,font=font,fill=(245,242,235)); y+=line_h
        draw.text((60,height-130),"WONDERVERSE",font=_font(30,True),fill=(198,167,119))
        img.save(work/f"scene_{index:02d}.png")
    concat=work/"scenes.txt"
    with concat.open("w",encoding="utf-8") as f:
        for i in range(len(scenes)):
            f.write(f"file 'scene_{i:02d}.png'\n"); f.write(f"duration {per_scene:.3f}\n")
        f.write(f"file 'scene_{len(scenes)-1:02d}.png'\n")
    video=out/f"{script['topic_id']}_{video_format}.mp4"
    subprocess.run([ffmpeg,"-y","-f","concat","-safe","0","-i",str(concat),"-i",str(narration),
      "-vf",f"scale={width}:{height},format=yuv420p","-r","30","-c:v","libx264","-preset","veryfast",
      "-c:a","aac","-b:a","128k","-af","apad","-t",str(duration),"-movflags","+faststart",str(video)],
      check=True,capture_output=True,cwd=str(work))
    srt=out/f"{script['topic_id']}_{video_format}.srt"
    def stamp(seconds):
        ms=int(seconds*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    with srt.open("w",encoding="utf-8") as f:
        for i,line in enumerate(scenes):
            f.write(f"{i+1}\n{stamp(i*per_scene)} --> {stamp((i+1)*per_scene)}\n{line}\n\n")
    return video,srt
