# KoalaTV phone-only production

All KoalaTV Top 10 production is coordinated by AION agents and Gemini, with final video assembly on the owner's Android phone in Termux.

## Required stages

1. `music_chart_researcher` verifies the current dated Philippines Top 10 and Billboard Global 200 Top 10 chart entries.
2. `music_rights_clearance` independently verifies that each MP3 source explicitly permits downloading and the intended YouTube synchronization/publication. The downloader accepts only direct HTTPS MP3 URLs with matching evidence; it never rips streams.
3. `lyric_video_producer` obtains licensed lyric text and uses Gemini to align each line to the actual vocal recording. LRC/SRT timing must be audio-derived, never evenly spaced.
4. SAMPLE GATE FIRST: before any batch, run `python scripts/generate_gemini_sample_gif.py`. This makes one Gemini image for the Wham! "Last Christmas" visual mood reference (no lyrics or audio), then FFmpeg in Termux creates a 6-second animated GIF. Inspect the actual GIF and receipt in `production/music_lyric_videos/sample_gif/`. Stop all batch image/GIF generation until the owner approves the sample. Gemini image generation is authorized for this one sample and song-specific images after sample approval only; do not use another image backend.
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

Install the Python dependencies declared by the repository's existing requirements file if they are not already installed. Do not install or configure GPU drivers, a remote server or an online editor.

## One-sample Gemini image + FFmpeg GIF command\n\nSet the Gemini API key in the Termux session without pasting it into chat or committing it:\n\n```sh\nexport GEMINI_API_KEY='YOUR_GEMINI_API_KEY'\npython scripts/generate_gemini_sample_gif.py\n```\n\nThe script saves the original Gemini PNG, prompt, animated GIF and a hash/FFprobe receipt under `production/music_lyric_videos/sample_gif/`. It requires `pkg install ffmpeg`. It fails closed if Gemini returns text but no actual image bytes. It creates no audio and no MP4.\n\n## Local rendering command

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
