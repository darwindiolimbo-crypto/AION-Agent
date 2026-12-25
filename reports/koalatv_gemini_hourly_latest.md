# KoalaTV Gemini Hourly Supervisor

- Checked: 2026-12-25T20:49:24.897867+00:00
- AI supervisor: Gemini/gemini-3.1-flash-lite
- Overall status: blocked
- Summary: Task #4 (Weekly Top 10) production is stalled due to unresolved source-asset availability and previous media-quality invalidations. The current workflow has no valid 1080p rendered outputs or authorized releases for the 20-entry chart slate. Roblox animation production is planned but currently lacks materialized daily episodes.

## Findings
- [critical] Asset Availability: 16 of 20 entries in the current chart manifest lack required audio, lyric, or background assets. 0 full-length rendered MP4s exist for the current 20-entry cycle. — Action: Specialist agents must acquire verifiable full-length audio and generate required LRC/SRT/artwork for the remaining entries in Task #4.
- [high] Historical Ledger: 10 historical global entries were marked 'invalidated_bad_media_quality'; no new valid renders or uploads have been generated to replace these. — Action: Do not delete historical records. Re-render affected entries with verified full-length audio and correct technical QA standards.
- [medium] Workflow Status: Roblox story-game production (Task #42) is in 'planned' status without materialized daily episodes since inception. — Action: Execute the scheduled daily episode materialization for the Roblox department as per owner directive.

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
- Missing audio, lyrics, and artwork for majority of chart entries.
- No valid 1080p MP4 renders produced for current production cycle.
- Roblox department requires materialization of daily episode slots.

## Next actions
- Run asset acquisition for Task #4 missing files (audio, lyrics, background) in sequential order.
- Materialize Roblox episodes for today's slots (Task #42).
- Perform technical QA and hash-bound review for any new generated renders before queuing for YouTube upload.
