import json
from types import SimpleNamespace
from PIL import Image
from wonderverse.pipeline import _upload_existing


class FakeStore:
    def __init__(self):
        self.published = []
        self.updated = []

    def record_published(self, video_id, topic_id):
        self.published.append((video_id, topic_id))

    def set_job(self, job_id, status, output_path=None):
        self.updated.append((job_id, status, output_path))


def test_existing_rendered_draft_uploads_privately(monkeypatch, tmp_path):
    output = tmp_path / "output"
    output.mkdir()
    video = output / "topic_shorts.mp4"
    video.write_bytes(b"mp4")
    metadata_path = output / "topic_shorts.json"
    metadata_path.write_text(json.dumps({"title": "Test story", "description": "Test description", "tags": ["test"]}),
                             encoding="utf-8")
    thumbnail = output / "topic_shorts_thumbnail.jpg"
    Image.new("RGB", (1280, 720)).save(thumbnail)
    subtitles = output / "topic_shorts.en.srt"
    subtitles.write_text("1\n00:00:00,000 --> 00:00:01,000\nHello\n", encoding="utf-8")

    captured = {}
    def fake_validate(*args):
        return {"duration_seconds": 45, "resolution": "1080x1920", "size_bytes": 100000}
    def fake_upload(*args):
        captured["args"] = args
        return "youtube-private-id"

    monkeypatch.setattr("wonderverse.pipeline.validate_media", fake_validate)
    monkeypatch.setattr("wonderverse.youtube.upload_video", fake_upload)
    cfg = SimpleNamespace(project_root=tmp_path, settings={"storage": {"output_directory": "output"}})
    store = FakeStore()
    result = _upload_existing(cfg, store, {"id": 7, "output_path": str(video)},
                              {"id": "topic", "title": "Test topic"}, "shorts")
    assert result["status"] == "uploaded"
    assert result["privacy"] == "private"
    assert result["youtube_video_id"] == "youtube-private-id"
    assert captured["args"][4] == "private"
    assert store.published == [("youtube-private-id", "topic")]
    assert store.updated[0][1] == "uploaded"


def test_existing_rendered_draft_can_be_published_publicly(monkeypatch, tmp_path):
    output = tmp_path / "output"
    output.mkdir()
    video = output / "topic_shorts.mp4"
    video.write_bytes(b"mp4")
    (output / "topic_shorts.json").write_text(json.dumps(
        {"title": "Test story", "description": "Test description", "tags": ["test"]}), encoding="utf-8")
    thumbnail = output / "topic_shorts_thumbnail.jpg"
    Image.new("RGB", (1280, 720)).save(thumbnail)
    subtitles = output / "topic_shorts.en.srt"
    subtitles.write_text("1\n00:00:00,000 --> 00:00:01,000\nHello\n", encoding="utf-8")

    captured = {}
    monkeypatch.setattr("wonderverse.pipeline.validate_media", lambda *args: {"duration_seconds": 45})
    monkeypatch.setattr("wonderverse.youtube.upload_video",
                        lambda *args: captured.setdefault("privacy", args[4]) or "youtube-public-id")
    cfg = SimpleNamespace(project_root=tmp_path, settings={"storage": {"output_directory": "output"}})
    store = FakeStore()
    result = _upload_existing(cfg, store, {"id": 8, "output_path": str(video)},
                              {"id": "topic", "title": "Test topic"}, "shorts", "public")
    assert result["privacy"] == "public"
    assert captured["privacy"] == "public"
