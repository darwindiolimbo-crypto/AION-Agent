# KoalaTV weekly music-video background standard

- One unique, original, song-specific still JPG per chart entry.
- The scene must clearly relate to the exact song title and emotional theme.
- Create the image only with the free Gemini Apps image generator (Nano Banana). Do not call the Gemini image API, enable billing, use GIF, stock art, Pillow/procedural drawings, ComfyUI or another image provider.
- AION runs `scripts/aion_gemini_jpg_handoff.py`: it prepares the exact prompt, opens Gemini Apps, watches Android Downloads, imports the saved image, validates 16:9 dimensions, normalizes to JPEG, calculates SHA-256, writes track-bound evidence and updates the manifest automatically.
- The owner only generates and saves each image in Gemini. Do not ask the owner to run per-track registration commands.
- A prompt or Gemini text response is not an image asset. The actual downloaded image bytes must be present and verified.
- If Gemini Apps free quota is unavailable, record `BLOCKED_GEMINI_APPS_QUOTA`; do not switch image providers or fabricate an image.
- Never reuse one JPG across multiple songs. AION validates unique file hashes and exact track binding before rendering.
- FFmpeg loops the still JPG only for the complete MP3 duration; audio is never looped or stretched.
