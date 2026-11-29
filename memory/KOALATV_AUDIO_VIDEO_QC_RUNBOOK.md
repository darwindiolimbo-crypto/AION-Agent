# KoalaTV Audio/Video Quality-Control Runbook

Status: mandatory release procedure
Owner policy: free-first; never upload a failed or uninspected render.
Applies to: every KoalaTV animation, long-form export, Shorts export, trailer and lyric video.

## 1. Non-negotiable workflow

1. Read `memory/KOALATV_AUTONOMOUS_OPERATING_POLICY.md` and the active task. Retrieve the approved character, series theme, objective/lesson and continuity references BEFORE writing any prompt.
2. Build a story and shot plan. Do not generate disconnected scenes. The Story Editor must approve the written story before generation.
3. Generate video and audio as separate, clearly named assets/stems. Keep dialogue/narration, music and sound effects separate until the final mix. Do not stack already-mixed audio repeatedly.
4. Render a review candidate. Do not upload, schedule, publish, or hand it to Publisher.
5. Run automated technical QC on the exact encoded candidate. Then watch every frame and listen to the complete candidate. Inspect representative frames at the beginning, middle, end and every scene transition.
6. If any test fails, mark the candidate REJECTED, record the defect, fix the source, rerender and rerun every test. Never patch a bad final file in place and keep its old approval/hash.
7. Four independent reviewers approve the exact final MP4, thumbnail and metadata hashes. Story Editor and Child Safety Reviewer must watch/listen to the full file.
8. Publisher rechecks hashes and all evidence immediately before upload. Only then may upload proceed.

## 2. Audio mix targets and safeguards

These are project QC targets, not permission to alter source rights:
- PCM working audio: 48,000 Hz, stereo where the content is stereo; preserve mono narration as mono until mixing.
- Final YouTube mix target: -16 LUFS integrated for stereo or -19 LUFS for mono, tolerance ±1 LU; true peak no higher than -1.5 dBTP.
- No clipped samples, crackling, digital distortion, dropouts, unexplained silence, abrupt cuts or missing cues.
- Dialogue/narration must remain intelligible above music and effects. Duck music under speech; never solve masking by simply raising the master gain.
- Keep headroom while mixing. Do not normalize each stem independently to 0 dBFS. Do not apply aggressive compression, denoising, pitch correction or time stretching without listening to the result.
- Sound effects must match the visible action and timing. Use original or properly licensed music, voice and effects.
- Listen on headphones and a phone speaker. Meter readings cannot replace listening.

## 3. Recommended final encode

Mix to a clean 48 kHz WAV first. Then encode the final candidate:

```bash
ffmpeg -hide_banner -y -i video_without_final_audio.mp4 -i final_mix_48k.wav \
  -map 0:v:0 -map 1:a:0 -c:v libx264 -preset medium -crf 18 \
  -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -ar 48000 \
  -af "aresample=48000:async=1:first_pts=0" -movflags +faststart \
  candidate.mp4
```

Use the project's intended frame rate if it is not 30 fps. Do not force 30 fps when it would create judder or duplicate frames. Keep the exact required aspect ratio: 16:9 for landscape and 9:16 for Shorts. Do not stretch the picture; use deliberate crop/fit/blurred-background composition.

For a clean stereo mix that already has headroom, a final loudness pass can use:
```bash
ffmpeg -i mix_pre_master.wav -af \
"loudnorm=I=-16:TP=-1.5:LRA=11:print_format=summary" \
-ar 48000 -c:a pcm_s24le mix_master.wav
```
For mono narration-only content, use `I=-19`. If the measured input needs a true two-pass loudness correction, collect first-pass measurements and feed those exact measured values to the second pass; do not invent measured_I, measured_TP, measured_LRA or measured_thresh. Re-listen after mastering.

## 4. Exact candidate diagnostics (run for EACH rendition)

