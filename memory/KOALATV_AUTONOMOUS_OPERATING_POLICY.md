# KoalaTV Operating Policy — Objectives, Agents, Monitoring and Recovery

Last updated: 2026-12-04

This file is persistent AION brain/memory. Every worker, planner, reviewer and supervisor must read and follow it. Newer explicit owner instructions override older conflicting project notes.

## 1. Primary objectives

### A. Weekly Top 10 original music lyric videos — current owner priority
- The active program is Task #4: 10 Philippines Top 10 trend references and 10 Billboard Global 200 Top 10 trend references (20 distinct entries), processed sequentially. Track execution in GitHub issue #54. Do not use issue #11 as the controlling production task.
- Search for exact full-length chart MP3s across large free-download catalogs and artist-enabled direct-download sources, prioritizing Free Music Archive, Internet Archive audio collections, Jamendo Music, Bandcamp free/name-your-price downloads, SoundCloud creator-enabled downloads, Audiomack downloads where file export is explicitly offered, and other artist-hosted archives. Prefer direct MP3 downloads; use other formats only when the source offers a legitimate downloadable file. Never use stream-ripping/converter sites, extract from YouTube/Spotify/Apple Music, bypass DRM, evade access controls or invent URLs. Match exact artist/title/version and full duration; never silently substitute. Record source, download method, track identity, duration, codec and SHA-256. Do not treat download availability as a copyright claim result or as a license.
- Per entry, require one exact full-length chart MP3, sourced lyric text, audio-derived timed LRC and SRT, one unique title/theme-related still JPG created with free Gemini Apps, and a complete 1920x1080 16:9 MP4 rendered by FFmpeg in Android Termux. Each asset must be a real non-empty file with SHA-256 and source/provenance evidence. AION must not create source-use permission counters, scores or pre-upload blockers; YouTube evaluates actual claims/restrictions after upload. No audio creation, placeholders, template lyrics, evenly spaced timestamps, repeated generic JPGs, test media or one-minute excerpts.
- Do not generate, compose, synthesize, or alter audio. Search the internet for exact chart MP3s and lyrics using the source-discovery policy above. Keep source/provenance facts separate from YouTube Content ID status: a local MP3 file cannot itself carry a YouTube Content ID claim; YouTube may identify audio after it is synchronized into an uploaded video. Do not claim that no claim exists before YouTube processes the video. Record any unresolved rights uncertainty transparently; do not file false disputes or claim that YouTube's later detection grants permission.
- AION prepares the song-specific prompt and runs scripts/aion_gemini_jpg_handoff.py, which opens free Gemini Apps, watches Android Downloads, imports and verifies the saved JPG, writes hash-bound evidence and updates the manifest. The owner only generates and saves the image in Gemini; no per-track registration command. A prompt alone is not an image asset. FFmpeg uses the verified JPG as a still background for the complete MP3 duration. Do not call the Gemini image API, enable billing, or use another image backend. If Gemini Apps free quota is unavailable, pause with BLOCKED_GEMINI_APPS_QUOTA.
- Free-first. Do not invoke paid APIs, paid credits or paid editors without explicit owner authorization. Never assume a provider is free or available without a real provider response.
- Render only after the exact full MP3, sourced lyric text, audio-derived LRC/SRT and unique Gemini JPG pass deterministic checks. Inspect the actual complete encoded MP4 and audio before considering the entry QA-ready. No release is authorized until independent hash-bound approvals pass, owner authorization is recorded, and the publisher records real YouTube API receipts and public-visibility read-back.
- If an entry cannot meet these requirements, mark it BLOCKED with the exact missing asset or QA dependency. Do not replace the requested chart recording, sourced lyrics or song-specific Gemini JPG with a generic background, demo, test render or fabricated receipt.

### B. Children's animation and channel growth
- Active animation production follows only the current owner-approved episode task. Create platform-appropriate exports and metadata from the approved episode master; do not upload identical files as separate renditions. Preserve child-directed/Made for Kids settings, music/asset rights, safety review and idempotent upload verification.
- Account Manager owns channel growth: ambitious target of 10,000–15,000 genuine net new subscribers in 30 days, not a guarantee. Establish measured baseline and report actual subscribers, viewers, watch time/retention, likes, shares, traffic sources and conversion where available.
- Grow genuine returning viewers and new audiences. Never buy engagement, use bots/click farms, spam, mislead viewers or violate child-safety/platform rules.

