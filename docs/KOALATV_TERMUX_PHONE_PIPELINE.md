# KoalaTV phone-only production

All KoalaTV Top 10 production is coordinated by AION agents and Gemini, with final video assembly on the owner's Android phone in Termux.

## Required stages

1. `music_chart_researcher` verifies the current dated Philippines Top 10 and Billboard Global 200 Top 10 chart entries.
2. `music_rights_clearance` independently verifies that each MP3 source explicitly permits downloading and the intended YouTube synchronization/publication. The downloader accepts only direct HTTPS MP3 URLs with matching evidence; it never rips streams.
3. `lyric_video_producer` obtains licensed lyric text and uses Gemini to align each line to the actual vocal recording. LRC/SRT timing must be audio-derived, never evenly spaced.
4. Gemini must return actual song-specific image bytes or frames. A prompt is not an image. FFmpeg in Termux assembles Gemini's output into a unique animated GIF. If Gemini image output is unavailable without paid access, stop at `BLOCKED_GEMINI_IMAGE_OUTPUT`; do not call paid models without explicit owner approval and do not use another backend.
5. `music_video_editor` validates the source audio and renders the complete MP3 + timed lyrics + animated GIF into a full-length MP4 using FFmpeg/FFprobe in Termux.
6. QA and rights approvals remain independent hard gates. Do not upload without exact-file approvals, a genuine YouTube API receipt and public visibility read-back.

## Termux setup

From the existing checkout:

```sh
cd ~/AI-Agent
pkg update
pkg install git python ffmpeg
python -m pip install --upgrade pip
```

Install the Python dependencies declared by the repository's existing requirements file if they are not already installed. Do not install or configure ComfyUI, ACE-Step, GPU drivers, a remote server or an online editor.

## Local rendering command

After the agents have produced all required assets and the manifest validates:

```sh
cd ~/AI-Agent
python3 scripts/koalatv_offline_top10.py --territory both
```

The renderer writes MP4s and reports under `production/music_lyric_videos/rendered_offline_top10/`. It must not be run until the authorized MP3s, licensed lyrics, verified LRC/SRT, unique Gemini-derived animated GIFs and required evidence exist.

## Sync

```sh
cd ~/AI-Agent
git status -sb
git fetch origin
git pull --ff-only origin main
git status -sb
git rev-parse --short HEAD
```

Preserve all local/runtime data and uncommitted work. Do not reset, clean, stash or overwrite local files. After production, keep the generated MP4s and evidence in the existing AION project; commit only files intended for GitHub and never commit credentials.
