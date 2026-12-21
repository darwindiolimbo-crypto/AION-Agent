#!/usr/bin/env python3
"""Run one Roblox episode through Gemini, NVIDIA Cosmos video generation, editing, QA, and YouTube."""
from __future__ import annotations
import argparse, asyncio, array, base64, hashlib, json, math, os, re, shutil, subprocess, sys, time, wave, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from modules.brain.router import ask_with_metadata, configured
from modules.departments import youtube_ops
from modules.departments.metadata_workflow import file_digest, metadata_digest

DURATION_PER_SCENE = 7
SCENE_COUNT = 4
OUTPUT_FPS = 24
WIDTH_OUT, HEIGHT_OUT = 1280, 720
AUDIO_RATE = 24000
TOTAL_DURATION = DURATION_PER_SCENE * SCENE_COUNT
NVIDIA_ENDPOINT = os.getenv("NVIDIA_COSMOS_ENDPOINT", "").strip() or "https://ai.api.nvidia.com/v1/cosmos/nvidia/cosmos3-nano"
BANNED = re.compile(r"\b(weapon|gun|knife|blood|murder|suicide|sexual|porn|drug|alcohol|gambling)\b", re.I)
TASKS_PATH = ROOT / "data" / "tasks.json"
ALLOWED_REVIEWERS = ["seo_specialist","story_editor","child_safety_reviewer"]

def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)

def read_json(path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default

def run(args, timeout=900):
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"Command failed: {args[0]}: {(result.stderr or result.stdout)[-2400:]}")
    return result.stdout + result.stderr

def parse_object(raw, label):
    text = re.sub(r"^\s*\x60{3}(?:json)?\s*|\s*\x60{3}\s*$", "", str(raw).strip(), flags=re.I)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError(f"{label} returned no JSON object.")
    value = json.loads(text[start:end + 1])
    if not isinstance(value, dict):
        raise ValueError(f"{label} returned invalid JSON.")
    return value

def gemini_json(prompt, label):
    if not configured("gemini"):
        raise RuntimeError("GEMINI_API_KEY is not configured.")
    receipt = ask_with_metadata(prompt, provider="gemini", history=[])
    if receipt.get("provider") != "gemini":
        raise RuntimeError("A non-Gemini reasoning provider was returned.")
    return parse_object(receipt.get("text", ""), label), {"provider":"gemini","model":receipt.get("model")}

def validate_task(task_id, episode_id):
    tasks = read_json(TASKS_PATH, [])
    task = next((x for x in tasks if int(x.get("id",0) or 0) == task_id), None)
    if not task or task.get("department") != "roblox_story_game" or task.get("episode_id") != episode_id:
        raise RuntimeError("Task/episode identity does not match the active Roblox task.")
    scope = read_json(ROOT / "data" / "active_task_scope.json", {})
    allowed = {int(x) for x in scope.get("allowed_task_ids", [])}
    if task_id not in allowed or "roblox_story_game" not in scope.get("active_departments", []):
        raise RuntimeError("Task is outside active owner scope.")
    cycle_started_at = str(task.get("started_at") or task.get("updated") or "")
    try:
        cycle_start = datetime.fromisoformat(cycle_started_at.replace("Z", "+00:00"))
    except ValueError:
        raise RuntimeError("Task execution cycle has no valid started_at timestamp.")
    missing = []
    for role in task.get("assigned_agents", []):
        # This role cannot review the episode before Gemini creates it. The
        # independent production-stage reviewer below inspects the actual
        # generated story, representative rendered frames and technical QA.
        # Publisher and child-safety review require the rendered episode.
        # They must run after rendering, not block the render they depend on.
        if role in {"task_supervisor", "child_safety_reviewer", "youtube_publisher"}:
            continue
        record = task.get("agent_statuses", {}).get(role, {})
        if record.get("status") not in {"responded", "successful", "passed"}:
            missing.append(role)
            continue
        try:
            handoff_time = datetime.fromisoformat(str(record.get("updated_at", "")).replace("Z", "+00:00"))
        except ValueError:
            missing.append(role)
            continue
        if handoff_time < cycle_start:
            missing.append(role + " (stale handoff)")
    if missing:
        raise RuntimeError("Missing fresh specialist handoffs for this execution cycle: " + ", ".join(missing))
    if task.get("agent_cycle_complete") is not True:
        raise RuntimeError("Task supervisor has not completed the pre-production specialist cycle.")
    # NVIDIA Cosmos supplies all final scene footage; pixel-art assets are not a production prerequisite.
    return task

