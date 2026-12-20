# KoalaTV Gemini Hourly Supervisor

- Checked: 2026-12-20T22:45:04.090952+00:00
- AI supervisor: Gemini/gemini-3.1-flash-lite
- Overall status: blocked
- Summary: Production is blocked due to missing media assets for both current chart lists (Philippines and Billboard Global 200) and the lack of automated rendering progress. The current manifest shows 20 entries with zero completed renders. Historical upload receipts are present but invalidated due to quality issues; no fresh YouTube read-backs exist.

## Findings
- [critical] Asset Availability: 20 entries in the manifest are missing required components; 10 entries lack both audio and visual files, while the other 10 lack lyrics and background art. — Action: Verify local Android storage paths for MP3/artwork assets; ensure music_producer and lyric_video_producer are triggered to intake available media.
- [critical] Rendering Workflow: Render count is 0/20. No output MP4 files exist in production/music_lyric_videos/rendered_offline_top10. — Action: Execute the FFmpeg rendering pipeline for entries where audio, lyrics, and artwork hashes are verified.
- [medium] YouTube Ledger: 10 historical global entries are marked 'invalidated_bad_media_quality'; no fresh YouTube visibility check performed. — Action: Perform a fresh YouTube read-back to determine current status of these videos before further actions.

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
- Missing audio/lyric/background assets for all 20 manifest entries.
- Render pipeline failure/inactivity (0 output files).
- YouTube API uploadLimitExceeded error from previous attempts remains unaddressed.

## Next actions
- Verify and populate production/music_lyric_videos/source_assets with verified full-length MP3s and Gemini artwork.
- Dispatch music_producer and lyric_video_producer to confirm asset integrity and generate missing SRT/LRC files.
- Run the FFmpeg rendering pipeline only after all asset hashes (MP3, SRT, JPG) are validated.
- Schedule YouTube visibility read-back for all existing video IDs (gji6faI8b3M, X0h4BMDmlUY, etc.) to confirm current channel state.
