# Weekly Music Lyric Video Department

## Target and roles
Produce up to 20 distinct lyric videos per ISO week: 10 Philippines chart entries and 10 international/global chart entries, unique across both lists. Deduplicate recordings and replace overlaps with the next eligible ranked track. Never invent chart data.
1. music_chart_researcher: verifies dated chart lists and autonomously finds lawful audio/lyric sources.
2. music_rights_clearance: verifies exact master and composition/lyrics licenses for YouTube synchronization, edits, monetization and territories.
3. lyric_video_producer: autonomously acquires permitted assets, generates timed lyrics, creates artwork and renders in the cloud.
4. youtube_account_manager: coordinates release progress, channel KPIs and promotion drafts.
5. youtube_publisher: independently reviews rights, exact rendered file, watermark, metadata and upload eligibility.

## Autonomous production
The agents must discover and retrieve the audio, lyrics/captions and artwork themselves. Never ask the user to upload audio/LRC, sign in to an editor, or perform manual editing. Accept only verified public-domain, CC0, CC BY or CC BY-SA assets when their terms permit the exact intended synchronization, adaptation, commercial monetization and territories. Verify the recording and composition separately. Skip any track with unclear or incompatible rights. For each blocked chart candidate, identify the verified rights holder or authorized licensing representative and the exact public business contact source. Send an individualized, non-binding permission inquiry through an available authenticated business email account or official licensing contact form; the owner has explicitly authorized these initial inquiries, so do not wait for another approval. Offer shared YouTube monetization/revenue share (use 50/50 of net YouTube receipts as a clearly negotiable opening proposal unless the owner has set another split). Specify the exact lyric-video use, territories, term, separate master and composition/lyrics permissions, Content ID allowlisting/claim handling, and request written terms. Log the public contact source, recipient, sent timestamp and verifiable message receipt. If no authenticated sender or official form is available, save the individualized draft and report EMAIL_SENDER_NOT_CONFIGURED with the exact next action; never claim it was sent. Do not invent contacts, scrape private details, mass-mail, accept or sign legal terms, or pay fees. Written rights-holder permission remains mandatory before using the recording/composition in a public monetized video. A pending request never blocks the next distinct candidate. In parallel with all chart-rights outreach, immediately produce at least one standalone NON-CHART video from verified CC0/public-domain/original music; do not wait until chart candidates are exhausted. Generate timed LRC/SRT from lawful source captions or local ASR/forced alignment and validate transcript quality.

Use the existing scripts/music_lyric_video_pipeline.py renderer in GitHub-hosted Actions. It builds 1920x1080 landscape MP4s with FFmpeg, burns in timed LRC lyrics, animates the supplied cleared artwork with a subtle zoom, creates 1280x720 thumbnails, and applies visible © KoalaTV 2026 branding. It validates audio/video streams, dimensions, duration, audio levels, decode integrity and SHA-256 hashes. No Clipchamp, paid API, premium stock or user-device rendering.

## First test
Auld Lang Syne by Bautsch is the first autonomous pipeline test: CC0 recording, traditional public-domain composition, source checksum verification, source timed-text cues normalized to audio duration, generated LRC/SRT, original artwork and validated MP4. This is a demo, not a chart entry. See AUTONOMOUS_PRODUCTION.md.

## Schedule and Publisher
- Monday 08:30 Asia/Manila: weekly task assignment.
- Monday 09:30 Asia/Manila: render all manifest entries that passed rights and asset validation using .github/workflows/weekly-music-render.yml.
- Account Manager: daily report at 08:45 Asia/Manila and weekly music coordination.
- Publisher reviews only actual rendered MP4s. Upload automatically only when rights and quality gates pass and YouTube OAuth/API/channel eligibility are configured. Otherwise preserve the artifact and report the precise blocker.

## Status discipline
Report chart research, rights, source acquisition, transcription, rendering, Publisher review, upload and public visibility separately. Never claim a render or upload without an actual file and verification.
