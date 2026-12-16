# WONDERVERSE AI

A zero-cost-first, cloud-runnable YouTube production starter. It creates original procedural visual stories, renders narrated MP4 videos, generates SRT captions, metadata and illustrated thumbnails, and can upload privately after YouTube OAuth is configured.

## Safety defaults
- Monthly spend is fixed at **$0**; paid APIs, card-required trials, automatic billing and quota bypass are prohibited.
- Uploads default to **private**. Public publishing is blocked by the application.
- Uploading requires an explicit workflow input and a valid YouTube OAuth token.
- Credentials and generated media must never be committed.
- If tools, credentials or validation are unavailable, the run stops rather than publishing an incomplete video.

## Implemented foundation
- YAML configuration validation and duplicate-key detection.
- SQLite job queue with deduplication, retry and lightweight GitHub Actions cache persistence between cloud runs.
- Curated original topic/script library for five story concepts.
- Topic-specific illustrated scenes (miniature ocean, mirror moon, three doors, impossible loop and astronaut mystery).
- Gentle FFmpeg camera motion, narration, SRT subtitles, JSON metadata and custom thumbnails.
- YouTube Data API OAuth upload, private-only, with best-effort thumbnail setting.
- GitHub Actions CI with unit tests, real FFmpeg/TTS render, video/audio stream validation and a downloadable 7-day test artifact.
- Scheduled/manual cloud draft rendering.

This is a working starter foundation, **not yet a fully autonomous viral-content system**. Trend/competitor discovery, AI-generated scripts, advanced 3D/video generation, true multi-minute long-form storytelling, analytics-driven topic learning and automatic subtitle upload are not implemented. The current horizontal format is a short procedural story, not a fully developed documentary. Free quotas and GitHub Actions availability are not guaranteed. GitHub Actions cache is best-effort and may be evicted; it is not permanent database storage.

## Local setup
Requires Python 3.11+, FFmpeg and espeak-ng (or espeak).

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Validate configuration:
```bash
PYTHONPATH=src python -m wonderverse.cli check
```

Render a draft:
```bash
PYTHONPATH=src python -m wonderverse.cli produce --format shorts
```

Generated files are stored under `output/` and are excluded from Git.

## YouTube authorization
1. In Google Cloud, create an OAuth Client ID of type **Desktop app** and enable YouTube Data API v3.
2. Download its client JSON as `client_secret.json` into the repository root. Never commit it.
3. Run `python scripts/authorize_youtube.py` locally and complete Google's consent screen.
4. Keep `token.json` private. To use GitHub Actions, add its full contents as repository secret `YOUTUBE_TOKEN_JSON` under Settings → Secrets and variables → Actions. Never paste tokens into chat or source code.
5. In Actions, manually run **WONDERVERSE Production** and explicitly set `upload_private=true`.

Google OAuth consent configuration, verification status, thumbnail eligibility and API quota remain the project owner's responsibility. Never share OAuth files or tokens.

## GitHub Actions
- **WONDERVERSE CI** runs tests, validates configuration, renders a Short and verifies video/audio/subtitle/thumbnail outputs.
- **WONDERVERSE Production** can be manually started with Shorts or horizontal format.
- Scheduled drafts: Tuesday (Shorts) and Friday (horizontal format), at 16:00 UTC. Scheduled runs do not upload.
- Upload requires a manual workflow run and the private-upload input.
- The production workflow caches only the small SQLite state database; generated videos are downloadable artifacts retained for 7 days.

## Configuration
- `config/settings.yaml`: project, content, quality, output and upload defaults.
- `config/config/providers.yaml`: free-only provider registry and fallback policy.
- `config/config/schedule.yaml`: production cadence, queue and safety rules.

## Tests
```bash
PYTHONPATH=src pytest -q
```
