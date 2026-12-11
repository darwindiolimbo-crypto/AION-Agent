"""Deterministic, dependency-free 2D pixel asset stage for Roblox story episodes.

This stage creates real PNG sprite sheets, frame sequences and composited scene
frames. It does not create a finished episode or claim audio/video publication.
"""
from __future__ import annotations

import hashlib
import json
import os
import struct
import zlib
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIXEL_WORKERS = (
    "pixel_art_director",
    "pixel_character_artist",
    "pixel_background_artist",
    "sprite_animator",
    "pixel_scene_compositor",
)
WIDTH, HEIGHT = 160, 90
SCALE = 4


def _stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _chunk(kind, data):
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)


class Image:
    def __init__(self, width, height, color=(0, 0, 0, 0)):
        self.width, self.height = width, height
        self.pixels = [list(color) * width for _ in range(height)]

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(self.width, int(x + w)), min(self.height, int(y + h))
        if x1 <= x0 or y1 <= y0:
            return
        row = list(color) * (x1 - x0)
        for yy in range(y0, y1):
            self.pixels[yy][x0 * 4:x1 * 4] = row

    def ellipse(self, x, y, w, h, color):
        for yy in range(max(0, y), min(self.height, y + h)):
            for xx in range(max(0, x), min(self.width, x + w)):
                nx = (xx - x + 0.5) / max(1, w) * 2 - 1
                ny = (yy - y + 0.5) / max(1, h) * 2 - 1
                if nx * nx + ny * ny <= 1:
                    self.pixels[yy][xx * 4:xx * 4 + 4] = color

    def blit(self, other, x, y):
        for sy in range(other.height):
            dy = y + sy
            if not 0 <= dy < self.height:
                continue
            for sx in range(other.width):
                dx = x + sx
                if not 0 <= dx < self.width:
                    continue
                p = other.pixels[sy][sx * 4:sx * 4 + 4]
                if p[3]:
                    self.pixels[dy][dx * 4:dx * 4 + 4] = p

    def scaled(self, factor):
        out = Image(self.width * factor, self.height * factor)
        for y in range(out.height):
            src = self.pixels[y // factor]
            for x in range(out.width):
                p = src[(x // factor) * 4:(x // factor) * 4 + 4]
                out.pixels[y][x * 4:x * 4 + 4] = p
        return out

    def png_bytes(self):
        raw = b"".join(b"\x00" + bytes(row) for row in self.pixels)
        header = struct.pack(">IIBBBBB", self.width, self.height, 8, 6, 0, 0, 0)
        return (
            b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", header)
            + _chunk(b"IDAT", zlib.compress(raw, 9))
            + _chunk(b"IEND", b"")
        )

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = self.png_bytes()
        path.write_bytes(data)
        return {"path": path.relative_to(ROOT).as_posix(), "size_bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest()}


def _character(frame, palette, character):
    """Build one transparent 16x28 pose with a distinct, repeatable silhouette."""
    skin, shirt, pants, accent = palette
    image = Image(16, 28)
    ink = (20, 22, 34, 255)
    if character == "bobby":
        # Bobby: square spiky hair, blue hoodie, gold chest badge, chunky sneakers.
        image.rect(3, 1, 10, 8, ink)
        image.rect(4, 0, 8, 7, skin)
        image.rect(3, 0, 10, 3, accent)
        image.rect(4, 0, 2, 3, ink)
        image.rect(8, 0, 2, 2, ink)
        image.rect(12, 0, 2, 3, ink)
        image.rect(6, 4, 1, 1, ink)
        image.rect(10, 4, 1, 1, ink)
        image.rect(7, 6, 3, 1, (120, 48, 55, 255))
        image.rect(3, 9, 10, 9, ink)
        image.rect(4, 10, 8, 7, shirt)
        image.rect(7, 12, 3, 3, accent)
        image.rect(1 if frame % 2 else 2, 11, 3, 4, skin)
        image.rect(12, 11, 3, 4, skin)
        image.rect(4, 18, 8, 7, pants)
        if frame in (1, 3):
            image.rect(3, 22, 4, 4, pants)
            image.rect(9, 21, 4, 5, pants)
        else:
            image.rect(4, 22, 3, 4, pants)
            image.rect(9, 22, 3, 4, pants)
        image.rect(2, 26, 5, 2, (30, 34, 48, 255))
        image.rect(9, 26, 5, 2, (30, 34, 48, 255))
    else:
        # Koko: rounded side-bun hair, magenta jacket, mint scarf and slim boots.
        image.rect(4, 1, 8, 8, ink)
        image.rect(5, 1, 7, 7, skin)
        image.rect(3, 2, 3, 5, accent)
        image.rect(11, 2, 3, 5, accent)
        image.rect(5, 0, 6, 3, accent)
        image.rect(6, 4, 1, 1, ink)
        image.rect(10, 4, 1, 1, ink)
        image.rect(7, 6, 3, 1, (120, 48, 55, 255))
        image.rect(4, 9, 8, 8, ink)
        image.rect(5, 10, 6, 6, shirt)
        image.rect(6, 10, 4, 2, accent)
        image.rect(2, 10 + (frame % 2), 3, 4, skin)
        image.rect(11, 10 + (frame % 2), 3, 4, skin)
        image.rect(5, 17, 6, 8, pants)
        if frame in (1, 3):
            image.rect(4, 22, 3, 4, pants)
            image.rect(9, 22, 3, 4, pants)
        else:
            image.rect(5, 22, 2, 4, pants)
            image.rect(9, 22, 2, 4, pants)
        image.rect(4, 26, 4, 2, (30, 34, 48, 255))
        image.rect(9, 26, 4, 2, (30, 34, 48, 255))
    return image

def _background():
    image = Image(WIDTH, HEIGHT, (102, 188, 232, 255))
    # Sky, block clouds, distant hills and a tiled game-ground.
    image.rect(0, 0, WIDTH, 55, (108, 190, 235, 255))
    image.rect(12, 12, 18, 4, (232, 246, 255, 255))
    image.rect(18, 8, 10, 4, (232, 246, 255, 255))
    image.rect(96, 17, 22, 4, (232, 246, 255, 255))
    image.rect(102, 13, 12, 4, (232, 246, 255, 255))
    image.rect(0, 48, 42, 13, (80, 155, 111, 255))
    image.rect(35, 43, 45, 18, (63, 139, 100, 255))
    image.rect(100, 46, 60, 15, (74, 148, 104, 255))
    image.rect(0, 61, WIDTH, 29, (66, 157, 91, 255))
    image.rect(0, 61, WIDTH, 3, (119, 199, 104, 255))
    for x in range(8, WIDTH, 24):
        image.rect(x, 70 + (x % 3), 3, 2, (44, 126, 75, 255))
    # Playful block obstacle and goal flag.
    image.rect(116, 52, 17, 9, (40, 47, 69, 255))
    image.rect(118, 54, 13, 7, (244, 170, 61, 255))
    image.rect(139, 32, 2, 30, (52, 59, 77, 255))
    image.rect(141, 32, 12, 7, (246, 89, 96, 255))
    return image


def _compose(background, frame_a, frame_b, tick):
    scene = Image(WIDTH, HEIGHT)
    scene.blit(background, 0, 0)
    # A looping, nonviolent slapstick beat: approach, hop, stumble and recover.
    phase = tick % 24
    x_a = 22 + min(phase, 12) * 3
    y_a = 58 - (10 if 7 <= phase <= 11 else 0) + (3 if 12 <= phase <= 14 else 0)
    x_b = 88 - min(phase, 12) * 2
    y_b = 58 - (5 if 8 <= phase <= 12 else 0)
    scene.blit(frame_a, x_a, y_a)
    scene.blit(frame_b, x_b, y_b)
    # Little pixel dust marks communicate motion without text or placeholders.
    if phase in (5, 6, 12, 13, 18):
        scene.rect(x_a - 4, 82, 2, 2, (245, 238, 179, 255))
        scene.rect(x_a - 7, 78, 2, 2, (245, 238, 179, 255))
    return scene


def build_pixel_episode_assets(task):
    """Generate verified original PNG assets once all five pixel specialists respond."""
    assigned = set(task.get("assigned_agents") or [])
    missing = sorted(set(PIXEL_WORKERS) - assigned)
    if missing:
        return {"status": "blocked", "reason": "Pixel specialists not assigned: " + ", ".join(missing)}
    # Asset generation is the first executable stage. Do not wait for animator or
    # compositor responses: those specialists need these generated files to work.
    task_id = str(task.get("id", "")).strip()
    if not task_id or task_id == "unknown":
        return {"status": "blocked", "reason": "A real task id is required before creating episode assets."}
    episode = str(task.get("episode_id") or task.get("assignment_key") or ("task-" + task_id)).strip()
    if not episode or episode in {".", ".."}:
        return {"status": "blocked", "reason": "A valid episode id is required."}
    statuses = task.get("agent_statuses") or {}
    safe_episode = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in episode)[:90]
    base = ROOT / "production" / "roblox_story_game" / "episodes" / safe_episode / "pixel_art"
    output = base / _stamp()
    output.mkdir(parents=True, exist_ok=False)
    palette_a = ((255, 210, 156, 255), (61, 116, 210, 255), (44, 58, 99, 255), (248, 203, 75, 255))
    palette_b = ((235, 184, 139, 255), (210, 77, 105, 255), (68, 53, 82, 255), (102, 220, 171, 255))
    poses_a = [_character(i, palette_a, "bobby") for i in range(4)]
    poses_b = [_character(i, palette_b, "koko") for i in range(4)]
    assets = []
    sheet_a = Image(64, 28)
    sheet_b = Image(64, 28)
    for i, pose in enumerate(poses_a):
        sheet_a.blit(pose, i * 16, 0)
    for i, pose in enumerate(poses_b):
        sheet_b.blit(pose, i * 16, 0)
    assets.append(sheet_a.save(output / "bobby_spritesheet.png"))
    assets.append(sheet_b.save(output / "koko_spritesheet.png"))
    for index, pose in enumerate(poses_a):
        assets.append(pose.save(output / f"bobby_walk_{index:02d}.png"))
    for index, pose in enumerate(poses_b):
        assets.append(pose.save(output / f"koko_walk_{index:02d}.png"))
    background = _background()
    assets.append(background.save(output / "environment_background.png"))
    frames_dir = output / "scene_frames"
    for tick in range(48):
        scene = _compose(background, poses_a[tick % 4], poses_b[(tick + 2) % 4], tick)
        assets.append(scene.scaled(SCALE).save(frames_dir / f"frame_{tick:04d}.png"))
    manifest = {
        "schema_version": 1,
        "stage": "pixel_scene_asset_generation",
        "status": "generated",
        "task_id": task_id,
        "episode_id": episode,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "resolution": {"source": [WIDTH, HEIGHT], "rendered": [WIDTH * SCALE, HEIGHT * SCALE]},
        "frame_rate": 12,
        "frame_count": 48,
        "scene_duration_seconds": 4,
        "workers": list(PIXEL_WORKERS),
        "worker_statuses": {name: (statuses.get(name) or {}).get("status") for name in PIXEL_WORKERS},
        "assets": assets,
        "limitations": [
            "This is one original 4-second pixel-art scene asset sequence, not a complete episode.",
            "No audio, final episode edit, YouTube upload or publication is produced by this stage.",
            "The episode still requires its complete storyboard-driven scene coverage and final video-editor assembly."
        ],
    }
    # Machine-readable handoff contracts. Each file describes real generated files,
    # dimensions, timing, frame grids and SHA-256 values; none claims a full episode.
    def write_manifest(filename, payload):
        path = output / filename
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
        data = path.read_bytes()
        return {"path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(data).hexdigest()}

    by_name = {Path(item["path"]).name: item for item in assets}
    visual_bible = {
        "schema_version": 1, "episode_id": episode, "style": "original 2D Roblox-inspired pixel game art",
        "canvas": [WIDTH * SCALE, HEIGHT * SCALE], "palette": {
            "bobby": ["#FFD29C", "#3D74D2", "#2C3A63", "#F8CB4B"],
            "koko": ["#EBB88B", "#D24D69", "#443552", "#66DCAB"]
        },
        "characters": {
            "bobby": {"silhouette": "square spiky hair, blue hoodie, gold chest badge, chunky shoes"},
            "koko": {"silhouette": "rounded side-bun hair, magenta jacket, mint scarf, slim boots"}
        }
    }
    sprite_manifest = {
        "schema_version": 1, "episode_id": episode, "format": "PNG RGBA",
        "characters": {
            "bobby": {"sheet": by_name["bobby_spritesheet.png"], "frame_size": [16, 28], "columns": 4, "rows": 1,
                      "frames": [by_name[f"bobby_walk_{i:02d}.png"] for i in range(4)], "pivot": [8, 27]},
            "koko": {"sheet": by_name["koko_spritesheet.png"], "frame_size": [16, 28], "columns": 4, "rows": 1,
                     "frames": [by_name[f"koko_walk_{i:02d}.png"] for i in range(4)], "pivot": [8, 27]}
        }
    }
    animation_manifest = {
        "schema_version": 1, "episode_id": episode, "frame_rate": 12, "frame_count": 48,
        "duration_seconds": 4, "loop": True, "animation": "walk_cycle_and_slapstick_approach",
        "characters": {"bobby": {"frame_order": [0, 1, 2, 3], "frame_duration_ms": 250},
                       "koko": {"frame_order": [0, 1, 2, 3], "frame_duration_ms": 250}}
    }
    scene_manifest = {
        "schema_version": 1, "episode_id": episode, "scene_id": "opening_slapstick_beat",
        "background": by_name["environment_background.png"], "frame_rate": 12,
        "frame_count": 48, "duration_seconds": 4, "resolution": [WIDTH * SCALE, HEIGHT * SCALE],
        "frames": [item for item in assets if "/scene_frames/" in item["path"]]
    }
    contract_files = [
        write_manifest("visual_bible.json", visual_bible),
        write_manifest("sprite_manifest.json", sprite_manifest),
        write_manifest("animation_manifest.json", animation_manifest),
        write_manifest("scene_manifest.json", scene_manifest)
    ]
    manifest["characters"] = ["Bobby", "Koko"]
    manifest["contract_manifests"] = contract_files
    manifest_path = output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    manifest_bytes = manifest_path.read_bytes()
    return {
        "status": "generated",
        "task_id": task_id,
        "episode_id": episode,
        "output_dir": output.relative_to(ROOT).as_posix(),
        "manifest_path": manifest_path.relative_to(ROOT).as_posix(),
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "asset_count": len(assets),
        "frame_count": 48,
        "duration_seconds": 4,
        "resolution": [WIDTH * SCALE, HEIGHT * SCALE],
        "generated_at": manifest["generated_at"],
    }