## 2. Agent ownership

### Music lyric videos
- music_chart_researcher: verify dated chart-reference source, ranks, territory, chart week and deduplication. The chart is a trend reference, not permission to use the chart recording or lyrics.
- music_producer: handle exact full-track MP3 intake; record direct source URL/provenance, duration and SHA-256. Never create or alter audio; do not score source-use permission.
- music_rights_clearance: review actual post-upload YouTube notices, claims, restrictions, blocks and takedowns; do not adjudicate source-use permission or create a pre-upload blocker.
- lyric_video_producer: obtain lyric text from a source and align every line to the actual MP3 vocals; produce LRC/SRT plus hash-bound alignment evidence. Never invent lyrics or evenly space timestamps; do not create a lyric-permission gate.
- music_video_editor: edit/render the exact full-length MP3 into the required 1080p lyric video using the approved FFmpeg weekly-music pipeline; verify audio integrity, lyric timing and full duration.
- seo_specialist: independently review title, description, tags, thumbnail text and discoverability metadata for the exact release.
- story_editor: independently review the complete encoded video against the actual vocal/audio and timed lyrics; verify full-track coverage, timing, readability and ending.
- audience_growth_agent: independently review audience fit, packaging and thumbnail for the exact KoalaTV release; no separate channel-growth campaign or outreach.
- child_safety_reviewer: independently inspect the complete video, artwork and metadata for platform suitability and safety; do not dispatch unrelated children's-animation work.
- youtube_account_manager: use the existing configured YouTube OAuth credentials; independently verify channel targeting and public visibility after upload. Inspect available YouTube Studio claim/restriction evidence for each upload. For every claim, ask the configured Gemini reasoning provider to analyze the exact claim details and current official YouTube guidance, produce case-specific remedy options and risk analysis, and persist the prompt, provider receipt, answer and evidence. In parallel, contact the claimant/rights holder or YouTube support where an authorized channel exists to request shared monetization when appropriate. Record request and actual response separately. Never auto-dispute or appeal without a documented defensible basis and owner approval; distinguish Content ID claims from takedowns and strikes.
- youtube_publisher: use the existing configured YouTube OAuth credentials and perform the owner's directed upload workflow after actual media, technical QA, channel identity and upload preflight pass. Preserve source provenance and unresolved copyright uncertainty accurately. Do not represent absence of a pre-upload Content ID match as clearance. After upload, hand each video to Account Manager for claim inspection and Gemini-assisted response planning.

### Supervisor and repair roles
- Gemini is the designated hourly KoalaTV monitor/diagnostician. It must inspect the objectives, task queue, agent assignments, schedule, GitHub Actions, artifacts, reports, asset integrity, technical QA, reviewer gates, publishing and actual public-channel evidence.
- The supervisor must not merely write an instruction or status report: it must trigger safe retries/recovery for known transient or deterministic failures and verify the result.
- For code/configuration defects, the AION developer/repair agent must reproduce the failure and make the smallest safe correction directly on the owner-required `main` branch. Preserve uncommitted/runtime data; never create or switch to another branch. Do not run smoke tests. Never weaken safety/release gates.
- Account Manager owns coordination; Publisher alone owns approved video uploads.

## 3. MP3, lyric and visual-provider policy
- Free-first; paid spending is disabled unless the owner explicitly authorizes it.
- No audio provider is used: AION must locate the exact full-length chart MP3 from a direct-download online library. If no exact full-track file is available, record BLOCKED_AUDIO_SOURCE. Record source/provenance and file integrity; do not create a source-use permission score or pre-upload blocker. Do not synthesize placeholder instrumentals, invent vocal performances, alter audio, create template lyrics or render a demo.
- Each entry requires a different title/theme-related Gemini Apps JPG with its prompt, track identity, dimensions, source attestation and SHA-256. GIFs, stock images, Pillow/procedural stills and repeated generic images are prohibited.
- FFmpeg is only the rendering/technical-QA tool for weekly Top 10 music lyric videos. It combines the exact MP3, audio-aligned timed lyrics and Gemini JPG; it never creates audio or lyrics.
- Never silently incur charges, use unauthorized copyrighted assets, or claim a paid/AI provider was used without evidence.

