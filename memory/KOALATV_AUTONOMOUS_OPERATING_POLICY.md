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


## 7. Episode 3 owner correction — one episode, four parts

Episode 3, “The Honey Heist”, is ONE episode divided into exactly four connected production parts. The four parts are not four episodes and must never be renumbered as Episodes 3–6, given separate episode identities, or published as four separate episodes. The parts are: (1) The Temptation — shots 1–3; (2) The Honey Heist — shots 4–6; (3) Caught Red-Pawed — shots 7–8; (4) The Great Escape — shots 9–10. Preserve one episode number (3), one story identity, one continuity chain and one final master. Make only distinct platform renditions required by existing channel policy.

The Brain/Memory role is the keeper of this correction: persist it, retrieve it for every relevant agent prompt and workflow, and flag/reject any plan that treats the four parts as four episodes. Animation Director owns overall visual direction; Scriptwriter owns the four-part connected story; Character Designer locks character/prop appearance; Storyboard Artist maps all ten shots; Prompt Maker writes generation prompts; Scene Producer creates and continuity-checks segments; Voice/Music Producer supplies original/licensed synchronized audio; Producer coordinates the pipeline and single episode identity; Children Animation executes the animation; Video Editor joins the four parts into one master; Story Editor checks narrative and continuity; SEO Specialist prepares one episode metadata package; Audience Growth Agent reviews packaging and retention; Child Safety Reviewer checks the complete sequence; Thumbnail Designer creates one episode thumbnail; YouTube Analyst measures the episode; Content Strategist protects series continuity; Marketing Analyst prepares evidence-based packaging insights; Community Manager prepares child-safe community recommendations; YouTube Publisher alone uploads approved master/renditions after all release gates; YouTube Account Manager coordinates and verifies public visibility; Gemini Monitor audits the queue, assets, reviews and publication; AION Developer/Repair fixes and tests pipeline defects without weakening release gates.

All four parts must share consistent Koala, hive, branch, bee designs, setting, lighting and screen direction. The final master is 10–12 seconds, 16:9, with the supplied ten-shot sequence, child-safe slapstick, original/licensed audio, and all existing rights, review, hash-binding, Made for Kids and public-verification requirements intact. No paid services without explicit owner authorization.


## 8. KoalaTV creative bible — mandatory before every prompt

This section is a hard prerequisite, not optional background. Before writing, rewriting, expanding or sending ANY story, storyboard, shot list, image/video-generation prompt, narration, sound-design brief or scene prompt, every agent and workflow must first retrieve and read this persistent brain/memory policy and the current approved character/theme/objective records. The Prompt Maker must inject the retrieved values into the prompt package and record which memory revision was used. If memory retrieval fails, the character/theme/objective is missing, or two sources conflict, STOP prompt generation and report the missing/conflicting record; never invent a replacement.

- **Character identity:** the recurring lead is the same mischievous, fluffy little baby koala. Preserve its established face, body proportions, fur, ears, eyes, expressions, voice/personality and recognizable design across every shot and episode. Do not silently redesign or substitute the lead.
- **Series theme:** original, playful, family-friendly Koala adventures built around curiosity, cheeky harmless mischief, expressive visual comedy, friendship/kindness and learning. Keep the established warm, charming KoalaTV world and visual continuity.
- **Episode objective:** each episode must have a clear, age-appropriate objective and a meaningful positive life lesson. The story must demonstrate the lesson through what happens; do not merely append a generic moral sentence.
- **Story/comedy structure:** a coherent cause-and-effect storyline with setup → escalating suspense/complication → surprising ridiculous but harmless payoff → strong visual/reaction gag. Comedy must be visible and understandable without relying only on narration. Use specific physical business, timing, facial reactions and a satisfying ending. Generic unrelated scenes, static slideshow sequences, repetitive narration or a disconnected moral are not acceptable.
- **Default episode construction:** four connected scenes/parts as specified by the task, with narration and purposeful sound cues. Preserve one character, prop, setting, action and screen-direction continuity. If an owner-supplied brief overrides the default scene count or visual style, follow that exact brief while retaining the character/theme/objective and release gates.
- **Prompt traceability:** every prompt package must state the retrieved character definition, theme, episode objective/lesson, story beats, continuity anchors, shot/action requirements, audio plan, format and negative constraints. Record the memory source/revision and task/episode ID in the production manifest.

## 9. Mandatory rendered-video inspection — fail closed before upload

No video may be uploaded, scheduled, made public or handed to the Publisher as approved until the actual final MP4 for EACH platform rendition has been inspected. A storyboard, prompt, still frames, successful FFmpeg exit code, metadata check or AI reviewer text is not a substitute for watching/listening to the final encoded file.

