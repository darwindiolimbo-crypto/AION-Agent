# Task #4 — Owner Directive Reset (2026-12-04)

**Purpose:** Correct the task interpretation after the previous Gemini specialist cycle followed superseded instructions.

## Authoritative owner workflow

1. Verify the exact current official Billboard Philippines Hot 100 Top 10 and Billboard Global 200 Top 10 chart entries and source URLs.
2. For each exact chart recording, find a lawful direct MP3 download and independently verify written permission for download, reproduction, synchronization, YouTube publication and monetization in the intended territories. A free/public file is not a licence.
3. Download only after permission is verified. Verify exact artist/title/version, full duration, codec and file integrity with FFprobe; calculate SHA-256 and preserve source/permission evidence.
4. Obtain lyric text only from a source with reproduction/synchronization permission. Use Gemini to align every lyric cue against the vocals in the exact MP3 and produce complete LRC/SRT with cue-level evidence bound to the MP3 and lyric hashes. Never invent or evenly space timestamps.
5. Create one unique song-specific 16:9 still JPG per track with free Gemini Apps (Nano Banana). AION prepares the prompt and automatically imports/registers the image saved to Android Downloads using `scripts/aion_gemini_jpg_handoff.py`.
6. Render the complete unchanged MP3, verified LRC/SRT and matching JPG as a 1920x1080 16:9 MP4 with FFmpeg/FFprobe in Termux on the owner's Android phone. Verify full decode, duration, audio integrity, vocal/lyric synchronization, image relevance and hashes.
7. Obtain four independent reviews of the exact hash-bound release: SEO metadata, editorial/lyric-video coherence, audience/release-package fit, and platform safety/suitability.
8. Publisher uploads only after rights, assets, technical QA, all four reviews, owner authorization and YouTube preflight pass. Account Manager verifies actual video ID, channel, visibility and playback.

## Explicitly superseded instructions

The following instructions in old reports, handoffs or Gemini-generated plans are invalid and must not be reused:
- Generate KoalaTV-original music/audio, synthesize vocals, create procedural audio, use oscillator WAVs or loops.
- Use ComfyUI, animated GIF backgrounds, GIF conversion or a GIF animator.
- Dispatch nonexistent helper agents such as `audio_master_producer`, `lyric_sync_specialist` or `comfyui_animator`.
- Treat a specialist response, prompt, checklist, plan or handoff as a downloaded file, generated image, rendered video, QA approval or upload.
- Ask the owner to manually register every JPG or supply routine assets that AION can lawfully discover and process.

## Execution boundary

GitHub Actions `cloud_worker.py` is a text-only Gemini orchestration/reporting worker. It cannot execute Termux commands, download media binaries, access Android Downloads, create a Gemini Apps image, render an MP4 or perform human listening. It must create precise per-track handoffs and a phone-side execution queue, and must not claim those actions happened. Actual media downloads/imports/renders require the AION runtime on the Android phone.

## Evidence and status contract

For every track, record separate statuses and evidence for chart verification, master rights, lyric rights, MP3 download/hash, licensed lyrics, LRC/SRT alignment, Gemini JPG/hash, MP4 render/QA, each of the four independent reviews, upload receipt and public-visibility read-back. Missing evidence is BLOCKED, never SUCCESSFUL. Do not fabricate source URLs, rights, files, timestamps, hashes, reviews or upload receipts.

**This reset supersedes all earlier Task #4 reports and agent outputs as sources of instructions. Preserve those records as historical evidence only.**
