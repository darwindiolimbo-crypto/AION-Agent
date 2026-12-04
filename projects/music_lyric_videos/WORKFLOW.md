# KoalaTV Weekly Music Lyric Video Production Standard

## Target and ownership

Produce 20 distinct original vocal lyric videos per ISO week only when real provider-generated assets and the required approvals are available: 10 Philippines chart entries and 10 Billboard Global 200 entries. Use the exact current dated chart editions, preserve rank/source evidence, treat chart titles/ranks as trend references only; produce 20 distinct artist/title pairs across the two territories. If one song appears in both Top 10s, keep its first selected territory entry and replace the duplicate in the second territory with the next unique ranked entry. Record the skipped duplicate and replacement rank; never reuse chart recordings, lyrics or compositions. Never invent chart entries or ranks.

- `music_chart_researcher`: verifies chart week, rank, artist, title, territory and source.
- `music_producer`: creates the original composition, full-length original vocal performance and provider-provenance evidence; stops with BLOCKED_NO_GENUINE_VOCAL_PROVIDER if no genuinely free provider is available.
- `music_rights_clearance`: verifies original-work ownership, provider terms and any third-party asset permissions actually used. Chart recordings, chart lyrics and commercial compositions are not used as source material.
- `lyric_video_producer`: creates original lyrics, derives timed LRC/SRT from the actual vocals, and coordinates one ComfyUI/open-model song-specific animated GIF per video, prompted by Gemini free text.
- `gemini_monitor`: uses Gemini free text for per-track visual prompts and verifies ComfyUI GIF generation, diagnoses provider failures and verifies real output evidence.
- `aion_developer_repair`: maintains the GIF-aware renderer, manifest validation and GitHub Actions execution.
- `music_video_editor` / QA: renders the complete vocal song through the weekly FFmpeg pipeline and reviews moving background, metadata, lyrics, timing, decode, AV sync, duration and output quality. FFmpeg is not an audio or GIF generator.
- `youtube_account_manager`: receives exact verified release handoffs and tracks channel follow-up.
- `youtube_publisher`: independently checks rights, approvals, exact MP4 bytes, metadata and YouTube upload/read-back.

## Mandatory Gemini animated background — every video

**One song = one unique GIF. No exceptions.**

For every chart entry, Gemini's free text API writes a distinct evidence-grounded visual prompt and ComfyUI with open-source models generates the actual original animated GIF for that exact song. Never reuse another song's GIF, a generic loop, random scenery, unrelated stock media, album artwork, artist likeness, a music-video frame or a static image renamed to .gif.

The Gemini prompt must use verified information and include:
- Exact chart title, artist, territory, rank, chart week and source metadata.
- Verified genre, mood, lyrical themes/meaning and tempo/energy where available. Label unknown details; do not invent interpretations.
- A distinct visual concept, setting, palette, subject, composition, motion direction and seamless loop transition.
- Landscape 16:9-safe framing with a quiet/readable lyric-safe area.
- No embedded lyrics, title, artist name, logos, watermarks or text.
- No copied album covers, artist likenesses, copyrighted characters, existing music-video scenes or unrelated stock imagery.

The GIF must visually communicate the song's actual mood and lyrical subject. It must be more than an equalizer or waveform unless that visual is genuinely central to the song's meaning.

Gemini is the prompt author, not the GIF binary generator. ComfyUI must return the actual animated GIF using the configured open-source model/workflow. Record prompt_provider=gemini and provider=comfyui; never claim Gemini generated the GIF binary. Do not silently substitute a still image. Do not claim generation unless the actual file exists and passes checks. If Gemini/media generation is unavailable, record the exact per-track error/blocker and continue other independent tracks.

Follow `memory/KOALATV_MUSIC_VIDEO_BACKGROUND_STANDARD.md` as the authoritative prompt, evidence and quality contract.

## Per-entry manifest and evidence

Every entry must contain:
- Actual authorized `audio_file` and timed `lyrics_file` paths.
- `background_file`: the actual animated GIF saved under `production/music_lyric_videos/assets/`.
- `background_generation`: provider=`comfyui`, actual open-model identifier, prompt_provider=`gemini`, actual Gemini text model, generation timestamp, complete exact prompt, concise song-specific visual relevance explanation, Gemini prompt/ComfyUI job evidence references, actual frame count, SHA-256 and status=`GENERATED_AND_VERIFIED`.

