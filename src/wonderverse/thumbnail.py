"""Generate original topic-specific YouTube thumbnail artwork."""
from pathlib import Path
from .art import create_thumbnail

def generate_thumbnail(script,output_dir,video_format="shorts"):
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    path=out/f"{script['topic_id']}_{video_format}_thumbnail.jpg"
    return create_thumbnail(script.get("visual_id",script["topic_id"]),script["title"],path)
