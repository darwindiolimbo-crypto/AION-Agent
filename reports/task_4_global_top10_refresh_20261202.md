# Task #4 — Billboard Global 200 Top 10 refresh

**Audit timestamp:** 2026-12-02 (Asia/Manila)  
**Chart edition:** Week of 2026-12-05  
**Authoritative chart source:** https://www.billboard.com/charts/billboard-global-200/

## Verified current Top 10

The Billboard Global 200 page currently identifies the chart edition as **Week of December 5, 2026**. Its displayed ranks 1–10 are:

| Rank | Track | Artist |
|---:|---|---|
| 1 | Last Christmas | Wham! |
| 2 | Flower In A Hurricane | Justice, Tame Impala, SZA & King Gizzard & The Lizard Wizard |
| 3 | All I Want For Christmas Is You | Mariah Carey |
| 4 | BbY WOW | Karol G With Judeline & rusowsky |
| 5 | Stop The Wedding! | Ashe |
| 6 | Rockin' Around The Christmas Tree | Brenda Lee |
| 7 | Housewife | Tate McRae |
| 8 | Jingle Bell Rock | Bobby Helms |
| 9 | Santa Tell Me | Ariana Grande |
| 10 | Babydoll | Jamie Miller |

## Repository update

- Refreshed the Global 200 entries in `production/music_lyric_videos/weekly_manifest.json` to the December 5, 2026 chart edition.
- Manifest update committed directly to `main`: `d80281a9e6f6ba6bede45ec488536a115cb80e88`.
- The other chart territory entries were retained unchanged.
- Every Global 200 track remains `NOT_ASSESSED` for both master and composition rights. This is an evidence status, not a finding of infringement, denial, or permission.
- Audio, timed lyrics, and background paths remain empty. No render or upload was attempted by this refresh.

## Publisher state at audit time

- `production/music_lyric_videos/release_queue.json`: `releases: []`.
- `production/music_lyric_videos/LATEST_PUBLISHER_RUN.json`: `BLOCKED_PREREQUISITE`, `uploads_attempted: 0`, message: render step did not complete successfully.
- Therefore there are no verified YouTube upload IDs or public URLs for this batch.

## Corrections for the next Task #4 execution

1. Use the December 5 chart above; the Global 200 list in the prior Task #4 specialist report is stale and does not match the current Billboard chart.
2. Investigate each song's master recording, composition, lyrics/synchronization, artwork, monetization scope, territories, and term separately. Do not mark any track denied or cleared without evidence.
3. Do not reuse the placeholder contact `licensing@koalatv.archive.publicdomain` from the earlier specialist report. It was not substantiated by a real rights-holder source and must not be treated as a verified contact.
4. A public-domain composition does not clear a particular sound recording. Any non-chart fallback needs an independently verified recording source/licence and actual audio file.
5. Produce and QA only from lawfully obtained assets. Publisher must remain gated by exact-file hashes, the required independent approvals, channel identity, and visibility read-back.
6. No smoke-test video, placeholder, synthetic receipt, or previously rejected test MP4 may be used for this production batch.

**Current result:** chart data refreshed; production and publishing remain pending. No claim of video production or upload is made.
