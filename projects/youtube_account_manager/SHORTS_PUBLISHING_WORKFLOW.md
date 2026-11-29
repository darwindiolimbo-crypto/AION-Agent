# KoalaTV YouTube Shorts workflow

## Purpose
Publish a separate YouTube Short alongside each suitable approved full episode to reach new viewers, while retaining the full episode as the primary story.

## Production
1. The Story and Continuity Editor selects a self-contained, funny, child-safe highlight with a clear beginning and payoff.
2. The Video Editor creates a separate vertical 9:16 edit, preferably 15–60 seconds and no longer than 180 seconds. Reframe landscape footage; never stretch it.
3. Add a strong opening visual, concise captions within mobile safe areas, synchronized narration/music/SFX, and the persistent `© KoalaTV 2026` watermark.
4. Export a separate MP4 and generate its own title, description, tags and thumbnail brief. Do not reuse the full episode's approval record.

## Approval and upload
- The Short must pass SEO, Story/Continuity, Audience Growth and Child Safety reviews.
- Approval must bind the exact Short file and its exact metadata using the existing SHA-256 approval mechanism.
- Publisher uploads with `modules.departments.youtube_ops.upload_short_file(...)`. This checks the media with FFprobe and rejects non-vertical files, missing video streams, or duration over 180 seconds before using the resumable YouTube uploader.
- Set `made_for_kids` accurately; KoalaTV children's animation should use `True` unless the content is genuinely not directed to children.
- Verify the returned video ID and visibility through a read-only channel lookup before announcing or promoting the Short.

## Safety rules
- Never upload a duplicate full episode under a Shorts label.
- Never use unlicensed music, images, clips, fonts or other assets.
- Do not bypass any specialist approval or human approval gate.
- If FFprobe, OAuth permissions, approval records, or upload verification are unavailable, stop and report the blocker. Do not claim publication.
