# KoalaTV Weekly Top 10 Lyric-Video Workflow

## Target
Produce the actual Philippines Hot 100 Top 10 and Billboard Global 200 Top 10 recordings for the verified chart editions. Preserve chart date, rank, artist, title and official source URL. Do not replace chart songs with invented instrumentals or other original audio.

## Media acquisition
- Audio: only complete MP3 recordings from direct sources that explicitly authorize downloading, reproduction, synchronization, YouTube publication and monetization in the intended territories. Require independently verified rights evidence before downloading. Never rip streaming services, bypass DRM, use previews or guess URLs.
- Lyrics: use only a lawful lyric-text source with explicit permission for reproduction and synchronization. Do not scrape or republish copyrighted lyrics without permission.
- Timing: produce genuine LRC and SRT cues aligned to the actual vocal performance. Do not invent lyrics or evenly space timestamps. Bind timing evidence to the exact audio and lyric-text hashes.
- Artwork: one unique original 16:9 JPG per song from the free Gemini Apps image generator. AION runs `scripts/aion_gemini_jpg_handoff.py` to prepare prompts, open Gemini, watch Android Downloads, import and verify each saved image, normalize to JPG, record SHA-256 evidence and update the manifest. The owner only generates and saves each image in Gemini; no per-song registration command. No Gemini image API, paid image model, GIF, stock art, procedural image, ComfyUI or alternate image provider.

## Production
- Render on the owner's Android phone in Termux using FFmpeg/FFprobe.
- Combine the full authorized MP3, audio-aligned licensed LRC/SRT and song-specific JPG still background.
- Full-length 1920x1080, 16:9 output. Loop the still image only; never loop, stretch or synthesize audio.
- Verify full decode, source/output duration, audio integrity, clipping, loudness, silence/dropouts, AV sync, lyric timing, subtitle coverage, artwork relevance and exact hashes.
- No demos, test MP4s, placeholders or shortened clips.

## Rights and release
- Independently verify master recording, composition/lyrics and artwork permissions for the intended territory and term.
- Four distinct independent reviewers must approve the exact video/audio/LRC/SRT/JPG/thumbnail/metadata hashes.
- Require explicit owner release authorization and authenticated YouTube channel preflight.
- Upload only through the authorized Publisher; upload the approved thumbnail and verify the API receipt, channel ID, visibility and public URL by read-back.
- An attempted API call is not an upload receipt. An upload receipt without public visibility verification is not a verified public release.
- Never auto-delete, reupload, or bypass a failed release gate.

## Agent ownership
- `music_chart_researcher`: official dated chart research.
- `music_rights_clearance`: independent rights and source verification.
- `music_producer`: authorized full-track MP3 source intake only; no audio generation.
- `lyric_video_producer`: coordinate licensed lyrics, timing evidence and complete asset handoffs.
- `music_video_editor`: FFmpeg Termux rendering and technical QA.
- `youtube_publisher`: preflight, authorized upload, thumbnail upload and API receipts.
- `youtube_account_manager`: independent channel, visibility and playback read-back.
