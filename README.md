# WONDERVERSE AI

A zero-cost-first cloud workflow that creates original illustrated English stories, narrates them with Piper, renders MP4 videos with FFmpeg, creates English SRT captions and thumbnails, validates the output, and publishes approved files to YouTube.

## Automation schedule

The production workflow runs on GitHub-hosted cloud runners. Your computer can be turned off.

- Monday, Wednesday and Friday — one vertical Short (9:16).
- Sunday — one horizontal video (16:9), at least 61 seconds.
- Start time: 09:20 UTC. This is after the YouTube Data API Pacific-time daily quota reset.
- Maximum: one video per scheduled run/day. If production, credentials, or validation fail, the run stops rather than publishing an incomplete file.
- Scheduled runs publish publicly only after the technical media validation gate passes.
- Manual workflow runs remain private-only for safe testing.

## Zero-cost policy

- Monthly budget is fixed at **$0**.
- No paid APIs, paid fallbacks, credit-card trials, automatic billing or quota bypass.
- Piper TTS, Pillow artwork and FFmpeg rendering run on the GitHub-hosted runner.
- YouTube API quota and GitHub Actions availability are subject to their platform limits.
- The repository is public; never commit OAuth files, tokens, private data or generated credentials.

## Implemented

- Cloud production with no dependency on your home computer.
- Original topic/script templates across visual puzzles, impossible worlds, satisfying loops, twist stories and miniature worlds.
- Topic selection avoids recently used topic IDs when the cached SQLite state is available.
- Natural English narration using the open-source Piper Lessac voice.
- Procedural illustrated scenes with gentle camera movement, MP4 encoding, English SRT subtitles and original 1280x720 thumbnails.
- Technical validation before publication: video/audio streams, expected dimensions, duration limits, English subtitle presence, thumbnail dimensions and required metadata.
- YouTube OAuth upload, private manual test mode and scheduled public mode.
- Lightweight SQLite state cache, workflow concurrency protection and downloadable run artifacts.
- Contextual mid-story and closing English subscribe/notification prompts.

## Important limitations (do not mistake configuration for implementation)

- Visuals are illustrated/procedural compositions, **not yet fully generated 3D animation**.
- Scripts use a small deterministic template library; there is no connected generative LLM or autonomous fact-checking system.
- The current horizontal format is a short landscape story (minimum 61 seconds), not yet an 8-minute documentary.
- Analytics-based retention learning, competitor analysis, automated topic-weight learning and a fully persistent external database are not implemented.
- GitHub Actions cache is best-effort and can be evicted. Topic-history protection may therefore reset if GitHub removes the cache.
- Custom thumbnail upload may be rejected by YouTube account eligibility; the video upload itself can still succeed.
- A successful workflow run confirms the steps executed, not audience performance or monetization eligibility.

## Required GitHub repository secrets

In **Settings → Secrets and variables → Actions**:

1. YOUTUBE_TOKEN_JSON — required for uploads. Store the complete OAuth token.json content. Do not paste it into chat or commit it.
2. YOUTUBE_API_KEY — optional. Enables YouTube trend discovery. If absent or unavailable, the system uses its original evergreen topic library.

## YouTube authorization

1. Enable YouTube Data API v3 in Google Cloud.
2. Create an OAuth Client ID of type **Desktop app**.
3. Download the client JSON as client_secret.json into the repository root. Never commit it.
4. Run python scripts/authorize_youtube.py locally and complete Google's consent screen.
5. Add the complete token.json contents as the YOUTUBE_TOKEN_JSON repository secret.

## Manual testing

Open **Actions → WONDERVERSE Production → Run workflow**. Choose Shorts or long. Leave upload_private unchecked to create a draft artifact; check it only when you want a private test upload.

Scheduled runs use the public-publishing path after validation. If YouTube rejects authorization, the workflow fails and does not silently switch to a paid service.

## Local development

Requires Python 3.11+, FFmpeg and the Piper voice model.

    pip install -r requirements.txt
    PYTHONPATH=src python -m wonderverse.cli check
    PYTHONPATH=src pytest -q
    PYTHONPATH=src python -m wonderverse.cli produce --format shorts


## Experimental Blender 3D engine

A separate **WONDERVERSE Blender 3D Preview** workflow is available under Actions. It builds original procedural 3D environments (miniature ocean island and lighthouse, reflective moon, portal doors, kinetic rings, and impossible city) with animated objects, ocean waves, moving camera, cinematic lights and stars.

This is intentionally isolated from scheduled publishing. Run it manually first and inspect the downloadable MP4 artifact. The current production workflow continues using the stable Pillow/FFmpeg renderer until the Blender preview is validated for visual quality, runner stability and render time. The preview workflow uses Blender's free/open-source software and does not require an API key or paid service.