def generate_story(task, episode_id):
    prompt_path = ROOT / "production" / "roblox_story_game" / "episodes" / episode_id / "GEMINI_VIDEO_PROMPT.md"
    memory_path = ROOT / "memory" / "ROBLOX_COMEDY_EPISODE_STANDARD.md"
    if not memory_path.is_file():
        raise RuntimeError("Owner-pinned Roblox episode standard is missing.")
    owner_standard = memory_path.read_text(encoding="utf-8")
    if prompt_path.is_file():
        canonical_prompt = prompt_path.read_text(encoding="utf-8")
        prompt_source = "episode-specific canonical prompt"
    else:
        # Never silently reuse another episode's story. When the scheduled prompt
        # package is absent, Gemini creates a fresh story from this task's own brief.
        canonical_prompt = (
            "No episode-specific prompt package exists yet for " + episode_id + ". "
            "Create a completely original, harmless, funny Roblox gameplay story "
            "for recurring characters Bobby and Koko. Use this task brief as the "
            "episode-specific creative seed: " + str(task.get("description", "")).strip()
            + ". Do not reuse the plot, scene beats, dialogue, or visual gags from any "
            "previous episode. Follow the four-scene, seven-second-per-scene format."
        )
        prompt_source = "fresh Gemini story from episode task brief"

    prompt = (
        "You are Gemini, the sole creative director and prompt author for this Roblox episode. "
        "Follow the owner-pinned standard and canonical episode prompt below; these supersede every "
        "older task description, pixel-art requirement, eight-scene format, and 64/80-second format. "
        "Return ONE complete JSON object only. Exactly four scene objects with scene_number 1..4, "
        "start_seconds/end_seconds [0,7],[7,14],[14,21],[21,28]. Every scene must include camera, "
        "setting, gestures_expressions, story_action, dialogue (array; each record speaker and text), "
        "audio_cues, nvidia_positive_prompt and nvidia_negative_prompt, continuity_in and continuity_out. "
        "Each positive prompt must be a self-contained moving-action prompt suitable for CogVideoX-Flash "
        "text-to-video, and must include camera motion, environment, Bobby and Koko's locked appearance, "
        "specific action, gestures and expressions. Include all metadata fields needed for YouTube. "
        "Use optional short dialogue only; no more than 6 words per line. Use common English. "
        "No pixel-art, sprites, PNG frame sequences, still slideshows, text overlays or logos. "
        "Output keys: episode_title, logline, story_arc, character_lock, global_visual_style, "
        "audio_master_spec, scenes, negative_prompt_global, continuity_map, youtube_metadata, "
        "thumbnail_brief, made_for_kids. youtube_metadata must include title, description and at least "
        "six tags. Follow the unique story seed and creative direction in this episode-specific canonical prompt; do not reuse another episode's plot. "
        "Episode ID: " + episode_id + "\n\n"
        "OWNER-PINNED STANDARD:\n" + owner_standard + "\n\n"
        "CANONICAL GEMINI PROMPT:\n" + canonical_prompt
    )
    story, provider = gemini_json(prompt, "Four-scene Roblox episode")
    scenes = story.get("scenes")
    if not isinstance(scenes, list) or len(scenes) != 4:
        raise ValueError("Gemini must return exactly four scenes.")
    metadata = story.get("youtube_metadata") or {}
    story["title"] = str(story.get("episode_title") or metadata.get("title") or "").strip()
    story["youtube_description"] = str(metadata.get("description") or story.get("youtube_description") or "").strip()
    story["youtube_tags"] = metadata.get("tags") or story.get("youtube_tags") or []
    story["thumbnail_brief"] = str(story.get("thumbnail_brief") or metadata.get("thumbnail_brief") or "").strip()
    story["made_for_kids"] = story.get("made_for_kids") is True
    all_text = [story["title"], story["youtube_description"], str(story.get("logline", ""))]
    normalized = []
    for number, scene in enumerate(scenes, 1):
        if not isinstance(scene, dict):
            raise ValueError(f"Scene {number} is not an object.")
        scene_number = int(scene.get("scene_number", scene.get("number", 0)) or 0)
        start = float(scene.get("start_seconds", scene.get("start", -1)))
        end = float(scene.get("end_seconds", scene.get("end", -1)))
        if scene_number != number or start != (number - 1) * 7 or end != number * 7:
            raise ValueError(f"Scene {number} must use the exact {((number-1)*7)}-{number*7}s boundary.")
        for required in ("camera", "setting", "gestures_expressions", "story_action", "nvidia_positive_prompt", "nvidia_negative_prompt", "continuity_in", "continuity_out"):
            if not str(scene.get(required, "")).strip():
                raise ValueError(f"Scene {number} is missing {required}.")
        dialogue = scene.get("dialogue") or []
        if not isinstance(dialogue, list):
            raise ValueError(f"Scene {number} dialogue must be an array.")
        normalized_dialogue = []
        for item in dialogue:
            if not isinstance(item, dict):
                raise ValueError(f"Scene {number} has an invalid dialogue record.")
            text_value = str(item.get("text") or item.get("line") or "").strip()
            speaker = str(item.get("speaker") or "").strip()
            if speaker not in {"Bobby", "Koko"} or not text_value or len(text_value) > 90:
                raise ValueError(f"Scene {number} has invalid {speaker or 'unknown'} dialogue.")
            default_time = (number - 1) * 7 + (0.45 if len(normalized_dialogue) == 0 else 3.8)
            try:
                dialogue_time = float(item.get("start_seconds", item.get("timecode_seconds", default_time)))
            except (TypeError, ValueError):
                raise ValueError(f"Scene {number} dialogue has an invalid start_seconds value.")
            if not (start <= dialogue_time < end):
                raise ValueError(f"Scene {number} dialogue timestamp falls outside its 7-second segment.")
            normalized_dialogue.append({**item, "speaker": speaker, "text": text_value, "start_seconds": dialogue_time})
            all_text.append(text_value)
        scene["scene_number"] = number
        scene["start_seconds"] = start
        scene["end_seconds"] = end
        scene["dialogue"] = normalized_dialogue
        all_text.extend(str(scene.get(key, "")) for key in ("story_action", "setting", "gestures_expressions"))
        normalized.append(scene)
    story["scenes"] = normalized
    if story["made_for_kids"] is not True:
        raise ValueError("Made for Kids classification must be explicit.")
    if BANNED.search("\n".join(all_text)):
        raise ValueError("The story contains disallowed content.")
    tags = story["youtube_tags"]
    if not isinstance(tags, list) or len(tags) < 6:
        raise ValueError("YouTube metadata requires at least six tags.")
    story["youtube_tags"] = list(dict.fromkeys(str(x).strip()[:30] for x in tags if str(x).strip()))
    if len(story["youtube_tags"]) < 6:
        raise ValueError("YouTube tags are empty or duplicated.")
    if not story["title"] or len(story["title"]) > 100:
        raise ValueError("Invalid YouTube title.")
    if not story["youtube_description"] or not story["thumbnail_brief"]:
        raise ValueError("YouTube description or thumbnail brief is missing.")
    if not any(scene["dialogue"] for scene in story["scenes"]):
        raise ValueError("At least one short, timed dialogue line is required.")
    return story, provider

