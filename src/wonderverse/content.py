"""Original, deterministic starter topics; no external text API is required."""
from __future__ import annotations
import hashlib

TOPICS = [
 {"id":"mirror-moon","category":"impossible_worlds","title":"The Moon That Reflected Tomorrow","hook":"Imagine a moon that shows tomorrow instead of tonight.","scenes":["A silent moon rises over a violet ocean.","Its surface reflects a city that has not been built yet.","One tiny light appears in the reflection: your window.","Would you travel there to see what happens next?"],"ending":"Somewhere, tomorrow may already be looking back."},
 {"id":"three-doors","category":"visual_puzzles","title":"Choose the Door That Keeps You Safe","hook":"Three doors. One choice. Look carefully before you decide.","scenes":["Door one is covered in frost, but the room behind it glows.","Door two is warm, and its shadow moves the wrong way.","Door three is quiet. A clock above it has no hands.","Which clue would you trust: temperature, shadow, or silence?"],"ending":"The safest clue is often the one you almost ignore."},
 {"id":"tiny-ocean","category":"miniature_entertainment","title":"A Whole Ocean Inside a Teacup","hook":"What if an entire world could fit inside one teacup?","scenes":["A blue drop ripples inside a porcelain cup.","Tiny islands rise as the water turns into a miniature sea.","A little lighthouse begins to shine between the waves.","A paper boat sails toward a horizon no bigger than a spoon."],"ending":"A small world can still hold an endless adventure."},
 {"id":"perfect-loop","category":"satisfying_animations","title":"The Impossible Perfect Loop","hook":"Watch closely: can you spot where this loop begins?","scenes":["A glass sphere rolls down a smooth spiral.","It becomes a glowing ring and passes through itself.","The ring turns into the spiral that started the motion.","The final frame matches the first frame exactly."],"ending":"If you blinked, the beginning disappeared."},
 {"id":"last-message","category":"twist_stories","title":"The Last Message From Earth","hook":"An astronaut receives one final message from Earth.","scenes":["The signal arrives after twelve years of silence.","It contains only four words: do not come home.","A second signal follows, timestamped tomorrow.","The astronaut looks out and sees Earth sending the message."],"ending":"The mystery is not who sent it. It is when."},
]
def choose_topic(seed=""):
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    return TOPICS[int.from_bytes(digest[:4], "big") % len(TOPICS)]
def build_script(topic, video_format="shorts"):
    lines = [topic["hook"], *topic["scenes"], topic["ending"]]
    if video_format == "long":
        # Expand with reflective prompts without inventing factual claims.
        lines = [topic["hook"], *topic["scenes"], "Pause and decide what you would do.", *topic["scenes"], topic["ending"]]
    return {"title": topic["title"], "topic_id": topic["id"], "format": video_format, "narration": " ".join(lines), "scenes": lines}
