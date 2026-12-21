# Zhipu CogVideoX-Flash in AION

AION's Roblox episode production workflow uses Zhipu BigModel's free-listed `cogvideox-flash` model for actual scene footage. This is a hosted video-generation API, not an LLM chat endpoint. The API is asynchronous: submit a generation request, poll its task ID, download the returned video, and verify it with FFprobe.

## One-time setup

1. Create an API key in the [Zhipu BigModel console](https://open.bigmodel.cn/).
2. In the AION GitHub repository, open **Settings → Secrets and variables → Actions → New repository secret**.
3. Set the secret name to exactly `ZHIPU_API_KEY` and paste only the API key value.
4. Run **Actions → Roblox Story Game — Two Daily Episodes + Full Release** only after the secret is saved.

Do not put the key in a workflow file, source file, prompt, issue, or commit. The workflow selects `AION_VIDEO_PROVIDER=zhipu`; it does not silently fall back to NVIDIA, FFmpeg slideshows, or another provider.

## What the workflow does

- Gemini remains the sole story/reasoning provider.
- CogVideoX-Flash generates four real video scenes per episode using the scene action, camera direction, setting, character lock, and expressions.
- The API's 10-second generation is trimmed to the required 7-second scene duration.
- FFprobe checks the generated clip and the edited 720p MP4; the final file is fully decoded before review.
- AION writes `cogvideox_generation_receipt.json` with task IDs, model, output paths, byte counts, and SHA-256 hashes.
- Existing child-safety, metadata, YouTube OAuth, upload, and public-visibility checks remain in place.

## Free-tier note

The current official Zhipu pricing table lists CogVideoX-Flash as free. The provider does not publish a guaranteed per-account daily quota on that pricing page; concurrency/rate limits and account eligibility can still apply. A free listing is not a promise of unlimited throughput or a commercial-use licence. Check the live console and applicable model terms before relying on it for scheduled production.

Official references:
- [CogVideoX-Flash model documentation](https://docs.bigmodel.cn/cn/guide/models/free/cogvideox-flash)
- [Official API pricing](https://docs.bigmodel.cn/cn/guide/start/pricing)
- [Asynchronous video generation](https://docs.bigmodel.cn/api-reference/模型-api/视频生成异步)
- [Async task result](https://docs.bigmodel.cn/api-reference/模型-api/查询异步结果)
