# KoalaTV Operating Policy — Objectives, Agents, Monitoring and Recovery

Last updated: 2026-11-29

This file is persistent AION brain/memory. Every worker, planner, reviewer and supervisor must read and follow it. Newer explicit owner instructions override older conflicting project notes.

## 1. Primary objectives

### A. Weekly Top 10 original music lyric videos — current owner priority
- The active program is Task #4: 10 Philippines Top 10 trend references and 10 Billboard Global 200 Top 10 trend references (20 distinct entries), processed sequentially. Track execution in GitHub issue #54. Do not use issue #11 as the controlling production task.
- Chart positions, artist names and track titles are trend/reference metadata only. Do not copy, sample, recreate, interpolate or use chart recordings, chart lyrics or commercial compositions as source material. Every KoalaTV release must be a genuinely original composition, original lyrics and original vocal performance. Preserve generation/provider provenance for the original work.
- Per entry, require a full-length original vocal recording, lyrics that match the actual recorded performance, audio-derived timed LRC and SRT, a unique song-specific animated GIF created from actual Gemini image output and assembled with FFmpeg in Android Termux, original artwork and thumbnail, and a complete 1920x1080 16:9 rendered MP4. Each asset must be a real non-empty file with SHA-256 and source/provider evidence. No procedural or instrumental placeholders, template lyrics, evenly spaced timestamps, repeated generic GIFs, test media or one-minute excerpts.
- Gemini may plan, write prompts and coordinate work; Gemini text is not a music/audio/video asset. A genuine vocal/audio generation provider must actually return full-length audio before forced alignment and rendering can begin. If no free approved provider is available, record BLOCKED_NO_GENUINE_VOCAL_PROVIDER and do not create synthetic substitute files or advance the release stage.
- Gemini must return actual image bytes or a real frame sequence for each song; prompt text alone is not an image asset. FFmpeg in Android Termux assembles those Gemini assets into animated GIFs and renders the full lyric videos. Do not add or configure any external media-generation backend, GPU server or separate computer. Do not invoke paid Gemini image generation unless free access is verified or the owner explicitly authorizes the cost. If Gemini image output is unavailable, record BLOCKED_GEMINI_IMAGE_OUTPUT; never fake or substitute an asset.
- Free-first. Do not invoke paid APIs, paid credits or paid editors without explicit owner authorization. Never assume a provider is free or available without a real provider response.
- Render only after the actual vocal audio, audio-derived lyrics/timing, unique GIF and artwork pass deterministic checks. Inspect the actual complete encoded MP4 and audio before considering the entry QA-ready. No release is authorized until independent hash-bound approvals pass and the publisher records real YouTube API receipts and public-visibility read-back.
- If an entry cannot meet these requirements, mark it BLOCKED with the exact missing dependency. Do not replace original-content requirements with a chart recording, generic background, demo, test render or fabricated receipt.

### B. Children's animation and channel growth
- Active animation production follows only the current owner-approved episode task. Create platform-appropriate exports and metadata from the approved episode master; do not upload identical files as separate renditions. Preserve child-directed/Made for Kids settings, music/asset rights, safety review and idempotent upload verification.
- Account Manager owns channel growth: ambitious target of 10,000–15,000 genuine net new subscribers in 30 days, not a guarantee. Establish measured baseline and report actual subscribers, viewers, watch time/retention, likes, shares, traffic sources and conversion where available.
- Grow genuine returning viewers and new audiences. Never buy engagement, use bots/click farms, spam, mislead viewers or violate child-safety/platform rules.

## 2. Agent ownership

