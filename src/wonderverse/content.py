"""Original deterministic English scripts with retention-aware calls to action."""
from __future__ import annotations
import hashlib

TOPICS = [
 {"id":"mirror-moon","category":"impossible_worlds","title":"The Moon That Reflected Tomorrow","hook":"Imagine a moon that shows tomorrow instead of tonight.","scenes":["A silent moon rises over a violet ocean.","Its surface reflects a city that has not been built yet.","One tiny light appears in the reflection: your window.","Would you travel there to see what happens next?"],"ending":"Somewhere, tomorrow may already be looking back."},
 {"id":"three-doors","category":"visual_puzzles","title":"Choose the Door That Keeps You Safe","hook":"Three doors. One choice. Look carefully before you decide.","scenes":["Door one is covered in frost, but the room behind it glows.","Door two is warm, and its shadow moves the wrong way.","Door three is quiet. A clock above it has no hands.","Which clue would you trust: temperature, shadow, or silence?"],"ending":"The safest clue is often the one you almost ignore."},
 {"id":"tiny-ocean","category":"miniature_entertainment","title":"A Whole Ocean Inside a Teacup","hook":"What if an entire world could fit inside one teacup?","scenes":["A blue drop ripples inside a porcelain cup.","Tiny islands rise as the water turns into a miniature sea.","A little lighthouse begins to shine between the waves.","A paper boat sails toward a horizon no bigger than a spoon."],"ending":"A small world can still hold an endless adventure."},
 {"id":"perfect-loop","category":"satisfying_animations","title":"The Impossible Perfect Loop","hook":"Watch closely: can you spot where this loop begins?","scenes":["A glass sphere rolls down a smooth spiral.","It becomes a glowing ring and passes through itself.","The ring turns into the spiral that started the motion.","The final frame matches the first frame exactly."],"ending":"If you blinked, the beginning disappeared."},
 {"id":"last-message","category":"twist_stories","title":"The Last Message From Earth","hook":"An astronaut receives one final message from Earth.","scenes":["The signal arrives after twelve years of silence.","It contains only four words: do not come home.","A second signal follows, timestamped tomorrow.","The astronaut looks out and sees Earth sending the message."],"ending":"The mystery is not who sent it. It is when."}
]


def choose_topic(seed="", trend=None, exclude_ids=None):
    """Choose a fresh topic; use a trend signal when available."""
    excluded = set(exclude_ids or [])
    if not trend:
        available = [item for item in TOPICS if item["id"] not in excluded] or TOPICS
        digest = hashlib.sha256(seed.encode("utf-8")).digest()
        return available[int.from_bytes(digest[:4], "big") % len(available)]

    category = trend.get("category", "visual_puzzles")
    keyword = " ".join((trend.get("keyword") or category.replace("_", " ")).split()[:3]).strip().title()
    templates = {
        "visual_puzzles": {
            "visual_id": "three-doors", "title": f"Can You Solve This {keyword} Mystery?",
            "hook": f"A new {keyword.lower()} mystery is catching attention. Most people miss the clue hiding in plain sight.",
            "scenes": [f"Three strange doors appear beside a clue about {keyword.lower()}.",
                       "The first door looks safe, but its shadow points the wrong way.",
                       "The second door is silent, except for a clock ticking backwards.",
                       "The third door has one detail that changes everything.",
                       "Look again: which clue would you trust before choosing?"],
            "ending": "Lock in your answer before you see the reveal. What did you notice?",
        },
        "impossible_worlds": {
            "visual_id": "mirror-moon", "title": f"The {keyword} World That Shouldn't Exist",
            "hook": f"Imagine a world where {keyword.lower()} follows a rule that should be impossible.",
            "scenes": ["At first, the horizon looks completely normal.",
                       f"Then a reflection reveals a hidden version of {keyword.lower()}.",
                       "A tiny light appears where no city or planet should be.",
                       "Every time the world turns, the reflection moves one second ahead.",
                       "The final clue suggests the world is watching you back."],
            "ending": "Would you enter a world that already knows your next move?",
        },
        "satisfying_animations": {
            "visual_id": "perfect-loop", "title": f"The Impossible {keyword} Loop",
            "hook": f"This {keyword.lower()} sequence looks simple. Wait for the moment it becomes impossible.",
            "scenes": ["One smooth shape begins moving through a perfect spiral.",
                       "Every turn creates a new shape with no visible seam.",
                       "The motion speeds up, but every piece stays perfectly aligned.",
                       "The final shape becomes the object that started the sequence.",
                       "Watch the first and last frames: can you spot the transition?"],
            "ending": "Did you catch the loop on the first watch, or did you replay it?",
        },
        "twist_stories": {
            "visual_id": "last-message", "title": f"The {keyword} Signal From Tomorrow",
            "hook": f"A strange {keyword.lower()} signal arrives from a source that should not exist.",
            "scenes": ["The message contains no name, no location, and no explanation.",
                       "A second signal arrives with a date one day in the future.",
                       "The warning describes an event that has not happened yet.",
                       "Then the receiver notices the signal is coming from their own device.",
                       "One final detail reveals who sent it — and why."],
            "ending": "Would you answer a message that appears to come from your future self?",
        },
        "miniature_entertainment": {
            "visual_id": "tiny-ocean", "title": f"A Tiny {keyword} World Hidden in Plain Sight",
            "hook": f"What if an entire {keyword.lower()} world could fit inside an ordinary object?",
            "scenes": ["A single drop begins to ripple inside a tiny glass space.",
                       "Miniature islands rise as the landscape comes to life.",
                       "A glowing landmark appears between impossibly small waves.",
                       "A tiny explorer discovers a hidden path beyond the edge.",
                       "The camera pulls back to reveal the whole world fits in your hand."],
            "ending": "What tiny world should we build next? Leave your idea below.",
        },
    }
    selected = templates.get(category, templates["visual_puzzles"])
    digest = hashlib.sha256((seed + category + keyword).encode("utf-8")).hexdigest()[:10]
    return {"id": f"trend-{digest}", "category": category, "title": selected["title"],
            "hook": selected["hook"], "scenes": selected["scenes"], "ending": selected["ending"],
            "visual_id": selected["visual_id"], "trend_keyword": keyword}


def build_script(topic, video_format="shorts"):
    """Build a concise Short or a horizontal story longer than the Shorts limit."""
    if video_format == "shorts":
        scenes = list(topic["scenes"])
        midpoint = max(1, min(2, len(scenes) - 1))
        story_beats = [topic["hook"], *scenes[:midpoint],
                       "If you think you have spotted the clue, stay for the final reveal.",
                       *scenes[midpoint:], topic["ending"],
                       "Subscribe and turn on notifications for the next mystery."]
    elif video_format == "long":
        scenes = list(topic["scenes"])
        story_beats = [topic["hook"], *scenes,
                       "Before the answer becomes clear, take a closer look at the details.",
                       *scenes,
                       "If you enjoy original mysteries and impossible worlds, subscribe and turn on notifications.",
                       topic["ending"],
                       "Thanks for watching. Subscribe for the next WONDERVERSE story."]
    else:
        raise ValueError("Unsupported video format")
    return {"title": topic["title"], "topic_id": topic["id"],
            "visual_id": topic.get("visual_id", topic["id"]), "format": video_format,
            "narration": " ".join(story_beats), "scenes": story_beats,
            "category": topic.get("category", "original")}