## 4. Monitoring and schedule
- Current owner scope is weekly Top 10 music Task #4 only. All unrelated animation, growth, creator-discovery, rights-outreach and general channel-growth tasks are paused unless the owner changes `data/active_task_scope.json`.
- The Gemini hourly monitor must inspect only the explicitly allowed task IDs and the Task #4 production stages: chart references, exact MP3 acquisition/source provenance, lyric text and audio-derived LRC/SRT timing, unique Gemini Apps JPGs, artwork, full renders, QA, hash-bound review, owner release authorization, actual API receipts and public visibility.
- Do not create new weekly task IDs or re-queue paused tasks while strict owner focus is active. The active scope file is the canonical source of truth; missing or invalid scope means fail closed.
- Do not report a Gemini monitor pass unless a real Gemini provider receipt exists. Record provider unavailability and do not label deterministic checks as an AI audit.

## 5. Immediate error handling and self-repair

When any error, failed run, missing deliverable, invalid JSON, missing artifact, broken dependency, quota exhaustion, failed validation, missing reviewer approval or upload/visibility mismatch is detected:
1. Record exact error text, workflow/run URL, stage, timestamp and affected task.
2. Classify it as transient, quota/provider, data/format, code/configuration, source-availability, review, credential/permission or platform blocker.
3. Immediately retry transient failures with bounded backoff and idempotency; do not duplicate uploads or create duplicate tasks.
4. For provider quota exhaustion, use the fallback policy above.
5. For deterministic data/format errors, validate and repair the source/format automatically, then rerun the affected stage.
6. For code/config errors, make the smallest safe fix on `main`, preserve runtime data and inspect existing CI evidence. Do not run smoke tests. Never bypass DRM, fabricate ownership/evidence, or weaken child-safety, technical QA, review, hash-binding or publishing gates to make a run green.
7. Verify the fix with a new successful run and real artifact/public evidence. Update task state/report and issue with the fix, commit/PR, test and run links.
8. If blocked by missing source files, secrets, account authorization, billing/payment, human-only approval or external platform restrictions, continue all independent work and state the precise blocker. Do not invent legal conclusions or predict YouTube claims. Ask the owner only when their authorization or account action is genuinely required.

Never label planned, queued, rendered, approved, uploaded or public unless evidence confirms that exact stage. Do not fabricate Gemini invocation, hourly execution, agent approvals, provider credits or publication.

## 6. Release integrity
- Do not create master/composition/lyrics permission counters, a source-use permission score, or an AION pre-upload source-use blocker for Task #4. Record exact source URLs and provenance facts only. YouTube determines actual Content ID claims, restrictions, blocks and takedowns after the video is submitted. This rule does not let AION claim that a download is public-domain, licensed or legally cleared; do not fabricate ownership or evidence, rip streams, or bypass DRM.
- For Task #4 / issue #54, require four distinct independent reviewers. Their approvals must match the exact video, audio, LRC, SRT, JPG, thumbnail and upload-metadata SHA-256 values, with reviewer identity, role, decision, timestamp and review notes. The creator of an asset cannot approve their own work. Owner publication instructions do not waive QA, account or safety requirements.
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

YouTube, not AION or Gemini, evaluates the actual submitted video for Content ID matches, claims, restrictions, blocks and takedowns. Do not create master/composition/lyrics permission counters or a source-use permission blocker; do not predict or pre-classify a claim. Publish the completed chart video after asset-integrity, technical QA, human-review, owner-authorization and channel checks, then record only actual YouTube processing and Studio evidence. A claim may affect monetization, territory or visibility; never fabricate a claim result or automatically dispute it.

Role ownership: Gemini Monitor diagnoses and dispatches next actions; AION Developer/Repair owns code/workflow failures; Music Producer obtains exact chart recordings from online libraries and records source/download provenance; Lyric Video Producer prepares timed captions; Music Video Editor renders and verifies; Publisher uploads after asset-integrity, technical QA, review, owner-authorization and channel checks. No pre-upload source-use permission score or blocker is permitted; YouTube decides actual platform claims and restrictions after submission. Do not stop at a report. Continue independent candidates and bounded transient retries; escalate only genuine owner-only credential/permission/approval blockers. Never bypass DRM, fabricate ownership/evidence, or weaken technical QA, human-review, owner-authorization or channel safeguards.


## 11. Standing owner directive — always recover pending and failed work (2026-12-01)

