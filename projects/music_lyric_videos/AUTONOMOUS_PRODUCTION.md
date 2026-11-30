# AION autonomous lyric-video production

## Current automated schedule

All GitHub Actions cron expressions use UTC.

| Time (Singapore/Manila, UTC+8) | UTC cron | Workflow action |
|---|---:|---|
| Monday 08:30 | Monday 00:30 | Queue the weekly music-department assignment in `data/tasks.json`. |
| Monday 09:00 | Monday 01:00 | Render and validate the Auld Lang Syne CC0 smoke-test video. |

Both workflows also support manual execution from the GitHub Actions tab. The 09:00 workflow is a smoke test only; it does NOT yet produce the Philippines and Global chart Top 10.

## First autonomous test

The test uses Auld Lang Syne, a traditional public-domain composition, and a CC0 recording by Wikimedia Commons contributor Bautsch. The runner fetches the audio, verifies its SHA-1 against the expected source checksum, uses the Wikimedia Commons timed-text cues to generate duration-normalized SRT/LRC captions, creates original KoalaTV artwork, renders a 1080×1920 MP4 with FFmpeg, and validates the output streams and dimensions.

No user-supplied audio, LRC, Clipchamp login, paid API, or local phone/computer is required for this test.

Run through GitHub Actions:
- Workflow: `.github/workflows/first-autonomous-lyric-video.yml`
- Automatic trigger: every Monday at 09:00 Singapore/Manila time (01:00 UTC), plus qualifying pushes to `main`.
- Manual trigger: GitHub Actions → AION First Autonomous Lyric Video (CC0 Smoke Test) → Run workflow.
- Output: workflow artifact containing MP4, thumbnail, generated LRC/SRT, provenance and production report.

The first test is a public-domain/CC0 demonstration, not a current chart entry. It does not count toward the 10 Philippines + 10 Global weekly chart target.

## What is not yet automated

The weekly queue currently records an assignment only. There is not yet a connected chart-research, asset-acquisition, rights-clearance and 20-video rendering workflow. The scheduled CC0 smoke test must not be reported as completion of the Top 10 task. A real chart-production workflow still needs to:
1. Retrieve and record dated Philippines and Global chart rankings from verifiable sources.
2. Deduplicate tracks and select eligible replacements.
3. Find audio, lyric/caption and artwork sources independently.
4. Verify master and composition/lyrics permissions for synchronization, edits, territories and monetization.
5. Render only eligible tracks, validate each output and preserve evidence.
6. Hand validated files to Publisher; upload only when channel authorization and YouTube API requirements are satisfied.

## Production policy

For chart tracks, accept public-domain or Creative Commons assets only when the exact license permits the planned YouTube use, including synchronization, edits and monetization. Preserve license page, creator, source URL, territory, attribution obligations and download checksum. Do not infer rights from a chart listing, streaming service, public lyrics page or an unverified uploader claim.

For tracks without a verifiable compatible license, skip to the next unique eligible chart entry. Use lawful source captions when available; otherwise use local ASR/forced alignment and validate transcript quality. The first demo uses source timed-text cues normalized to the audio duration, so its timing is approximate and requires listening review.

Use the free cloud renderer in GitHub Actions. Do not require Clipchamp or an interactive browser session. Every video and thumbnail must visibly carry © KoalaTV 2026.

## Publishing

The smoke-test workflow renders and validates an artifact; it does not upload to YouTube. Upload is a separate Publisher stage and may run only when YouTube API credentials, channel upload permission, applicable API audit requirements, rights record, final media validation and Publisher checks are satisfied. Never claim upload/public visibility from a render artifact alone.

## Weekly target

The intended target remains 20 unique videos each ISO week: 10 Philippines chart tracks and 10 Global chart tracks. The demo song above is not counted as a chart entry. A chart candidate is eligible only when the chart entry is verifiable and the master recording plus composition/lyrics rights permit the exact planned YouTube synchronization and monetization.


## Direct YouTube Publisher authorization

The Publisher uses the resumable YouTube Data API upload path in `modules/departments/youtube_ops.py`. Before starting an upload, it must verify that the OAuth account's `channels.list(mine=true)` result contains the exact `YOUTUBE_CHANNEL_ID`; a mismatch or missing ID blocks the upload.

Configure these repository Actions secrets (never commit their values):
- `YOUTUBE_TOKEN_JSON`: OAuth token JSON containing an access token and a refresh token with YouTube upload and channel-read scopes.
- `YOUTUBE_OAUTH_CLIENT_JSON`: Google OAuth Desktop/Web client JSON matching the token.
- `YOUTUBE_CHANNEL_ID`: the exact target channel ID to which AION is authorized to upload.

The upload module returns the verified channel ID with the YouTube upload receipt. A successful render is not an upload; an upload receipt is not proof of public visibility. The Publisher must still use the exact hash-bound approval record, Made for Kids setting and release gates, then verify the returned video ID and actual channel visibility.

The weekly render workflow invokes `scripts/publish_music_videos.py` after rendering. It reads only `production/music_lyric_videos/release_queue.json`. Each release record must match an exact manifest row with verifiable master/composition/lyrics/artwork rights and assets, set `release_authorized: true`, explicitly set Made-for-Kids and privacy status, and contain the four-role approval record bound to the exact MP4, thumbnail and metadata hashes. The workflow receives the three YouTube secrets only in the Publisher step, never in Gemini's text-worker step. An empty release queue means no upload is attempted. The Publisher writes an idempotent upload ledger and verifies the target channel and resulting visibility. Ambiguous upload attempts are not automatically repeated.
