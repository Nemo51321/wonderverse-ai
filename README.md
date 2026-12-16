# WONDERVERSE AI

A zero-cost-first, cloud-runnable YouTube production starter. It creates original procedural visual stories, renders narrated MP4 videos, generates SRT captions, metadata and thumbnails, and can upload privately after YouTube OAuth is configured.

## Safety defaults
- Monthly spend is fixed at **$0**; paid APIs, card-required trials, automatic billing and quota bypass are prohibited.
- Uploads default to **private**. Public publishing is not enabled by this starter.
- Uploading requires an explicit workflow input and a valid YouTube OAuth token.
- Credentials and generated media must never be committed.
- If tools, credentials or validation are unavailable, the run stops rather than publishing an incomplete video.

## Implemented foundation
- YAML configuration validation and duplicate-key detection.
- SQLite persistent job queue and duplicate-job protection, with retry of failed jobs.
- Small curated original topic/script library.
- Procedural vertical Shorts and horizontal video rendering using Pillow, FFmpeg and espeak-ng.
- Narration-length-based duration, SRT subtitles, JSON metadata and original thumbnail artwork.
- YouTube Data API OAuth upload, private by default, with best-effort thumbnail setting.
- GitHub Actions CI, end-to-end render smoke test and scheduled/manual cloud rendering.

This is a working starter foundation, **not yet a fully autonomous viral-content system**. Trend/competitor discovery, true AI script generation, advanced 3D/video generation and analytics-driven topic learning are not implemented. The current horizontal format is a short procedural story, not a fully developed multi-minute documentary. Free quotas and GitHub Actions availability are not guaranteed.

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
- **WONDERVERSE CI** runs tests, validates configuration and renders a smoke-test Short.
- **WONDERVERSE Production** can be manually started with Shorts or horizontal format.
- Scheduled drafts: Tuesday (Shorts) and Friday (horizontal format), at 16:00 UTC. Scheduled runs do not upload.
- Upload requires a manual workflow run and the private-upload input.

## Configuration
- `config/settings.yaml`: project, content, quality, output and upload defaults.
- `config/config/providers.yaml`: free-only provider registry and fallback policy.
- `config/config/schedule.yaml`: production cadence, queue and safety rules.

## Tests
```bash
PYTHONPATH=src pytest -q
```