def nvidia_api_key():
    """Extract exactly one NVIDIA token, tolerating an accidentally pasted curl command."""
    raw = os.getenv("NVIDIA_API_KEY", "").strip()
    if not raw:
        raise RuntimeError("NVIDIA_API_KEY is missing from GitHub Actions secrets.")
    matches = list(dict.fromkeys(re.findall(r"(?<![A-Za-z0-9_-])nvapi-[A-Za-z0-9_-]{20,}(?![A-Za-z0-9_-])", raw)))
    if len(matches) != 1:
        raise RuntimeError("NVIDIA_API_KEY must contain exactly one recognizable nvapi- token; no NVIDIA request was sent.")
    return matches[0]


def nvidia_call(payload, label, timeout=2400):
    key = nvidia_api_key()
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(NVIDIA_ENDPOINT, data=body, headers={
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "AION-Agent/Roblox-Episode-Producer",
    }, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:1800]
        if error.code == 404:
            raise RuntimeError(
                "NVIDIA Cosmos 3 Nano returned plain-text HTTP 404 during " + label + " (model_mode=" + str(payload.get("model_mode")) + ") at " + NVIDIA_ENDPOINT +
                ". The endpoint path matches NVIDIA's published API, so this response is consistent "
                "with missing Public API Endpoints permission or Cosmos3-Nano model provisioning for "
                "the NVIDIA organization. Verify that NVIDIA has enabled public API inference for this "
                "organization, or set NVIDIA_COSMOS_ENDPOINT to the exact provisioned URL supplied by NVIDIA. "
                "No provider fallback was attempted. Response: " + detail
            ) from error
        if error.code in (401, 403):
            raise RuntimeError("NVIDIA authentication/authorization failed (HTTP " + str(error.code) + "): " + detail) from error
        if error.code == 429:
            raise RuntimeError("NVIDIA quota/rate limit reached (HTTP 429): " + detail) from error
        raise RuntimeError(f"NVIDIA {label} failed with HTTP {error.code}: {detail}") from error
    except Exception as error:
        raise RuntimeError(f"NVIDIA {label} request failed: {type(error).__name__}: {error}") from error
    try:
        result = json.loads(raw)
    except ValueError as error:
        raise RuntimeError(f"NVIDIA {label} returned invalid JSON.") from error
    return result


def render_zhipu_frames(story, output):
    """Generate all four real scenes with free-tier CogVideoX-Flash; never use a slideshow fallback."""
    from modules.zhipu_video import generate_clip
    if not os.getenv("ZHIPU_API_KEY", "").strip():
        raise RuntimeError("ZHIPU_API_KEY is missing; free CogVideoX-Flash production cannot start.")
    scenes_dir = output / "cogvideox_scenes"
    scenes_dir.mkdir(parents=True, exist_ok=True)
    character_lock = json.dumps(story.get("character_lock", {}), ensure_ascii=False)
    global_style = str(story.get("global_visual_style", "Polished 3D Roblox-inspired game animation."))
    clips = []
    receipts = []
    for index, scene in enumerate(story["scenes"], 1):
        prompt = (
            "Original polished 3D Roblox-inspired game animation. Keep the same two blocky avatars "
            "and exact outfits throughout. Character identity: " + character_lock + ". Visual style: "
            + global_style + ". Scene action: " + str(scene["story_action"]) + ". Setting: "
            + str(scene["setting"]) + ". Facial gestures and expressions: "
            + str(scene["gestures_expressions"]) + ". Camera: " + str(scene["camera"])
            + ". Continuous natural movement, expressive acting, playful family-friendly comedy, "
            "stable character anatomy, no text, no logos."
        )
        raw_clip = scenes_dir / f"scene_{index:02d}_raw.mp4"
        receipt = generate_clip(prompt, raw_clip, duration=10, size="1280x720", fps=30)
        clip = scenes_dir / f"scene_{index:02d}.mp4"
        run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(raw_clip), "-t", str(DURATION_PER_SCENE), "-an",
             "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,fps=24",
             "-c:v", "libx264", "-preset", "medium", "-crf", "18",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(clip)], 300)
        probe = json.loads(run(["ffprobe", "-v", "error", "-show_entries",
            "format=duration,size", "-show_entries", "stream=codec_type,codec_name,width,height",
            "-of", "json", str(clip)], 90))
        video_stream = next((x for x in probe.get("streams", []) if x.get("codec_type") == "video"), None)
        duration = float(probe.get("format", {}).get("duration") or 0)
        if not video_stream or video_stream.get("width") != WIDTH_OUT or video_stream.get("height") != HEIGHT_OUT or not 6.8 <= duration <= 7.2:
            raise RuntimeError(f"CogVideoX scene {index} failed final 720p/7-second validation: {probe}")
        receipt.update({
            "scene_number": index,
            "trimmed_output": str(clip.relative_to(ROOT)),
            "trimmed_duration_seconds": round(duration, 3),
            "trimmed_sha256": file_digest(clip),
            "trimmed_bytes": clip.stat().st_size,
        })
        receipts.append(receipt)
        clips.append(clip)
        print(json.dumps({"generator": "Zhipu CogVideoX-Flash", **receipt}, ensure_ascii=False), flush=True)
    if len(clips) != SCENE_COUNT:
        raise RuntimeError("CogVideoX-Flash did not generate all four required scenes.")
    write_json(output / "cogvideox_generation_receipt.json", {
        "provider": "Zhipu AI",
        "model": "cogvideox-flash",
        "scene_count": len(receipts),
        "generation_mode": "text-to-video",
        "scenes": receipts,
    })
    return clips


