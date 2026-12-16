# KoalaTV Gemini Hourly Supervisor

- Checked: 2026-12-16T03:07:44.884831+00:00
- AI supervisor: Gemini/gemini-3.1-flash-lite
- Overall status: attention
- Summary: The Roblox story-game department production is currently planned but not operational; Task #4 remains in a backlog state despite owner directives. Music production assets for the historical 20-entry chart slate remain incomplete and unrendered, with no valid releases from the prior 20-entry batch.

## Findings
- [critical] roblox_story_game: Task #42 is status 'planned'. The mandatory 2D pixel-art worker pipeline (pixel_art_director, etc.) has not been triggered and no footage or renders exist. — Action: Execute the materialized Roblox episode workflow for Task #42 to begin asset production.
- [high] music_lyric_videos: Task #4 (weekly music) has 20 manifest entries but 0 rendered MP4s. 66 media assets are missing across the 20 entries. — Action: Complete the media acquisition for the 20-entry chart slate according to the source-intake policy.
- [medium] youtube_account_manager: 10 historical global entries were flagged 'invalidated_bad_media_quality'; 10 Philippines entries received 'uploadLimitExceeded' (HTTP 400). — Action: Perform a fresh YouTube read-back for existing video IDs and monitor quota reset status before further publishing.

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
- Missing assets for Task #4 (Music)
- Uninitialized pixel-art production pipeline for Task #42 (Roblox)

## Next actions
- Materialize Task #42 (Roblox) for the current Asia/Manila date and initiate the pixel-art production pipeline.
- Continue acquisition of missing media assets for Task #4 entries sequentially.
- Run a fresh YouTube visibility audit for video IDs: gji6faI8b3M, X0h4BMDmlUY, W71IWe9NhrY, DGIRluPCyWY, 6cQjRqlz9uw, 6qgyx-ESUIA, yaVa883Y45U, qWXrHDy1UWQ, xlBI9DRYLas, mQ3OztsKwd4.
