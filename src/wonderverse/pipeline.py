"""Quality-gated production pipeline; upload is opt-in and private by default."""
from __future__ import annotations
import json
from datetime import datetime, timezone
from .config import load_config
from .content import choose_topic, build_script
from .database import Store
from .render import render_video
from .thumbnail import generate_thumbnail

def run_pipeline(project_root=None,video_format="shorts",upload=False):
    cfg=load_config(project_root); root=cfg.project_root
    if upload and not cfg.settings["youtube"]["upload"].get("enabled",False):
        raise RuntimeError("YouTube uploads are disabled in settings.")
    if upload and cfg.settings["youtube"]["upload"].get("privacy_status")=="public" and not cfg.settings["youtube"]["upload"].get("auto_publish",False):
        raise RuntimeError("Public publishing is blocked unless explicitly enabled in settings.")
    store=Store(root/cfg.settings["storage"]["database_path"])
    seed=datetime.now(timezone.utc).date().isoformat()+":"+video_format
    topic=choose_topic(seed)
    job_id,created=store.enqueue(f"{topic['id']}:{seed}",video_format)
    if not created: return {"status":"already_exists","job_id":job_id,"topic":topic["title"]}
    try:
        script=build_script(topic,video_format); output=root/cfg.settings["storage"]["output_directory"]
        video,subtitles=render_video(script,output,video_format)
        thumbnail=generate_thumbnail(script,output,video_format)
        if not video.is_file() or video.stat().st_size<100_000:
            raise RuntimeError("Rendered video failed the minimum file-integrity check.")
        metadata={"title":script["title"],"description":script["narration"]+"\n\nA WONDERVERSE original visual story.",
                  "tags":["wonderverse","visual story","mystery","short story"],"topic_id":topic["id"]}
        (output/f"{topic['topic_id'] if 'topic_id' in topic else topic['id']}_{video_format}.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
        store.set_job(job_id,"rendered",str(video))
        result={"status":"rendered","job_id":job_id,"video":str(video),"subtitles":str(subtitles),
                "thumbnail":str(thumbnail),"topic":topic["title"]}
        if upload:
            from .youtube import upload_video
            video_id=upload_video(video,metadata["title"],metadata["description"],metadata["tags"],
                                  cfg.settings["youtube"]["upload"]["privacy_status"],thumbnail)
            store.record_published(video_id,topic["id"]); store.set_job(job_id,"uploaded",str(video))
            result.update(status="uploaded",youtube_video_id=video_id)
        return result
    except Exception as exc:
        store.set_job(job_id,"failed",error=str(exc)); raise
