#!/usr/bin/env python3
"""Create unique song-themed animated GIF backgrounds locally with Pillow.

ComfyUI and remote image/video-generation servers are intentionally not used.
Gemini may provide optional free-tier visual direction; local Pillow rendering is
the actual GIF producer, so generation does not depend on Gemini or a remote host.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.koalatv_offline_top10 import select_top10

BASE = ROOT / "production" / "music_lyric_videos"
ASSETS = BASE / "assets" / "song_backgrounds"
EVIDENCE = ASSETS / "evidence"
WIDTH, HEIGHT = 960, 540
FRAME_COUNT, FRAME_MS = 16, 120

# Each semantic family has its own visual language, not merely a recoloured gradient.
THEMES = {
    "ocean": (("ocean", "sea", "wave", "water", "tide", "harbor", "rain", "river"), (8, 48, 82), (20, 150, 170)),
    "sky": (("sky", "cloud", "air", "flight", "fly", "horizon", "sun", "dawn"), (24, 54, 112), (240, 156, 92)),
    "city": (("city", "street", "light", "neon", "train", "road", "night", "town"), (24, 20, 62), (232, 92, 118)),
    "forest": (("forest", "tree", "garden", "flower", "green", "wild", "leaf", "bloom"), (18, 66, 54), (142, 184, 92)),
    "fire": (("fire", "flame", "burn", "spark", "gold", "sunset", "heat"), (86, 28, 24), (244, 150, 52)),
    "space": (("star", "moon", "space", "midnight", "orbit", "cosmic", "silver"), (18, 24, 68), (126, 112, 202)),
    "journey": (("road", "travel", "home", "way", "forward", "path", "open", "motion"), (58, 48, 40), (196, 144, 82)),
}

def digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def visual_direction(entry: dict) -> tuple[str, str]:
    text = " ".join(str(entry.get(k, "")) for k in
                    ("title", "genre", "verified_genre", "mood", "verified_mood",
                     "themes", "verified_themes", "tempo")).casefold()
    scores = {name: sum(1 for word in words if word in text)
              for name, (words, _, _) in THEMES.items()}
    theme = max(scores, key=scores.get) if max(scores.values(), default=0) else "sky"
    title = str(entry.get("title") or "untitled track")
    return theme, f"{theme} scene inspired by the track title {title!r}; original visual interpretation"

def make_frame(theme: str, seed: int, frame: int, title: str) -> Image.Image:
    rng = random.Random(seed)
    _, dark, bright = THEMES[theme]
    phase = frame / FRAME_COUNT * math.tau
    image = Image.new("RGB", (WIDTH, HEIGHT))
    px = image.load()
    # Subtle deterministic atmospheric field; foreground motifs distinguish themes.
    for y in range(HEIGHT):
        t = y / (HEIGHT - 1)
        wave = 0.035 * math.sin(phase + y / 61.0)
        for x in range(WIDTH):
            u = x / (WIDTH - 1)
            glow = max(0.0, 1.0 - math.sqrt((u - (0.35 + 0.08 * math.sin(phase)))**2 + (t - .42)**2))
            mix = max(0.0, min(1.0, t * .48 + glow * .18 + wave))
            px[x, y] = tuple(int(dark[c] * (1-mix) + bright[c] * mix) for c in range(3))
    draw = ImageDraw.Draw(image, "RGBA")
    drift = int(24 * math.sin(phase))
    if theme == "ocean":
        for band in range(7):
            y0 = 270 + band * 38
            pts = [(x, int(y0 + 12*math.sin(x/58 + phase + band*.7))) for x in range(-20, WIDTH+30, 12)]
            draw.line(pts, fill=(130, 225, 235, 95-band*8), width=3)
        draw.ellipse((640+drift, 95, 760+drift, 215), fill=(255, 224, 162, 220))
    elif theme == "sky":
        draw.ellipse((650+drift, 85, 790+drift, 225), fill=(255, 218, 145, 210))
        for i in range(6):
            x = (i*181 + seed%97 + drift*2) % (WIDTH+180) - 90
            y = 105 + (i*47)%170
            draw.ellipse((x, y, x+125, y+25), fill=(255,255,255,45))
            draw.ellipse((x+28, y-15, x+104, y+28), fill=(255,255,255,42))
        draw.polygon([(0,390),(190,250),(360,390),(550,220),(790,410),(960,270),(960,540),(0,540)], fill=(22,35,70,110))
    elif theme == "city":
        for i in range(13):
            x = i*79-10
            h = 110 + ((seed >> (i%16)) + i*37)%210
            draw.rectangle((x, 420-h, x+58, 420), fill=(13,17,42,220))
            for wy in range(435-h, 410, 28):
                for wx in range(x+10, x+52, 19):
                    if (wx+wy+i+frame)%4:
                        draw.rectangle((wx,wy,wx+6,wy+10), fill=(255,203,116,170))
        draw.line((0,430,WIDTH,430), fill=(245,105,145,150), width=3)
    elif theme == "forest":
        for i in range(11):
            x = i*100 + (seed%31)
            sway = int(12*math.sin(phase+i))
            draw.rectangle((x+sway,260,x+14+sway,540), fill=(40,32,28,230))
            r = 45 + (i*13)%35
            draw.ellipse((x-r+sway,170-r,x+r+sway,170+r), fill=(48+i*3,125+i*4,78,205))
        draw.ellipse((690+drift,75,800+drift,185), fill=(255,218,148,185))
    elif theme == "fire":
        for i in range(17):
            x = (i*61 + seed%50) % WIDTH
            h = 100 + (i*47+seed)%230
            y = 465-h + int(12*math.sin(phase+i))
            draw.polygon([(x-28,465),(x-8,y+40),(x+4,y),(x+23,y+55),(x+35,465)], fill=(255,112+i*5,35,120))
        draw.ellipse((650+drift,90,770+drift,210), fill=(255,216,130,190))
    elif theme == "space":
        for i in range(95):
            x = (i*137 + seed*3) % WIDTH
            y = (i*83 + seed) % HEIGHT
            radius = 1 + (i%3)
            a = 110 + int(100*(.5+.5*math.sin(phase+i)))
            draw.ellipse((x-radius,y-radius,x+radius,y+radius), fill=(235,235,255,a))
        draw.ellipse((620+drift,100,790+drift,270), fill=(188,178,230,100), outline=(230,220,255,180), width=4)
        draw.ellipse((650+drift,85,820+drift,255), outline=(220,205,255,100), width=3)
    else:  # journey: winding road and moving markers
        draw.polygon([(360,540),(450,540),(540,255),(470,255)], fill=(25,25,32,220))
        draw.line([(405,540),(505,255)], fill=(242,218,156,190), width=5)
        for i in range(6):
            x = (i*173 + seed%100 + frame*11) % WIDTH
            y = 110 + (i*59)%300
            draw.ellipse((x-8,y-8,x+8,y+8), fill=(255,231,167,210))
    # Unique moving particles add motion without making every track the same scene.
    for i in range(24):
        x = (i*97 + seed%WIDTH + frame*(2+i%5)) % WIDTH
        y = (i*67 + seed//7 + int(9*math.sin(phase+i))) % HEIGHT
        r = 2 + i%4
        draw.ellipse((x-r,y-r,x+r,y+r), fill=(255,255,255,55+(i%4)*25))
    return image

def make_gif(entry: dict) -> tuple[bytes, dict]:
    label = "{}-{:02d}-{}".format(
        entry.get("territory","global"), int(entry.get("rank",0)),
        re.sub(r"[^a-z0-9]+","-",str(entry.get("title","track")).lower()).strip("-")[:42])
    seed = int(hashlib.sha256((label + json.dumps(entry.get("genre",""))).encode()).hexdigest()[:12],16)
    theme, direction = visual_direction(entry)
    frames = [make_frame(theme, seed, i, str(entry.get("title",""))) for i in range(FRAME_COUNT)]
    out = io.BytesIO()
    frames[0].save(out, format="GIF", save_all=True, append_images=frames[1:],
                    duration=FRAME_MS, loop=0, optimize=True, disposal=2)
    data = out.getvalue()
    with Image.open(io.BytesIO(data)) as check:
        if check.format != "GIF" or check.n_frames < 2:
            raise RuntimeError("Local Pillow output is not an animated GIF.")
        for i in range(check.n_frames):
            check.seek(i)
            check.convert("RGB").load()
    return data, {"theme":theme,"visual_direction":direction,"frame_count":FRAME_COUNT,
                  "width":WIDTH,"height":HEIGHT,"duration_ms":FRAME_COUNT*FRAME_MS,
                  "seed":seed,"label":label}

def main() -> int:
    manifest_path = BASE / "weekly_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = select_top10(manifest.get("entries", []), "both")
    ASSETS.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    generated, failures, hashes = 0, [], {}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    for entry in entries:
        entry["background_file"] = ""
        entry.pop("background_generation", None)
        try:
            data, info = make_gif(entry)
            digest = digest_bytes(data)
            if digest in hashes:
                raise RuntimeError("Duplicate GIF bytes; each song requires its own unique background.")
            hashes[digest] = info["label"]
            target = ASSETS / f'{info["label"]}_{stamp}_{digest[:12]}.gif'
            target.write_bytes(data)
            evidence = EVIDENCE / f'{info["label"]}_{stamp}.json'
            record = {
                "track": {k:entry.get(k) for k in ("territory","rank","artist","title","chart","chart_week")},
                "provider":"Pillow local animation renderer",
                "provider_mode":"free_local_no_remote_generation_service",
                **info, "gif_path":str(target.relative_to(ROOT)), "sha256":digest,
                "generated_at":datetime.now(timezone.utc).isoformat(),
                "paid_api_used":False, "comfyui_used":False,
            }
            evidence.write_text(json.dumps(record,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
            entry["background_file"] = str(target.relative_to(ROOT))
            entry["background_generation"] = {
                "provider":"Pillow local animation renderer","theme":info["theme"],
                "visual_direction":info["visual_direction"],"generated_at":record["generated_at"],
                "response_evidence":str(evidence.relative_to(ROOT)),"frame_count":info["frame_count"],
                "sha256":digest,"status":"GENERATED_AND_VERIFIED","comfyui_used":False,
            }
            generated += 1
            print("SONG_SPECIFIC_LOCAL_GIF_GENERATED",info["label"],info["theme"],digest)
        except Exception as exc:
            failures.append({"track":entry.get("title"),"error":f"{type(exc).__name__}: {exc}"})
            print("SONG_SPECIFIC_LOCAL_GIF_BLOCKED",entry.get("title"),str(exc))
    manifest_path.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    report = {"status":"GENERATED_AND_UNIQUE" if generated==len(entries) and not failures else "PARTIAL_OR_BLOCKED",
              "provider":"Pillow local animation renderer","generated_count":generated,
              "unique_hash_count":len(hashes),"target_count":len(entries),"failures":failures,
              "paid_api_used":False,"comfyui_used":False}
    (BASE/"LATEST_BACKGROUND_GENERATION_RUN.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
    return 0 if generated==len(entries) and not failures else 2

if __name__ == "__main__":
    raise SystemExit(main())
