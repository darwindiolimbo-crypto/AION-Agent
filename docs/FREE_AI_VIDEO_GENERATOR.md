# Free AI video generation in AION

AION now has an adapter for **ComfyUI + open-weight video models**. The adapter itself is free and does not call a paid generation API. You run ComfyUI on a computer/GPU you control, select a model whose licence permits your intended use, export its workflow in **API format**, and let AION submit prompts and collect the generated MP4/GIF.

## What is free—and what is not

- ComfyUI and supported open-weight models can be used without a per-video API fee.
- Generation still needs suitable GPU hardware, storage, electricity and model downloads. AION's hosted GitHub Actions Ubuntu runner is CPU-only; it is not a free hosted GPU.
- The user's Android/Termux device is not assumed to have enough GPU memory for video diffusion. Run ComfyUI on a compatible GPU host and expose its API only through a trusted private network or authenticated tunnel.
- Check the exact model and asset licences before commercial YouTube use. “Open weights” does not automatically mean every output or training-data use is rights-cleared.

## Connect ComfyUI

1. Install ComfyUI on a GPU computer and install a video workflow/model supported by that ComfyUI version (for example, a Wan-family or LTX workflow).
2. In ComfyUI, export the workflow using **Save (API Format)**. Keep the exported JSON private if it contains local paths or custom node details.
3. In the workflow JSON, put `{{PROMPT}}` in the positive text encoder and optionally `{{NEGATIVE_PROMPT}}` in the negative text encoder.
4. Make sure the workflow ends with a video output node (for example, VHS Video Combine) that writes an MP4/GIF to ComfyUI's output directory.
5. Set `AION_COMFYUI_URL` to the ComfyUI server base URL. Do not expose an unauthenticated ComfyUI port to the public internet.

## Generate from AION

```bash
export AION_COMFYUI_URL="http://127.0.0.1:8188"
python3 scripts/ai_video_generator.py \
  --workflow /path/to/comfyui_api_workflow.json \
  --prompt "A cinematic slow dolly through a neon-lit rainy city street, reflections moving across wet pavement" \
  --negative-prompt "text, logos, flicker, warped geometry, abrupt camera movement" \
  --output-dir production/ai_video/generated/city_scene
```

AION submits the API-format workflow to `/prompt`, polls `/history/{prompt_id}`, downloads generated media from `/view`, and writes `aion_video_generation.json`. It fails closed if the workflow does not contain the prompt placeholder or returns no video output.

## Current boundary

This is an AI **visual asset generator**, not a chart-music rights bypass. It may generate original background footage for a lyric video, but it cannot create permission to use a copyrighted master recording, lyrics, composition or third-party artwork. It also does not itself publish to YouTube. Use AION's separate rights-cleared FFmpeg renderer and Publisher workflow for those stages.
