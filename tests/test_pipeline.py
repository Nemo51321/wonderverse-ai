import json
from types import SimpleNamespace
from wonderverse.pipeline import _upload_existing

class FakeStore:
    def __init__(self): self.published=[]; self.updated=[]
    def record_published(self,video_id,topic_id): self.published.append((video_id,topic_id))
    def set_job(self,job_id,status,output_path=None): self.updated.append((job_id,status,output_path))

def test_existing_rendered_draft_uploads_privately(monkeypatch,tmp_path):
    output=tmp_path/"output"; output.mkdir()
    video=output/"topic_shorts.mp4"; video.write_bytes(b"mp4")
    (output/"topic_shorts.json").write_text(json.dumps({
        "title":"Test story","description":"Test description","tags":["test"]
    }),encoding="utf-8")
    thumbnail=output/"topic_shorts_thumbnail.jpg"; thumbnail.write_bytes(b"jpg")
    (output/"topic_shorts.en.srt").write_text("1\\n00:00:00,000 --> 00:00:01,000\\nHello\\n",encoding="utf-8")
    (output/"topic_shorts.fa.srt").write_text("1\\n00:00:00,000 --> 00:00:01,000\\nسلام\\n",encoding="utf-8")
    captured={}
    def fake_upload(*args):
        captured["args"]=args
        return "youtube-private-id"
    monkeypatch.setattr("wonderverse.youtube.upload_video",fake_upload)
    cfg=SimpleNamespace(project_root=tmp_path,settings={"storage":{"output_directory":"output"}})
    store=FakeStore()
    result=_upload_existing(cfg,store,{"id":7,"output_path":str(video)},
                             {"id":"topic","title":"Test topic"},"shorts")
    assert result["status"]=="uploaded"
    assert result["youtube_video_id"]=="youtube-private-id"
    assert captured["args"][4]=="private"
    assert store.published==[("youtube-private-id","topic")]
    assert store.updated[0][1]=="uploaded"
