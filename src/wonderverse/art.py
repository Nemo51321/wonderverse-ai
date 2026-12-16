"""Original topic-aware illustrations built with Pillow primitives."""
from __future__ import annotations
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

PALETTE={"ink":(9,14,32),"navy":(18,30,62),"blue":(48,105,160),"cyan":(90,210,220),
         "gold":(224,183,112),"cream":(248,242,225),"coral":(238,126,112),"violet":(128,112,190)}

def _font(size,bold=False):
    candidates=[
      "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
      "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"]
    for path in candidates:
        if Path(path).exists(): return ImageFont.truetype(path,size)
    return ImageFont.load_default()

def _background(w,h,seed):
    top=Image.new("RGB",(w,h),(8,13,31)); bottom=Image.new("RGB",(w,h),(25,38,78))
    mask=Image.linear_gradient("L").rotate(90).resize((w,h))
    image=Image.composite(bottom,top,mask)
    draw=ImageDraw.Draw(image,"RGBA"); rng=random.Random(seed)
    for _ in range(max(50,w*h//18000)):
        x=rng.randrange(w); y=rng.randrange(h); r=rng.choice([1,2,3])
        draw.ellipse((x-r,y-r,x+r,y+r),fill=(210,225,255,rng.randrange(70,180)))
    return image

def _wrap(draw,text,font,max_width):
    words=text.split(); lines=[]; line=""
    for word in words:
        trial=f"{line} {word}".strip()
        if draw.textbbox((0,0),trial,font=font)[2]<=max_width: line=trial
        else:
            if line: lines.append(line)
            line=word
    if line: lines.append(line)
    return lines

def _scene_art(draw,topic,cx,cy,r,index):
    s=r/500
    def box(x1,y1,x2,y2): return (cx+x1*s,cy+y1*s,cx+x2*s,cy+y2*s)
    def line(points,fill,width=4):
        draw.line([(cx+x*s,cy+y*s) for x,y in points],fill=fill,width=max(2,int(width*s)),joint="curve")
    if topic=="tiny-ocean":
        draw.ellipse(box(-390,250,390,360),fill=(190,207,230),outline=(245,244,238),width=max(3,int(8*s)))
        draw.polygon([(cx-300*s,cy-100*s),(cx+300*s,cy-100*s),(cx+220*s,cy+270*s),(cx-220*s,cy+270*s)],fill=(226,232,239),outline=(255,255,255))
        draw.ellipse(box(-300,-155,300,-40),fill=(34,123,174),outline=(143,224,233),width=max(3,int(8*s)))
        draw.arc(box(-280,-145,280,-25),0,180,fill=(110,225,232),width=max(3,int(9*s)))
        draw.ellipse(box(230,-65,430,155),outline=(245,244,238),width=max(8,int(32*s)))
        draw.ellipse(box(258,-35,400,125),outline=(120,170,210),width=max(5,int(16*s)))
        if index>=1:
            draw.ellipse(box(-140,-165,95,-85),fill=(63,133,91),outline=(166,211,148),width=max(2,int(5*s)))
        if index>=2:
            draw.rectangle(box(-15,-300,28,-155),fill=(238,232,211),outline=(255,255,255))
            draw.polygon([(cx-24*s,cy-300*s),(cx+36*s,cy-300*s),(cx+52*s,cy-265*s),(cx-38*s,cy-265*s)],fill=PALETTE["coral"])
            draw.ellipse(box(-35,-335,45,-285),fill=(255,220,130))
        if index>=3:
            line([(-220,-40),(-125,-95),(-30,-45),(75,-110),(180,-40)],(180,240,240),7)
        if index>=4:
            draw.polygon([(110,-175),(210,-135),(110,-95)],fill=(245,242,225),outline=(255,255,255))
            line([(110,-175),(110,-95)],(90,110,140),5)
        if index>=5:
            draw.ellipse(box(-250,-230,-205,-185),fill=PALETTE["gold"])
    elif topic=="mirror-moon":
        draw.ellipse(box(-240,-380,240,100),fill=(224,220,205),outline=(255,245,225),width=max(3,int(7*s)))
        for x,y,rr in [(-110,-240,34),(90,-300,24),(130,-145,18)]:
            draw.ellipse(box(x-rr,y-rr,x+rr,y+rr),fill=(186,184,179))
        draw.polygon([(cx-480*s,cy+120*s),(cx+480*s,cy+120*s),(cx+390*s,cy+380*s),(cx-390*s,cy+380*s)],fill=(20,63,104))
        for k in range(6):
            yy=150+k*36
            line([(-360,yy),(360,yy)],(75,170,200),max(3,8-k))
        for i,(x,hh) in enumerate([(-260,100),(-175,170),(-85,125),(10,210),(120,145),(220,190)]):
            draw.rectangle(box(x,100-hh,x+62,100),fill=(18,30,56),outline=(110,170,190))
            for wy in range(int(120-hh),95,35):
                if index>=2 or (i+index)%2==0:
                    draw.rectangle(box(x+15,wy,x+27,wy+12),fill=(242,195,110))
        if index>=4:
            for k in range(3):
                draw.arc(box(-430-k*35,-420-k*35,430+k*35,420+k*35),210,330,fill=(105,210,225),width=max(2,int(6*s)))
    elif topic=="three-doors":
        for i,x in enumerate([-330,-110,110]):
            draw.rounded_rectangle(box(x-12,-320,x+205,330),radius=int(24*s),fill=(20,35,67),outline=(180,199,222),width=max(3,int(9*s)))
            draw.rounded_rectangle(box(x+12,-295,x+181,305),radius=int(14*s),outline=(120,155,190),width=max(2,int(5*s)))
            draw.ellipse(box(x+145,-15,x+170,10),fill=PALETTE["gold"])
            if i==0 and index>=1:
                for j in range(5):
                    draw.ellipse(box(x+25+j*25,-250+j*55,x+37+j*25,-238+j*55),fill=(205,235,255))
            elif i==1 and index>=2:
                draw.polygon([(cx+(x+20)*s,cy-280*s),(cx+(x+175)*s,cy-280*s),(cx+(x+110)*s,cy+260*s),(cx+(x+20)*s,cy+260*s)],fill=(255,200,105,75))
            elif i==2 and index>=3:
                draw.ellipse(box(x+45,-230,x+155,-120),outline=PALETTE["gold"],width=max(3,int(8*s)))
                line([(x+100,-175),(x+100,-225)],PALETTE["gold"],7)
                line([(x+100,-175),(x+130,-145)],PALETTE["gold"],7)
    elif topic=="perfect-loop":
        for k in range(9):
            rr=390-k*37
            draw.ellipse(box(-rr,-rr,rr,rr),outline=(75+k*10,115+k*9,205+k*5),width=max(3,int(8*s)))
        angle=index*0.75
        px=math.cos(angle)*300; py=math.sin(angle)*300
        draw.ellipse(box(px-58,py-58,px+58,py+58),fill=PALETTE["gold"],outline=(255,240,190),width=max(3,int(9*s)))
        for a in range(0,360,30):
            xx=math.cos(math.radians(a))*440; yy=math.sin(math.radians(a))*440
            draw.ellipse(box(xx-5,yy-5,xx+5,yy+5),fill=(180,220,255))
    else:
        draw.ellipse(box(-390,-350,80,120),fill=(35,105,170),outline=(130,210,235),width=max(4,int(9*s)))
        for k in range(4):
            draw.arc(box(-360+k*35,-320+k*25,40-k*35,100-k*25),190,350,fill=(65,160,190),width=max(3,int(8*s)))
        draw.ellipse(box(80,-280,390,30),fill=(205,218,230),outline=(250,250,245),width=max(5,int(12*s)))
        draw.ellipse(box(125,-235,345,-10),fill=(18,35,65),outline=(120,190,220),width=max(4,int(9*s)))
        draw.polygon([(cx+130*s,cy+5*s),(cx+335*s,cy+5*s),(cx+390*s,cy+310*s),(cx+65*s,cy+310*s)],fill=(218,225,232),outline=(255,255,255))
        draw.ellipse(box(195,80,270,155),fill=PALETTE["gold"])
        for k in range(3+min(index,3)):
            draw.arc(box(220+k*35,-170-k*35,470+k*35,80+k*35),210,330,fill=(105,210,225),width=max(3,int(7*s)))

def create_scene(topic_id,text,index,width,height):
    image=_background(width,height,f"{topic_id}:{index}")
    draw=ImageDraw.Draw(image,"RGBA")
    cx=width//2; cy=int(height*.40); radius=int(min(width*.44,height*.27))
    _scene_art(draw,topic_id,cx,cy,radius,index)
    panel_top=int(height*.70)
    draw.rounded_rectangle((int(width*.055),panel_top,int(width*.945),int(height*.91)),
                           radius=max(18,int(width*.025)),fill=(5,10,25,220),outline=(125,155,205,130),width=max(2,width//500))
    font=_font(max(28,int(width*.052)),True)
    lines=_wrap(draw,text,font,int(width*.78)); line_h=int(font.size*1.25)
    y=panel_top+(int(height*.21)-len(lines)*line_h)//2
    for line_text in lines[:3]:
        bbox=draw.textbbox((0,0),line_text,font=font); x=(width-(bbox[2]-bbox[0]))//2
        draw.text((x+2,y+3),line_text,font=font,fill=(0,0,0,220))
        draw.text((x,y),line_text,font=font,fill=PALETTE["cream"]+(255,))
        y+=line_h
    draw.text((int(width*.06),int(height*.94)),"WONDERVERSE",font=_font(max(18,int(width*.022)),True),fill=PALETTE["gold"])
    return image

def create_thumbnail(topic_id,title,output_path):
    image=_background(1280,720,f"thumb:{topic_id}")
    draw=ImageDraw.Draw(image,"RGBA")
    _scene_art(draw,topic_id,970,315,250,2)
    draw.rounded_rectangle((35,35,755,685),radius=34,fill=(5,10,25,205),outline=(125,155,205,110),width=3)
    font=_font(58,True); lines=_wrap(draw,title,font,640); y=190-(len(lines)*72)//2
    for line_text in lines[:5]:
        draw.text((76,y+4),line_text,font=font,fill=(0,0,0,230))
        draw.text((72,y),line_text,font=font,fill=PALETTE["cream"]+(255,))
        y+=72
    draw.text((76,610),"WONDERVERSE",font=_font(27,True),fill=PALETTE["gold"])
    image.save(output_path,quality=94,optimize=True)
    return Path(output_path)