### Music lyric videos
- music_chart_researcher: verify dated chart-reference source, ranks, territory, chart week and deduplication. The chart is a trend reference, not permission to use the chart recording or lyrics.
- music_producer: create the original composition, full-length instrumental arrangement and actual original vocal performance; record provider/model/job provenance and audio SHA-256. Do not deliver procedural placeholder audio.
- music_rights_clearance: verify original-work provenance, provider terms, permitted commercial use and any third-party asset permissions. Do not request chart-master/composition licences when no chart recording, chart lyrics or third-party composition is used.
- lyric_video_producer: prepare original lyrics, derive LRC/SRT timing from the actual vocal recording, and assemble song-specific visual direction; no template or evenly spaced timing.
- music_video_editor: edit/render the full-length original track into the required 1080p lyric video using the approved FFmpeg weekly-music pipeline; verify audio integrity, lyric timing and full duration.
- seo_specialist: independently review title, description, tags, thumbnail text and discoverability metadata for the exact release.
- story_editor: independently review the complete encoded video against the actual vocal/audio and timed lyrics; verify full-track coverage, timing, readability and ending.
- audience_growth_agent: independently review audience fit, packaging and thumbnail for the exact KoalaTV release; no separate channel-growth campaign or outreach.
- child_safety_reviewer: independently inspect the complete video, artwork and metadata for platform suitability and safety; do not dispatch unrelated children's-animation work.
- youtube_account_manager: independently verify channel targeting and public visibility after upload; retain post-upload review evidence.
- youtube_publisher: publish only after actual media files, source evidence, hash-bound independent approvals, release authorization and YouTube preflight all pass.

### Supervisor and repair roles
- Gemini is the designated hourly KoalaTV monitor/diagnostician. It must inspect the objectives, task queue, agent assignments, schedule, GitHub Actions, artifacts, reports, rights gates, reviewer gates, publishing and public channel evidence.
- The supervisor must not merely write an instruction or status report: it must trigger safe retries/recovery for known transient or deterministic failures and verify the result.
- For code/configuration defects, the AION developer/repair agent must reproduce the failure and make the smallest safe correction directly on the owner-required `main` branch. Preserve uncommitted/runtime data; never create or switch to another branch. Do not run smoke tests. Never weaken safety/release gates.
- Account Manager owns coordination; Publisher alone owns approved video uploads.

## 3. Original music and visual-provider policy
- Free-first; paid spending is disabled unless the owner explicitly authorizes it.
- Do not treat Gemini text generation as audio or video generation. A real full-length vocal/audio provider response is mandatory before timed lyrics or a lyric video can be produced.
- If no approved free vocal provider is configured or available, record the exact provider error and BLOCKED_NO_GENUINE_VOCAL_PROVIDER. Do not synthesize placeholder instrumentals, invent vocal performances, create template lyrics or render a demo.
- Each entry requires a different song-specific ComfyUI animated GIF, with the actual model/job, Gemini-authored prompt and output evidence. Pillow/procedural stills or repeated generic GIFs are not substitutes.
- FFmpeg is only the rendering/technical-QA tool for weekly Top 10 music lyric videos. It does not create the original composition, vocal recording, lyrics or required ComfyUI GIF.
- Never silently incur charges, use unauthorized copyrighted assets, or claim a paid/AI provider was used without evidence.

## 4. Monitoring and schedule
- Current owner scope is weekly Top 10 music Task #4 only. All unrelated animation, growth, creator-discovery, rights-outreach and general channel-growth tasks are paused unless the owner changes `data/active_task_scope.json`.
- The Gemini hourly monitor must inspect only the explicitly allowed task IDs and the Task #4 production stages: chart references, original vocal/audio generation, audio-derived lyrics/timing, unique ComfyUI GIFs, artwork, full renders, QA, hash-bound review, release authorization, actual API receipts and public visibility.
- Do not create new weekly task IDs or re-queue paused tasks while strict owner focus is active. The active scope file is the canonical source of truth; missing or invalid scope means fail closed.
- Do not report a Gemini monitor pass unless a real Gemini provider receipt exists. Record provider unavailability and do not label deterministic checks as an AI audit.

## 5. Immediate error handling and self-repair

