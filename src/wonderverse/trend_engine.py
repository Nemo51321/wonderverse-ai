"""Free trend discovery using the official YouTube Data API."""
from __future__ import annotations

import os
import re
import warnings
from datetime import datetime, timedelta, timezone

QUERIES = [
    ("visual_puzzles", "visual puzzle optical illusion mystery"),
    ("impossible_worlds", "surreal impossible architecture fantasy worlds"),
    ("satisfying_animations", "satisfying 3D animation perfect loop"),
    ("twist_stories", "short mystery twist story science fiction"),
    ("miniature_entertainment", "miniature world miniature cooking tiny objects"),
]
STOP_WORDS = {
    "the", "and", "for", "with", "this", "that", "from", "your", "you",
    "how", "why", "what", "when", "where", "new", "best", "most", "top",
    "video", "shorts", "short", "official", "episode", "part", "watch",
    "amazing", "viral", "trending", "2026", "2025", "3d", "animation",
}

def _keyword(title, fallback):
    words = re.findall(r"[a-zA-Z]{3,}", (title or "").lower())
    chosen = []
    for word in words:
        if word not in STOP_WORDS and word not in chosen:
            chosen.append(word)
        if len(chosen) == 2:
            break
    return " ".join(chosen) if chosen else fallback.replace("_", " ")

def discover_trend(api_key=None, region="US", now=None):
    """Return the strongest fresh niche signal, or None when unavailable.

    Searches only the project's five content pillars, then ranks recent results
    by views/hour and lightweight engagement. It never downloads or copies videos.
    """
    api_key = api_key or os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        return None
    try:
        from googleapiclient.discovery import build
        service = build("youtube", "v3", developerKey=api_key, cache_discovery=False)
        now = now or datetime.now(timezone.utc)
        published_after = (now - timedelta(days=7)).isoformat().replace("+00:00", "Z")
        found = {}
        for category, query in QUERIES:
            response = service.search().list(
                part="snippet", q=query, type="video", order="viewCount",
                publishedAfter=published_after, maxResults=5, regionCode=region,
                relevanceLanguage="en", safeSearch="strict",
            ).execute()
            for item in response.get("items", []):
                video_id = item.get("id", {}).get("videoId")
                snippet = item.get("snippet", {})
                if video_id and video_id not in found:
                    found[video_id] = {
                        "id": video_id, "category": category,
                        "title": snippet.get("title", ""),
                        "published_at": snippet.get("publishedAt", ""),
                    }
        if not found:
            return None
        stats = service.videos().list(
            part="statistics", id=",".join(found.keys()), maxResults=50
        ).execute()
        ranked = []
        for item in stats.get("items", []):
            candidate = found.get(item.get("id"))
            if not candidate:
                continue
            published = datetime.fromisoformat(candidate["published_at"].replace("Z", "+00:00"))
            age_hours = max((now - published).total_seconds() / 3600, 1)
            values = item.get("statistics", {})
            views = int(values.get("viewCount", 0))
            likes = int(values.get("likeCount", 0))
            comments = int(values.get("commentCount", 0))
            if views < 100:
                continue
            velocity = views / age_hours
            engagement = (likes + comments * 2) / max(views, 1)
            score = velocity * (1 + min(engagement * 20, 1))
            ranked.append((score, candidate))
        if not ranked:
            return None
        score, winner = max(ranked, key=lambda pair: pair[0])
        return {
            "category": winner["category"],
            "keyword": _keyword(winner["title"], winner["category"]),
            "score": round(score, 2),
            "source_video_id": winner["id"],
            "source_title": winner["title"],
            "region": region,
        }
    except Exception as exc:
        warnings.warn(f"Trend discovery unavailable; using original evergreen ideas: {exc}")
        return None
