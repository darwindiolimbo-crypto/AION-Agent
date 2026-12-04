# KoalaTV phone-only production

AION coordinates weekly Philippines Top 10 + Billboard Global 200 Top 10 lyric videos. All final video assembly runs locally on the owner's Android phone in Termux.

## Required assets for every song

1. **Gemini JPG:** Create one original still image in the free Gemini Apps image generator. The scene must clearly relate to the exact song title and theme. Download the JPG to the phone. No Gemini image API key, paid image API, GIF, stock image, Pillow artwork, procedural art, ComfyUI or other image generator.
2. **Full-length MP3:** Research the exact chart recording on the internet. Download only from a direct source whose terms or written permission explicitly authorize downloading and the intended YouTube use. Do not rip YouTube/Spotify/streaming audio, bypass DRM, use previews, or infer permission from availability. If permission is absent, record BLOCKED_AUDIO_SOURCE.
3. **Lyrics:** Find the correct lyrics from an authorized lyric source. Permission must cover the intended reproduction/synchronization and YouTube use. Do not scrape or republish copyrighted lyrics without permission. If permission is absent, record BLOCKED_LYRICS_RIGHTS.
4. **Timestamps:** Align every licensed lyric line against the actual full MP3 vocals. Produce LRC and SRT from real audio alignment and review. Never invent lyrics or evenly space timestamps. Bind timing evidence to exact MP3 and lyric hashes.
5. **FFmpeg MP4:** Use the Gemini JPG as a still background for the complete duration of the MP3. Overlay the timestamped lyrics and render a full-length 1920x1080, 30fps MP4 with FFmpeg/FFprobe in Termux. No GIF stage.

## Gemini Apps image workflow

On Android, open https://gemini.google.com, choose Images, and prompt Gemini to create a 16:9 scene related to the exact song title and theme. Do not request artist likenesses, album covers, logos, or copied artwork. Touch and hold the generated image and save it to the device. Google's instructions: https://support.google.com/gemini/answer/14286560?co=GENIE.Platform%3DAndroid&hl=en

For each chart entry, save the exact prompt in a text file. Register the downloaded JPG against its manifest entry:

```sh
cd ~/AI-Agent
python scripts/register_gemini_song_jpg.py \
  --territory global \
  --rank 1 \
  --image /storage/emulated/0/Download/song-background.jpg \
  --prompt-file /storage/emulated/0/Download/song-prompt.txt \
  --visual-relevance "Describe how the scene reflects this exact song's title and theme."
```

Use `--territory philippines` for Philippines entries. Change the rank and filenames for each song. The helper checks JPEG encoding, minimum 1280x720 landscape dimensions, exact title in the prompt, computes SHA-256, copies the JPG into `production/music_lyric_videos/assets/gemini_jpg/`, writes track-bound evidence, and updates only that entry in `weekly_manifest.json`. It refuses to overwrite existing files. The evidence records an owner attestation that the file was downloaded from Gemini Apps; it is not an independent Google-signed provenance receipt.

## Termux setup and render

```sh
cd ~/AI-Agent
pkg update
pkg install git python ffmpeg
```

Install the repository's declared Python dependencies if they are not already present. Do not install GPU drivers, configure a remote server, or use an online video editor.

After all authorized MP3s, licensed lyrics, LRC/SRT files, Gemini JPGs and required evidence are present, render the validated slate:

```sh
cd ~/AI-Agent
python scripts/koalatv_offline_top10.py --territory both
```

The renderer produces full-length MP4s and QA reports under `production/music_lyric_videos/rendered_offline_top10/`. Each song gets a separate still JPG background. FFmpeg loops the still image only for the duration of the actual MP3; it does not loop or stretch the audio.

## Hard release gates

- Separate master recording, composition/lyrics and artwork permissions must be evidenced for the intended territories and YouTube use.
- MP3 duration must represent the complete recording. No test clips, previews, generated audio or substitutes.
- Lyrics must be lawfully sourced and synchronized against the actual MP3; both LRC and SRT are required.
- Audio integrity, clipping/distortion, AV sync, full decode, MP4 duration, dimensions and SHA-256 must pass.
- Independent reviewers must approve the exact file hashes. A model response is not an approval.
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
