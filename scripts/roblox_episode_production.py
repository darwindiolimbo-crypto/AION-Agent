#!/usr/bin/env python3
"""Run one Roblox episode through Gemini, pixel rendering, audio, QA, and YouTube."""
from __future__ import annotations
import argparse, asyncio, array, hashlib, json, math, os, re, shutil, subprocess, sys, time, wave
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from modules.brain.router import ask_with_metadata, configured
from scripts.pixel_art_pipeline import Image as PixelImage, _character, WIDTH, HEIGHT
from modules.departments import youtube_ops
from modules.departments.metadata_workflow import file_digest, metadata_digest

DURATION_PER_SCENE = 10
SCENE_COUNT = 8
SOURCE_FPS = 12
OUTPUT_FPS = 24
WIDTH_OUT, HEIGHT_OUT = 1280, 720
AUDIO_RATE = 24000
TOTAL_DURATION = DURATION_PER_SCENE * SCENE_COUNT
PALETTE_A = ((255,210,156,255),(61,116,210,255),(44,58,99,255),(248,203,75,255))
PALETTE_B = ((235,184,139,255),(210,77,105,255),(68,53,82,255),(102,220,171,255))
LOCATIONS = {"town_square","park","schoolyard","beach","arcade","forest","rooftop","obstacle_course"}
ACTIONS = {"walk","run","jump","hide","slip","chase","celebrate","sneak"}
PROPS = {"banana","hat","bubbles","pancake","umbrella","book","kite","sock_puppet","paper_plane","paint","flag","shoes"}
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
    missing = [
        role for role in task.get("assigned_agents", []) if role != "task_supervisor"
        and (task.get("agent_statuses", {}).get(role, {}).get("status") not in {"responded","successful","passed"})
    ]
    if missing:
        raise RuntimeError("Unfinished specialist handoffs: " + ", ".join(missing))
    if task.get("agent_cycle_complete") is not True:
        raise RuntimeError("Task supervisor has not completed the specialist cycle.")
    pixel = task.get("pixel_art_pipeline", {})
    manifest_path = ROOT / str(pixel.get("manifest_path", ""))
    if pixel.get("status") != "generated" or not manifest_path.is_file():
        raise RuntimeError("Pixel-art base assets have not been generated.")
    if file_digest(manifest_path) != pixel.get("manifest_sha256"):
        raise RuntimeError("Pixel-art manifest hash mismatch.")
    manifest = read_json(manifest_path, {})
    for asset in manifest.get("assets", []):
        p = ROOT / asset.get("path", "")
        if not p.is_file() or file_digest(p) != asset.get("sha256"):
            raise RuntimeError("Pixel-art asset missing or hash mismatch: " + asset.get("path", ""))
    return task

