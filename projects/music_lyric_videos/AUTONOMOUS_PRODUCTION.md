# AION autonomous lyric-video production

## First autonomous test

The first test uses Auld Lang Syne, a traditional public-domain composition, and a CC0 recording by Wikimedia Commons contributor Bautsch. The agent fetches the audio itself, verifies its SHA-1 against Wikimedia Commons metadata, uses the Wikimedia Commons timed-text source to generate duration-normalized SRT/LRC captions, creates original KoalaTV artwork, renders a 1080×1920 MP4 with FFmpeg on the cloud runner, and validates the output streams and dimensions.

No user-supplied audio, LRC, Clipchamp login, paid API, or local phone/computer is required for this test.

Run through GitHub Actions:
- Workflow: .github/workflows/first-autonomous-lyric-video.yml
- Automatic trigger: push to main that changes the producer or workflow.
- Manual trigger: GitHub Actions → AION First Autonomous Lyric Video → Run workflow.
- Output: workflow artifact containing MP4, thumbnail, generated LRC/SRT, provenance and production report.

The first test is a public-domain/CC0 demonstration, not a current chart entry. It does not count toward the 10 Philippines + 10 Global weekly chart target.

## Production policy

For future tracks, the music agents must autonomously research chart entries and source recordings/lyrics from official or licensed sources. Accept CC0, public-domain or Creative Commons assets only when the exact license permits the planned YouTube use, including synchronization, edits and monetization. Preserve license page, creator, source URL, territory, attribution obligations and download checksum. Do not infer rights from a chart listing, streaming service, public lyrics page or an unverified uploader claim.

For tracks without a verifiable compatible license, skip to the next unique eligible chart entry. The agent—not the user—must search for and retrieve eligible assets. Use lawful source captions when available; otherwise use local ASR/forced alignment and validate transcript quality. The first demo uses source timed-text cues normalized to the audio duration, so its timing is marked approximate and requires listening review.

Use the free cloud renderer in GitHub Actions. Do not require Clipchamp or an interactive browser session. Every video and thumbnail must visibly carry © KoalaTV 2026.

## Publishing

The first test workflow renders and validates an artifact; it does not upload to YouTube. Upload is a separate Publisher stage and may run only when YouTube API credentials, channel upload permission, applicable API audit requirements, rights record, final media validation and Publisher checks are satisfied. Never claim upload/public visibility from a render artifact alone.

## Weekly target

Continue to target 20 unique videos each ISO week: 10 Philippines chart tracks and 10 Global chart tracks. The demo song above is not counted as a chart entry. A chart candidate is eligible only when the chart entry is verifiable and the master recording plus composition/lyrics rights permit the exact planned YouTube synchronization and monetization.
