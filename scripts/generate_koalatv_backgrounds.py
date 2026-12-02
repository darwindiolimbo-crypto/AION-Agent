#!/usr/bin/env python3
"""Create original abstract animated GIF backgrounds with Pillow (no remote service)."""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.koalatv_offline_top10 import select_top10
BASE = ROOT / "production" / "music_lyric_videos"
ASSETS = BASE / "assets"
EVIDENCE = BASE / "background_generation_evidence"
WIDTH, HEIGHT = 960, 540
FRAME_COUNT, FRAME_MS = 12, 120


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def palette_for(entry: dict) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    identity = "|".join(str(entry.get(k, "")) for k in ("territory", "rank", "artist", "title"))
    digest = hashlib.sha256(identity.encode("utf-8")).digest()
    a = (28 + digest[0] // 5, 24 + digest[1] // 5, 48 + digest[2] // 4)
    b = (18 + digest[3] // 7, 35 + digest[4] // 5, 55 + digest[5] // 4)
    return a, b


def make_frame(entry: dict, frame: int) -> Image.Image:
    a, b = palette_for(entry)
    image = Image.new("RGB", (WIDTH, HEIGHT))
    draw_base = ImageDraw.Draw(image)
    phase = 2 * math.pi * frame / FRAME_COUNT
    for y in range(HEIGHT):
        t = y / (HEIGHT - 1)
        wave = 0.5 + 0.5 * math.sin(phase + t * 2.2)
        mix = max(0.0, min(1.0, 0.30 + 0.42 * t + 0.10 * wave))
        color = tuple(int(a[k] * (1 - mix) + b[k] * mix) for k in range(3))
        draw_base.line((0, y, WIDTH, y), fill=color)
    haze = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(haze)
    seed = int(hashlib.sha256(str(entry.get("title", "")).encode()).hexdigest()[:8], 16)
    for i in range(7):
        angle = phase + i * (2 * math.pi / 7) + (seed % 31) / 31
        cx = int(WIDTH * (0.5 + 0.38 * math.cos(angle)))
        cy = int(HEIGHT * (0.5 + 0.30 * math.sin(angle * 0.83)))
        radius = 36 + (i * 13) % 58
        alpha = 25 + (i * 7) % 25
        draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius),
                     fill=(150 + i * 10, 170 + i * 8, 235, alpha))
    haze = haze.filter(ImageFilter.GaussianBlur(32))
    image = Image.alpha_composite(image.convert("RGBA"), haze)
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ImageDraw.Draw(overlay).ellipse((210, 105, 750, 435), fill=(8, 12, 24, 34))
    image = Image.alpha_composite(image, overlay)
    return image.convert("RGB").quantize(colors=128)


def main() -> int:
    manifest_path = BASE / "weekly_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = select_top10(manifest.get("entries", []), "both")
    ASSETS.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    failures, generated = [], 0

    for entry in entries:
        label = "{}-{:02d}-{}".format(
            entry["territory"], int(entry["rank"]),
            re.sub(r"[^a-z0-9]+", "-", entry["title"].lower()).strip("-")[:48],
        )
        try:
            target = ASSETS / (label + ".gif")
            evidence_path = EVIDENCE / (label + ".json")
            if target.exists() or evidence_path.exists():
                if not target.is_file() or not evidence_path.is_file():
                    raise RuntimeError("Existing background or evidence is incomplete; preserving both for manual reconciliation.")
                existing = json.loads(evidence_path.read_text(encoding="utf-8"))
                if existing.get("sha256") != sha256(target):
                    raise RuntimeError("Existing background hash does not match its evidence; preserving it for manual reconciliation.")
                if existing.get("track", {}).get("title") != entry.get("title") or existing.get("track", {}).get("rank") != entry.get("rank"):
                    raise RuntimeError("Existing background belongs to a different chart entry; preserving it.")
                entry["background_file"] = str(target.relative_to(ROOT))
                entry["background_generation"] = {
                    "provider": "pillow_procedural",
                    "model": existing["model"],
                    "prompt_provider": "local_template",
                    "generated_at": existing["generated_at"],
                    "prompt": existing["prompt"],
                    "visual_relevance": existing["visual_relevance"],
                    "response_evidence": str(evidence_path.relative_to(ROOT)),
                    "frame_count": existing["frame_count"],
                    "sha256": existing["sha256"],
                    "status": "GENERATED_AND_VERIFIED",
                }
                generated += 1
                print("GIF_REUSED_VERIFIED", label, existing["sha256"])
                continue
            frames = [make_frame(entry, n) for n in range(FRAME_COUNT)]
            frames[0].save(target, save_all=True, append_images=frames[1:],
                           duration=FRAME_MS, loop=0, optimize=False, disposal=2)
            with Image.open(target) as gif:
                if gif.format != "GIF" or gif.n_frames != FRAME_COUNT:
                    raise RuntimeError("GIF frame verification failed")
                width, height = gif.size
                duration = 0
                for i in range(gif.n_frames):
                    gif.seek(i)
                    gif.convert("RGB").load()
                    duration += int(gif.info.get("duration", 0))
            if width < 640 or height < 360 or duration < 1000:
                raise RuntimeError("GIF failed minimum dimensions or motion duration")
            stamp = datetime.now(timezone.utc).isoformat()
            digest = sha256(target)
            prompt = "Original abstract animated gradient, drifting soft-focus light orbs, seamless loop, lyric-safe uncluttered center; no text, logos, artist likeness, album art, or copied imagery."
            relevance = "Decorative abstract visual keyed only by a deterministic track identifier; it does not assert or depict the song's lyrics, artist, or official music video."
            record = {
                "track": {k: entry.get(k) for k in ("territory", "rank", "artist", "title", "chart_week")},
                "provider": "pillow_procedural",
                "model": "Pillow 10-compatible procedural renderer",
                "prompt": prompt,
                "visual_relevance": relevance,
                "gif_path": str(target.relative_to(ROOT)),
                "sha256": digest,
                "frame_count": FRAME_COUNT,
                "width": width,
                "height": height,
                "duration_ms": duration,
                "generated_at": stamp,
                "paid_api_used": False,
            }
            evidence_path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            entry["background_file"] = str(target.relative_to(ROOT))
            entry["background_generation"] = {
                "provider": "pillow_procedural",
                "model": record["model"],
                "prompt_provider": "local_template",
                "generated_at": stamp,
                "prompt": prompt,
                "visual_relevance": relevance,
                "response_evidence": str(evidence_path.relative_to(ROOT)),
                "frame_count": FRAME_COUNT,
                "sha256": digest,
                "status": "GENERATED_AND_VERIFIED",
            }
            generated += 1
            print("GIF_GENERATED", label, digest)
        except Exception as exc:
            failures.append({"track": label, "error": f"{type(exc).__name__}: {exc}"})
            print("GIF_BLOCKED", label, str(exc))

    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = {"status": "GENERATED" if not failures and generated == 20 else "PARTIAL_OR_BLOCKED",
              "generated_count": generated, "target_count": 20, "failures": failures,
              "provider": "pillow_procedural", "paid_api_used": False}
    (BASE / "LATEST_BACKGROUND_GENERATION_RUN.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if generated == 20 and not failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
