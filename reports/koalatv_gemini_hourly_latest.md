# KoalaTV Gemini Hourly Supervisor

- Checked: 2026-12-17T10:28:14.034818+00:00
- AI supervisor: Gemini/gemini-3.1-flash-lite
- Overall status: attention
- Summary: Production is currently blocked by source-asset availability and previous upload limitations. The weekly Top 10 music task (Task #4) has zero valid releases in the current chart slate. System is stable but requires manual resolution of the source-intake limitation for the required assets.

## Findings
- [critical] media_assets: 18 of 20 entries in the current manifest are missing essential audio, lyrics, or background assets. Render_root is empty. — Action: Manually ensure the required full-track MP3s and lyric files are present in the designated repository path for the assigned agents to process.
- [high] youtube_publishing: Previous upload attempts for Philippines chart entries resulted in 'uploadLimitExceeded' (HTTP 400). Global entries exist but are flagged 'invalidated_bad_media_quality'. — Action: Wait for account quota reset and ensure current media passes technical QA before re-attempting upload via youtube_publisher.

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
- Missing media files for 18/20 required entries.
- YouTube upload quota exhaustion (uploadLimitExceeded).
- Historical entries flagged for poor media quality.

## Next actions
- Identify and populate the missing audio and lyric files into the repository structure for Task #4.
- Perform technical QA on the existing Global chart entries to determine if they can be re-rendered or if new media is required.
- Monitor YouTube account status for quota reset to proceed with publishing authorized episodes.