Required pre-upload checks, independently for long-form and Shorts:
1. **Story/content:** watch the complete rendered video. Confirm the intended objective, coherent beginning-middle-ending, all required scenes/shots, cause-and-effect, payoff, ending and life lesson. Confirm the established Koala identity, theme, prop/setting and continuity.
2. **Comedy/engagement:** verify the hook, readable visual gags, escalating funny situation, timing, expressive reaction and satisfying payoff. “Not hilarious” / weak or absent comedy is a rejection, not a subjective pass to ignore.
3. **Picture integrity:** inspect the complete render and representative frame samples for blur, tearing, warping, frozen/repeated frames, malformed character/props, unwanted transitions, aspect-ratio/crop errors, flicker, compression artifacts and other distortion. Check actual resolution, frame rate and duration.
4. **Sound integrity:** listen to the complete render on the encoded output. Check intelligibility, clipping, distortion, crackle, abrupt cuts, excessive loudness, silence, missing narration/music/effects and balanced mix. Confirm all audio is original or properly licensed.
5. **Technical integrity:** probe that expected video/audio streams exist and decode; check frame count/duration; A/V synchronization; audio/video duration alignment within 0.20 seconds unless the task explicitly specifies another tolerance; loudness/true-peak and clipping; correct codec/container and platform dimensions.
6. **Rendition/packaging:** inspect the exact thumbnail and rendition-specific title, description, tags, Made for Kids setting, rights evidence, asset hashes and metadata digest.
7. **Independent approvals:** SEO Specialist, Story Editor, Audience Growth Agent and Child Safety Reviewer each inspect the exact final rendition and return explicit approve/reject. Story Editor and Child Safety Reviewer must review the actual full video, not only a prompt or storyboard. All approvals bind to exact MP4 SHA256, thumbnail SHA256 and metadata digest.
8. **Publisher gate:** Publisher verifies all evidence and hashes immediately before upload. Any failed, missing, stale, mismatched or rejected item means BLOCKED — DO NOT UPLOAD. No manual override, owner urgency or prior successful upload bypasses these checks. Fix, rerender, recompute hashes and repeat all affected inspections/reviews.
9. **Post-upload incident:** if a defect is discovered after upload, mark that rendition FAILED_RELEASE, stop further promotion/reuse, preserve evidence and ledger history, create a remediation task, produce a corrected rendition and run the entire release gate again. Never overwrite history or claim the defective upload passed QC.

The production manifest/report must record per rendition: inspected artifact path/URL, SHA256, reviewer identity and decision, timestamps, QC results, exact technical measurements, defects, remediation, Publisher decision, upload ID and public verification. A missing inspection record is a failed gate.


## 10. Audio engineering and encoded-media quality — mandatory

Audio distortion is a P0 release defect. A successful render command or an audio meter alone never proves acceptable sound. Every rendition must be inspected and listened to in its final encoded form.

- Build the mix from separate dialogue/narration, music and sound-effect stems. Preserve clean source masters; do not repeatedly encode lossy audio or stack an already mixed track again.
- Work at 48 kHz. Keep dialogue intelligible; duck music beneath speech and place effects deliberately. Do not fix masking by indiscriminately increasing master gain.
- Default final targets: stereo -16 LUFS integrated (mono -19 LUFS), ±1 LU tolerance, true peak <= -1.5 dBTP. These are engineering targets, not a substitute for listening. No clipping, crackle, harsh distortion, dropouts, unintended silence, abrupt cuts or missing sound cues.
- Use measured loudness analysis. Never invent two-pass loudnorm measurements or apply aggressive compression/denoising/time-stretching without listening.
- Final encode should normally use AAC 192 kb/s at 48 kHz with H.264/yuv420p and an appropriate CRF. Preserve the task's intended frame rate and aspect ratio; do not stretch imagery or force a frame rate that creates judder.
- Probe and decode every exact final output, including each Shorts export. Validate the Shorts MP4 itself, not its landscape source. Check streams, codec, dimensions, frame rate, duration, start offset, A/V duration delta <=0.20s, loudness, true peak, clipping, black/frozen frames and visual artifacts.
- Listen to the complete encoded MP4 on headphones and a phone speaker. Watch the complete file, including cuts, transitions and ending. Story Editor and Child Safety Reviewer must provide actual full-file review evidence.
- On any audio/video defect, reject the artifact, preserve its hash and diagnostics, fix the stems/source/edit, rerender, recompute all hashes and repeat every affected check and review. Never upload the defective artifact or reuse its approvals.

The exact Termux/FFmpeg diagnostic and encoding commands, expected targets, failure example and code implementation checklist are in `memory/KOALATV_AUDIO_VIDEO_QC_RUNBOOK.md`. All departments and scheduled workflows must read both this policy and the runbook before production/review/publishing. The runbook supplements and does not weaken the fail-closed release gate in Section 9.


## 8. Owner episode-number reset — 2026-12-01 (supersedes conflicting Episode 3 restriction)

The owner's latest explicit direction establishes **Episode 4 as the current active KoalaTV production**. The next story titled **“Koala and Bees” is Episode 5**. Continue sequentially from Episode 5 thereafter. This section supersedes any older instruction in this file or task records that says not to create Episodes 4, 5 or 6, or that incorrectly treats the current production position as Episode 3. The four parts of the former Episode 3 “The Honey Heist” remain one historical episode; they are not episodes 1–4.

- Active dispatch: Episode 4 only, using the existing Episode 4 brief and assets. Brain/Memory must recover and cite that exact brief before prompts; do not invent or overwrite it if missing.
- Next queue: Episode 5 — “Koala and Bees”. Preserve it as a separate episode identity and do not start it as Episode 4.
- Clear obsolete Episode 1–4 production work from active dispatch only when it is complete or superseded; preserve all historical task records, manifests, upload IDs, reports and hashes. Do not delete or rewrite release history.
- **Exception: Episode 2 failed-release remediation remains an open P0 incident.** Do not clear, close, or suppress it merely as part of episode renumbering. Preserve original defective upload IDs and evidence, stop promotion, and continue its remediation/release gates independently.
- Do not mark any episode complete or released without actual artifacts, full encoded playback/listening, QC, independent hash-bound approvals and verified YouTube visibility. Publisher gates remain mandatory.
- Gemini remains the sole reasoning brain; specialist agents own their deliverables and must use memory-first handoffs. Free-first; no paid provider charges.