def generate_story(task, episode_id):
    prompt = (
        "Create a complete, original, child-directed 80-second Roblox-inspired 2D pixel story for KoalaTV. "
        "Use Bobby and Koko only. Return JSON with title, logline, youtube_description, youtube_tags, "
        "thumbnail_brief, made_for_kids:true, and scenes. Exactly 8 scenes, each containing scene_number, "
        "location, action_type, prop, visual_action, and exactly two dialogue records: Bobby first, Koko second. "
        "Allowed locations: town_square, park, schoolyard, beach, arcade, forest, rooftop, obstacle_course. "
        "Allowed actions: walk, run, jump, hide, slip, chase, celebrate, sneak. "
        "Allowed props: banana, hat, bubbles, pancake, umbrella, book, kite, sock_puppet, paper_plane, paint, flag, shoes. "
        "Each spoken line max 90 characters. All scenes must form a coherent story with a hook, escalating funny mishap, "
        "reversal and satisfying resolution. Use nonviolent slapstick only; no profanity, adult themes, dangerous stunts, "
        "weapons, bullying, hate, gambling, drugs, alcohol, or copied game/movie characters. "
        "Do not claim this is actual Roblox gameplay or official Roblox content. JSON only. Episode " + episode_id
    )
    story, provider = gemini_json(prompt, "Episode script")
    scenes = story.get("scenes")
    if not isinstance(scenes, list) or len(scenes) != SCENE_COUNT:
        raise ValueError("Script must contain exactly eight scenes.")
    all_text = [str(story.get("title","")), str(story.get("youtube_description",""))]
    for n, scene in enumerate(scenes, 1):
        if scene.get("scene_number") != n or scene.get("location") not in LOCATIONS or scene.get("action_type") not in ACTIONS or scene.get("prop") not in PROPS:
            raise ValueError(f"Scene {n} failed the location/action/prop contract.")
        if len(str(scene.get("visual_action","")).strip()) < 20:
            raise ValueError(f"Scene {n} has no visual action.")
        dialogue = scene.get("dialogue")
        if not isinstance(dialogue, list) or len(dialogue) != 2:
            raise ValueError(f"Scene {n} must have two dialogue lines.")
        for speaker, line in zip(("Bobby","Koko"), dialogue):
            if line.get("speaker") != speaker or not str(line.get("line","")).strip() or len(line["line"]) > 90:
                raise ValueError(f"Scene {n} has invalid {speaker} dialogue.")
            all_text.append(line["line"])
        all_text.append(scene["visual_action"])
    if story.get("made_for_kids") is not True:
        raise ValueError("Made for Kids classification must be explicit.")
    if BANNED.search("\n".join(all_text)):
        raise ValueError("The story contains disallowed content.")
    tags = story.get("youtube_tags")
    if not isinstance(tags, list) or len(tags) < 6:
        raise ValueError("Script has insufficient YouTube tags.")
    story["youtube_tags"] = list(dict.fromkeys(str(x).strip()[:30] for x in tags if str(x).strip()))
    if len(story["youtube_tags"]) < 6:
        raise ValueError("YouTube tags are empty or duplicated.")
    if not story.get("title") or len(story["title"]) > 100:
        raise ValueError("Invalid YouTube title.")
    if not story.get("youtube_description") or not story.get("thumbnail_brief"):
        raise ValueError("YouTube description or thumbnail brief is missing.")
    return story, provider

