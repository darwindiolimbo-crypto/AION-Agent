# Task #4 — Global 200 Top 10: actionable recovery plan

**Audit date:** 2026-12-02  
**Latest officially published chart used:** Billboard Global 200, week of 2026-11-28  
**Official chart source:** https://ca.billboard.com/charts/billboard-global-200/2026-11-28

## Chart correction

The previously committed 2026-12-05 list was premature. As of this audit, Billboard's accessible chart page is dated 2026-11-28. A third-party video previewing a December 5 chart is not an authoritative substitute. The production manifest has been corrected to the latest published chart.

| Rank | Track | Artist |
|---:|---|---|
| 1 | BbY WOW | Karol G With Judeline & rusowsky |
| 2 | Stop The Wedding! | Ashe |
| 3 | Housewife | Tate McRae |
| 4 | Last Christmas | Wham! |
| 5 | All I Want For Christmas Is You | Mariah Carey |
| 6 | Nicole Kidman | ADELA |
| 7 | Babydoll | Jamie Miller |
| 8 | Ain't In LA | ADELA |
| 9 | The Cure | Olivia Rodrigo |
| 10 | Choosin' Texas | Ella Langley |

Manifest correction commit: `696a111e8f738d85a01f91e1233a42ed55fd31be`.

## What is actually possible now

### 1. Pursue licensing rather than treating all chart tracks as denied

The ten chart entries remain `NOT_ASSESSED`. This is correct until the evidence is reviewed. The required rights are separate:
- **Master-use permission** for the exact sound recording/version.
- **Composition and lyric synchronization permission** from every necessary publisher/rightsholder.
- Explicit permission for a full-length YouTube lyric video, lyric display, monetization/revenue share, edits, worldwide territories (or defined territories), and a defined term.

UMG Film & TV Licensing states that permission from publishers is required for composition/lyrics and that sound recording use also needs master rights; it accepts licensing requests from outside the United States. Start with its official FAQ and request route: https://www.umgsync.com/faqs/

WIPO's rights-clearance guide explains the separate synchronization, master-use and adaptation permissions and the need to identify all co-writers/publishers. https://www.wipo.int/edocs/pubdocs/en/wipo-pub-2018-26-en-rights-clearance-a-guide-for-independent-filmmakers.pdf

### 2. Do not rely on Creator Music from a Philippines-based channel

YouTube currently says Creator Music is available to U.S. YPP creators, with expansion outside the U.S. pending. Therefore it is not a dependable licensing route for this Philippines-based channel at present. Even where available, each track's usage terms control; a lyric-video/sync use must be expressly covered. References:
- https://support.google.com/youtube/answer/11610212?hl=en
- https://support.google.com/youtube/answer/11610609?hl=en

### 3. Obtain exact assets only after the rights route is confirmed

The renderer requires these non-empty files under `production/music_lyric_videos/assets/`:
- Exact licensed master audio (`.mp3`, `.wav`, `.m4a`, `.aac`, `.flac`, or `.ogg`).
- Properly licensed timed lyrics in `.lrc` format.
- Licensed background artwork (`.png`, `.jpg`, `.jpeg`, or `.webp`).

The existing validator additionally requires, independently for master and composition:
- A non-empty permission evidence file (`.pdf`, `.txt`, `.md`, or `.eml`).
- Territory and unexpired term end.
- Explicit `youtube_sync: true`, `monetization: true`, and `derivative_edits: true`.

The pipeline then renders 1920x1080, 30fps H.264/AAC landscape video, timed captions, a 1280x720 thumbnail, FFprobe validation and full decode. Publisher separately requires the four hash-bound reviews, explicit release authorization, target-channel identity and verified visibility.

## Technical state and concrete blockers

- `release_queue.json` is empty.
- Latest publisher report says `BLOCKED_PREREQUISITE`; uploads attempted: 0.
- The workflow is triggered by a push to `main`, scheduled weekly, or manual `workflow_dispatch`. The connected GitHub actions integration in this session exposes read and rerun operations but no workflow-dispatch action; no run was triggered.
- The existing renderer is a validator/renderer, not a rights-acquisition service. It cannot obtain label permissions, download licensed masters, or supply licensed lyrics/artwork.
- The previous rights-leads note contains preliminary metadata leads only; it is not sufficient to clear any track. The earlier unverified KoalaTV archive email must not be contacted or treated as real.

## Best next actions

1. Send individually addressed licensing inquiries to the verified master owners and every publisher/share administrator for each track. UMG's official route is a starting point for UMG-controlled masters; other tracks require their own verified label/publisher contact routes.
2. Ask for written terms expressly covering full-length landscape lyric videos, timed lyrics, monetization/revenue sharing, editing, worldwide availability, duration, and Content ID claim/allowlisting handling.
3. Request delivery of the licensed master and approved lyric text/timing and artwork, or written authority to create those materials.
4. Save each executed permission and source record in the assets directory; fill the manifest permission structures only after reviewing the actual document.
5. Stage the exact audio/LRC/background files, run the existing renderer, perform human listening and lyric-timing review, obtain all four independent hash-bound approvals, then queue each release.
6. Upload each cleared release immediately and verify its YouTube video ID, thumbnail, channel and requested visibility.

## Decision

The Global 200 Top 10 can be produced only track-by-track as the relevant permissions and source assets are obtained. There is no legitimate technical switch that makes chart rank or Content ID availability equal a sync/master licence. Do not use ripped streams, lyric-site copy, unlicensed covers, the rejected smoke-test MP4, or fabricated upload receipts.

**Current uploads:** 0 verified.  
**Current rendered Top 10 videos:** 0 evidenced.  
**Current state:** rights and source assets pending; publisher queue empty.
