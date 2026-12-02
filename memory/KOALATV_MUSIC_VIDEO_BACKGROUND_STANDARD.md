# KoalaTV Music Lyric Video Visual Background Standard

**Status:** Mandatory canonical production memory  
**Applies to:** Every KoalaTV weekly chart lyric video, every Top 10 entry, every territory, every Gemini prompt, every specialist handoff, and every renderer/publisher workflow.

## Non-negotiable creative requirement

Every individual video MUST have its own original, animated GIF background generated for that exact song with Gemini. The background must be recognizably related to the song's verified genre, mood, lyrical themes, tempo/energy and metadata. It must visually support the lyrics rather than distract from them. A generic loop, random scenery, unrelated stock clip, static image renamed to .gif, or a background reused from another song is NOT acceptable.

The finished video is assembled offline by AION's FFmpeg renderer on GitHub Actions. Gemini supplies the song-specific animated GIF; AION combines that GIF with the authorized audio, timed lyrics and verified metadata. Gemini is not asked to render the final MP4.

## Integration truth and cost guard

The current AION Gemini reasoning route in `modules/brain/router.py` calls the text `generateContent` endpoint using its configured reasoning model. That route is text-only; it does NOT return GIF/image bytes. A text prompt, Gemini explanation, JSON response or generated concept is never a background asset.

To satisfy this requirement automatically, AION must invoke a separately configured Gemini image/video-generation capability that returns actual media bytes or a retrievable media artifact. If no such capability is configured or the model/API rejects the request, record the exact blocker as `GEMINI_MEDIA_GENERATION_NOT_CONFIGURED` or the actual provider error for that track. Do not mark the GIF stage complete and do not silently substitute ComfyUI output or a still image while claiming Gemini generated it.

Do not call a billable Gemini image/video model or enable billing without explicit owner authorization. The current Gemini Developer API pricing page lists the image-generation models without a free tier. A Gemini Apps browser workflow is a separate integration and must not be assumed available to the GitHub worker unless an authenticated, authorized browser/download path is actually configured.

## Per-song Gemini background generation brief

For EACH track, the responsible agent must send Gemini a distinct prompt containing:
- Exact chart title, artist, territory, rank, chart week and verified chart/source metadata.
- Verified genre/style, mood, lyrical themes and meaning, tempo/energy and relevant cultural/era context. Clearly label unknown details; do not invent lyrical interpretations.
- A visual concept, setting, palette, subjects, composition, camera/motion direction and loop transition.
- A 16:9 landscape-safe composition with a clear central/subtitle-safe area and low visual clutter behind lyrics.
- A request for an original, seamless, animated GIF of suitable duration/resolution, with no embedded lyrics, title, artist name, logos, watermarks or text.
- Explicit exclusions: no copied album art, artist likeness, existing music-video frames, copyrighted characters, trademarked logos, or unrelated stock imagery.

Ask Gemini to provide the actual GIF file. If its available interface cannot directly return GIF, ask Gemini to design a consistent sequence of original frames and use an available image/video-generation or frame-rendering tool to create the animation, then encode the frames as a looping GIF. Do not claim Gemini produced a GIF unless the actual animated file exists and has been checked. Do not silently substitute a still image.

## Required manifest evidence

Each entry must include:
- `background_file`: repository-relative path to the actual GIF under `production/music_lyric_videos/assets/`.
- `background_generation.provider`: `gemini`.
- `background_generation.model`: actual model identifier used, not a guessed model.
- `background_generation.generated_at`: timestamp.
- `background_generation.prompt`: complete prompt sent to Gemini.
- `background_generation.visual_relevance`: concise explanation of how the imagery reflects this song's verified mood/themes/metadata.
- `background_generation.response_evidence`: durable reference to the actual Gemini response or generated-file handoff/artifact.
- `background_generation.frame_count`: actual frame count, greater than one.
- `background_generation.sha256`: SHA-256 of the exact GIF file.
- `background_generation.status`: `GENERATED_AND_VERIFIED` only after file/frame/decode checks pass.

