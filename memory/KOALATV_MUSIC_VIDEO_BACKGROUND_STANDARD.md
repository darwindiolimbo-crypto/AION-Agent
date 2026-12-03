# KoalaTV Music Lyric Video Background Standard

**Mandatory production memory:** every chart entry receives its own original animated GIF background, and the final MP4 is assembled offline by FFmpeg.

## Free-only generation contract

- Gemini is used through the free-tier text API to write a distinct, song-specific visual prompt and explain its relevance. Default model: `gemini-2.5-flash`; use only a Google AI Studio free-tier project. Do not enable billing, use paid-tier endpoints, or retry through paid models. If the free quota is exhausted, record the exact 429/quota blocker and stop that entry.
- The actual animated GIF is generated with ComfyUI and locally/self-hosted open-source image/video models. The required workflow is supplied in API-format JSON through `AION_COMFYUI_WORKFLOW_JSON_B64`; `AION_COMFYUI_URL` identifies the reachable ComfyUI server and `AION_COMFYUI_MODEL_ID` records the exact installed open model.
- ComfyUI output is labelled `provider: comfyui`; Gemini's contribution is separately recorded as `prompt_provider: gemini`. Never claim Gemini generated the GIF binary. Never silently call a paid Gemini image/video model or substitute a paid hosted generator.
- If the free Gemini API, ComfyUI endpoint, open model, or GIF output node is unavailable, record the exact blocker. Do not create placeholder files or report generation success.

## Per-song creative brief

For each track, Gemini receives verified artist/title, chart, territory, rank, chart week and official chart source. Use verified genre, mood, lyrical themes and tempo only when independently supported; otherwise label them unknown and do not invent lyric meaning. The prompt must request a distinct, original seamless animated 16:9 landscape scene, at least 640x360, with a quiet lyric-safe centre, coherent motion and loop transition, no embedded text/logos/watermarks, no copied album art, artist likeness, existing music-video scene, copyrighted character or unrelated stock media.

## Required manifest provenance

Each entry stores the actual GIF path and:
- `provider: comfyui`, exact `model` identifier and `generated_at`;
- `prompt_provider: gemini`, exact `prompt_model`, complete prompt and visual relevance;
- response/evidence JSON path, frame count, SHA-256 and `GENERATED_AND_VERIFIED` status.

The evidence JSON stores the ComfyUI prompt/job ID, actual model identifier, dimensions, duration, exact GIF hash and Gemini prompt evidence. Verify the file bytes, GIF format, all frames decode, more than one frame, minimum 640x360, landscape ratio 1.6–1.9 and at least one second of animation. The final FFmpeg render must use the moving GIF as its background, not a flattened still.

## Production and release gates

The offline FFmpeg renderer combines the exact authorized audio, timed LRC/SRT lyrics, verified chart metadata and `© KoalaTV 2026` watermark. Every output needs full FFprobe/FFmpeg decode, dimensions, duration, AV-sync, lyric timing and hash checks. No GIF means no visual-asset success. No non-empty QA-passed MP4 means no video success. No genuine YouTube API read-back receipt means no upload success.

Rights remain independent hard gates: a generated background does not grant master, composition, lyric/synchronization or artwork permissions. `NOT_ASSESSED` is pending evidence, not a denial. Do not publish without affirmative, exact-file rights and release approvals. Never fabricate assets, prompts, hashes, reviews, MP4s or YouTube receipts.

## Audio integrity and vocal synchronization hard gates

- Decode the complete source audio with FFmpeg before rendering. Reject any clipped samples, sample peak above -1.0 dBFS, RMS below -28 dBFS or above -7 dBFS, absolute DC offset above 0.01, or unexplained silence lasting 2.5 seconds or longer. Record the measured metrics in the per-video render report.
- Objective measurements are not a substitute for listening. Require a separate human listening approval bound to the exact source-audio SHA-256, with reviewer, timestamp, notes, and explicit `distortion_free: true` and `clipping_free: true`. A missing or stale approval blocks the track.
- Lyric timing must be validated cue by cue against the actual vocal. Alignment evidence must bind the exact audio and LRC SHA-256 values and contain exactly one cue record per LRC line, with matching lyric text, start/end timestamps and a start-time difference no greater than 0.35 seconds.
- Forced-alignment cues must include an exact alignment model and confidence of at least 0.80 for every cue. Human-reviewed alignment evidence must identify the reviewer, timestamp and review notes. A top-level `status: VERIFIED` without per-cue evidence is invalid.
- Never use evenly spaced timestamps, template timing, instrumental-only waveform timing, or inferred timing as proof of vocal synchronization. Any mismatch, missing cue, low-confidence cue, clipped audio, or audible distortion blocks rendering/release. Keep YouTube publishing disabled until these gates pass.

## Free workflow configuration

The weekly GitHub Actions workflow uses:
- `GEMINI_API_KEY`: key from a free-tier Google AI Studio project with billing disabled;
- `AION_GEMINI_FREE_MODEL`: defaults to `gemini-2.5-flash`;
- `AION_COMFYUI_URL`: reachable self-hosted ComfyUI API endpoint;
- `AION_COMFYUI_MODEL_ID`: exact installed open model identifier;
- `AION_COMFYUI_WORKFLOW_JSON_B64`: base64-encoded ComfyUI API workflow with `{{PROMPT}}` and `{{NEGATIVE_PROMPT}}` placeholders and an animated GIF output node.

No paid API or billing fallback is permitted. If any required free backend setting is missing, the workflow must report `FREE_BACKGROUND_GENERATION_NOT_CONFIGURED` and must not mark GIF generation complete. The manifest validator must reject any non-ComfyUI GIF provider, missing Gemini prompt provenance, mismatched song/evidence binding, duplicate asset path or duplicate GIF SHA-256 across entries.
