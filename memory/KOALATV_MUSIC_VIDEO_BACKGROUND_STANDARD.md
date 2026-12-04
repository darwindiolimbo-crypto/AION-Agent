# KoalaTV Music Lyric Video Background Standard

**Mandatory:** every chart entry requires a distinct, song-specific animated GIF made from actual Gemini image output and assembled with FFmpeg in Android Termux.

## Gemini-only visual workflow

- Use the existing Gemini connection and existing credential. Do not add ComfyUI, ACE-Step, another image/video backend, GPU host, separate computer, server, or new infrastructure.
- Gemini must return actual image bytes or a real frame sequence. A text prompt or JSON description is not an image asset.
- Do not invoke a paid Gemini image-generation model unless free access is verified or the owner explicitly authorizes the cost. Do not enable billing or fall back to a paid model. If authorized image output is unavailable, mark `BLOCKED_GEMINI_IMAGE_OUTPUT`; do not create a fake GIF.
- FFmpeg in Termux assembles Gemini image/frame output into a unique animated GIF. Do not use stock images, copied album art, artist likenesses, existing music-video scenes, copyrighted characters, Pillow drawings or procedural substitutes.

## Per-song brief and evidence

Gemini receives verified artist/title, chart, territory, rank, chart week and official chart source. It must create an original visual with a lyric-safe centre, no embedded text/logos/watermarks, and a distinct visual identity for every track. Unknown genre, mood or lyrical themes remain unknown.

Each manifest entry records:
- `provider: gemini`, exact image model, request ID, timestamp and response evidence;
- source image/frame paths and SHA-256 values;
- `gif_assembly_provider: ffmpeg_termux`, exact FFmpeg command/version;
- GIF path, frame count, dimensions, duration, SHA-256 and `GENERATED_AND_VERIFIED` status.

The evidence JSON must bind the exact territory, rank, artist, title and chart week. Verify every GIF frame decodes, more than one frame exists, duration is nonzero, resolution is at least 640x360 and aspect ratio is landscape 16:9-safe. The final MP4 must use the animated GIF, not a flattened still.

## Phone-only production

All production assets remain under `production/music_lyric_videos/assets/` in the existing AION repository. Android Termux runs FFmpeg and FFprobe. Do not use GitHub-hosted runners for media rendering. No PC, GPU VPS, ComfyUI server, ACE-Step or online editor is required.

The renderer combines the exact authorized MP3, audio-aligned LRC/SRT, song-specific GIF, verified metadata and `© KoalaTV 2026` watermark. Require full decode, dimensions, duration, AV sync, lyric timing, audio integrity and SHA-256 checks. No GIF means no visual success. No non-empty QA-passed MP4 means no video success. No genuine YouTube API receipt plus visibility read-back means no upload success.

## Rights and audio gates

Rights remain independent hard gates. A generated background does not grant master, composition, lyric/synchronization or artwork permissions. Never fabricate assets, prompts, hashes, reviews, MP4s or YouTube receipts.

Decode the complete source audio with FFmpeg before rendering. Reject clipped samples, sample peak above -1.0 dBFS, RMS outside -28 to -7 dBFS, absolute DC offset above 0.01, or unexplained silence lasting 2.5 seconds or longer. Require human listening approval bound to the exact source-audio SHA-256, with reviewer, timestamp, notes, `distortion_free: true` and `clipping_free: true`.

Lyric timing must be checked cue by cue against the actual vocal. Alignment evidence binds exact audio and LRC SHA-256 values and contains one cue record per LRC line, matching lyric text and start/end timestamps; start-time difference must not exceed 0.35 seconds. Forced alignment records its model and confidence >=0.80 for every cue. Never use evenly spaced timestamps or inferred timing as proof of vocal synchronization.
