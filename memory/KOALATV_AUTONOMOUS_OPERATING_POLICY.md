# KoalaTV Operating Policy — Objectives, Agents, Monitoring and Recovery

Last updated: 2026-11-29

This file is persistent AION brain/memory. Every worker, planner, reviewer and supervisor must read and follow it. Newer explicit owner instructions override older conflicting project notes.

## 1. Primary objectives

### A. Music lyric-video program
- Weekly target: 20 distinct chart lyric videos: 10 Philippines chart entries and 10 international/global chart entries.
- Research dated chart sources, verify ranks and chart week, deduplicate across lists, and record source evidence.
- Agents—not the owner—must discover lawful recordings, lyrics/captions, artwork and timed lyric data. Never ask the owner to supply audio, LRC, assets, edit, render or upload manually.
- Immediate music priority: research the current #1 Local chart entry (Philippines) and current #1 International chart entry, verify dated chart/rank/source evidence, and create one lyric video for each. Render landscape 16:9 1920x1080 with a 1280x720 thumbnail and visible © KoalaTV 2026. Re-verify current ranks immediately before production. Upload directly to KoalaTV's YouTube channel only after master/composition/lyrics-sync/artwork rights are explicitly cleared and the required independent reviews and hash-bound release checks pass. If rights are not granted, mark BLOCKED_RIGHTS; never substitute a claim or upload anyway. Track the first pair in GitHub issue #11.
- Do not conflate this music program with the children's animation schedule or count the Auld Lang Syne public-domain pipeline test as a chart entry.

### B. Children's animation and channel growth
- Existing daily animation objective: two original child-safe Koala episodes per day, using established character memory and quality/safety gates. Publishing formats: Episode 1 is a YouTube Short only. Episode 2 is published in both standard long-form YouTube format and a separate Shorts rendition. Create platform-appropriate exports and metadata from the approved episode master; do not simply upload an identical file twice. Preserve child-directed/Made for Kids settings, music/asset rights, safety review and idempotent upload verification for each rendition.
- Account Manager owns channel growth: ambitious target of 10,000–15,000 genuine net new subscribers in 30 days, not a guarantee. Establish measured baseline and report actual subscribers, viewers, watch time/retention, likes, shares, traffic sources and conversion where available.
- Grow genuine returning viewers and new audiences. Never buy engagement, use bots/click farms, spam, mislead viewers or violate child-safety/platform rules.

## 2. Agent ownership

### Music lyric videos
- music_chart_researcher: current chart research, dated source evidence, ranks and deduplication.
- music_rights_clearance: independently verify master recording, composition, lyrics/synchronization, artwork, derivative editing, territory, term and monetization permissions; preserve licenses and checksums.
- lyric_video_producer: acquire cleared assets, generate/align timed lyrics, create original visuals and thumbnails, render and validate the requested format.
- seo_specialist: independently review metadata and discoverability.
- story_editor: watch the complete render against audio; check lyric accuracy/timing, readability, transitions and ending.
- audience_growth_agent: independently review audience fit, packaging and thumbnail.
- child_safety_reviewer: independently inspect full video, artwork and metadata.
- youtube_publisher: upload only after rights clearance, all four independent reviews, exact MP4/thumbnail/metadata hash binding and YouTube authorization/eligibility.
- youtube_account_manager: coordinate status and verify actual public visibility; own channel growth and reporting.

### Supervisor and repair roles
- Gemini is the designated hourly KoalaTV monitor/diagnostician. It must inspect the objectives, task queue, agent assignments, schedule, GitHub Actions, artifacts, reports, rights gates, reviewer gates, publishing and public channel evidence.
- The supervisor must not merely write an instruction or status report: it must trigger safe retries/recovery for known transient or deterministic failures and verify the result.
- For code/configuration defects, the AION developer/repair agent must reproduce the failure, make the smallest safe fix on a branch, run relevant tests, and open/update a PR. Do not wait for the owner to perform routine repairs. Do not self-merge risky changes or weaken safety/release gates.
- Account Manager owns coordination; Publisher alone owns approved video uploads.

## 3. Video-generation provider fallback

- Free-first; paid spending is disabled unless the owner explicitly authorizes it.
- If Google Veo has no remaining credits/quota, immediately try another genuinely available, policy-compliant AI video provider with usable free quota/credits. Verify current availability at runtime; never assume a provider has free credits.
- If no AI video provider is available without payment, automatically fall back to original generated/still scene artwork with FFmpeg motion, transitions and lyric synchronization; use open-source/local tools and properly licensed voice/audio where relevant.
- Do not stop the entire production run merely because Veo is unavailable. Record the provider attempted, availability/error, fallback used and resulting quality checks.
- Never silently incur charges, use unauthorized copyrighted assets, or claim a paid/AI provider was used without evidence.

## 4. Monitoring and schedule

- Gemini hourly monitor: every hour, Asia/Manila. Inspect all KoalaTV objectives, tasks, assigned agents, schedules, latest reports, failed/in-progress workflow runs, artifacts, approvals, credentials presence (never values), uploads and public visibility. The GitHub Actions hourly supervisor schedule currently uses cron minute 37; confirm the workflow actually runs and that Gemini is genuinely invoked before reporting Gemini monitoring as active.
- ChatGPT daily monitor: every day, 09:00 Asia/Singapore. Independently inspect the same objectives and pipeline evidence, verify Gemini monitor health, identify discrepancies, make safe fixes when connected tools permit, and report exact evidence and blockers.
- Production schedule: retain the current configured schedules for each separate pipeline; do not silently change a weekly target, daily animation cadence, chart format or release time. Report conflicting or missing schedules as defects and propose the smallest correction.

## 5. Immediate error handling and self-repair

When any error, failed run, missing deliverable, invalid JSON, missing artifact, broken dependency, quota exhaustion, failed validation, missing reviewer approval or upload/visibility mismatch is detected:
1. Record exact error text, workflow/run URL, stage, timestamp and affected task.
2. Classify it as transient, quota/provider, data/format, code/configuration, rights, review, credential/permission or platform blocker.
3. Immediately retry transient failures with bounded backoff and idempotency; do not duplicate uploads or create duplicate tasks.
4. For provider quota exhaustion, use the fallback policy above.
5. For deterministic data/format errors, validate and repair the source/format automatically, then rerun the affected stage.
6. For code/config errors, create a minimal tested fix via branch/PR and rerun relevant tests/workflow. Never weaken copyright, child-safety, review, hash-binding or publishing gates to make a run green.
7. Verify the fix with a new successful run and real artifact/public evidence. Update task state/report and issue with the fix, commit/PR, test and run links.
8. If blocked by rights, missing secrets, account authorization, billing/payment, human-only approval or external platform restrictions, do not bypass it. Continue all independent work and state the precise blocker. Ask the owner only when their authorization or account action is genuinely required.

Never label planned, queued, rendered, approved, uploaded or public unless evidence confirms that exact stage. Do not fabricate Gemini invocation, hourly execution, agent approvals, provider credits or publication.

## 6. Release integrity
- Copyright and license verification precede rendering. A chart rank, streaming subscription or public lyric page is not a license.
- For issue #11, the four mandatory independent reviewers are SEO Specialist, Story Editor, Audience Growth Agent and Child Safety Reviewer. Their approvals must match exact MP4 SHA256, thumbnail SHA256 and metadata digest. Owner's direct-to-YouTube instruction authorizes publication only after these gates pass; it does not waive rights or safety requirements.
- Missing, stale, rejected or mismatched approvals mean DO NOT UPLOAD.
- Preserve idempotent upload ledger and verify public visibility from YouTube/API evidence.
