# KoalaTV Gemini Hourly Supervisor

- Checked: 2026-12-18T07:08:54.107966+00:00
- AI supervisor: Gemini/gemini-3.1-flash-lite
- Overall status: attention
- Summary: Production of Task #4 (weekly Top 10 music) is currently stalled due to significant asset-acquisition and QA failures. No 1080p MP4 lyric videos have been rendered for the current 20-entry chart slate. All previous historical uploads were marked invalidated by technical QA, and subsequent attempts were rejected by YouTube's API (upload limit).

## Findings
- [critical] media_acquisition: 19 out of 20 entries are missing required MP3 audio files; 20/20 entries are missing lyrics, SRT, and unique Gemini-generated background artwork. — Action: Execute the dedicated asset acquisition and generation pipeline for the manifest entries in sequence.
- [high] production_pipeline: Zero MP4 lyric videos have been rendered; production/music_lyric_videos/rendered_offline_top10 is empty. — Action: Initiate FFmpeg rendering only after mandatory files (MP3, LRC/SRT, unique Gemini JPG) pass integrity checks.
- [medium] api_status: Previous upload attempts were rejected by YouTube (HTTP 400: uploadLimitExceeded). — Action: Wait for daily upload quota reset before attempting new publications; do not retry failed API calls during the same cycle.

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
- Missing source media (audio/lyrics/backgrounds) for the current 20-entry manifest.
- YouTube API upload limit exceeded.
- Lack of verified 1080p rendered outputs for final QA/independent review.

## Next actions
- Prioritize acquisition of confirmed MP3/lyrics for indices 1-20.
- Generate unique Gemini JPGs for each track, ensuring SHA-256 and prompt provenance.
- Perform technical QA on each asset before rendering final MP4s.
- Submit for independent four-agent hash-bound review once assets are ready.
- Monitor YouTube API quota status before scheduling next upload attempt.
