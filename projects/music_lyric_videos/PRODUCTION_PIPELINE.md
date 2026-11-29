# Weekly music lyric-video production

## Weekly target and schedule
- Target: 20 distinct videos per ISO week: 10 Philippines chart tracks + 10 global chart tracks.
- Monday 08:30 Asia/Manila: music assignment is queued.
- Monday 09:00 Asia/Manila: GitHub Actions validates rights/assets and builds Clipchamp-ready handoff packages.
- Account Manager: daily growth cycle plus weekly music-release coordination.
- Publisher: weekly independent review of actual Clipchamp exports and release approvals.
- AION cloud worker runs hourly and creates reviewable reports; it is not an always-on browser operator.

## Required online editor
**Microsoft Clipchamp free online editor:** https://app.clipchamp.com/

Music lyric videos must be edited/exported in Clipchamp only. Do not use FFmpeg, a local video editor, an AI video generator, paid editor features, premium stock or paid exports. Use free editor features and user-owned/licensed assets only. Include visible **© KoalaTV 2026** branding on every video and thumbnail.

GitHub Actions can prepare timelines and asset instructions, but it cannot sign in to or operate a private Clipchamp browser session by itself. Until an authorized browser session/automation integration is connected, the workflow must report the actual editor/export stage as BLOCKED and must not claim an MP4 exists.

## Rights and assets
Both written master-recording permission and composition/lyrics synchronization permission are mandatory. Evidence must include YouTube synchronization, monetization, territory and unexpired term. Audio, timed LRC lyrics, artwork and evidence must be supplied by the rights holder/user under production/music_lyric_videos/assets/. A chart ranking, public lyric page, streaming subscription or attribution is not a license.

## Manifest
Edit production/music_lyric_videos/weekly_manifest.json. Add exactly 10 unique Philippines and 10 unique global entries with ranks 1–10, artist, title, chart week, dated HTTPS source URL, asset paths and separate master/composition permission records. The workflow blocks incomplete rights or assets.

## Clipchamp handoff output
Run:
```bash
python scripts/build_clipchamp_handoff.py
```
It creates one folder per eligible track under production/music_lyric_videos/clipchamp_handoff/<week>/, containing edit_brief.md, timeline.csv, asset_map.json and thumbnail_brief.md. GitHub Actions saves this handoff as an artifact. It does not create an MP4, upload or publish.

## Account Manager and Publisher responsibilities
The Account Manager coordinates weekly research/rights/edit status and prepares approval-gated promotion drafts after the Publisher confirms a successful upload. The Publisher independently verifies both rights grants, chart evidence, actual Clipchamp export, watermark, thumbnail, metadata and exact-file approvals. The Publisher alone may upload after all required independent approvals pass. Music agents never upload.

## Honest reporting
Report chart research, rights clearance, Clipchamp-ready package, actual Clipchamp export, Publisher review, upload and public visibility as separate stages. A prepared edit brief is not a rendered video. Missing permissions/assets or browser access means blocked work, not fabricated completion.