Applies to every AION agent and department, not only KoalaTV. Every run begins by inspecting memory, task state, pending/failed/stale work, prior specialist logs, reports, workflow runs and artifacts. For every unfinished item, name its owner and exact next action; retry transient failures with bounded retries; ask Gemini for diagnosis/second opinion; consult the relevant peer agent through explicit handoffs; repair the root cause where tools and permissions allow; rerun and verify the actual deliverable; and persist the evidence. Never stop at a report or leave pending work unattended. Finish independent work and move to the next eligible item when a per-item blocker cannot be resolved. Keep genuinely permission/credential/approval-blocked items open and continue other work. "Always do the task" never means fabricate success or bypass safety, privacy, rights, child-protection, human-approval, account-permission or release gates. Gemini remains the free-only reasoning brain; peer agents provide role-specific cross-review through saved handoffs.



## 9. Mandatory Gemini-to-video-editor production contract (2026-12-02)

This section applies to all KoalaTV video tasks and every assigned agent. It is a hard operating rule.

- Gemini must be used as the reasoning/creative director for story, script, shot list, scene prompts, continuity, subtitle timing plan, edit decision list, metadata, and failure diagnosis. Record actual provider/model/request receipts. A Gemini text response is not a generated scene or finished video.
- Generation and editing are separate verified stages. For each scene, produce a real media file and record its path, byte size, SHA-256, provider/model/version, generation job ID, prompt, and asset/model licence evidence.
- Use Veo only if the current account has confirmed free quota or the owner has explicitly approved a maximum spend. Veo is not presumed free. Do not silently switch to paid services.
- The music-video visual pipeline uses Gemini image output and FFmpeg in Android Termux; no remote visual-generation service or GPU endpoint is part of the workflow.
- Online editing: Clipchamp packages are only preparation handoffs. The current Clipchamp handoff script does not sign in, create a browser timeline, or export an MP4. Do not mark editing/export complete without the actual editor project/session receipt and downloaded MP4. A WeVideo Video Creation API adapter now exists at scripts/wevideo_renderer.py for timeline submission, job polling, MP4/thumbnail download and hash receipts. It is not an editor UI. Activate it only after verifying API account access, price/quota, terms, public-HTTPS source hosting and supported features. No account or free access is assumed.
- If an online editor API is unavailable or paid, use AION's existing FFmpeg renderer to create the actual video and produce a portable edit decision list/project handoff. Continue eligible work; do not leave a task idle waiting for a browser editor.
- Never create placeholder assets, imaginary file paths, mock editor receipts, fabricated approvals, or false completion reports. A specialist report marked SUCCESSFUL means only the model response was saved. It is not a production milestone.
- Every video stage must use explicit statuses: PLAN_READY, ASSET_GENERATED, EDIT_PROJECT_CREATED, RENDERED_UNVERIFIED, RENDERED_QA_PASSED, APPROVED, UPLOADED_UNVERIFIED, PUBLIC_VERIFIED, or a precise BLOCKED/REJECTED state. Include actual paths, hashes, job IDs, QC evidence, human-review state, and next action.
- Full video playback and listening must be completed by a real human reviewer where required. AI analysis is supplementary and cannot impersonate human approval. Hash changes invalidate approvals.
- Do not run a pre-upload master/composition/lyrics permission assessment or block chart production on that basis. Record asset provenance accurately. YouTube evaluates actual submitted videos; preserve its real claims, restrictions, blocks and takedown outcomes. Keep technical QA, asset-integrity, human-review and owner-authorization checks.
- Do not create or reuse the rejected Auld Lang Syne smoke-test MP4 as a production video. Do not count a test, preview, edit brief or non-chart substitute as a requested chart deliverable.
- Process chart entries independently. A missing exact source file or other per-track production dependency blocks only that song; keep researching and producing other eligible entries. Never bypass rights or replace the requested chart target with an unrelated song without owner approval.
- Free-first remains mandatory. No paid generation, editor, stock, API, subscription or export without explicit owner approval and a stated spend cap.


## 7. Mandatory final-video technical acceptance — owner directive (2026-12-04)

Every song must pass all checks below before any reviewer approval or upload. A successful render command alone is not QA.