Set the file path, then run:
```bash
VIDEO="path/to/candidate.mp4"
test -s "$VIDEO" || { echo "FAIL: missing/empty file"; exit 1; }
ffprobe -v error -show_entries \
  format=duration,size:stream=index,codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels,channel_layout,start_time,duration \
  -of json "$VIDEO"
ffmpeg -v error -i "$VIDEO" -f null - || { echo "FAIL: decode error"; exit 1; }
ffmpeg -hide_banner -i "$VIDEO" -map 0:a:0 -af \
  "ebur128=peak=true,astats=metadata=1:reset=0" -f null - 2> audio_metrics.txt
ffmpeg -hide_banner -i "$VIDEO" -vf \
  "blackdetect=d=0.10:pix_th=0.10,freezedetect=n=-50dB:d=1.0" \
  -an -f null - 2> video_anomalies.txt
```
Inspect `audio_metrics.txt` for integrated loudness, loudness range, true peak, sample peak, clipping and silence. Inspect `video_anomalies.txt`; investigate every black/frozen segment rather than automatically assuming it is an error. Compare expected duration, frame rate, dimensions and aspect ratio to the task specification.

For audio-only listening diagnostics:
```bash
ffmpeg -hide_banner -i "$VIDEO" -map 0:a:0 -c:a pcm_s16le qc_listen.wav
```
Listen to the entire `qc_listen.wav` and the actual encoded MP4. Never approve from meters alone.

## 5. A/V sync and duration checks

Run the repository validator on the exact output file, not the source:
```bash
python - <<'PY'
from pathlib import Path
from modules.av_sync import inspect_av
p = Path("path/to/candidate.mp4")
print(inspect_av(p, tolerance=0.20))
PY
```
For Shorts, probe and validate the Shorts MP4 itself. Do not validate the landscape source in place of the Shorts export. Validate every scene clip and final joined file. If stream start offset or audio/video duration delta exceeds 0.20 seconds, reject and repair. Check sync by listening/watching action-to-sound events as well.

## 6. Visual inspection

Extract a contact sheet or representative frames:
```bash
mkdir -p qc_frames
ffmpeg -i "$VIDEO" -vf "fps=1/2,scale=640:-1" qc_frames/frame_%03d.jpg
```
Also inspect the first frame, last frame, every cut/transition and any frame flagged by the visual reviewer. Check for blur, tearing, warping, malformed character/props, flicker, frozen/repeated frames, crop/stretch errors, inconsistent character identity, abrupt exposure/color shifts and compression artifacts. A contact sheet supplements, but does not replace, complete playback.

## 7. Example failure record

```json
{
  "rendition": "shorts",
  "status": "REJECTED",
  "artifact_sha256": "<sha256-of-exact-candidate>",
  "audio": {
    "integrated_lufs": -8.2,
    "true_peak_dbtp": 0.4,
    "clipping": true,
    "listening_result": "audible crackle and harsh narration"
  },
  "video": {
    "resolution": "1080x1920",
    "decode_errors": 0,
    "visual_result": "koala face warps during transition"
  },
  "av_sync": {
    "duration_delta_seconds": 0.34,
    "passed": false
  },
  "defects": [
    "audio exceeds true-peak ceiling",
    "audible clipping/crackle",
    "character distortion",
    "A/V duration mismatch exceeds 0.20s"
  ],
  "action": "Fix source mix and transition, rerender, recompute hashes, repeat all QC and reviews. DO NOT UPLOAD."
}
```

The values above are an illustrative failure example, not measurements from an actual KoalaTV file.

## 8. Required code-level implementation

AION Developer/Repair must implement and test:
- A single shared QC module called by all animation, Shorts and music render paths.
- Separate dialogue, music and SFX stems with controlled mix/ducking and a measured final master.
- Loudness/true-peak/clipping checks plus decode, stream, frame-rate, dimensions, duration and A/V checks on every final rendition.
- Actual Shorts-output validation after crop/scale/encode.
- A mandatory full-file playback/visual-review evidence record; automated checks alone cannot set human/listening approval to passed.
- Hash-bound review records invalidated on any file, thumbnail or metadata change.
- Publisher fail-closed behavior when any evidence is missing, failed, stale or mismatched.
- Regression fixtures with intentionally clipped audio, silent audio, missing audio stream, corrupt video, duration mismatch, wrong aspect ratio and a clean passing file.

Never claim a video was watched, listened to, approved, rendered, uploaded or verified unless the evidence actually exists. No paid services or charges without explicit owner approval.