def render_frames(story, output):
    video_provider = os.getenv("AION_VIDEO_PROVIDER", "nvidia").strip().lower()
    if video_provider == "zhipu":
        return render_zhipu_frames(story, output)
    if video_provider != "nvidia":
        raise RuntimeError("AION_VIDEO_PROVIDER must be explicitly set to 'zhipu' or 'nvidia'.")
    if not os.getenv("NVIDIA_API_KEY", "").strip():
        raise RuntimeError("NVIDIA_API_KEY is required for the selected NVIDIA video provider.")
    scenes_dir = output / "nvidia_scenes"
    scenes_dir.mkdir(parents=True, exist_ok=True)
    character_lock = json.dumps(story.get("character_lock", {}), ensure_ascii=False)
    global_style = str(story.get("global_visual_style", "Polished 3D Roblox-inspired cinematic game animation."))
    reference_prompt = (
        "Create one polished 3D character identity reference image, 16:9, showing exactly two original "
        "blocky toy-like Roblox-inspired avatars, full body, side by side, neutral studio background. "
        "Bobby: same short blocky boy avatar, warm tan skin, dark swept hair, cobalt-blue hoodie, navy shorts, "
        "white sneakers, expressive eyebrows. Koko: same short blocky girl avatar, warm peach skin, dark twin-bun "
        "hair, coral-pink jacket, teal skirt, white sneakers, expressive eyes. Preserve the supplied character lock: "
        + character_lock + ". Style: " + global_style +
        " Exact stable face, hair, silhouette, proportions, wardrobe and colors. No extra people, words, logos or watermark."
    )
    reference = nvidia_call({
        "model_mode": "text2image",
        "prompt": reference_prompt[:20000],
        "resolution": "720_16_9",
        "num_inference_steps": 35,
        "guidance_scale": 6,
        "flow_shift": 10,
    }, "character reference generation")
    encoded_image = reference.get("b64_image")
    if not isinstance(encoded_image, str) or not encoded_image:
        raise RuntimeError("NVIDIA returned no b64_image for the shared character reference.")
    try:
        image_bytes = base64.b64decode(encoded_image, validate=True)
    except Exception as error:
        raise RuntimeError("NVIDIA character reference was not valid base64.") from error
    if len(image_bytes) < 10000 or not image_bytes.startswith(b"\xff\xd8"):
        raise RuntimeError("NVIDIA character reference is not a valid JPEG.")
    reference_path = output / "character_reference.jpg"
    reference_path.write_bytes(image_bytes)
    reference_data = "data:image/jpeg;base64," + base64.b64encode(image_bytes).decode("ascii")
    clips = []
    scene_receipts = []
    for index, scene in enumerate(story["scenes"], 1):
        positive = str(scene["nvidia_positive_prompt"]).strip()
        negative = "\n".join(
            value for value in (
                str(story.get("negative_prompt_global", "")).strip(),
                str(scene["nvidia_negative_prompt"]).strip(),
            ) if value
        )
        if len(positive) > 20000 or len(negative) > 20000:
            raise RuntimeError(f"Gemini scene {index} prompt exceeds NVIDIA's 20,000-character limit.")
        response = nvidia_call({
            "model_mode": "image2video",
            "prompt": positive,
            "negative_prompt": negative,
            "input_reference": reference_data,
            "resolution": "720_16_9",
            "num_frames": 168,
            "fps": 24,
            "num_inference_steps": 35,
            "guidance_scale": 6,
            "flow_shift": 10,
        }, f"scene {index} video generation")
        encoded = response.get("b64_video")
        if not isinstance(encoded, str) or not encoded:
            raise RuntimeError(f"NVIDIA scene {index} returned no b64_video.")
        try:
            video_bytes = base64.b64decode(encoded, validate=True)
        except Exception as error:
            raise RuntimeError(f"NVIDIA scene {index} returned invalid base64 video.") from error
        clip = scenes_dir / f"scene_{index:02d}.mp4"
        clip.write_bytes(video_bytes)
        if len(video_bytes) < 50000 or b"ftyp" not in video_bytes[:32]:
            raise RuntimeError(f"NVIDIA scene {index} is not a valid MP4 container.")
        probe = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
            "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate", "-of", "json", str(clip)], 90))
        stream = next((x for x in probe.get("streams", []) if x.get("codec_type") == "video"), None)
        duration = float(probe.get("format", {}).get("duration") or 0)
        if not stream or stream.get("width") != 1280 or stream.get("height") != 720 or not 6.8 <= duration <= 7.25:
            raise RuntimeError(f"NVIDIA scene {index} failed 720p/7-second validation: {probe}")
        clips.append(clip)
        scene_receipts.append({
            "scene_number": index,
            "model": "nvidia/cosmos3-nano",
            "mode": "image2video",
            "endpoint": NVIDIA_ENDPOINT,
            "num_frames": 168,
            "fps": 24,
            "resolution": "720_16_9",
            "clip_path": str(clip.relative_to(ROOT)),
            "duration_seconds": round(duration, 3),
            "resolution_pixels": [stream["width"], stream["height"]],
            "codec": stream.get("codec_name"),
            "bytes": len(video_bytes),
            "sha256": file_digest(clip),
        })
        print(json.dumps({"generator": "NVIDIA Cosmos 3 Nano", **scene_receipts[-1]}), flush=True)
    if len(clips) != 4:
        raise RuntimeError("NVIDIA did not generate all four required scenes.")
    write_json(output / "nvidia_generation_receipt.json", {
        "provider": "NVIDIA",
        "model": "nvidia/cosmos3-nano",
        "endpoint": NVIDIA_ENDPOINT,
        "reference_image": str(reference_path.relative_to(ROOT)),
        "reference_image_sha256": hashlib.sha256(image_bytes).hexdigest(),
        "scene_count": len(scene_receipts),
        "scenes": scene_receipts,
    })
    return clips

