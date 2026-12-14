# KoalaTV Gemini Hourly Supervisor

- Checked: 2026-12-14T09:07:44.065727+00:00
- AI supervisor: Gemini/gemini-3.1-flash-lite
- Overall status: attention
- Summary: Production of music lyric videos (Task #4) is blocked by significant missing assets, including missing background art, lyrics, and SRT files for nearly all chart entries. The Roblox story-game department (Task #42) is planned but currently lacks materialized episodes and production footage.

## Findings
- [critical] music_lyric_videos: 18 out of 20 manifest entries are missing background artwork; 17 entries are missing lyric files and SRT files. — Action: Execute the lyric_video_producer and artist agents to generate missing assets for Task #4, ensuring hash-bound verification per the KoalaTV policy.
- [high] roblox_story_game: Task #42 is status 'planned' with no materialized episodes or scene footage produced since the owner's 2026-12-11 directive. — Action: Dispatch animation_director, scriptwriter, and scene_producer to initialize production for the 2026-12-14 episode slots as per the owner directive.
- [medium] youtube_publisher: Previous YouTube upload attempts reached limit 400 (uploadLimitExceeded) or were invalidated due to media quality (1:01 instrumentals). — Action: Verify current YouTube quota/limits before attempting new uploads; ensure renders are full-length MP4s per policy.

## Automatic recovery attempts
- No safe transient retry was justified.

## Deterministic production evidence

- Status: production_incomplete
- Manifest entries inspected: 20
- Non-empty rendered MP4 files: 0
- Upload ledger schema: events
- Historical API receipts: 10
- Valid release receipts: 0
- Invalidated uploads with API receipts: 10
- Definitively rejected upload attempts without API receipts: 10
- Upload-uncertain events without API receipts: 0
- Missing media fields: 67
- entry 1 background_file missing
- entry 2 lyrics_file missing
- entry 2 srt_file missing
- entry 2 background_file missing
- entry 3 lyrics_file missing
- entry 3 srt_file missing
- entry 3 background_file missing
- entry 4 lyrics_file missing
- entry 4 srt_file missing
- entry 4 background_file missing
- entry 5 lyrics_file missing
- entry 5 srt_file missing
- entry 5 background_file missing
- entry 6 lyrics_file missing
- entry 6 srt_file missing
- entry 6 background_file missing
- entry 7 lyrics_file missing
- entry 7 srt_file missing
- entry 7 background_file missing
- entry 8 lyrics_file missing
- entry 8 srt_file missing
- entry 8 background_file missing
- entry 9 lyrics_file missing
- entry 9 srt_file missing
- entry 9 background_file missing
- entry 10 lyrics_file missing
- entry 10 srt_file missing
- entry 10 background_file missing
- entry 11 audio_file missing
- entry 11 lyrics_file missing
- entry 11 srt_file missing
- entry 11 background_file missing
- entry 12 audio_file missing
- entry 12 lyrics_file missing
- entry 12 srt_file missing
- entry 12 background_file missing
- entry 13 audio_file missing
- entry 13 lyrics_file missing
- entry 13 srt_file missing
- entry 13 background_file missing
- entry 14 lyrics_file missing
- entry 14 srt_file missing
- entry 14 background_file missing
- entry 15 audio_file missing
- entry 15 lyrics_file missing
- entry 15 srt_file missing
- entry 15 background_file missing
- entry 16 audio_file missing
- entry 16 lyrics_file missing
- entry 16 srt_file missing

## Blockers
- Missing lyric, SRT, and background asset files for Task #4 entries.
- No materialized scene footage or edited video for Task #42 (Roblox episodes).
- Exceeded YouTube upload limits (HTTP 400) from prior production attempts.

## Next actions
- Dispatch specialist agents to materialize episode assets for Task #42.
- Task_supervisor to trigger scene_producer and lyric_video_producer to fulfill missing Task #4 assets.
- Verify YouTube API quota status prior to any new publication attempt.
- Perform technical QA on any newly produced files before hash-bound independent review.
