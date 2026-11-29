# Weekly Music Lyric Video Department

## Target and roles
Produce up to 20 distinct lyric videos per ISO week: 10 Philippines chart entries and 10 international/global chart entries, unique across both lists. Deduplicate recordings across the two lists, replacing overlaps with the next eligible chart-ranked entry. Never invent ranks or chart data.
1. music_chart_researcher: verifies dated official chart lists and source sheet.
2. music_rights_clearance: verifies written permission for BOTH master recording and composition/lyrics synchronization, territory, term, monetization and edits.
3. lyric_video_producer: creates the Klaket Editor-ready edit package and performs editing only in Klaket Editor.
4. youtube_account_manager: coordinates weekly release progress, channel KPIs and approval-gated promotion drafts.
5. youtube_publisher: independently reviews rights, exact export, watermark, metadata and release approvals; owns upload after all gates pass.

## Schedule
- Monday 08:30 Asia/Manila: weekly task assignment.
- Monday 09:00 Asia/Manila: Klaket Editor-ready handoff package build.
- Account Manager: daily report at 08:45 Asia/Manila and weekly music coordination.
- Publisher: weekly review after the Klaket Editor package build; actual upload only after an authorized human-reviewed release record exists.
- AION cloud worker checks pending work hourly; scheduled Actions are not an always-on browser session.

## Editor-only rule
Use **Microsoft Klaket Editor free online editor**: https://app.klaket.com/
No FFmpeg, local video editor, AI video generator, paid editor, premium stock or paid export. Use only free editor features and rights-holder/user-supplied assets. Every video and thumbnail must carry visible © KoalaTV 2026.

GitHub Actions only creates a Klaket Editor-ready package. It cannot operate a browser tab on your device or access locally stored assets. Until an export file is supplied and verified, report EDITOR/EXPORT BLOCKED; do not claim a rendered MP4.

## Inputs and rights
Use user/rights-holder-supplied audio, timed LRC lyrics, artwork and written permission evidence in production/music_lyric_videos/assets/. A public lyric page, chart position, subscription, credit or attribution does not grant synchronization rights. Never copy or scrape full lyrics from unlicensed sources. Missing/unclear/expired permission blocks the track.

## Commands
From the repository root:
```bash
python scripts/queue_weekly_music.py
python scripts/build_klaket_handoff.py
python -m unittest tests.test_music_lyric_video_pipeline tests.test_klaket_handoff tests.test_weekly_music_scheduler -v
```
Open Klaket Editor at https://app.klaket.com/, create a 9:16 portrait project, import the cleared audio/background assets, place each LRC line at its timestamp, add transitions and title/artist, add visible © KoalaTV 2026, then export using free settings. Upload the exported file and evidence only through the Publisher's normal independent review.

## Publisher handoff
A Klaket Editor-ready package is not an upload-ready MP4. The Publisher must independently inspect actual export, rights evidence, thumbnail, metadata and approval records; reject incomplete packages. Only Publisher may upload after all required gates pass. Account Manager prepares promotion drafts only after a verified upload and obtains human approval before posting.

## Status discipline
Report research, rights, edit package, actual export, Publisher review, upload and public visibility separately. Missing rights/assets/browser access means BLOCKED. Never claim a render or upload without evidence.