def make_thumbnail(story, output, clips):
    from PIL import Image, ImageDraw, ImageFont
    still=output/"thumbnail_source.png"
    run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y","-ss","3.5","-i",str(clips[0]),"-frames:v","1",str(still)],120)
    if not still.is_file() or still.stat().st_size<1000:
        raise RuntimeError("Cannot create thumbnail from NVIDIA-generated footage.")
    with Image.open(still) as source:
        canvas=source.convert("RGB").resize((WIDTH_OUT,HEIGHT_OUT),Image.Resampling.LANCZOS)
    draw=ImageDraw.Draw(canvas)
    font_path="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font=ImageFont.truetype(font_path,58) if Path(font_path).is_file() else ImageFont.load_default()
    draw.rounded_rectangle((34,28,1246,148),radius=24,fill=(18,25,45),outline=(255,218,86),width=7)
    draw.text((58,53),"BOBBY & KOKO",font=font,fill=(255,236,142),stroke_width=3,stroke_fill=(23,28,42))
    small=ImageFont.truetype(font_path,34) if Path(font_path).is_file() else ImageFont.load_default()
    draw.text((48,635),story["title"][:54],font=small,fill=(255,255,255),stroke_width=4,stroke_fill=(20,26,42))
    path=output/"thumbnail.jpg"; canvas.save(path,quality=94,optimize=True)
    if path.stat().st_size<10000: raise RuntimeError("Thumbnail output is invalid.")
    return path

