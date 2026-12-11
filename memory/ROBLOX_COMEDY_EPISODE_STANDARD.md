# Owner-Pinned Roblox Comedy Video Production Standard

Status: Active owner directive — 2026-12-11
Applies to: AION brain, Gemini, every Roblox story-game specialist, OpenCode repair agents, NVIDIA video generation, editor, supervisor and auditor.

## Required episode format
- Produce funny, mischievous, childlike Roblox-style gameplay comedy. Keep it playful, harmless, original and suitable for children; no horror, humiliation, bullying, dangerous imitation or adult themes.
- Exactly four continuous scene segments per episode. Scene boundaries: 00:00–00:07, 00:07–00:14, 00:14–00:21, 00:21–00:28. The episode is 28 seconds of story, with up to a 2-second final hold/end beat inside the fourth segment; never add a fifth scene.
- One coherent story: immediate visual hook, harmless mischievous setup, escalating funny consequence, clever reversal and satisfying payoff. Each segment must advance the same story and preserve exact character identity, props, location logic and screen direction.
- Keep the same two approved recurring character designs, proportions, faces, hair, clothing, colors and accessories in every shot. No character drift, clones, extra characters or sudden wardrobe changes.

## Gemini is the creative director and prompt author
Gemini must produce the structured story, storyboard and four final shot prompts. It must not merely return a vague idea or generic description. For each 7-second segment, output:
1. Timestamp and story purpose.
2. Camera angle, lens/framing, camera movement, subject placement and screen direction.
3. Time of day, exact place, weather, lighting, set dressing and environmental motion.
4. Character-by-character gestures, body acting, facial expressions, eye direction, timing and reactions.
5. Exact action choreography with beginning, middle and end states; cause-and-effect continuity into the next segment.
6. Short, natural dialogue lines with speaker, exact wording, delivery/emotion and timecode; use clean standard English, no overlapping speech, no invented words, no garbled syllables.
7. Sound cues and ambience, with dialogue kept clearly above music and SFX.
8. NVIDIA-ready positive prompt and negative prompt. Prompts must describe visible moving action, not rely on text, logos, UI or narration to tell the story.
9. Continuity anchors: character reference, wardrobe, props, location, lighting, camera direction and last-frame handoff to the next scene.

Return machine-readable JSON with exactly four scene objects. Reject and regenerate malformed output. Gemini text/prompt generation is not video generation and must never be reported as a rendered clip.

## NVIDIA owns actual video generation
- NVIDIA Cosmos 3 Nano is the required scene-video generator. Use the configured NVIDIA API endpoint and NVIDIA_API_KEY. Do not silently substitute FFmpeg, procedural animation, still-image slideshows or another provider as generated footage.
- Generate four separate moving 720p 16:9 clips, one for each 7-second segment, using the same Gemini-authored character reference and continuity anchors. At 24 fps use 168 frames per 7-second scene, subject to the NVIDIA endpoint's current frame limits.
- Preserve real motion, expressive faces, clean anatomy, stable geometry, stable clothing and smooth camera movement. Regenerate only the defective scene when safe and retain its receipt.
- If NVIDIA credentials, quota, endpoint access or model availability fail, record the exact provider response and continue independent script, audio, storyboard, metadata and QA work. Never fabricate a clip or report a prompt as a video.

## Editor, audio and media QA
- FFmpeg is permitted only for editing, stitching, subtitles, audio mixing/encoding, thumbnail extraction and technical verification. It must not create substitute scenes or replace NVIDIA-generated footage.
- Final episode: 28–30 seconds, four segments, 1280x720 minimum, 24 fps target, H.264/AAC MP4, correct aspect ratio, full decode succeeds, no black/frozen/corrupt frames, no broken transitions, no missing video/audio streams.
- Dialogue must be intelligible, natural, correctly timed and free of clipping, distortion, robotic artifacts, overlapping lines or abrupt cutoffs. Keep music/SFX restrained under speech; normalize sample rate/channel layout and use limiting without audible pumping.
- Check scene joins at 7, 14 and 21 seconds; verify opening hook, continuity, ending, subtitles and audio sync. Review the actual final MP4 and representative frames, not only prompts or manifests.

