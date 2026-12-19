"""Validated production pipeline with explicit private and scheduled public upload modes."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

from .config import load_config
from .content import choose_topic, build_script
from .trend_engine import discover_trend
from .database import Store
from .render import render_video
from .thumbnail import generate_thumbnail


def build_hashtags(topic, video_format="shorts", trend=None):
    """Build relevant description hashtags; only call a topic trend-derived when a trend was found."""
    def tag(value):
        words = re.findall(r"[A-Za-z0-9]+", str(value or ""))
        return "#" + "".join(word[:1].upper() + word[1:] for word in words)[:48] if words else None

    candidates = []
    if trend and trend.get("keyword"):
        candidates.append(tag(trend["keyword"]))
    category_tags = {
        "visual_puzzles": "#VisualPuzzles",
        "impossible_worlds": "#FantasyWorlds",
        "satisfying_animations": "#SatisfyingAnimation",
        "twist_stories": "#MysteryStories",
        "miniature_entertainment": "#MiniatureWorlds",
    }
    candidates.append(category_tags.get(topic.get("category")))
    candidates.extend(["#3DAnimation", "#Wonderverse"])
    if video_format == "shorts":
        candidates.append("#Shorts")
    return list(dict.fromkeys(item for item in candidates if item))[:5]


def validate_media(video, subtitles, thumbnail, video_format, metadata):
    """Fail closed unless the rendered assets are structurally valid and format-correct."""
    video, subtitles, thumbnail = Path(video), Path(subtitles), Path(thumbnail)
    if not video.is_file() or video.stat().st_size < 100_000:
        raise RuntimeError("Rendered video is missing or smaller than the 100 KB safety minimum.")
    if not subtitles.is_file() or subtitles.stat().st_size < 20:
        raise RuntimeError("English subtitle file is missing or empty.")
    subtitle_text = subtitles.read_text(encoding="utf-8-sig")
    if "-->" not in subtitle_text or not any(line.strip() for line in subtitle_text.splitlines()[2:]):
        raise RuntimeError("English subtitles do not contain valid timed captions.")
    if not thumbnail.is_file():
        raise RuntimeError("Required thumbnail is missing.")
    try:
        with Image.open(thumbnail) as image:
            image.verify()
        with Image.open(thumbnail) as image:
            if image.size != (1280, 720):
                raise RuntimeError(f"Thumbnail must be 1280x720, found {image.size}.")
    except Exception as exc:
        if isinstance(exc, RuntimeError):
            raise
        raise RuntimeError(f"Thumbnail is not a valid image: {exc}") from exc

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe is required for the final media quality gate.")
    probe = subprocess.run(
        [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
        check=True, capture_output=True, text=True,
    )
    data = json.loads(probe.stdout)
    streams = data.get("streams", [])
    video_stream = next((item for item in streams if item.get("codec_type") == "video"), None)
    audio_stream = next((item for item in streams if item.get("codec_type") == "audio"), None)
    if not video_stream or not audio_stream:
        raise RuntimeError("Final video must contain both video and natural narration audio streams.")
    expected = (1080, 1920) if video_format == "shorts" else (1920, 1080)
    actual = (int(video_stream.get("width", 0)), int(video_stream.get("height", 0)))
    if actual != expected:
        raise RuntimeError(f"Incorrect {video_format} dimensions: expected {expected}, found {actual}.")
    duration = float(data.get("format", {}).get("duration", 0))
    if video_format == "shorts" and not 15 <= duration <= 60:
        raise RuntimeError(f"Shorts duration must be 15–60 seconds; rendered duration is {duration:.1f}s.")
    if video_format == "long" and not 61 <= duration <= 900:
        raise RuntimeError(f"Landscape long-form duration must be 61–900 seconds; rendered duration is {duration:.1f}s.")
    if not metadata.get("title") or len(metadata["title"]) > 100:
        raise RuntimeError("Video title is missing or exceeds YouTube's 100-character limit.")
    if not metadata.get("description") or not metadata.get("tags"):
        raise RuntimeError("Video description and tags are required.")
    return {"duration_seconds": round(duration, 2), "resolution": f"{actual[0]}x{actual[1]}",
            "size_bytes": video.stat().st_size}


def _draft_assets(cfg, job, topic, video_format):
    output = cfg.project_root / cfg.settings["storage"]["output_directory"]
    video = Path(job["output_path"]) if job and job.get("output_path") else None
    metadata = output / f"{topic['id']}_{video_format}.json"
    thumbnail = output / f"{topic['id']}_{video_format}_thumbnail.jpg"
    return video, metadata, thumbnail, output / f"{topic['id']}_{video_format}.en.srt"


def _upload_existing(cfg, store, job, topic, video_format, privacy="private"):
    video, metadata_path, thumbnail, en_srt = _draft_assets(cfg, job, topic, video_format)
    if not video or not metadata_path.is_file():
        raise RuntimeError("The rendered draft is incomplete; it must be regenerated before upload.")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    validate_media(video, en_srt, thumbnail, video_format, metadata)
    from .youtube import upload_video
    video_id = upload_video(video, metadata["title"], metadata["description"], metadata["tags"], privacy, thumbnail,
                            [(en_srt, "en", "English")])
    store.record_published(video_id, topic["id"])
    store.set_job(job["id"], "uploaded", str(video))
    return {"status": "uploaded", "privacy": privacy, "job_id": job["id"],
            "youtube_video_id": video_id, "topic": topic["title"]}


def run_pipeline(project_root=None, video_format="shorts", upload=False, publish=False):
    if video_format not in {"shorts", "long"}:
        raise ValueError("Unsupported video format")
    if upload and publish:
        raise ValueError("Choose either private upload or public publishing, not both.")
    cfg = load_config(project_root)
    upload_settings = cfg.settings["youtube"]["upload"]
    if (upload or publish) and not upload_settings.get("enabled", False):
        raise RuntimeError("YouTube uploads are disabled in settings.")
    if publish and (upload_settings.get("auto_publish") is not True or upload_settings.get("privacy_status") != "public"):
        raise RuntimeError("Scheduled public publishing is not enabled in the validated configuration.")
    privacy = "public" if publish else "private"

    store = Store(cfg.project_root / cfg.settings["storage"]["database_path"])
    seed = datetime.now(timezone.utc).date().isoformat() + ":" + video_format
    trend = discover_trend()
    excluded = store.recent_topic_ids(limit=30)
    topic = choose_topic(seed, trend, exclude_ids=excluded)
    topic_key = f"{topic['id']}:{seed}"
    job_id, created = store.enqueue(topic_key, video_format)
    job = store.get_job(job_id)
    if not created:
        if (upload or publish) and job and job["status"] == "rendered":
            video, metadata_path, thumbnail, en_srt = _draft_assets(cfg, job, topic, video_format)
            if video and video.is_file() and metadata_path.is_file() and thumbnail.is_file() and en_srt.is_file():
                return _upload_existing(cfg, store, job, topic, video_format, privacy)
            store.set_job(job_id, "failed", error="Rendered media was not present on this runner; rebuilding.")
            job_id, created = store.enqueue(topic_key, video_format)
        else:
            return {"status": "already_exists", "job_id": job_id, "topic": topic["title"],
                    "job_status": job["status"] if job else "unknown"}
    if not created:
        raise RuntimeError("Unable to safely resume this production job.")

    try:
        script = build_script(topic, video_format)
        output = cfg.project_root / cfg.settings["storage"]["output_directory"]
        video, subtitles = render_video(script, output, video_format)
        thumbnail = generate_thumbnail(script, output, video_format)
        hashtags = build_hashtags(topic, video_format, trend)
        metadata = {
            "title": script["title"],
            "description": script["narration"] + "\\n\\nA WONDERVERSE original visual story.\\n\\nSubscribe for more impossible worlds, visual mysteries, and original stories.\\n\\n" + " ".join(hashtags),
            "hashtags": hashtags,
            "tags": [topic.get("trend_keyword", topic.get("category", "wonderverse")), "visual story", "mystery", "animation", "miniature worlds"],
            "topic_id": topic["id"],
        }
        (output / f"{topic['id']}_{video_format}.json").write_text(
            json.dumps(metadata, indent=2), encoding="utf-8"
        )
        quality = validate_media(video, subtitles, thumbnail, video_format, metadata)
        store.set_job(job_id, "rendered", str(video))
        result = {"status": "rendered", "job_id": job_id, "video": str(video),
                  "subtitles": str(subtitles), "thumbnail": str(thumbnail),
                  "topic": topic["title"], "quality_check": quality}
        if upload or publish:
            from .youtube import upload_video
            video_id = upload_video(video, metadata["title"], metadata["description"], metadata["tags"], privacy,
                                    thumbnail, [(subtitles, "en", "English")])
            store.record_published(video_id, topic["id"])
            store.set_job(job_id, "uploaded", str(video))
            result.update(status="uploaded", privacy=privacy, youtube_video_id=video_id)
        return result
    except Exception as exc:
        store.set_job(job_id, "failed", error=str(exc))
        raise