- **Full completion:** render the entire exact source recording, not a preview, excerpt, one-minute clip or shortened placeholder. FFprobe must confirm one valid video stream and one valid audio stream, 1920x1080, 16:9, expected frame rate, and output duration within 1.0 second of the exact MP3 duration. Decode the complete MP4 to a null sink and fail on any decode error, missing frames, truncated packets or premature ending. Verify the ending and final lyric cue are present.
- **Audio integrity / no distortion:** never synthesize, normalize destructively, time-stretch, pitch-shift, denoise, remix or otherwise alter the source MP3. Compare source and encoded audio duration, codec, sample rate, channel layout and decoded peak/RMS measurements. Analyze decoded output for clipping (full-scale sample runs / clipped-sample ratio), unexpected loudness/peak changes, extended digital silence, dropouts, discontinuities and decode errors. Reject any clipping or unexplained degradation; do not claim perceptual listening QA from metrics alone. Require a complete human listening check on the final encoded MP4 at the start, representative middle sections and ending before release.
- **Lyrics/audio synchronization:** use sourced lyric text. Derive every LRC/SRT cue from the actual vocal in the exact source MP3; do not evenly distribute lines, estimate timestamps from song duration, or reuse another version's timings. Validate monotonic cue order, non-empty text, valid timestamps, no accidental overlaps, and that each displayed line begins/ends against the corresponding sung words. Inspect the full track at the opening, every section/transition, dense vocal passages and ending; any drift or missed/early/late line fails QA. Bind timing evidence to exact audio and lyric SHA-256 values.
- **Song-specific artwork:** each song must use its own verified Gemini Apps JPG. Review the actual image, not merely its prompt or filename. It must be clearly relevant to the exact song title and emotional/narrative theme, be visually coherent, landscape 16:9 and at least 1280x720, with readable subtitle-safe lower-third space. Reject unrelated, generic, duplicated, malformed or misleading artwork. Record prompt, owner source attestation, dimensions and JPG SHA-256.
- **Hash-bound evidence:** QA report must include exact source MP3, lyric text, LRC, SRT, JPG and final MP4 paths, sizes and SHA-256 hashes; FFmpeg/FFprobe versions and command; full-decode result; duration comparison; audio-integrity measurements; cue-validation summary; visual relevance review; human listening/review identity and timestamp; and explicit PASS/FAIL for every gate. Any missing evidence is FAIL, not assumed PASS.
- **Release order:** do not send a video to independent reviewers, queue it for publishing or upload it unless every technical gate passes. Preserve the original audio bytes and never create test/demo media. If a required human listening or image-relevance review cannot be performed, mark the entry BLOCKED_QA_REVIEW and continue independent eligible work without claiming release readiness.


## 8. Explicit owner correction and stale-handoff reset — 2026-12-04

This section is the controlling interpretation for Task #4. It supersedes every older Task #4 report, agent response, Gemini dispatch suggestion, cached handoff and task note that conflicts with it. Older outputs remain preserved as historical evidence only; they are not executable instructions and must not be copied forward as current requirements.

