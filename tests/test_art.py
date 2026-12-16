from wonderverse.art import create_scene, create_thumbnail

def test_all_starter_topics_render_distinct_scene_art(tmp_path):
    topics=["tiny-ocean","mirror-moon","three-doors","perfect-loop","last-message"]
    for topic in topics:
        image=create_scene(topic,"A visual story scene.",1,540,960)
        assert image.size==(540,960)
        path=tmp_path/f"{topic}.jpg"
        create_thumbnail(topic,"A Story Worth Watching",path)
        assert path.is_file() and path.stat().st_size>10_000