def make_contact_sheet(clips, output):
    from PIL import Image, ImageDraw
    if len(clips)!=4:
        raise RuntimeError("Contact sheet requires exactly four NVIDIA-generated scenes.")
    tile_w,tile_h=320,180
    sheet=Image.new("RGB",(tile_w*4,tile_h),(20,24,38)); draw=ImageDraw.Draw(sheet)
    for i,clip in enumerate(clips):
        still=output/f"scene_review_{i+1:02d}.png"
        run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y","-ss","3.5","-i",str(clip),"-frames:v","1",str(still)],120)
        if not still.is_file() or still.stat().st_size<1000:
            raise RuntimeError(f"Could not extract review frame from NVIDIA scene {i+1}.")
        with Image.open(still) as source:
            tile=source.convert("RGB").resize((tile_w,tile_h),Image.Resampling.LANCZOS)
        x=(i%4)*tile_w; y=(i//4)*tile_h; sheet.paste(tile,(x,y))
        draw.rectangle((x+5,y+5,x+36,y+31),fill=(19,27,43)); draw.text((x+12,y+8),str(i+1),fill=(255,242,166))
    path=output/"contact_sheet.png"; sheet.save(path,optimize=True); return path

def time_srt(seconds):
    ms=int(round(seconds*1000)); h,rem=divmod(ms,3600000); m,rem=divmod(rem,60000); s,millis=divmod(rem,1000)
    return f"{h:02d}:{m:02d}:{s:02d},{millis:03d}"

async def synthesize_lines(lines, output):
    import edge_tts
    voices={"Bobby":"en-US-GuyNeural","Koko":"en-US-JennyNeural"}
    result=[]
    for i,item in enumerate(lines,1):
        path=output/f"dialogue_{i:02d}.mp3"
        await edge_tts.Communicate(text=item["text"],voice=voices[item["speaker"]],rate="+12%").save(str(path))
        if not path.is_file() or path.stat().st_size<1000: raise RuntimeError(f"TTS clip {i} is missing.")
        result.append(path)
    return result

def make_voice_track(story, output, clips):
    lines=[{"scene":si,**line} for si,scene in enumerate(story["scenes"]) for line in scene["dialogue"]]
    if len(lines)!=len(clips): raise RuntimeError("Voice clip count does not match story.")
    track=bytearray(TOTAL_DURATION*AUDIO_RATE*4); cues=[]
    for i,(line,clip) in enumerate(zip(lines,clips)):
        wav_path=output/f"dialogue_{i+1:02d}.wav"
        run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y","-i",str(clip),"-ac","2","-ar",str(AUDIO_RATE),"-c:a","pcm_s16le",str(wav_path)],120)
        with wave.open(str(wav_path),"rb") as audio:
            params=audio.getparams()
            if (params.nchannels,params.sampwidth,params.framerate)!=(2,2,AUDIO_RATE): raise RuntimeError("TTS audio is not normalized.")
            data=audio.readframes(params.nframes); duration=params.nframes/AUDIO_RATE
        if duration>3.65: raise RuntimeError(f"Dialogue {i+1} exceeds the NVIDIA scene voice slot ({duration:.2f}s).")
        start=float(line.get("start_seconds", line["scene"]*DURATION_PER_SCENE+0.45))
        offset=int(start*AUDIO_RATE)*4; end=offset+len(data)
        if end>len(track) or any(track[offset:end]): raise RuntimeError("Dialogue audio timeline overlaps or exceeds the episode.")
        track[offset:end]=data
        cues.append(f"{i+1}\n{time_srt(start)} --> {time_srt(start+duration)}\n{line['speaker']}: {line['text']}\n")
    path=output/"dialogue.wav"
    with wave.open(str(path),"wb") as audio:
        audio.setnchannels(2); audio.setsampwidth(2); audio.setframerate(AUDIO_RATE); audio.writeframes(track)
    srt=output/"subtitles.srt"; srt.write_text("\n".join(cues),encoding="utf-8")
    return path,srt

def make_soundtracks(output):
    count=TOTAL_DURATION*AUDIO_RATE
    music=array.array("h")
    notes=(392.00,493.88,587.33,493.88,440.00,523.25,659.25,523.25)
    bass=(98.00,123.47,146.83,110.00)
    for n in range(count):
        t=n/AUDIO_RATE; melody=math.sin(2*math.pi*notes[int(t/0.25)%len(notes)]*t)
        low=math.sin(2*math.pi*bass[int(t/2.0)%len(bass)]*t)
        env=0.65+0.35*math.sin(2*math.pi*t/8.0)
        music.append(int(32767*0.11*env*(0.72*melody+0.28*low)))
    music_path=output/"original_chiptune.wav"
    with wave.open(str(music_path),"wb") as audio:
        audio.setnchannels(1); audio.setsampwidth(2); audio.setframerate(AUDIO_RATE); audio.writeframes(music.tobytes())
    sfx=array.array("h",[0])*count
    for scene in range(SCENE_COUNT):
        start=int((scene*DURATION_PER_SCENE+0.1)*AUDIO_RATE); length=int(0.42*AUDIO_RATE)
        for i in range(length):
            p=i/max(1,length-1); value=int(32767*0.20*(1-p)*math.sin(2*math.pi*(980-620*p)*(i/AUDIO_RATE)))
            if start+i<count: sfx[start+i]=value
    sfx_path=output/"original_sfx.wav"
    with wave.open(str(sfx_path),"wb") as audio:
        audio.setnchannels(1); audio.setsampwidth(2); audio.setframerate(AUDIO_RATE); audio.writeframes(sfx.tobytes())
    return music_path,sfx_path

def render_video(clips, voice, music, sfx, subtitles, output):
    if len(clips)!=SCENE_COUNT or not all(x.is_file() and x.stat().st_size>50000 for x in clips):
        raise RuntimeError("NVIDIA-generated scene clips are incomplete.")
    concat=output/"nvidia_scene_concat.txt"
    concat.write_text("\n".join("file '"+str(p.resolve())+"'" for p in clips)+"\n",encoding="utf-8")
    subtitle_filter="fps=24,scale=1280:720:flags=lanczos,subtitles="+str(subtitles.resolve()).replace("\\","/").replace(":","\\:")+":force_style='FontName=DejaVu Sans,FontSize=24,Outline=3,MarginV=30'"
    run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y",
        "-f","concat","-safe","0","-i",str(concat),
        "-i",str(voice),"-i",str(music),"-i",str(sfx),
        "-filter_complex","[1:a]aresample=48000,volume=1.0[v];[2:a]aresample=48000,volume=0.16[m];[3:a]aresample=48000,volume=0.20[s];[v][m][s]amix=inputs=3:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.94,atrim=duration=28[a]",
        "-vf",subtitle_filter,"-map","0:v:0","-map","[a]",
        "-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p","-r",str(OUTPUT_FPS),
        "-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart","-shortest",str(output)],1800)
    if not output.is_file() or output.stat().st_size<1000000: raise RuntimeError("Editor did not create a valid full-quality MP4.")
    probe=json.loads(run(["ffprobe","-v","error","-show_entries","format=format_name,duration,size","-show_entries","stream=codec_type,codec_name,width,height,sample_rate","-of","json",str(output)],90))
    video=next((x for x in probe.get("streams",[]) if x.get("codec_type")=="video"),None)
    audio=next((x for x in probe.get("streams",[]) if x.get("codec_type")=="audio"),None)
    duration=float(probe.get("format",{}).get("duration") or 0)
    if not video or not audio or video.get("codec_name")!="h264" or video.get("width")!=WIDTH_OUT or video.get("height")!=HEIGHT_OUT or audio.get("codec_name")!="aac" or not 27.5 <= duration <= 30.0:
        raise RuntimeError("Final MP4 failed codec, resolution, audio-stream or duration QA.")
    run(["ffmpeg","-nostdin","-v","error","-i",str(output),"-f","null","-"],1200)
    volume=run(["ffmpeg","-nostdin","-hide_banner","-i",str(output),"-map","0:a:0","-af","volumedetect","-f","null","-"],180)
    match=re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB",volume)
    if not match or float(match.group(1))<=-42: raise RuntimeError("Final audio failed audible-level QA.")
    generator = "Zhipu CogVideoX-Flash" if os.getenv("AION_VIDEO_PROVIDER", "nvidia").strip().lower() == "zhipu" else "NVIDIA Cosmos 3 Nano"
    return {"status":"passed","video_generator":generator,"editor":"FFmpeg mux/transcode only; no generated scenes",
        "duration_seconds":round(duration,3),"resolution":[WIDTH_OUT,HEIGHT_OUT],"frame_rate":OUTPUT_FPS,
        "video_codec":"h264","audio_codec":"aac","audio_mean_volume_db":float(match.group(1)),
        "file_bytes":output.stat().st_size,"sha256":file_digest(output),"full_decode":"passed","ffprobe":probe}

def review_text(role,prompt):
    obj,provider=gemini_json(prompt,role)
    if obj.get("verdict")!="approved" or obj.get("issues") not in ([],None):
        raise RuntimeError(role+" blocked release: "+json.dumps(obj,ensure_ascii=False)[:1200])
    return {"role":role,**provider,"review":obj}

