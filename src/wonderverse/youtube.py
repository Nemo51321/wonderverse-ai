"""YouTube OAuth and upload integration. Tokens are never committed."""
from __future__ import annotations
import os
import json
import warnings
from pathlib import Path

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.force-ssl"]


def youtube_service():
    raw = os.getenv("YOUTUBE_TOKEN_JSON")
    if not raw:
        token_path = Path(os.getenv("YOUTUBE_TOKEN_PATH", "token.json"))
        if not token_path.is_file():
            raise RuntimeError("YouTube OAuth token missing. Run scripts/authorize_youtube.py locally.")
        raw = token_path.read_text(encoding="utf-8")
    credentials = Credentials.from_authorized_user_info(json.loads(raw), SCOPES)
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
    if not credentials.valid:
        raise RuntimeError("YouTube credentials are invalid or expired; re-authorize locally.")
    return build("youtube", "v3", credentials=credentials, cache_discovery=False)


def upload_video(video_path, title, description, tags=None, privacy="private", thumbnail_path=None, subtitle_paths=None):
    if privacy not in {"private", "unlisted", "public"}:
        raise ValueError("Invalid privacy status")
    service = youtube_service()
    body = {
        "snippet": {"title": title[:100], "description": description[:5000],
                    "tags": (tags or ["wonderverse", "mystery", "visual entertainment"])[:500],
                    "categoryId": "24", "defaultLanguage": "en"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True)
    response = service.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    video_id = response["id"]

    if thumbnail_path and Path(thumbnail_path).is_file():
        try:
            service.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumbnail_path), mimetype="image/jpeg"),
            ).execute()
        except Exception as exc:
            warnings.warn(f"Video uploaded, but YouTube thumbnail setting failed: {exc}")

    for subtitle_path, language, name in (subtitle_paths or []):
        path = Path(subtitle_path)
        if not path.is_file() or path.stat().st_size == 0:
            warnings.warn(f"Video uploaded, but optional {language} captions were unavailable: {path}")
            continue
        try:
            service.captions().insert(
                part="snippet",
                body={"snippet": {"videoId": video_id, "language": language, "name": name, "isDraft": False}},
                media_body=MediaFileUpload(str(path), mimetype="application/x-subrip", resumable=True),
            ).execute()
        except Exception as exc:
            warnings.warn(f"Video uploaded, but {language} captions could not be attached: {exc}")
    return video_id