## Agent and tool responsibilities
- OpenCode: owns the weekly prompt-production workflow. It reads canonical memory and the episode schedule, builds the structured creative brief, communicates with Gemini through the configured free Gemini model, validates Gemini's returned creative package, and persists each date/slot prompt. OpenCode is the prompt-workflow orchestrator and assembler; it must not bypass Gemini or invent the creative output.
- Gemini: sole reasoning and creative-generation brain for Roblox story-game work under the free-only provider policy. OpenCode must ask Gemini to create the story, storyboard, timestamped shot prompts, dialogue, facial acting, camera choreography and negative prompts; Gemini responses must be validated before persistence.
- Prompt Maker + Scriptwriter + Storyboard Artist + Character Designer + Animation Director: collaborate on one canonical Gemini output and preserve the same four-scene story/character continuity.
- NVIDIA: generate the four actual scene clips and return provider receipts and media hashes.
- Scene Producer + Voice/Music Producer: provide scene inputs, dialogue/audio stems, SFX and timing evidence.
- Video Editor + Producer: assemble only the real NVIDIA clips and approved audio; export and verify the actual final file.
- Story Editor + Child Safety Reviewer: review story and final media for coherence, age suitability, harmless comedy and visual defects.
- SEO + Thumbnail Designer: prepare episode-accurate metadata and thumbnail based on the finished video.
- OpenCode engineering repair agent: use it for code defects, provider adapters, routing, workflow wiring, agent dispatch, retry logic, state persistence and QA guardrails. The separate OpenCode video-prompt producer owns weekly prompt orchestration and Gemini handoff as defined in .opencode/agents/aion-video-prompt-producer.md. Neither workflow may pretend to generate media.
- Task Supervisor + Gemini Monitor + Completion Auditor: dispatch every assigned specialist, monitor actual state, chase missing handoffs, reconcile outputs, verify files and hashes, and keep the task open until the real video and all required evidence exist.
- Publisher + Account Manager: do not publish placeholders or tests. Publishing requires a complete reviewed final MP4 and valid YouTube authorization; only genuine API receipts count.

## Execution and truthfulness
- Every agent must receive a bounded episode-specific action, produce an evidence-linked handoff and update its actual status. PENDING, IN_PROGRESS or RESPONDED is not completion. A successful model response is not proof of a video.
- On failure, record the first failing step and exact sanitized error, ask Gemini for diagnosis, route code defects to OpenCode, repair the root cause and retry the affected stage. Continue independent work while blocked.
- No smoke tests per owner directive. Do not create branches; integrate on main only. Preserve local runtime data, task state, user files, production assets and historical evidence.
- Do not claim all agents are working unless current execution receipts prove it. Do not claim a video exists until a non-empty MP4 is generated by NVIDIA, fully decoded, reviewed and hash-recorded.
- This directive supersedes conflicting older reports, prompts and production assumptions, including horror/mystery concepts, eight-scene/64-second formats, pixel-art-only fallback, or generic prompts. The current owner instruction always wins.


## Weekly OpenCode → Gemini prompt schedule (owner directive — 2026-12-12)
- Every Monday at 00:05 Asia/Manila, the AION Weekly Roblox Video Prompt workflow prepares the next seven calendar days.
- Produce 14 distinct episode prompt packages: one at 09:00 and one at 18:00 Asia/Manila for each of the seven days, matching production/roblox_story_game/episode_schedule.json.
- OpenCode owns orchestration and the final structured prompt package; it must explicitly communicate with Gemini using the configured free Gemini model for creative generation. No paid inference or provider fallback.
- Apply both .opencode/skills/producer-pro-mode/SKILL.md and .opencode/skills/pro-videographer/SKILL.md to every episode prompt.
- Every action, movement, facial gesture/expression, eye movement, reaction, camera move, dialogue, sound cue and transition requires explicit millisecond timestamps. Give facial acting and reactions special emphasis. Specify camera angle, shot size, framing, lens intent, camera path/speed, focus, blocking, screen direction, lighting and motivated transitions.
- Preserve idempotency: never overwrite existing date/slot prompts or historical evidence. Save each package under production/roblox_story_game/prompts/YYYY-MM-DD/episode_1.json or episode_2.json.
- Prompt packages are planning assets only. They are not rendered videos and cannot mark an episode complete.
