# KoalaTV Gemini Hourly Supervisor

- Checked: 2026-12-19T18:48:24.705036+00:00
- AI supervisor: Gemini/gemini-3.1-flash-lite
- Overall status: attention
- Summary: Production of Task #4 (Weekly Top 10) is currently stalled due to missing media assets (lyrics, SRT, and backgrounds) for 19 of 20 entries. The system has 10 invalidated historical receipts and 10 rejected upload attempts; no new videos have been produced for the current cycle. The Roblox story-game department is the primary active focus, but production of the required 14 prompt packages/week is not reflected in the ledger as materialized video output.

## Findings
- [critical] media_assets: 19 of 20 manifest entries in Task #4 lack mandatory lyrics, SRT, and background files. Only one entry has an audio file and lyrics present. — Action: Execute the music_producer and lyric_video_producer workflow steps to acquire and align missing assets for the 20-entry chart slate.
- [high] roblox_story_game: Task #42 is marked as 'planned' but lacks materialized episode footage, rendered MP4s, and associated evidence for the required two-episode-per-day production schedule. — Action: Dispatch assigned specialists to finalize the script, storyboard, and pixel-art rendering pipeline for episode materialization.
- [medium] upload_ledger: The ledger contains 10 'invalidated_bad_media_quality' receipts and 10 'uploadLimitExceeded' rejections. No new uploads have occurred. — Action: Perform a fresh YouTube visibility read-back for existing video IDs and resolve technical metadata blockers before further upload attempts.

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
- Missing lyrics, SRT, and background assets for Task #4 entries.
- Roblox story-game pipeline has not materialized footage or final video renders.
- YouTube account 'uploadLimitExceeded' error for Philippines-territory entries.

## Next actions
- Execute missing media acquisition for Task #4 entries 2-20.
- Materialize Roblox Episode 2026-12-19-episode-1 and episode-2 per owner mandate.
- Verify YouTube upload capacity and resolve metadata/quality issues before initiating new uploads.
- Confirm pixel-art assets and hashes for current episode production.
