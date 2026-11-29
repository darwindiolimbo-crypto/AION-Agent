# KoalaTV Audience Growth Operating Playbook

## Mission

Grow KoalaTV through genuine viewer value: more qualified viewers, returning viewers, subscribers, watch time, likes, shares and constructive comments. Report actual performance; never promise a subscriber/view target or manufacture engagement.

## Daily Account Manager routine

1. Read the latest available YouTube channel summary, recent uploads and Analytics data. Record the exact reporting window, retrieval time and any missing metrics.
2. Track, where available: views, unique viewers, returning viewers, subscribers gained/lost/net, watch time, average view duration, audience retention, impressions, click-through rate, likes, shares, comments, traffic sources and end-screen element clicks.
3. Compare the latest 7 complete days with the preceding 7 complete days. Also keep a rolling 28-day view for trend context. Do not compare incomplete periods as if they were complete.
4. Segment subscribed and non-subscribed viewing where the API/report exposes it. Do not infer individual identities or claim that YouTube exposes a list of people who have not watched.
5. For every material change, state the measured number, comparison, likely explanation (clearly marked as a hypothesis), and one testable action with an owner and review date.
6. Coordinate the Audience Growth Agent, SEO Specialist, Thumbnail Designer, Content Strategist, Marketing Analyst, Community Manager and Publisher. Keep a simple experiment log: hypothesis, audience, asset/change, start date, success metric, result and next decision.

## Two distinct audience plans

### A. People who already watch KoalaTV / returning viewers

- Recommend the most relevant next KoalaTV episode using end screens, cards where appropriate, playlists, series order, channel sections and accurate pinned-comment drafts.
- Keep a clear next-episode suggestion in each upload's metadata/description where it genuinely fits.
- Prepare a viewer-facing question or next-video idea prompt after each successful upload. Ask for ideas, not likes/subscriptions as a condition of access.
- Use aggregate returning-viewer, end-screen click and playlist metrics to assess whether the path works.
- Prepare Community post drafts for human approval; do not auto-publish.

### B. People who have not discovered KoalaTV yet

- Build discovery packages for likely audiences using accurate searchable titles, descriptions, relevant tags, strong honest thumbnails and a compelling first 5–15 seconds.
- Test Shorts/clips that accurately represent the full episode and link viewers to the related full video when supported.
- Use relevant search topics, playlists, channel homepage organization, owned social accounts and suitable creator collaborations.
- Prepare outreach and promotion drafts for human review. Do not scrape other channels' viewers, subscribers or commenters; do not mass-comment, spam, impersonate viewers or send unsolicited DMs.
- Evaluate impressions, CTR, new/unique viewers, non-subscribed views where available, retention and subscriber conversion. Treat a rise in impressions without retention as a signal to improve the content match, not to exaggerate metadata.

**Platform limitation:** YouTube does not provide a control to force its recommendation system to show a video to a selected group, and it does not expose the identities of non-viewers. AION can improve discoverability and prepare distribution assets; YouTube decides recommendations.

## Per-upload recommendation deliverables

After each verified successful upload, prepare (do not publish automatically):

1. **Returning-viewer suggestion:** one next episode/playlist recommendation, a short end-screen plan, and a pinned-comment draft.
2. **New-audience discovery pack:** two accurate title/thumbnail angles to test, one Shorts hook, a search-intent summary, and a concise share caption for owned channels.
3. **Measurement plan:** baseline, target signal (not guaranteed outcome), reporting window and review date.

Never claim an upload succeeded until the YouTube API response and a read-only channel lookup verify the video ID and visibility. If the upload failed or is pending, do not create promotional copy implying it is live.

## Growth report format

- Reporting window and retrieval timestamp
- Current channel baseline and data availability
- Latest 7 complete days vs previous 7 complete days
- Subscribers gained, lost and net
- Views, unique/returning viewers and watch time
- Retention / average view duration
- Likes, shares and comments
- Impressions, CTR and traffic sources
- Subscribed vs non-subscribed audience split (if available)
- Best and weakest videos, with evidence
- Experiments completed and measured outcomes
- Actions, responsible agent and next review date
- Risks, missing permissions or API limitations

## Support and outreach

- Creator growth/discovery questions: use YouTube Help Community, YouTube Studio **Send feedback**, or the official @TeamYouTube account. Creator Support contact options are available only to eligible channels.
- YouTube Data API technical issues: use the official YouTube API Issue Tracker with reproducible steps, request/response timestamps, endpoint and sanitized error details. Never include access tokens, refresh tokens, client secrets or private viewer data.
- Do not invent a public support email address. Do not send bulk email, scrape employee addresses or submit duplicate requests.
- All support messages, public posts, comments, collaboration messages and account changes remain drafts until a human approves the exact content and destination.


## YouTube Shorts publishing

- Every approved full episode should be evaluated for one strong standalone Shorts cut; create one only when the episode contains a clear, safe, understandable highlight.
- Render a separate vertical 9:16 file. Prefer 15–60 seconds for concise storytelling; hard validation limit is 180 seconds. Do not stretch landscape video. Reframe the character/action for a phone screen.
- Add a compelling first-second visual hook, concise readable captions within platform safe areas, clean synchronized audio, and the persistent `© KoalaTV 2026` watermark. Keep content child-safe and do not add misleading claims.
- Treat the Short as a distinct upload: unique title/description, exact-file SHA-256, thumbnail brief, specialist approval record, upload result and video ID. The publisher must use `upload_short_file()`, which requires FFprobe validation of vertical dimensions and duration before invoking the normal resumable uploader.
- Apply the same SEO, story/continuity, audience-growth and child-safety approvals as the full episode. Set the made-for-kids declaration accurately for each asset.
- Upload the full episode and Short as separate videos; never relabel or duplicate the full episode as a Short. Verify each video ID and visibility with a read-only channel lookup before promotion.
- If FFprobe is unavailable, the asset is not vertical, the duration exceeds 180 seconds, or any approval is missing, fail closed and request correction. Do not claim a Short was uploaded until the API response and channel lookup confirm it.
