"""Quality-gated production pipeline; uploads are explicit and private-only."""
from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from .config import load_config
from .content import choose_topic, build_script
from .database import Store
from .render import render_video
from .thumbnail import generate_thumbnail

def _draft_assets(cfg,job,topic,video_format):
    output=cfg.project_root/cfg.settings["storage"]["output_directory"]
    video=Path(job["output_path"]) if job and job.get("output_path") else None
    metadata=output/f"{topic['id']}_{video_format}.json"
    thumbnail=output/f"{topic['id']}_{video_format}_thumbnail.jpg"
    return video,metadata,thumbnail,output/f"{topic['id']}_{video_format}.en.srt",output/f"{topic['id']}_{video_format}.fa.srt"

def _upload_existing(cfg,store,job,topic,video_format):
    video,metadata_path,thumbnail,en_srt,fa_srt=_draft_assets(cfg,job,topic,video_format)
    if not video or not video.is_file() or not metadata_path.is_file() or not thumbnail.is_file() or not en_srt.is_file() or not fa_srt.is_file():
        raise RuntimeError("The rendered draft is incomplete; it must be regenerated before upload.")
    metadata=json.loads(metadata_path.read_text(encoding="utf-8"))
    from .youtube import upload_video
    video_id=upload_video(video,metadata["title"],metadata["description"],metadata["tags"],"private",thumbnail,
                 [(en_srt,"en","English"),(fa_srt,"fa","فارسی")])
    store.record_published(video_id,topic["id"])
    store.set_job(job["id"],"uploaded",str(video))
    return {"status":"uploaded","job_id":job["id"],"youtube_video_id":video_id,"topic":topic["title"]}

def run_pipeline(project_root=None,video_format="shorts",upload=False):
    if video_format not in {"shorts","long"}: raise ValueError("Unsupported video format")
    cfg=load_config(project_root); root=cfg.project_root
    upload_settings=cfg.settings["youtube"]["upload"]
    if upload and not upload_settings.get("enabled",False):
        raise RuntimeError("YouTube uploads are disabled in settings.")
    if upload and upload_settings.get("privacy_status")!="private":
        raise RuntimeError("This starter only permits private uploads.")
    store=Store(root/cfg.settings["storage"]["database_path"])
    seed=datetime.now(timezone.utc).date().isoformat()+":"+video_format
    topic=choose_topic(seed); topic_key=f"{topic['id']}:{seed}"
    job_id,created=store.enqueue(topic_key,video_format); job=store.get_job(job_id)
    if not created:
        if upload and job and job["status"]=="rendered":
            video,metadata_path,thumbnail,en_srt,fa_srt=_draft_assets(cfg,job,topic,video_format)
            if video and video.is_file() and metadata_path.is_file() and thumbnail.is_file() and en_srt.is_file() and fa_srt.is_file():
                return _upload_existing(cfg,store,job,topic,video_format)
            # Hosted runners are ephemeral. Rebuild if the prior run's media is unavailable.
            store.set_job(job_id,"failed",error="Rendered media was not present on this runner; rebuilding.")
            job_id,created=store.enqueue(topic_key,video_format)
        else:
            return {"status":"already_exists","job_id":job_id,"topic":topic["title"],"job_status":job["status"] if job else "unknown"}
    if not created: raise RuntimeError("Unable to safely resume this production job.")
    try:
        script=build_script(topic,video_format); output=root/cfg.settings["storage"]["output_directory"]
        video,subtitles=render_video(script,output,video_format)
        thumbnail=generate_thumbnail(script,output,video_format)
        if not video.is_file() or video.stat().st_size<100_000:
            raise RuntimeError("Rendered video failed the minimum file-integrity check.")
        metadata={"title":script["title"],"description":script["narration"]+"\n\nA WONDERVERSE original visual story.",
                  "tags":["wonderverse","visual story","mystery","short story"],"topic_id":topic["id"]}
        (output/f"{topic['id']}_{video_format}.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
        store.set_job(job_id,"rendered",str(video))
        result={"status":"rendered","job_id":job_id,"video":str(video),"subtitles":str(subtitles),
                "thumbnail":str(thumbnail),"topic":topic["title"]}
        if upload:
            from .youtube import upload_video
            video_id=upload_video(video,metadata["title"],metadata["description"],metadata["tags"],"private",thumbnail,
                                  [(output/f"{topic['id']}_{video_format}.en.srt","en","English"),
                                   (output/f"{topic['id']}_{video_format}.fa.srt","fa","فارسی")])
            store.record_published(video_id,topic["id"]); store.set_job(job_id,"uploaded",str(video))
            result.update(status="uploaded",youtube_video_id=video_id)
        return result
    except Exception as exc:
        store.set_job(job_id,"failed",error=str(exc)); raise
