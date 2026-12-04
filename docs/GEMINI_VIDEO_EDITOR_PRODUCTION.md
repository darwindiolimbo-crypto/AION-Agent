# Gemini + online video editor: AION production design

Updated: 2026-12-02

## Objective

Turn AION's existing specialist reports and asset scripts into a real, auditable video-production chain. Gemini is the creative/reasoning director; a generation backend creates actual media; an editor assembles the timeline; QA checks the exported file; Publisher handles the authorized YouTube upload.

## Recommended architecture

### 1. Gemini creative director (already present)

Use the configured Gemini brain in `modules/brain/router.py` to produce structured JSON for:
- creative brief, audience, lesson/story objective and continuity constraints;
- scene list with duration, camera movement, framing, character/prop state, dialogue and sound cues;
- image/video prompts and negative prompts for each shot;
- subtitle/caption script and edit decision list;
- QC checklist and metadata draft.

Persist the exact Gemini provider/model/request receipt and prompt/response references. Do not confuse a text response with media generation.

### 2. Scene generation

Preferred free-first order:
1. A genuinely available free video-generation quota, if verified at runtime.
2. Gemini image output only when actual image bytes are returned under verified free access or explicitly owner-authorized spend. FFmpeg in Android Termux assembles Gemini output into the animated GIF and final MP4.
3. Original still artwork plus FFmpeg camera motion, parallax, transitions and timed text when no video model is available.

Google Veo generation is not a free default. The Google Gemini API pricing page currently lists Veo 3.1 with no free-tier generation price and paid per-second rates. AION must therefore block Veo API calls unless free quota is actually confirmed or the owner authorizes a spend cap. Gemini text reasoning can remain free-first and separate from Veo generation.

### 3. Online editor / timeline assembly


Gemini can return a structured JSON edit plan, which AION converts to WeVideo timeline XML using `scripts/build_wevideo_timeline.py`. Layer order is top-to-bottom; each layer's items play sequentially. Media URLs must be publicly reachable HTTPS URLs.

Example plan:
```json
{
  "layers": [
    {"items": [{"type": "text", "text": "KOALATV PRESENTS", "duration_ms": 4000, "font": "Roboto", "fontSize": 72, "color": "#ffffff"}]},
    {"items": [{"type": "video", "src": "https://media.example.com/scene-01.mp4", "duration_ms": 8000}]},
    {"items": [{"type": "audio", "src": "https://media.example.com/narration.wav", "duration_ms": 8000}]}
  ]
}
```

Convert and render:
```bash
python3 scripts/build_wevideo_timeline.py \\\n  --plan-json production/video_jobs/episode/timeline.json \\\n  --output-xml production/video_jobs/episode/timeline.xml
python3 scripts/wevideo_renderer.py \\\n  --timeline-xml production/video_jobs/episode/timeline.xml \\\n  --resolution 1080p --fps 30 \\\n  --output-dir production/wevideo_exports/episode
```

The repository currently has two different things:
- `scripts/build_clipchamp_handoff.py`: creates a Clipchamp brief, timeline CSV, asset map and thumbnail brief. It does not open Clipchamp, manipulate the editor, or export MP4.
- `scripts/music_lyric_video_pipeline.py` and the animation FFmpeg editor: can assemble and encode a real MP4 without a browser login.

For true unattended online-editor rendering, evaluate a documented timeline API. WeVideo documents a server-to-server Video Creation API: submit an XML timeline, poll a job, then retrieve a signed MP4 URL. It is a renderer API, not an online editor UI. Before enabling it, AION must verify an authorized account, current plan/pricing/quota, terms, upload limits and supported timeline operations. Do not assume it is free or available.

Clipchamp remains a supported human-browser handoff when an authenticated editor session is required. AION prepares all source assets, timed captions, timeline CSV, edit instructions and QA checklist first. It must report the exact browser-session/export dependency and cannot claim an export until the actual MP4 is returned and verified.

### 4. Automated QA and human review

For every export:
- file exists, non-empty, and SHA-256 recorded;
- ffprobe confirms codec, dimensions, frame rate, duration and audio stream;
- full decode succeeds;
- audio loudness/true peak/clipping and A/V sync are checked;
- captions/lyrics and scene timing are checked against the actual media;
- branding/watermark, thumbnail, visual continuity and rights evidence are checked;
- a human watches and listens to the complete final file where policy requires it;
- every approval binds to exact MP4, thumbnail and metadata hashes.

Any edit invalidates the affected approvals and requires fresh review.

### 5. Truthful completion and publishing

Use the stage names in `memory/AION_AUTONOMOUS_OPERATING_STANDARD.md`. Agent execution SUCCESSFUL means only that its response was recorded. Production success requires actual artifacts. Upload success requires a real YouTube API receipt; public success requires a visibility readback on the intended KoalaTV channel.

Never create placeholder files or fictional asset paths. Never use the rejected smoke-test MP4 as production. Keep chart rights as a per-song gate and continue independent songs rather than stopping the whole batch.

## WeVideo adapter usage\n\nAfter confirming an authorized API account and configuring the secret in the runner environment (never in Git), AION can render a timeline with:\n\n```bash\nexport WEVIDEO_API_SECRET='(configure securely in runner environment)'\npython3 scripts/wevideo_renderer.py \\\n  --timeline-xml production/video_jobs/episode/timeline.xml \\\n  --resolution 1080p --fps 30 \\\n  --output-dir production/wevideo_exports/episode\n```\n\nThe adapter returns `RENDERED_UNVERIFIED`; technical QC and complete human playback/listening review are still mandatory.\n\n## Current verified implementation boundary

- Gemini reasoning adapter exists in `modules/brain/router.py`.
- KoalaTV music-video assets are Gemini-derived; FFmpeg renders locally in Termux. No external media-generation backend is used.
- FFmpeg render/assembly exists in the music and animation pipelines.
- Clipchamp handoff package builder exists, but browser editing/export is not automated.
- The WeVideo renderer adapter is implemented, but no WeVideo credentials, plan, account permission, or free quota are confirmed in this repository.
- No Veo generation quota is confirmed; the published Gemini API pricing page currently lists Veo generation as paid with no free tier.

## Sources

- Google Gemini API pricing: https://ai.google.dev/gemini-api/docs/pricing
- WeVideo programmatic Video Creation API: https://www.wevideo.com/documentation/docs/guides/video-creation
- Clipchamp editor: https://app.clipchamp.com/