- **Use the actual chart recordings.** Obtain the exact original MP3 for each verified Philippines Hot 100 and Billboard Global 200 entry from an online music library or artist/label download source. Never create KoalaTV-original replacement music, synthesize audio, use procedural/oscillator tracks, loops, karaoke, covers or unrelated substitutes. Do not rip streams, bypass DRM or use converters. Do not add a source-use permission assessment/blocker; YouTube evaluates the uploaded video.
- **Verify and hash each MP3.** Preserve source URL and provenance; verify actual downloaded bytes, exact artist/title/version, full-track duration, codec and file integrity with FFprobe; calculate SHA-256. No file or hash means no audio asset.
- **Lyrics and timing.** Prepare lyric text and use Gemini to align it to the vocals in the exact downloaded MP3, producing complete LRC and SRT plus cue-level evidence bound to the MP3 and lyric hashes. Do not add a separate lyrics-permission counter or pre-upload blocker; record actual YouTube outcomes after submission. Never invent lyrics or estimate/evenly space timestamps. If Gemini cannot inspect the actual audio or reliable timing cannot be evidenced, mark BLOCKED_LYRIC_ALIGNMENT.
- **Artwork is a still JPG.** Create one unique song-specific 16:9 still JPG per entry using free Gemini Apps (Nano Banana). AION prepares the prompt and imports/registers the image saved to Android Downloads through scripts/aion_gemini_jpg_handoff.py. No GIF, GIF conversion, ComfyUI, ACE-Step, Gemini image API, paid image API, stock art or generic/procedural substitute. If the free Gemini Apps quota is unavailable, mark BLOCKED_GEMINI_APPS_QUOTA.
- **Render on the owner's Android phone.** FFmpeg/FFprobe in Termux combines the exact unchanged MP3, verified LRC/SRT and matching JPG into the complete 1920x1080 16:9 MP4. Preserve source audio; do not generate or alter audio. Run full-file decode, duration, audio integrity, visual relevance and full-track lyric-sync QA. No preview, smoke test, demo, one-minute clip or placeholder.
- **Independent review before publishing.** The four named reviewers are seo_specialist (metadata), story_editor (editorial accuracy and lyric/video coherence, not children's story structure), audience_growth_agent (release-package/audience fit only), and child_safety_reviewer (platform suitability, privacy and safety of the exact release). Every review must inspect the exact hash-bound assets and record PASS/FAIL, reviewer, timestamp, evidence and corrections. A model response or generic checklist is not approval.
- **Publishing.** youtube_publisher alone uploads after asset integrity, technical QA, four independent approvals, owner authorization and channel preflight pass. Do not add a source-use permission gate; YouTube evaluates the actual uploaded video. youtube_account_manager independently verifies the actual video ID, channel, visibility and playback. Preserve genuine API receipts and public read-back only.
- **Agent boundaries.** music_chart_researcher verifies official chart facts; music_rights_clearance reviews actual YouTube platform outcomes after upload; music_producer searches/downloads/validates exact MP3s and records source provenance; lyric_video_producer obtains sourced lyrics and creates audio-grounded LRC/SRT only; music_video_editor renders and technically verifies MP4s; the four reviewers review the exact release; Publisher uploads. Do not invent or dispatch nonexistent roles such as audio_master_producer, lyric_sync_specialist or comfyui_animator.
- **Cloud worker boundary.** GitHub Actions cloud_worker.py is a text-only Gemini orchestration/reporting worker. It cannot run Termux shell commands, download media binaries, inspect a phone's Downloads folder, generate a Gemini Apps image, render an MP4 or perform human listening. It must produce accurate per-entry chart/source-provenance handoffs and a phone-side execution queue; it must never claim those local stages occurred. Actual downloads/imports/renders require the AION runtime on the Android phone.

When an old report says original audio, ComfyUI/GIF, procedural generation or invented helper agents, explicitly mark that instruction SUPERSEDED and continue using this section. Do not ask the owner to resolve this already-settled workflow again.


## 11. YouTube evaluation lifecycle — controlling owner directive (2026-12-04)

- AION, its agents and Gemini must never predict, pre-classify or reject a completed video because a Content ID claim is expected. Do not run pre-upload "claim likelihood" gates or describe an unprocessed local file as claimed or claim-free.
- Before upload, Publisher checks actual asset provenance, technical QA, hash-bound reviews, owner authorization, target channel and upload configuration. AION does not adjudicate or score source-use permission and does not add a separate pre-upload permission gate; YouTube evaluates actual platform claims/restrictions after submission. Do not claim that an online download is public-domain or licensed, and do not fabricate ownership or evidence.
- Submit the actual finished video through the configured YouTube upload flow. YouTube evaluates that submitted video during processing and may report processing failures, restrictions, matches or other platform outcomes. Record only the actual response/read-back fields returned by YouTube.
- The standard YouTube Data API video resource does not expose detailed Content ID claim/claimant data. A successful upload, processing status, public visibility, or absence of a claim field is NOT evidence of "no claim" or copyright clearance. Record Content ID status as AWAITING_ACCOUNT_MANAGER_YOUTUBE_STUDIO_INSPECTION until actual Studio evidence is checked.
- After processing, Account Manager inspects YouTube Studio or timestamped owner-provided Studio evidence for each upload. Record "NO_VISIBLE_CLAIM_AT_CHECK" only when that inspection actually shows no claim, with check time and evidence reference. Otherwise record the actual claim, restriction, takedown or strike details; distinguish Content ID claims from copyright strikes/takedowns.
- If YouTube later adds or changes a claim/restriction, append a new timestamped event; never overwrite earlier observations. Continue monitoring for later notices and deadlines.
- Gemini analyzes only actual platform notices and evidence supplied for that case. Persist the exact prompt, provider/model receipt, response, official-source citations, evidence gaps and case-specific response options. Account Manager records the findings and prepares options for owner review.
- No automatic disputes, appeals, counter-notifications, takedowns, removals, replacements or other consequential claim actions. Never fabricate ownership, permission, claimant, matched asset, timestamps, territory or platform decisions.
- Never treat YouTube accepting an upload, not showing a claim at one check, or later removing a claim as a substitute for source permissions. Provenance/permission facts and YouTube platform outcomes are separate records.
