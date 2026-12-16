"""Generate original, locally rendered YouTube thumbnail artwork."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def generate_thumbnail(script,output_dir,video_format="shorts"):
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    image=Image.new("RGB",(1280,720),(12,17,40))
    draw=ImageDraw.Draw(image)
    for i in range(7):
        inset=35+i*28
        draw.ellipse((inset,inset,1280-inset,720-inset),outline=(55+i*12,75+i*8,130+i*10),width=4)
    font_path="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font=ImageFont.truetype(font_path,62) if Path(font_path).exists() else ImageFont.load_default()
    words=script["title"].split(); lines=[]; current=""
    for word in words:
        trial=f"{current} {word}".strip()
        if draw.textbbox((0,0),trial,font=font)[2] <= 1080: current=trial
        else:
            if current: lines.append(current)
            current=word
    if current: lines.append(current)
    line_height=82; y=(720-len(lines)*line_height)//2
    for line in lines:
        box=draw.textbbox((0,0),line,font=font); x=(1280-(box[2]-box[0]))//2
        draw.text((x+3,y+3),line,font=font,fill=(0,0,0))
        draw.text((x,y),line,font=font,fill=(248,244,235)); y+=line_height
    brand_font=ImageFont.truetype(font_path,26) if Path(font_path).exists() else ImageFont.load_default()
    draw.text((40,665),"WONDERVERSE",font=brand_font,fill=(198,167,119))
    path=out/f"{script['topic_id']}_{video_format}_thumbnail.jpg"
    image.save(path,quality=92,optimize=True)
    return path
