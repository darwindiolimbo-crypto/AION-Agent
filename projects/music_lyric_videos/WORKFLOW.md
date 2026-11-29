# Weekly Music Lyric Video Department

## Weekly assignment
Run once per week. Research two separate current chart lists:
- Philippines/local Top 10 (prefer Billboard Philippines Top Philippine Songs or the Official Philippines Chart by PRM/IFPI).
- International/global Top 10 (prefer Billboard Global 200).
- Use dated, verifiable weekly charts; record publisher, chart week, rank, artist, title and source URL.
- Deduplicate the two lists. If the same recording appears in both, keep its higher-ranked placement and replace the duplicate in the other list with the next eligible chart entry until each list has ten unique tracks.

The chart researcher must include the chart publisher, dated chart week, rank, artist, track title, and source URL for every entry. Do not invent missing ranks or treat an undated list as current.

## Three specialist agents
1. `music_chart_researcher` — gathers and verifies the weekly local and international Top 10 lists.
2. `music_rights_clearance` — verifies written authorization for the sound recording/master AND composition/lyrics, including synchronization in lyric videos, YouTube territory, term, and monetization scope. Missing or unclear rights means BLOCKED.
3. `lyric_video_producer` — searches for official/authorized lyric source links, then creates the visual concept, timed lyric layout, typography, backgrounds, transitions, audio-sync/edit notes, captions and thumbnail brief only for rights-cleared tracks. A public lyric page is not permission to reproduce lyrics. For blocked tracks, propose original or verified public-domain alternatives.

## Editing tool and automation
- Do not use an AI video generator for lyric videos.
- Preferred free online editor: Microsoft Clipchamp at https://app.clipchamp.com/ . Use only free-tier features, free assets or user-owned assets, and exports that do not require payment.
- Create a background, lyric timeline, music track, timed line/word captions, transitions and end card; check synchronization against the licensed audio before handoff.
- If unattended cloud automation cannot operate the browser editor, do not pretend it did. Deliver a Clipchamp-ready asset/timing package and clearly mark the editor/render stage as awaiting browser operation. Never replace it silently with a paid editor or AI video generator.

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
The three specialist roles are registered and a weekly GitHub Actions queue workflow is configured for Mondays at 08:30 Asia/Manila. It creates one idempotent weekly assignment in data/tasks.json; the existing hourly cloud worker then generates a reviewable text report from the task. The queue workflow only assigns work; the cloud worker must separately prove that it can browse current chart sources and operate the selected online editor. Do not claim live chart verification, rights clearance, editor project creation, MP4 rendering, or upload without evidence. Rights-holder contact and permission requests remain draft-only until approved.