The GIF must be non-empty, true GIF format, at least 640x360 and landscape 16:9-safe, contain more than one frame, have at least one second of decoded animation, and every frame must decode. The declared frame count and SHA-256 must match the actual file bytes. A text response, prompt, screenshot, URL, empty file or claimed-but-missing download is not an asset.

The responsible agent must visually inspect representative frames and confirm that the concept matches the exact song. Reject generic, unrelated, reused or poor-quality GIFs and request a corrected Gemini output. Preserve Gemini prompt response and ComfyUI job/output evidence in the structured handoff.

## Original audio and lyric timing

Every entry requires a genuine full-length original vocal recording, not an instrumental loop or procedural substitute. If a free approved provider is unavailable, mark the entry BLOCKED_NO_GENUINE_VOCAL_PROVIDER and stop; do not write fake WAVs, template lyrics or evenly spaced timing. LRC/SRT timestamps must be derived from the actual vocal audio by forced alignment or documented timing review.

## Video assembly

AION's offline FFmpeg renderer runs on GitHub-hosted Actions. For each track it must:
1. Use the actual animated GIF as a looping video input for the full authorized audio duration. Never flatten the final MP4 background to one still frame.
2. Combine that moving background with the exact authorized audio and timestamped LRC/SRT lyrics.
3. Display verified artist, title, chart name, rank and chart week as video metadata/overlay, plus visible `© KoalaTV 2026`.
4. Keep lyrics readable with safe margins and contrast; preserve the authorized lyric text and timing.
5. Export 1920x1080, 16:9 H.264/AAC MP4 at 30 fps.
6. Run FFprobe stream/duration/dimension checks, full FFmpeg decode, lyric timing checks, audio-video sync checks and frame-sample QA.
7. Record exact GIF/audio/lyrics/metadata/MP4 hashes and the QA report for the exact output.

No Clipchamp or interactive phone editing is required. The GitHub-hosted FFmpeg renderer is the offline assembly tool; Gemini supplies the free song-specific visual prompt; ComfyUI supplies the animated GIF background.

## Rights and release gates

Production preparation, media acquisition, GIF generation and technical QA are tracked separately from release authorization. Do not interpret NOT_ASSESSED or missing records as a copyright denial. Do not publish or upload until original-work ownership, actual provider terms, any third-party assets used, and all independent review/QA requirements are affirmatively verified for the intended territory, term, monetization and YouTube use. If only original AION-created music, vocals, lyrics and visuals are used, do not request licences for chart recordings, chart lyrics or commercial compositions that were not used.

Publisher must verify all required independent hash-bound approvals against the exact MP4 and metadata, then upload through the authorized YouTube API and record a genuine YouTube video ID plus read-back visibility/status. A local MP4, workflow success, agent completion or upload attempt is not an upload receipt.

## Status discipline

Report chart research, audio acquisition, lyrics/timing, Gemini GIF generation, visual relevance QA, rights verification, rendering, independent review, upload and public visibility as separate states. Never report a GIF/video/upload as complete without its actual file or external read-back evidence.

**NO GIF, NO VISUAL-ASSET SUCCESS. NO MP4, NO VIDEO SUCCESS. NO VERIFIED YOUTUBE READ-BACK, NO UPLOAD SUCCESS.**


## Free-only generation configuration

The GitHub render workflow reads `GEMINI_API_KEY` from a Google AI Studio free-tier project and uses `gemini-2.5-flash` for prompt writing only. The actual GIF is produced by a reachable ComfyUI server using an open-source model. Required settings are `AION_COMFYUI_URL`, `AION_COMFYUI_MODEL_ID`, and `AION_COMFYUI_WORKFLOW_JSON_B64` (API-format workflow with prompt placeholders and an animated GIF output node). No paid image/video model, paid endpoint, billing activation or paid fallback is allowed. If the free Gemini quota or ComfyUI configuration is unavailable, report the exact blocker and do not mark the background generated.
