# Weekly music lyric-video production

## Target and schedule
- Target: 20 distinct videos per ISO week: 10 Philippines chart tracks + 10 global chart tracks.
- Monday 08:30 Asia/Manila: music assignment is queued.
- Monday 09:00 Asia/Manila: dedicated GitHub Actions workflow discovers lawful source assets, transcribes lyrics, renders MP4s and validates outputs.
- Account Manager: daily growth cycle plus weekly music-release coordination.
- Publisher: reviews actual cloud-rendered MP4s, source/license evidence and release metadata.
- The hourly AION text worker does not execute music tasks; the dedicated Actions workflow performs the production steps.

## First autonomous test
See AUTONOMOUS_PRODUCTION.md. The first test uses the CC0 recording of Auld Lang Syne by Bautsch and its public-domain traditional composition. The agent downloads and checksum-verifies the recording, transcribes it using the free faster-whisper model, creates timed LRC/SRT, generates original artwork, renders a 1080×1920 MP4 in the GitHub-hosted runner, and validates the result. No user-supplied files, Clipchamp session, paid API or local device are needed.

The first test is not a chart entry and does not count toward the weekly 10 Philippines + 10 Global target.

## Source and rights requirements
The agents must search for and retrieve audio, lyrics/captions and artwork themselves. Accept only exact licenses that allow YouTube synchronization, adaptation/editing, commercial monetization and the intended territories. CC0, public domain, CC BY and CC BY-SA may qualify when their full terms are satisfied. Preserve license page, creator/performer, source URL, territory, attribution requirements, term and downloaded-file checksum. Never infer permission from chart position, public lyrics, streaming access or attribution alone. Skip any track with unclear or incompatible rights. Generate timed lyrics from lawful captions or local ASR/forced alignment; fail closed if transcription quality is insufficient.

## Cloud rendering
Use GitHub-hosted Actions and free open-source rendering/transcription tools. Do not require Clipchamp, a browser login, user-supplied audio/LRC, local device rendering, paid APIs, premium stock or paid exports. Every video and thumbnail must carry visible © KoalaTV 2026. Validate MP4 streams, resolution, duration, audio/video alignment, transcript, watermark and thumbnail.

## Publishing
Publisher may upload only after rights, chart evidence, exact-file checks, thumbnail, metadata and required specialist reviews pass. Automated upload additionally requires configured YouTube OAuth credentials, API eligibility/audit and channel permissions. If unavailable, keep the validated MP4 artifact and report the precise upload blocker; never claim public visibility without verification.

## Weekly target
Research 10 unique Philippines and 10 unique Global chart entries. Deduplicate overlaps and replace them with the next eligible ranked tracks. Do not claim 20 videos if rights-cleared sources are insufficient. Report chart research, rights clearance, rendering, Publisher review, upload and public visibility separately.
