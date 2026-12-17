from wonderverse.content import choose_topic, build_script
from wonderverse.trend_engine import discover_trend

def test_missing_api_key_uses_safe_fallback(monkeypatch):
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    assert discover_trend(None) is None

def test_trend_signal_creates_original_topic_and_script():
    topic = choose_topic("test-seed", {
        "category": "visual_puzzles",
        "keyword": "optical illusion",
        "source_title": "A source video title that must not be copied",
    })
    script = build_script(topic, "shorts")
    assert topic["id"].startswith("trend-")
    assert topic["visual_id"] == "three-doors"
    assert "Optical Illusion" in script["title"]
    assert script["title"] != "A source video title that must not be copied"
    assert len(script["scenes"]) >= 5