def review_child_safety(story,contact,technical):
    from google import genai
    from google.genai import types
    prompt=("You are the independent child_safety_reviewer. Inspect the attached contact sheet of real representative frames from the final rendered video, together with the script and QA. "
        "Check unsafe imitation, frightening imagery, bullying, humiliation, dangerous stunts, adult themes, and visual/script consistency. "
        "Return JSON only: {\"verdict\":\"approved|blocked\",\"issues\":[],\"summary\":\"...\"}. "
        "Approve only when no material child-safety problem exists.\n"+json.dumps({"story":story,"technical_qc":technical},ensure_ascii=False)[:12000])
    client=genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    model=os.getenv("AION_GEMINI_MODEL","gemini-3.5-flash-lite")
    result=client.models.generate_content(model=model,contents=[types.Part.from_text(text=prompt),types.Part.from_bytes(data=contact.read_bytes(),mime_type="image/png")])
    obj=parse_object(getattr(result,"text",""),"Child safety review")
    if obj.get("verdict")!="approved" or obj.get("issues") not in ([],None): raise RuntimeError("Child safety reviewer blocked release: "+json.dumps(obj,ensure_ascii=False)[:1200])
    return {"role":"child_safety_reviewer","provider":"gemini","model":model,"review":obj}

def do_publish(story,video,thumbnail,approval,out):
    channel=youtube_ops.verify_upload_channel()
    response=youtube_ops.upload_video_file(str(video),story["title"],story["youtube_description"],"20",story["youtube_tags"],"public","youtube_publisher",True,thumbnail_path=str(thumbnail),made_for_kids=True)
    video_id=str(response.get("id") or "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}",video_id): raise RuntimeError("YouTube did not return a valid video ID.")
    write_json(out/"youtube_upload_response.json",response)
    thumb=youtube_ops.upload_thumbnail_file(video_id,str(thumbnail),approval,str(video),story["title"],story["youtube_description"],"20",story["youtube_tags"])
    write_json(out/"youtube_thumbnail_response.json",thumb)
    deadline=time.monotonic()+900; readback=None
    while time.monotonic()<deadline:
        readback=youtube_ops.youtube_post_upload_status(video_id,department="youtube_account_manager")
        if readback.get("readback_status")!="READ_BACK" or readback.get("privacy_status")!="public": raise RuntimeError("YouTube public video read-back failed.")
        state=readback.get("processing_status")
        if state=="succeeded": break
        if state in {"failed","terminated"}: raise RuntimeError("YouTube processing failed: "+str(readback))
        time.sleep(20)
    else: raise TimeoutError("YouTube processing not completed within 15 minutes.")
    if readback.get("upload_status")!="processed" or not youtube_ops.verify_public_video(video_id,require_made_for_kids=True):
        raise RuntimeError("YouTube public/processed/Made-for-Kids verification failed.")
    return {"video_id":video_id,"video_url":"https://www.youtube.com/watch?v="+video_id,"channel":channel,"upload_response":response,"thumbnail_response":thumb,"readback":readback,"public_visibility_verified":True,"made_for_kids_verified":True,"processing_status":"succeeded"}

def persist_task(task_id,patch):
    tasks=read_json(TASKS_PATH,[])
    for item in tasks:
        if int(item.get("id",0) or 0)==task_id:
            item.update(patch); item["updated"]=datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
            write_json(TASKS_PATH,tasks)
            state_path=ROOT/"data"/"task_state"/f"task_{task_id}.json"
            state=read_json(state_path,{})
            state.update(item); write_json(state_path,state)
            return
    raise RuntimeError("Task disappeared before state persistence.")

