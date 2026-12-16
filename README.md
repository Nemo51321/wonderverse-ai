# WONDERVERSE AI

A zero-cost-first, cloud-runnable YouTube production starter. It creates original procedural visual stories, renders narrated MP4 videos, generates SRT captions and metadata, and can upload privately after YouTube OAuth is configured.

## Safety defaults
- Monthly spend is fixed at **$0**; paid APIs, card-required trials, automatic billing and quota bypass are prohibited.
- Uploads default to **private**. Public publishing is not enabled by this starter.
- Uploading requires an explicit workflow input and a valid YouTube OAuth token.
- Credentials and generated media must never be committed.
- If tools, credentials or validation are unavailable, the run stops rather than publishing an incomplete video.

## Implemented foundation
- YAML configuration validation and duplicate-key detection.
- SQLite persistent job queue and duplicate-job protection.
- Small curated original topic/script library.
- Procedural vertical Shorts and horizontal long-form rendering using Pillow, FFmpeg and espeak-ng.
- SRT subtitles and JSON metadata.
- YouTube Data API OAuth upload, private by default.
- GitHub Actions CI and scheduled/manual cloud rendering.

This is a working starter foundation, **not yet a fully autonomous viral-content system**. Trend/competitor discovery, true AI script generation, advanced 3D/video generation, automatic thumbnail upload and analytics-driven topic learning are not implemented. The current long format is a short procedural story expanded into a four-minute visual sequence, not a finished documentary. Free quotas and GitHub Actions availability are not guaranteed.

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

Google OAuth consent configuration, verification status and API quota remain the project owner's responsibility. Never share OAuth files or tokens.

## GitHub Actions
- **WONDERVERSE CI** runs tests and configuration validation on pushes and pull requests.
- **WONDERVERSE Production** can be manually started with Shorts or long format.
- A weekly scheduled run renders a Shorts draft and stores it as a 7-day artifact; scheduled runs do not upload.
- Upload requires a manual workflow run and the private-upload input.

## Configuration
- `config/settings.yaml`: project, content, quality, output and upload defaults.
- `config/config/providers.yaml`: free-only provider registry and fallback policy.
- `config/config/schedule.yaml`: production cadence, queue and safety rules.

## Tests
```bash
PYTHONPATH=src pytest -q
```
