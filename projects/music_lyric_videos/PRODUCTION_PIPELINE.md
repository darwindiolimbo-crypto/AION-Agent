# Weekly music lyric-video production

## Target and actual schedule
- Intended target: 20 distinct videos per ISO week: 10 Philippines chart tracks + 10 Global chart tracks.
- Monday 08:30 Singapore/Manila time (00:30 UTC): GitHub Actions queues one weekly assignment.
- Monday 09:00 Singapore/Manila time (01:00 UTC): GitHub Actions renders the Auld Lang Syne CC0 smoke test and uploads its artifact.
- The smoke test is not a chart entry and does not satisfy the 20-video target.
- The weekly chart research, rights-clearance and 20-video production workflow is not yet implemented. Do not claim it runs just because an assignment was queued.
- The hourly AION text worker does not execute music tasks.

## First autonomous test
See AUTONOMOUS_PRODUCTION.md. The test uses the CC0 recording of Auld Lang Syne by Bautsch and its public-domain traditional composition. The runner downloads and checksum-verifies the recording, uses Commons timed-text cues to create duration-normalized LRC/SRT, generates original artwork, renders a 1080×1920 MP4 and validates the result. No user-supplied files, Clipchamp session, paid API or local device are needed.

## Source and rights requirements
For chart candidates, independently verify the chart entry and source date. The agents must find and retrieve audio, lyrics/captions and artwork themselves. Accept only exact licenses that allow YouTube synchronization, adaptation/editing, commercial monetization and the intended territories. CC0, public domain, CC BY and CC BY-SA may qualify when their full terms are satisfied. Preserve license page, creator/performer, source URL, territory, attribution requirements, term and downloaded-file checksum. Never infer permission from chart position, public lyrics, streaming access or attribution alone. Skip any track with unclear or incompatible rights. Generate timed lyrics from lawful captions or local ASR/forced alignment; fail closed if transcription quality is insufficient.

## Cloud rendering
Use GitHub-hosted Actions and free open-source rendering tools. Do not require Clipchamp, a browser login, user-supplied audio/LRC, local device rendering, paid APIs, premium stock or paid exports. Every video and thumbnail must carry visible © KoalaTV 2026. Validate MP4 streams, resolution, duration, audio/video alignment, transcript, watermark and thumbnail.

## Publishing
Publisher may upload only after rights, chart evidence, exact-file checks, thumbnail, metadata and required specialist reviews pass. Automated upload additionally requires configured YouTube OAuth credentials, API eligibility/audit and channel permissions. If unavailable, keep the validated MP4 artifact and report the precise upload blocker; never claim public visibility without verification.

## Weekly target
Research 10 unique Philippines and 10 unique Global chart entries. Deduplicate overlaps and replace them with the next eligible ranked tracks. Do not claim 20 videos if rights-cleared sources are insufficient. Report chart research, rights clearance, rendering, Publisher review, upload and public visibility separately.
