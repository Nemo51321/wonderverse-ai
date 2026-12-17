import json
from types import SimpleNamespace
from PIL import Image
import pytest

from wonderverse.content import TOPICS, build_script, choose_topic
from wonderverse.database import Store
from wonderverse.pipeline import validate_media


def _write_srt(path, caption="A clear caption."):
    path.write_text(chr(10).join(["1", "00:00:00,000 --> 00:00:02,000", caption, ""]), encoding="utf-8")


def test_shorts_script_has_contextual_and_closing_cta():
    script = build_script(TOPICS[1], "shorts")
    assert any("spotted the clue" in line.lower() for line in script["scenes"])
    assert "subscribe and turn on notifications" in script["scenes"][-1].lower()


def test_recent_topics_are_excluded_when_alternatives_exist(tmp_path):
    store = Store(tmp_path / "jobs.sqlite")
    job_id, _ = store.enqueue("mirror-moon:2026-12-17:shorts", "shorts")
    store.set_job(job_id, "rendered")
    assert "mirror-moon" in store.recent_topic_ids()
    selected = choose_topic("seed", exclude_ids=store.recent_topic_ids())
    assert selected["id"] != "mirror-moon"


def test_media_quality_gate_accepts_valid_short(monkeypatch, tmp_path):
    video = tmp_path / "sample.mp4"
    video.write_bytes(b"x" * 100_001)
    subtitles = tmp_path / "sample.en.srt"
    _write_srt(subtitles)
    thumbnail = tmp_path / "thumbnail.jpg"
    Image.new("RGB", (1280, 720)).save(thumbnail)
    probe = {
        "streams": [
            {"codec_type": "video", "width": 1080, "height": 1920},
            {"codec_type": "audio", "codec_name": "aac"},
        ],
        "format": {"duration": "45.0"},
    }
    monkeypatch.setattr("wonderverse.pipeline.shutil.which", lambda _: "/usr/bin/ffprobe")
    monkeypatch.setattr("wonderverse.pipeline.subprocess.run",
                        lambda *args, **kwargs: SimpleNamespace(stdout=json.dumps(probe)))
    result = validate_media(video, subtitles, thumbnail, "shorts",
                            {"title": "A story", "description": "Description", "tags": ["story"]})
    assert result["duration_seconds"] == 45.0
    assert result["resolution"] == "1080x1920"


def test_media_quality_gate_rejects_missing_audio(monkeypatch, tmp_path):
    video = tmp_path / "sample.mp4"
    video.write_bytes(b"x" * 100_001)
    subtitles = tmp_path / "sample.en.srt"
    _write_srt(subtitles, "Caption.")
    thumbnail = tmp_path / "thumbnail.jpg"
    Image.new("RGB", (1280, 720)).save(thumbnail)
    probe = {"streams": [{"codec_type": "video", "width": 1080, "height": 1920}],
             "format": {"duration": "45.0"}}
    monkeypatch.setattr("wonderverse.pipeline.shutil.which", lambda _: "/usr/bin/ffprobe")
    monkeypatch.setattr("wonderverse.pipeline.subprocess.run",
                        lambda *args, **kwargs: SimpleNamespace(stdout=json.dumps(probe)))
    with pytest.raises(RuntimeError, match="audio"):
        validate_media(video, subtitles, thumbnail, "shorts",
                       {"title": "A story", "description": "Description", "tags": ["story"]})
