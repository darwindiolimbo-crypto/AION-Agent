# Episode 2 — Canonical Gemini Video Prompt (Owner-Directed)

**Task:** 202612112  
**Episode:** 2026-12-11-episode-2  
**Format:** 4 scenes × 7 seconds = 28 seconds; up to 2 seconds of final hold within scene 4.  
**Creative direction:** funny, mischievous, childlike Roblox gameplay comedy.

## Gemini instruction — generate the production-ready episode

You are AION's Gemini creative director and prompt author. Read `memory/ROBLOX_COMEDY_EPISODE_STANDARD.md` first. This prompt supersedes every older prompt or report for this episode. Do not use horror, mystery, dark suspense, pixel-art-only scenes, eight-scene structure or an 80-second/64-second format.

Create an original, laugh-out-loud but harmless Roblox gameplay story featuring the two recurring characters Bobby and Koko. Use this seed as the starting point, and improve it creatively without changing the four-part structure:

**Story seed — “The Great Bubble Button Prank”:** In a bright Roblox arcade on a sunny afternoon, Bobby spots a giant shiny button marked by a simple red symbol (do not render readable text). Bobby plans a tiny harmless prank; Koko sees the plan and tries to stop him. The button releases a comically huge stream of colorful bubbles. Their attempts to catch and control the runaway bubble cloud escalate into playful chaos. Koko notices the arcade's bubble-cleanup fan/lever, uses it cleverly, and the final bubble gently pops over Bobby like a silly crown. Both laugh and clean up together. No danger, injury, humiliation or mean-spirited prank.

### Mandatory scene timeline

**Scene 1 — 00:00–00:07 | Hook + mischievous setup**
- Establish the Roblox arcade immediately with a wide, readable gameplay camera.
- Show Bobby sneaking toward the shiny button with exaggerated tiptoe steps, raised eyebrows and a sideways grin.
- Koko notices, gives a suspicious side-eye, leans forward and silently gestures “don't do it”.
- End with Bobby's finger hovering just above the button; hold the exact pose for a clean handoff.

**Scene 2 — 00:07–00:14 | Button press + comic surprise**
- Match-cut from the same camera direction and hand position.
- Bobby presses once. A bright, colorful bubble burst fills the arcade; no explosion, smoke or frightening flash.
- Bobby's eyes widen, mouth forms a surprised “O”, arms pop up; Koko ducks, then peeks through the bubbles with an amused expression.
- The bubble cloud moves consistently through the same environment. End with one oversized bubble drifting away.

**Scene 3 — 00:14–00:21 | Escalation + chase**
- Follow the oversized bubble with a smooth tracking camera, then reveal Bobby and Koko chasing it through the arcade.
- Bobby runs with short exaggerated game-avatar strides and windmilling arms; Koko points at its path, hops sideways and narrowly misses it.
- A harmless bubble gently bounces off Bobby's head; his hair and eyebrows wobble comically, then he gives a goofy dizzy-but-happy look.
- Keep all motion readable, physically coherent and continuous. End with Koko spotting the cleanup fan/lever.

**Scene 4 — 00:21–00:28 (+ up to 2-second final hold) | Clever reversal + payoff**
- Medium two-shot: Koko points to the cleanup fan/lever, gives Bobby a confident “I've got this” grin and activates it.
- The fan gently gathers the bubbles into one giant bubble. Bobby tries to look innocent, tiptoes behind Koko, and the bubble settles over his head like a transparent crown.
- The giant bubble pops softly into a few harmless sparkles; Bobby freezes with a ridiculous wide-eyed grin, Koko laughs, then both high-five.
- Finish on a clean happy two-shot; allow a 1–2 second stable final hold for the punchline/end beat.

### For EACH scene, provide all required production details
1. **Camera:** exact angle (wide/medium/close/over-shoulder/low/high), lens feel, framing, camera height, subject placement, screen direction, movement, focus and transition into next scene.
2. **Setting:** exact time of day, arcade location/layout, weather outside if visible, lighting, colors, materials, background props, ambient movement and atmosphere.
3. **Gestures and expressions:** precise body movement, hand/arm/leg poses, facial expression, eye direction, reaction timing and emotional change for Bobby and Koko.
4. **Story:** purpose of the beat, cause and effect, beginning/middle/end state, prop continuity and exact last-frame handoff.
5. **Dialogue:** optional but preferred, very short natural lines (maximum 6 words each), with speaker, exact words, delivery, emotion and timecode. No overlapping speech. Use plain standard English and common words only. No improvised filler.
6. **Audio:** clean dialogue recording, clear pronunciation, no clipping, crackle, distortion, robotic syllables or background speech. Give music and SFX cue timestamps; keep them below dialogue. Use soft bubble pops, button click, light footsteps and playful arcade ambience only.
7. **NVIDIA prompt:** a complete self-contained positive prompt for Cosmos 3 Nano image-to-video, plus a negative prompt. It must describe actual motion and camera action, not just a still image. No text, logos, watermark, subtitles or UI.
8. **Continuity:** use the same approved character reference image for every scene. Bobby: same blocky avatar silhouette, face, hair, cobalt-blue hoodie, navy shorts and white sneakers. Koko: same blocky avatar silhouette, face, twin-bun hair, coral-pink jacket, teal skirt and white sneakers. Keep prop scale, arcade layout, light direction and left/right screen direction consistent.

### Output contract
Return JSON only, with:
- `episode_title`, `logline`, `story_arc`, `character_lock`, `global_visual_style`, `audio_master_spec`, `scenes`, `negative_prompt_global`, `continuity_map`, `youtube_metadata`.
- Exactly four scene objects numbered 1–4 with start/end seconds [0,7], [7,14], [14,21], [21,28].
- Each scene must include `camera`, `setting`, `gestures_expressions`, `story_action`, `dialogue`, `audio_cues`, `nvidia_positive_prompt`, `nvidia_negative_prompt`, `continuity_in`, `continuity_out`.
- Each NVIDIA positive prompt must be detailed enough to generate that scene without relying on the other prompts.
- Each dialogue line must have `speaker` and `text` string fields. Never use ambiguous field names such as `line`, `say`, or `content`.
- Validate the JSON structure yourself before returning it. If any required field is missing, regenerate the complete JSON.

Do not claim NVIDIA has generated anything. Your deliverable is the Gemini-authored story, storyboard and four scene prompts. NVIDIA must separately generate four real MP4 clips from these prompts.