def background(location, scene_no):
    colours = {
        "town_square":((107,190,235,255),(84,162,104,255),(229,175,105,255)),
        "park":((120,202,241,255),(68,160,91,255),(93,179,108,255)),
        "schoolyard":((144,201,237,255),(86,157,91,255),(245,190,102,255)),
        "beach":((104,190,239,255),(222,192,125,255),(70,166,215,255)),
        "arcade":((51,50,91,255),(52,47,83,255),(236,88,176,255)),
        "forest":((105,173,129,255),(61,121,75,255),(49,93,60,255)),
        "rooftop":((84,133,190,255),(74,82,105,255),(51,63,88,255)),
        "obstacle_course":((119,195,238,255),(79,158,102,255),(239,151,68,255)),
    }
    sky, ground, accent = colours[location]
    img = PixelImage(WIDTH, HEIGHT, sky)
    img.rect(0,0,WIDTH,48,sky)
    for x in (10 + (scene_no*7)%24, 95):
        img.rect(x,12,18,4,(239,248,255,255)); img.rect(x+4,8,10,4,(239,248,255,255))
    img.rect(0,48,WIDTH,42,ground); img.rect(0,48,WIDTH,3,(153,211,128,255))
    for x in range(0,WIDTH,16): img.rect(x,72+(x//16%3),2,2,(39,109,73,255))
    if location in {"town_square","schoolyard","arcade","rooftop"}:
        img.rect(10,24,34,27,accent); img.rect(16,32,8,11,(53,68,94,255))
        img.rect(28,32,8,11,(53,68,94,255)); img.rect(52,18,6,34,(54,58,79,255))
        img.rect(58,20,18,4,accent); img.rect(82,37,31,14,(178,128,94,255))
    elif location in {"park","forest"}:
        for x,y in ((12,34),(43,28),(121,31),(145,37)):
            img.rect(x+5,y+12,4,21,(111,75,50,255)); img.rect(x,y,14,17,(34,126,79,255))
            img.rect(x+3,y-4,9,10,(57,156,86,255))
    elif location == "beach":
        img.rect(0,51,WIDTH,9,(60,171,224,255)); img.rect(0,60,WIDTH,30,(228,193,123,255))
    else:
        img.rect(98,37,18,14,(250,166,55,255)); img.rect(119,29,18,22,(213,82,91,255))
        img.rect(140,39,12,12,(65,126,212,255))
    return img

def draw_prop(img, name, x, y):
    ink=(29,34,48,255)
    if name == "banana":
        img.rect(x,y+4,17,3,(250,219,77,255)); img.rect(x+2,y+2,12,3,(250,219,77,255)); img.rect(x+14,y+4,3,3,ink)
    elif name == "hat":
        img.rect(x+3,y+1,11,7,(237,75,83,255)); img.rect(x,y+7,18,3,ink)
    elif name == "bubbles":
        img.ellipse(x,y+1,7,7,(194,240,255,230)); img.ellipse(x+9,y-3,9,9,(194,240,255,230)); img.ellipse(x+20,y+3,6,6,(194,240,255,230))
    elif name == "pancake":
        img.ellipse(x,y+4,18,8,(212,146,75,255)); img.ellipse(x+2,y+2,14,6,(255,221,143,255))
    elif name == "umbrella":
        img.ellipse(x,y,20,12,(226,83,96,255)); img.rect(x+9,y+7,2,12,ink)
    elif name == "book":
        img.rect(x,y,18,13,(68,105,192,255)); img.rect(x+8,y+1,2,11,(247,238,194,255))
    elif name in {"kite","paper_plane"}:
        img.rect(x+5,y,10,10,(238,94,110,255)); img.rect(x+9,y+8,2,2,ink); img.rect(x+11,y+12,2,5,(238,94,110,255))
    elif name == "sock_puppet":
        img.rect(x+3,y,12,15,(243,207,97,255)); img.rect(x+5,y+3,2,2,ink); img.rect(x+11,y+3,2,2,ink)
    elif name == "paint":
        img.rect(x+3,y+6,15,9,(69,137,203,255)); img.rect(x+8,y,5,8,(246,197,78,255))
    elif name == "flag":
        img.rect(x+5,y,2,20,ink); img.rect(x+7,y,13,8,(235,80,92,255))
    else:
        img.rect(x+3,y+9,14,5,(57,63,87,255)); img.rect(x+4,y+4,12,5,(236,184,95,255))

def render_frames(story, output):
    frames_dir=output/"frames"; frames_dir.mkdir(parents=True,exist_ok=True)
    bobby=[_character(i,PALETTE_A,"bobby").scaled(2) for i in range(4)]
    koko=[_character(i,PALETTE_B,"koko").scaled(2) for i in range(4)]
    paths=[]; frame_no=0
    for si, scene in enumerate(story["scenes"]):
        bg=background(scene["location"],si); action=scene["action_type"]
        for tick in range(DURATION_PER_SCENE*SOURCE_FPS):
            p=tick/max(1,DURATION_PER_SCENE*SOURCE_FPS-1); beat=math.sin(p*math.pi*4)
            if action in {"run","chase"}: xa=12+int(p*57); xb=123-int(p*51)
            elif action=="sneak": xa=20+int(p*18); xb=116-int(p*13)
            elif action=="hide": xa=23+int(p*7); xb=113
            elif action=="celebrate": xa=35+int(beat*5); xb=91-int(beat*5)
            else: xa=22+int(p*37); xb=105-int(p*27)
            ja=int(abs(beat)*7) if action in {"jump","run","chase","celebrate"} else 0
            jb=int(abs(math.sin(p*math.pi*4+1.4))*6) if action in {"jump","slip","chase"} else 0
            ya=55+int(abs(beat)*5) if action=="slip" else 57-ja
            yb=57-jb
            frame=PixelImage(WIDTH,HEIGHT); frame.blit(bg,0,0)
            draw_prop(frame,scene["prop"],68+int(math.sin(p*math.pi*2)*10),49+int(math.cos(p*math.pi*2)*2))
            frame.blit(bobby[(tick//3)%4],xa,ya); frame.blit(koko[(tick//3+2)%4],xb,yb)
            if tick%9 in (0,1):
                frame.rect(max(2,xa-4),84,2,2,(250,244,181,255))
                frame.rect(min(155,xb+26),82,2,2,(250,244,181,255))
            path=frames_dir/f"frame_{frame_no:06d}.png"
            frame.scaled(4).save(path); paths.append(path); frame_no+=1
    if frame_no != SCENE_COUNT*DURATION_PER_SCENE*SOURCE_FPS: raise RuntimeError("Incomplete frame sequence.")
    return paths

def pil_image(pixel):
    from PIL import Image
    rgba=bytes(component for row in pixel.pixels for component in row)
    return Image.frombytes("RGBA",(pixel.width,pixel.height),rgba)

def make_thumbnail(story, output):
    from PIL import Image, ImageDraw, ImageFont
    scene=background(story["scenes"][0]["location"],0)
    scene.blit(_character(1,PALETTE_A,"bobby").scaled(5),16,25)
    scene.blit(_character(2,PALETTE_B,"koko").scaled(5),100,25)
    canvas=pil_image(scene).resize((WIDTH_OUT,HEIGHT_OUT),Image.Resampling.NEAREST).convert("RGB")
    draw=ImageDraw.Draw(canvas)
    font_path="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font=ImageFont.truetype(font_path,74) if Path(font_path).is_file() else ImageFont.load_default()
    draw.rounded_rectangle((42,34,1238,190),radius=28,fill=(18,25,45),outline=(255,218,86),width=8)
    draw.text((75,60),"BOBBY & KOKO",font=font,fill=(255,236,142),stroke_width=4,stroke_fill=(23,28,42))
    small=ImageFont.truetype(font_path,38) if Path(font_path).is_file() else ImageFont.load_default()
    draw.text((58,625),story["title"][:50],font=small,fill=(255,255,255),stroke_width=4,stroke_fill=(20,26,42))
    path=output/"thumbnail.jpg"; canvas.save(path,quality=93,optimize=True)
    if path.stat().st_size<10000: raise RuntimeError("Thumbnail output is invalid.")
    return path

def make_contact_sheet(frames, output):
    from PIL import Image, ImageDraw
    tile_w,tile_h=320,180
    sheet=Image.new("RGB",(tile_w*4,tile_h*2),(20,24,38)); draw=ImageDraw.Draw(sheet)
    for i in range(SCENE_COUNT):
        index=i*DURATION_PER_SCENE*SOURCE_FPS + (DURATION_PER_SCENE*SOURCE_FPS)//2
        with Image.open(frames[index]) as source:
            tile=source.convert("RGB").resize((tile_w,tile_h),Image.Resampling.NEAREST)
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
        await edge_tts.Communicate(text=item["line"],voice=voices[item["speaker"]],rate="+12%").save(str(path))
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
        if duration>4.25: raise RuntimeError(f"Dialogue {i+1} exceeds the scene voice slot ({duration:.2f}s).")
        start=line["scene"]*DURATION_PER_SCENE+(0.7 if i%2==0 else 5.0)
        offset=int(start*AUDIO_RATE)*4; end=offset+len(data)
        if end>len(track) or any(track[offset:end]): raise RuntimeError("Dialogue audio timeline overlaps or exceeds the episode.")
        track[offset:end]=data
        cues.append(f"{i+1}\n{time_srt(start)} --> {time_srt(start+duration)}\n{line['speaker']}: {line['line']}\n")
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
    sfx_path=output/"original_pixel_sfx.wav"
    with wave.open(str(sfx_path),"wb") as audio:
        audio.setnchannels(1); audio.setsampwidth(2); audio.setframerate(AUDIO_RATE); audio.writeframes(sfx.tobytes())
    return music_path,sfx_path

def render_video(frames, voice, music, sfx, subtitles, output):
    expected=SCENE_COUNT*DURATION_PER_SCENE*SOURCE_FPS
    if len(frames)!=expected or not all(x.is_file() and x.stat().st_size>100 for x in frames):
        raise RuntimeError("Missing rendered scene frames.")
    subtitle_filter="fps=24,scale=1280:720:flags=neighbor,subtitles="+str(subtitles.resolve()).replace("\\","/").replace(":","\\:")+":force_style='FontName=DejaVu Sans,FontSize=24,Outline=3,MarginV=30'"
    run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y",
        "-framerate",str(SOURCE_FPS),"-i",str(frames[0].parent/"frame_%06d.png"),
        "-i",str(voice),"-i",str(music),"-i",str(sfx),
        "-filter_complex","[1:a]aresample=48000,volume=1.0[v];[2:a]aresample=48000,volume=0.16[m];[3:a]aresample=48000,volume=0.20[s];[v][m][s]amix=inputs=3:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.94,atrim=duration=80[a]",
        "-vf",subtitle_filter,"-map","0:v:0","-map","[a]",
        "-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p","-r",str(OUTPUT_FPS),
        "-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart","-shortest",str(output)],1800)
    if not output.is_file() or output.stat().st_size<100000: raise RuntimeError("FFmpeg did not create a valid MP4.")
    probe=json.loads(run(["ffprobe","-v","error","-show_entries","format=format_name,duration,size","-show_entries","stream=codec_type,codec_name,width,height,sample_rate","-of","json",str(output)],90))
    video=next((x for x in probe.get("streams",[]) if x.get("codec_type")=="video"),None)
    audio=next((x for x in probe.get("streams",[]) if x.get("codec_type")=="audio"),None)
    duration=float(probe.get("format",{}).get("duration") or 0)
    if not video or not audio or video.get("codec_name")!="h264" or video.get("width")!=WIDTH_OUT or video.get("height")!=HEIGHT_OUT or audio.get("codec_name")!="aac" or duration<79:
        raise RuntimeError("Final MP4 failed codec, resolution, audio-stream or duration QA.")
    run(["ffmpeg","-nostdin","-v","error","-i",str(output),"-f","null","-"],1200)
    volume=run(["ffmpeg","-nostdin","-hide_banner","-i",str(output),"-map","0:a:0","-af","volumedetect","-f","null","-"],180)
    match=re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB",volume)
    if not match or float(match.group(1))<=-42: raise RuntimeError("Final audio failed audible-level QA.")
    return {"status":"passed","duration_seconds":round(duration,3),"resolution":[WIDTH_OUT,HEIGHT_OUT],"frame_rate":OUTPUT_FPS,"video_codec":"h264","audio_codec":"aac","audio_mean_volume_db":float(match.group(1)),"file_bytes":output.stat().st_size,"sha256":file_digest(output),"full_decode":"passed","ffprobe":probe}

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
        story,provider=generate_story(task,episode_id); write_json(out/"script.json",story); receipt["script_provider"]=provider
        frames=render_frames(story,out); thumbnail=make_thumbnail(story,out); contact=make_contact_sheet(frames,out)
        lines=[line for scene in story["scenes"] for line in scene["dialogue"]]
        clips=asyncio.run(synthesize_lines(lines,out)); voice,subtitles=make_voice_track(story,out,clips)
        music,sfx=make_soundtracks(out); video=out/"episode_final.mp4"
        technical=render_video(frames,voice,music,sfx,subtitles,video); write_json(out/"technical_qc.json",technical)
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
        youtube=do_publish(story,video,thumbnail,approval,out)
        hashes={p.name:file_digest(p) for p in out.iterdir() if p.is_file() and p.name not in {"episode_receipt.json","file_hashes.json"}}
        write_json(out/"file_hashes.json",hashes)
        receipt.update({"status":"PUBLISHED_VERIFIED","completed_at":datetime.now(timezone.utc).isoformat(),"video_path":str(video.relative_to(ROOT)),"video_sha256":technical["sha256"],"technical_qc":technical,"youtube":youtube,"file_hashes":hashes})
        write_json(out/"episode_receipt.json",receipt)
        persist_task(task_id,{"status":"completed","production_complete":True,"agent_cycle_complete":True,"completed_at":receipt["completed_at"],"youtube_video_id":youtube["video_id"],"youtube_url":youtube["video_url"],"production_video_sha256":technical["sha256"],"production_receipt":str((out/"episode_receipt.json").relative_to(ROOT)),"next_action":"Episode produced, fully QA-checked, uploaded and public visibility verified."})
        return receipt
    except Exception as error:
        receipt.update({"status":"BLOCKED","blocked_at":datetime.now(timezone.utc).isoformat(),"error":f"{type(error).__name__}: {str(error)[:1800]}","production_complete":False})
        write_json(out/"episode_receipt.json",receipt)
        persist_task(task_id,{"status":"pending","production_complete":False,"last_error":receipt["error"],"last_production_attempt":receipt["blocked_at"],"production_receipt":str((out/"episode_receipt.json").relative_to(ROOT)),"next_action":"Repair the exact recorded blocker and retry this same episode ID."})
        raise

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--task-id",type=int,required=True); parser.add_argument("--episode-id",required=True)
    args=parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,79}",args.episode_id): parser.error("Invalid episode ID.")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"): raise SystemExit("FFmpeg and FFprobe are required.")
    print(json.dumps(produce(args.task_id,args.episode_id),ensure_ascii=False,indent=2)); return 0

if __name__=="__main__":
    raise SystemExit(main())