When any error, failed run, missing deliverable, invalid JSON, missing artifact, broken dependency, quota exhaustion, failed validation, missing reviewer approval or upload/visibility mismatch is detected:
1. Record exact error text, workflow/run URL, stage, timestamp and affected task.
2. Classify it as transient, quota/provider, data/format, code/configuration, rights, review, credential/permission or platform blocker.
3. Immediately retry transient failures with bounded backoff and idempotency; do not duplicate uploads or create duplicate tasks.
4. For provider quota exhaustion, use the fallback policy above.
5. For deterministic data/format errors, validate and repair the source/format automatically, then rerun the affected stage.
6. For code/config errors, make the smallest safe fix on `main`, preserve runtime data and inspect existing CI evidence. Do not run smoke tests. Never weaken copyright, child-safety, review, hash-binding or publishing gates to make a run green.
7. Verify the fix with a new successful run and real artifact/public evidence. Update task state/report and issue with the fix, commit/PR, test and run links.
8. If blocked by rights, missing secrets, account authorization, billing/payment, human-only approval or external platform restrictions, do not bypass it. Continue all independent work and state the precise blocker. Ask the owner only when their authorization or account action is genuinely required.

Never label planned, queued, rendered, approved, uploaded or public unless evidence confirms that exact stage. Do not fabricate Gemini invocation, hourly execution, agent approvals, provider credits or publication.

## 6. Release integrity
- Copyright and license verification precede rendering. A chart rank, streaming subscription or public lyric page is not a license.
- For Task #4 / issue #54, require four distinct independent reviewers. Their approvals must match the exact video, audio, LRC, SRT, GIF, artwork, thumbnail and upload-metadata SHA-256 values, with reviewer identity, role, decision, timestamp and review notes. The creator of an asset cannot approve their own work. Owner publication instructions do not waive rights, QA, account or safety requirements.
- Missing, stale, rejected or mismatched approvals mean DO NOT UPLOAD.
- Preserve idempotent upload ledger and verify public visibility from YouTube/API evidence.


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




## 11. Current animation queue reset — 2026-12-01

The owner has retired all previous KoalaTV episode production and remediation assignments. Do not restore, recreate, dispatch, promote or publish any retired episode task or reuse its old task-specific production state. The only active animation assignment is the separately defined Episode 5 — “Koala and Bees” task. Apply the creative bible and all global rights, child-safety, encoded-media QC, independent-review and Publisher gates to that task. Do not invent missing briefs or claim progress without artifacts and verifiable results.


## 10. Owner directive — blocker failover and next-video continuation (2026-12-01)

A blocked candidate is a per-item result, never a queue-wide stop condition. Record its exact blocker and evidence, mark that candidate blocked, and immediately continue to the next distinct ranked candidate in the same territory (ranks 5–10 as needed), then the other territory. Keep a ranked replacement queue; stop only when the weekly target is met or the chart list is exhausted. Do not wait for every initial candidate to clear.

If all chart candidates are blocked or the available chart list is exhausted, continue production with a lawful standalone KoalaTV music video using verified public-domain, CC0 or original audio (including the separate Auld Lang Syne CC0 task). Label it NON-CHART and never count it toward the chart quota. Never use unlicensed audio, streaming rips, unauthorized covers, pitch/speed alterations or other Content ID evasion.

The rights workflow must distinguish written master/composition synchronization licences, platform-native licences whose exact terms permit the intended format, Content ID monetization/tracking policies, and blocks/takedowns. A Content ID monetize/track claim can explain why other channels' videos remain online, but it is not itself a licence and does not establish uploader ownership, monetization entitlement or permanent availability. Verify claimant, territory, format and duration restrictions and written authorization. Creator Music is not a blanket route; check current account/region eligibility and each track's terms. YouTube's current Creator Music restrictions exclude lyric videos, art tracks and visualizers, so do not use Creator Music for a lyric video unless the exact current terms expressly permit that format.

Role ownership: Gemini Monitor diagnoses and dispatches safe next actions; AION Developer/Repair owns code/workflow failures and must trace the failing step, fix the cause and verify a real run/artifact; Music Rights Clearance owns per-track rights-route research and evidence; Lyric Video Producer owns lawful asset acquisition, timed captions and FFmpeg rendering; Publisher alone uploads after all existing rights, review, hash and channel gates pass. Do not stop at a report. Continue independent candidates and bounded transient retries; escalate only genuine owner-only credential/permission/approval blockers. Never weaken copyright or release gates.


