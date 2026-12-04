# KoalaTV Music Lyric Video Background Standard

**Mandatory:** every chart entry requires one distinct, song-specific still JPG created with the free Gemini Apps image generator (Nano Banana). No GIF output or animation stage.

## Gemini Apps-only visual workflow

- Open Gemini Apps and use its built-in Images feature. Do not call the Gemini image API, require an API key, enable billing or use a paid image service.
- Generate a single original landscape image whose scene clearly relates to the exact song title and theme. The prompt must name the exact song title and describe the relevant visual metaphor, setting, mood and composition.
- Download the JPG from Gemini Apps to the owner's Android phone. If free quota is unavailable, record `BLOCKED_GEMINI_APPS_QUOTA`; do not switch image providers or fabricate an image.
- Do not use stock images, copied album art, artist likenesses, music-video scenes, copyrighted characters, logos, text overlays, Pillow drawings, procedural substitutes, GIFs, ComfyUI or another image backend.
- A prompt or Gemini text response is not an image asset. The actual downloaded JPG bytes must be present and verified.

## Registration and evidence

Use `scripts/register_gemini_song_jpg.py` for each chart entry. It accepts the downloaded JPG, exact prompt text file, territory/rank and a short explanation of title/theme relevance. It verifies JPEG encoding, minimum 1280x720 landscape dimensions, exact song title in the prompt, copies the image into `production/music_lyric_videos/assets/gemini_jpg/`, computes SHA-256, writes track-bound evidence and updates only that manifest entry. It refuses to overwrite existing files.

Each manifest entry records:
- `background_file`: unique JPG path under the assets directory;
- `background_generation.provider: gemini_image` and model label `Gemini Apps Nano Banana`;
- exact prompt, generation timestamp and visual relevance explanation;
- evidence JSON path, track identity, image dimensions and SHA-256;
- owner attestation that the image was downloaded from Gemini Apps.

The evidence is an owner-supplied source attestation, not a Google-signed generation receipt. Review the actual image before approving it. Every song must have distinct JPG bytes and a unique visual composition. The validator rejects missing, invalid, undersized, duplicate or hash-mismatched images.

## Phone-only FFmpeg production

All production assets remain under `production/music_lyric_videos/assets/` in the existing AION repository. Android Termux runs FFmpeg and FFprobe. Do not use GitHub-hosted runners for media rendering. No PC, GPU VPS, GIF stage or online editor is required.

The renderer combines the exact authorized full-length MP3, licensed audio-aligned LRC/SRT, song-specific Gemini JPG, verified metadata and `© KoalaTV 2026` watermark. FFmpeg loops only the still image for the duration of the MP3. It must never loop, stretch, synthesize or otherwise alter the audio. Require full decode, dimensions, duration, AV sync, lyric timing, audio integrity and SHA-256 checks. No JPG means no visual success. No non-empty QA-passed MP4 means no video success. No genuine YouTube API receipt plus visibility read-back means no upload success.

## Rights and audio gates

A generated background does not grant master, composition, lyric/synchronization or artwork permissions. Use MP3 and lyrics only when the exact source terms or written permissions authorize the intended downloading, reproduction, synchronization, monetization, territories and YouTube publication. Never rip streaming audio or scrape/republish copyrighted lyrics without permission.

Decode the complete source MP3 with FFmpeg before rendering. Reject clipped samples, sample peak above -1.0 dBFS, RMS outside -28 to -7 dBFS, absolute DC offset above 0.01, or unexplained silence lasting 2.5 seconds or longer. Require human listening approval bound to the exact source-audio SHA-256, with reviewer, timestamp, notes, `distortion_free: true` and `clipping_free: true`.

Lyric timing must be checked cue by cue against the actual vocal. Alignment evidence binds exact audio and LRC SHA-256 values and contains one cue record per LRC line, matching lyric text and start/end timestamps; start-time difference must not exceed 0.35 seconds. Forced alignment records its model and confidence >=0.80 for every cue. Never use evenly spaced timestamps or inferred timing as proof of vocal synchronization.
