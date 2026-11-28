# Weekly Music Lyric Video Department

## Weekly assignment
Run once per week. Research two separate current chart lists:
- Philippines/local Top 10.
- International/global Top 10.

The chart researcher must include the chart publisher, dated chart week, rank, artist, track title, and source URL for every entry. Do not invent missing ranks or treat an undated list as current.

## Three specialist agents
1. `music_chart_researcher` — gathers and verifies the weekly local and international Top 10 lists.
2. `music_rights_clearance` — verifies written authorization for the sound recording/master AND composition/lyrics, including synchronization in lyric videos, YouTube territory, term, and monetization scope. Missing or unclear rights means BLOCKED.
3. `lyric_video_producer` — creates the visual concept, timed lyric layout, typography, backgrounds, transitions, audio-sync/edit notes, captions, and thumbnail brief only for rights-cleared tracks. For blocked tracks, propose original or verified public-domain alternatives.

## Handoff and ownership
- The lyric video producer hands completed, rights-cleared files and metadata to the existing `youtube_publisher`.
- The Publisher remains the only upload/publishing department.
- The existing `youtube_account_manager` remains responsible for channel status, comments, moderation, analytics, and post-upload channel management.
- Music agents do not upload, publish, post comments, or change channel settings.

## Copyright release gate
A Top 10 ranking is not a license. A YouTube upload, streaming subscription, public availability, or attribution does not grant lyric-video rights. Both master-recording and composition/lyrics synchronization rights must be documented before production/publication. Never reproduce full lyrics or use a commercial recording without authorization. Do not rely on a generic fair-use claim.

## Weekly deliverables
- Dated Philippines Top 10 and international Top 10 source sheets.
- Rights status and evidence reference for each candidate.
- List of cleared tracks, blocked tracks, and missing permissions.
- Production package for cleared tracks only.
- Final handoff manifest for Publisher and Account Manager.

## Operational status
The three specialist roles are registered and a weekly GitHub Actions queue workflow is configured for Mondays at 08:30 Asia/Manila. It creates one idempotent weekly assignment in data/tasks.json; the existing hourly cloud worker then generates a reviewable text report from the task. The worker does not browse the web, verify live chart sources, contact rights holders, obtain licenses, render MP4 files, or upload videos. Those capabilities remain blocked until their connectors, permission-request workflow, licensed audio/lyrics inputs, and rendering service are implemented and tested. Never describe the scheduled queue/report as completed lyric-video production.