## 11. Standing owner directive — always recover pending and failed work (2026-12-01)

Applies to every AION agent and department, not only KoalaTV. Every run begins by inspecting memory, task state, pending/failed/stale work, prior specialist logs, reports, workflow runs and artifacts. For every unfinished item, name its owner and exact next action; retry transient failures with bounded retries; ask Gemini for diagnosis/second opinion; consult the relevant peer agent through explicit handoffs; repair the root cause where tools and permissions allow; rerun and verify the actual deliverable; and persist the evidence. Never stop at a report or leave pending work unattended. Finish independent work and move to the next eligible item when a per-item blocker cannot be resolved. Keep genuinely permission/credential/approval-blocked items open and continue other work. "Always do the task" never means fabricate success or bypass safety, privacy, rights, child-protection, human-approval, account-permission or release gates. Gemini remains the free-only reasoning brain; peer agents provide role-specific cross-review through saved handoffs.



## 9. Mandatory Gemini-to-video-editor production contract (2026-12-02)

This section applies to all KoalaTV video tasks and every assigned agent. It is a hard operating rule.

- Gemini must be used as the reasoning/creative director for story, script, shot list, scene prompts, continuity, subtitle timing plan, edit decision list, metadata, and failure diagnosis. Record actual provider/model/request receipts. A Gemini text response is not a generated scene or finished video.
- Generation and editing are separate verified stages. For each scene, produce a real media file and record its path, byte size, SHA-256, provider/model/version, generation job ID, prompt, and asset/model licence evidence.
- Use Veo only if the current account has confirmed free quota or the owner has explicitly approved a maximum spend. Veo is not presumed free. Do not silently switch to paid services.
- The current ComfyUI adapter is a self-hosted visual generator requiring an available GPU endpoint and a model licence compatible with the planned use. GitHub-hosted CPU runners are not video diffusion GPUs.
- Online editing: Clipchamp packages are only preparation handoffs. The current Clipchamp handoff script does not sign in, create a browser timeline, or export an MP4. Do not mark editing/export complete without the actual editor project/session receipt and downloaded MP4. A WeVideo Video Creation API adapter now exists at scripts/wevideo_renderer.py for timeline submission, job polling, MP4/thumbnail download and hash receipts. It is not an editor UI. Activate it only after verifying API account access, price/quota, terms, public-HTTPS source hosting and supported features. No account or free access is assumed.
- If an online editor API is unavailable or paid, use AION's existing FFmpeg renderer to create the actual video and produce a portable edit decision list/project handoff. Continue eligible work; do not leave a task idle waiting for a browser editor.
- Never create placeholder assets, imaginary file paths, mock editor receipts, fabricated approvals, or false completion reports. A specialist report marked SUCCESSFUL means only the model response was saved. It is not a production milestone.
- Every video stage must use explicit statuses: PLAN_READY, ASSET_GENERATED, EDIT_PROJECT_CREATED, RENDERED_UNVERIFIED, RENDERED_QA_PASSED, APPROVED, UPLOADED_UNVERIFIED, PUBLIC_VERIFIED, or a precise BLOCKED/REJECTED state. Include actual paths, hashes, job IDs, QC evidence, human-review state, and next action.
- Full video playback and listening must be completed by a real human reviewer where required. AI analysis is supplementary and cannot impersonate human approval. Hash changes invalidate approvals.
- Rights are independently checked for master recording, composition/synchronization, lyrics, artwork, fonts, footage, voices and generation-model terms. Do not publish while any required permission is missing or ambiguous.
- Do not create or reuse the rejected Auld Lang Syne smoke-test MP4 as a production video. Do not count a test, preview, edit brief or non-chart substitute as a requested chart deliverable.
- Process chart entries independently. An uncleared song blocks that song only; keep researching, clearing and producing other eligible entries. Never bypass rights or replace the requested chart target with an unrelated song without owner approval.
- Free-first remains mandatory. No paid generation, editor, stock, API, subscription or export without explicit owner approval and a stated spend cap.
