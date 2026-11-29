# Weekly Music Lyric Video Department

## Weekly target and research
Produce 20 distinct lyric videos per ISO week: exactly 10 Philippines chart tracks and 10 international/global chart tracks. Use dated, independently verifiable chart sources. Preferred sources are Billboard Philippines Top Philippine Songs or the Official Philippines Chart (PRM/IFPI) for the Philippines and Billboard Global 200 for international. Record chart publisher, chart week/date, rank, artist, title, source URL and verification date. Deduplicate across lists; replace overlaps with the next eligible chart entry until each list has ten unique recordings. Never invent chart entries or ranks.

## Specialist ownership
1. `music_chart_researcher` — verifies the two Top 10 lists and creates the source sheet.
2. `music_rights_clearance` — verifies written authorization for BOTH the sound recording/master and composition/lyrics synchronization, including YouTube territory, term, monetization and edits. Missing/unclear rights means BLOCKED.
3. `lyric_video_producer` — produces videos only for tracks whose chart details and both rights are verified.

## Free rendering
- Do not use an AI video generator or paid editor.
- Use the repository's free FFmpeg + Pillow renderer: `scripts/music_lyric_video_pipeline.py`.
- Supply rights-holder/user-owned audio, timed LRC lyrics, artwork and written permission evidence under `production/music_lyric_videos/assets/`.
- Populate `production/music_lyric_videos/weekly_manifest.json` with exactly 10 Philippines and 10 global unique entries.
- The renderer validates both rights records, renders portrait 1080x1920 MP4s, generates thumbnails and writes a Publisher handoff manifest.
- The production workflow runs Mondays at 09:00 Asia/Manila, after the 08:30 assignment, and can also run on push or manual dispatch.

## Copyright release gate
A Top 10 ranking is not a license. Public lyric pages, streaming subscriptions, attribution or chart ranking do not grant synchronization rights. Do not reproduce full copyrighted lyrics or use commercial recordings without written permission for both master and composition/lyrics. Evidence must be stored in the assets directory and identify territory, term, YouTube synchronization and monetization scope. The renderer blocks missing, expired or incomplete permissions. No placeholders or inferred approvals.

## Publisher handoff
The renderer writes `rendered/<week>/publisher_handoff.json` and stores output videos/thumbnails as GitHub Actions artifacts. This is not an upload. The existing `youtube_publisher` must independently review rights, exact file hashes and metadata and create the normal approval record before upload. Music agents never upload or publish. The `youtube_account_manager` retains channel management, comments, moderation and analytics.

## Honest status
The pipeline reports chart research, rights clearance, assets, renders and Publisher handoff separately. If fewer than 20 tracks have complete rights and assets, fewer than 20 videos will render. If none are cleared, the run reports zero renders; it must never claim the weekly target is complete without 20 validated MP4s.