Save the exact GIF in the asset directory. Verify the hash against file bytes. Preserve provider/model response evidence or a handoff reference. A prompt, URL, model response text, screenshot, empty file, static PNG/JPG, or claimed generation is not the GIF deliverable.

## GIF quality and relevance checks

Before rendering, verify:
1. File exists, is non-empty, has GIF format and more than one frame.
2. Animation has a positive total duration; it can loop cleanly and covers the whole song when looped by FFmpeg.
3. Every frame decodes; no corrupt frames, unintended flashing, black frames, or accidental one-frame still.
4. Visual theme directly matches the exact song's verified mood/lyrical subject/genre; record the rationale.
5. Landscape composition is suitable for 1920x1080 and lyrics remain readable over the imagery. Apply a subtle dark/blurred lyric-safe treatment if necessary without obscuring the background.
6. No copied album art, artist likeness, protected characters, embedded lyrics/title, logo or watermark.
7. The exact file hash matches the manifest metadata.

Reject an unrelated or reused GIF and ask Gemini for a corrected song-specific version. If generation fails, record a per-track blocker with the exact tool/model error and continue other independent eligible tracks. Never fabricate an output or mark the track complete.

## Video assembly contract

AION's offline FFmpeg renderer must:
- Use the animated GIF as an actual moving video input, looping it to the licensed audio duration; do not flatten it to a still frame for the final MP4.
- Combine it with the exact authorized audio, LRC/SRT timed lyric cues, and verified title/artist/chart metadata.
- Display lyrics with legible contrast, safe margins and accurate timing; do not rewrite lyrics.
- Add the required `© KoalaTV 2026` watermark and truthful video metadata.
- Export 1920x1080, 16:9, H.264/AAC MP4 at 30 fps (unless an approved platform profile says otherwise).
- Run FFprobe, full FFmpeg decode, duration/stream checks, lyric timing checks, audio-video sync checks and frame-sample review.
- Record GIF/audio/lyrics/metadata/MP4 hashes and QA evidence for the exact output.

A successful render is not release authorization. Master recording, composition/synchronization, lyric display, and any other required rights remain independently assessed and must pass before upload. A Gemini-generated background does not grant rights to the song, recording or lyrics. Publisher must still verify exact-file approvals and genuine YouTube API upload/read-back receipts.

## Responsibilities for every agent

- **Brain/Memory:** load this standard and inject it into every music-video handoff; preserve the actual Gemini prompt, model, timestamp, file hash and relevance evidence.
- **Prompt Maker:** build a distinct complete Gemini prompt for every song using verified chart/music metadata and this standard.
- **Gemini Monitor / Gemini:** generate or direct generation of a distinct original animated GIF for every video; return the real file and provenance; never claim success without it.
- **Music Chart Researcher:** supply verified chart metadata; do not invent genre, tempo or lyric themes.
- **Music Rights Clearance:** assess background asset provenance/licensing separately from master, composition, lyrics and synchronization rights; never imply generated art clears music rights.
- **Lyric Video Producer:** own one GIF per track, validate its relevance and evidence, update the manifest and hand off the exact asset.
- **AION Developer/Repair:** maintain GIF-aware validation and animated FFmpeg rendering; fix the pipeline rather than replacing GIFs with static images.
- **Video Editor / QA:** verify actual motion, readability, lyric timing, AV sync, frame quality and metadata.
- **SEO/Thumbnail specialists:** use the exact song metadata and final GIF/video visual identity; do not invent claims or alter lyrics.
- **Publisher / Account Manager:** publish only the exact reviewed MP4 after all independent rights and approval gates pass; verify the returned YouTube video ID and visibility.

## Definition of done

A song's visual-background stage is complete only when its own song-responsive animated GIF exists, its actual bytes and SHA-256 are verified, Gemini provenance and relevance are recorded, and animation/decode/visual checks pass. A video is complete only when the GIF, authorized audio, timed lyrics and verified metadata have been assembled into a non-empty MP4 that passes QA. No GIF means no render success. No MP4 means no video success. No verified YouTube read-back means no upload success.