def produce(task_id,episode_id):
    task=validate_task(task_id,episode_id)
    out=ROOT/"production"/"roblox_story_game"/"episodes"/episode_id/"deliveries"/stamp()
    out.mkdir(parents=True,exist_ok=False)
    receipt={"schema_version":1,"task_id":task_id,"episode_id":episode_id,"status":"IN_PROGRESS","started_at":datetime.now(timezone.utc).isoformat()}
    write_json(out/"episode_receipt.json",receipt)
    try:
        story,provider=generate_story(task,episode_id)
        write_json(out/"script.json",story)
        write_json(out/"storyboard.json",{
            "episode_id": episode_id,
            "duration_seconds": TOTAL_DURATION,
            "scene_count": SCENE_COUNT,
            "fps": OUTPUT_FPS,
            "frames_per_scene": 168,
            "scenes": story["scenes"],
            "continuity_map": story.get("continuity_map", {}),
        })
        receipt["script_provider"]=provider
        receipt["video_provider"]=os.getenv("AION_VIDEO_PROVIDER", "nvidia").strip().lower()
        scene_clips=render_frames(story,out); contact=make_contact_sheet(scene_clips,out); thumbnail=make_thumbnail(story,out,scene_clips)
        lines=[line for scene in story["scenes"] for line in scene["dialogue"]]
        audio_clips=asyncio.run(synthesize_lines(lines,out)); voice,subtitles=make_voice_track(story,out,audio_clips)
        music,sfx=make_soundtracks(out); video=out/"episode_final.mp4"
        technical=render_video(scene_clips,voice,music,sfx,subtitles,video); write_json(out/"technical_qc.json",technical)
        reviews=[
            review_text("story_editor","Review story coherence, originality, continuity, pacing, resolution and character consistency. Return JSON only: {\"verdict\":\"approved|blocked\",\"issues\":[],\"summary\":\"...\"}.\n"+json.dumps(story,ensure_ascii=False)),
            review_text("seo_specialist","Review exact YouTube title/description/tags for accuracy and non-misleading metadata. Return JSON only: {\"verdict\":\"approved|blocked\",\"issues\":[],\"summary\":\"...\"}.\n"+json.dumps({"title":story["title"],"description":story["youtube_description"],"tags":story["youtube_tags"],"thumbnail_brief":story["thumbnail_brief"]},ensure_ascii=False)),
            review_child_safety(story,contact,technical),
        ]
        write_json(out/"review_approvals.json",{"reviews":reviews,"approvals":{x["role"]:"approved" for x in reviews}})
        approval={"status":"approved","required_approvers":ALLOWED_REVIEWERS,"approvals":{x["role"]:"approved" for x in reviews},
            "thumbnail_sha256":file_digest(thumbnail),"thumbnail_brief":story["thumbnail_brief"],
            "metadata_sha256":metadata_digest(story["title"],story["youtube_description"],"20",story["youtube_tags"],thumbnail_sha256=file_digest(thumbnail),thumbnail_brief=story["thumbnail_brief"]),
            "file_sha256":file_digest(video),"approved_at":datetime.now(timezone.utc).isoformat()}
        write_json(out/"episode_approval.json",approval)
        if os.getenv("AION_YOUTUBE_PREFLIGHT_STATUS", "").strip().lower() != "success":
            receipt.update({
                "status": "VIDEO_READY_UPLOAD_BLOCKED",
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "video_path": str(video.relative_to(ROOT)),
                "video_sha256": technical["sha256"],
                "technical_qc": technical,
                "review_approvals": {"reviews": reviews, "approvals": {x["role"]: "approved" for x in reviews}},
                "next_action": "Video is generated and reviewed; repair YouTube OAuth/channel preflight, then resume upload without regenerating footage.",
            })
            write_json(out/"episode_receipt.json", receipt)
            persist_task(task_id, {
                "status": "pending", "production_complete": False, "video_ready": True,
                "production_video_sha256": technical["sha256"],
                "production_receipt": str((out/"episode_receipt.json").relative_to(ROOT)),
                "next_action": receipt["next_action"],
            })
            return receipt
        youtube=do_publish(story,video,thumbnail,approval,out)
        hashes={p.name:file_digest(p) for p in out.iterdir() if p.is_file() and p.name not in {"episode_receipt.json","file_hashes.json"}}
        write_json(out/"file_hashes.json",hashes)
        receipt.update({"status":"PUBLISHED_VERIFIED","completed_at":datetime.now(timezone.utc).isoformat(),"video_path":str(video.relative_to(ROOT)),"video_sha256":technical["sha256"],"technical_qc":technical,"youtube":youtube,"file_hashes":hashes})
        write_json(out/"episode_receipt.json",receipt)
        persist_task(task_id,{"status":"completed","production_complete":True,"agent_cycle_complete":True,"completed_at":receipt["completed_at"],"youtube_video_id":youtube["video_id"],"youtube_url":youtube["video_url"],"production_video_sha256":technical["sha256"],"production_receipt":str((out/"episode_receipt.json").relative_to(ROOT)),"next_action":"Episode produced, fully QA-checked, uploaded and public visibility verified."})
        return receipt
    except Exception as error:
        error_text = f"{type(error).__name__}: {str(error)[:1800]}"
        blocker_category = "PRODUCTION_PIPELINE_ERROR"
        next_action = "Repair the exact recorded blocker and retry this same episode ID."
        if "NVIDIA Cosmos 3 Nano returned plain-text HTTP 404" in error_text:
            blocker_category = "NVIDIA_PUBLIC_API_ENDPOINT_ACCESS"
            next_action = (
                "Request NVIDIA to enable Cosmos 3 Nano Public API Endpoint access for this account, "
                "or set the GitHub Actions secret NVIDIA_COSMOS_ENDPOINT to the exact provisioned NVIDIA URL; "
                "then retry this same episode ID."
            )
        elif "ZHIPU_API_KEY" in error_text or "Zhipu video API" in error_text or "CogVideoX-Flash" in error_text:
            blocker_category = "ZHIPU_COGVIDEOX_VIDEO_GENERATION"
            next_action = (
                "Check the ZHIPU_API_KEY repository secret, CogVideoX-Flash account eligibility, "
                "and the provider's current free-tier concurrency/quota status; then retry this same episode ID."
            )
        elif "rate limit or free-tier quota reached" in error_text or "RESOURCE_EXHAUSTED" in error_text:
            blocker_category = "GEMINI_FREE_TIER_RATE_LIMIT"
            next_action = "Wait for the provider-supplied cooldown and retry this same episode ID; keep the configured Gemini request pacing."
        elif "YOUTUBE_TOKEN_JSON.refresh_token" in error_text or "YouTube refresh token missing" in error_text:
            blocker_category = "YOUTUBE_REFRESH_TOKEN_MISSING"
            next_action = "Add refresh_token to the YOUTUBE_TOKEN_JSON GitHub secret using an offline-access YouTube authorization, then retry upload."
        receipt.update({
            "status": "BLOCKED",
            "blocker_category": blocker_category,
            "blocked_at": datetime.now(timezone.utc).isoformat(),
            "error": error_text,
            "next_action": next_action,
            "production_complete": False,
        })
        write_json(out/"episode_receipt.json",receipt)
        persist_task(task_id,{"status":"pending","production_complete":False,"last_error":receipt["error"],"last_production_attempt":receipt["blocked_at"],"production_receipt":str((out/"episode_receipt.json").relative_to(ROOT)),"next_action":next_action})
        raise

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--task-id",type=int,required=True); parser.add_argument("--episode-id",required=True)
    args=parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,79}",args.episode_id): parser.error("Invalid episode ID.")
    video_provider = os.getenv("AION_VIDEO_PROVIDER", "nvidia").strip().lower()
    if video_provider == "zhipu":
        if not os.getenv("ZHIPU_API_KEY", "").strip():
            raise SystemExit("ZHIPU_API_KEY is missing. Add it as a GitHub Actions repository secret.")
    elif video_provider == "nvidia":
        try:
            nvidia_api_key()
        except RuntimeError as error:
            raise SystemExit(str(error))
    else:
        raise SystemExit("AION_VIDEO_PROVIDER must be explicitly set to 'zhipu' or 'nvidia'.")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"): raise SystemExit("FFmpeg/FFprobe are required only for editing and technical QA.")
    print(json.dumps(produce(args.task_id,args.episode_id),ensure_ascii=False,indent=2)); return 0

if __name__=="__main__":
    raise SystemExit(main())
