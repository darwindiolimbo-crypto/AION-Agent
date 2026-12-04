# KoalaTV phone-only production

AION coordinates the Philippines Top 10 and Billboard Global 200 Top 10 lyric-video pipeline. All final video assembly runs locally on the owner's Android phone in Termux.

## Gemini Apps JPG handoff — no per-image commands

Free Gemini Apps does not expose a supported public image-generation API for AION. AION therefore uses a phone-side handoff: it prepares the exact song-specific prompt, copies it to the Android clipboard, opens Gemini, watches the Android Downloads folder, imports the newly saved image, converts it to JPG if needed, verifies it, records evidence, updates the correct manifest row and advances to the next song. The owner only needs to generate and save each image in Gemini; no manual registration command or API key is required.

One-time Android setup:

```sh
cd ~/AI-Agent
termux-setup-storage
pkg install python ffmpeg termux-api
```

Install the Termux:API Android companion app from the same trusted source as Termux if clipboard integration is wanted. The handoff still works without clipboard integration; it prints the prompt in the terminal.

Start AION's sequential Gemini handoff:

```sh
cd ~/AI-Agent
python scripts/aion_gemini_jpg_handoff.py --territory both
```

For each missing image AION:
1. Selects the next chart entry and writes a title/theme-specific 16:9 prompt.
2. Copies the prompt and opens Gemini Apps.
3. Waits for a newly saved image in `/storage/emulated/0/Download`.
4. Validates the image dimensions and format, normalizes it to a high-quality JPG, hashes it, creates track-bound evidence and updates the manifest automatically.
5. Advances to the next missing chart entry.

In Gemini, create the image from the copied prompt and use Save/Download. Do not download unrelated images while the watcher is waiting. Keep the Termux process running until the handoff finishes or is stopped with Ctrl+C. If Gemini's free image quota is exhausted, stop; do not switch to a paid API or another image provider. The owner attestation is recorded as provenance; it is not a Google-signed receipt.

## Required production assets for every song

1. **Gemini JPG:** One original title/theme-related still image from free Gemini Apps, imported by the handoff above.
2. **Full-length MP3:** A direct source whose terms or written permission explicitly authorize downloading and intended YouTube use. Never rip YouTube/Spotify/streaming audio, bypass DRM, or use previews. If rights are absent, record BLOCKED_AUDIO_SOURCE.
3. **Lyrics:** A lawful lyric source with permission for reproduction, synchronization and YouTube use. Do not scrape or republish copyrighted lyrics without permission. Otherwise record BLOCKED_LYRICS_RIGHTS.
4. **Timestamps:** Align every licensed lyric line against the actual full MP3 vocals. Produce LRC and SRT from genuine audio alignment and review. Never invent lyrics or evenly space timestamps. Bind evidence to exact MP3 and lyric hashes.
5. **FFmpeg MP4:** Use the still JPG for the complete duration of the MP3. Overlay timestamped lyrics and render a full-length 1920x1080, 30fps MP4 with FFmpeg/FFprobe in Termux. No GIF stage.

## Render after all assets and rights are cleared

```sh
cd ~/AI-Agent
python scripts/koalatv_offline_top10.py --territory both
```

The renderer produces full-length MP4s and QA reports under `production/music_lyric_videos/rendered_offline_top10/`. FFmpeg loops only the still image for the duration of the actual MP3; it does not loop or stretch audio.

## Hard release gates

- Separate master recording, composition/lyrics and artwork permissions must be evidenced for intended territories and YouTube use.
- MP3 duration must represent the complete recording. No test clips, previews, generated audio or substitutes.
- Lyrics must be lawfully sourced and synchronized against the actual MP3; both LRC and SRT are required.
- Audio integrity, clipping/distortion, AV sync, full decode, MP4 duration, dimensions and SHA-256 must pass.
- Independent reviewers must approve exact file hashes.
- Do not upload until rights, exact-file QA, owner authorization, independent reviews and YouTube preflight pass. Preserve genuine YouTube API receipts and visibility read-back only.

## Sync

```sh
cd ~/AI-Agent
git status -sb
git fetch origin
git pull --ff-only origin main
git status -sb
git rev-parse --short HEAD
```

Preserve all local/runtime data and uncommitted work. Never reset, clean, stash or overwrite local files. Do not commit credentials or generated private media unless specifically intended.
