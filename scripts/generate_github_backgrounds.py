from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

# Ensure Pillow has JPEG plugin loaded
Image.init()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _render_koala_fallback_jpg(out_path: Path, index: int, width: int = 1280, height: int = 720) -> None:
    """Deterministic local Pillow background generator (no fake LLM claims)."""
    palettes = [
        ((24, 58, 52), (76, 145, 118), (235, 196, 108)),
        ((30, 44, 78), (82, 126, 178), (245, 178, 120)),
        ((48, 34, 66), (124, 88, 152), (248, 190, 142)),
        ((38, 62, 42), (112, 162, 92), (250, 214, 126)),
    ]
    top_c, mid_c, accent_c = palettes[(index - 1) % len(palettes)]

    img = Image.new("RGB", (width, height), top_c)
    draw = ImageDraw.Draw(img)

    # Smooth vertical gradient
    for y in range(height):
        t = y / max(height - 1, 1)
        if t < 0.65:
            k = t / 0.65
            r = int(top_c[0] * (1 - k) + mid_c[0] * k)
            g = int(top_c[1] * (1 - k) + mid_c[1] * k)
            b = int(top_c[2] * (1 - k) + mid_c[2] * k)
        else:
            k = (t - 0.65) / 0.35
            r = int(mid_c[0] * (1 - k) + accent_c[0] * k)
            g = int(mid_c[1] * (1 - k) + accent_c[1] * k)
            b = int(mid_c[2] * (1 - k) + accent_c[2] * k)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Soft eucalyptus / lyric stage shapes
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    cx = int(width * (0.25 + 0.5 * ((index * 7) % 10) / 10))
    cy = int(height * (0.3 + 0.35 * ((index * 3) % 10) / 10))
    r_orb = int(min(width, height) * 0.28)
    gdraw.ellipse((cx - r_orb, cy - r_orb, cx + r_orb, cy + r_orb), fill=(255, 245, 210, 65))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=36))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")

    # Save baseline JPEG cleanly
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="JPEG", quality=90, optimize=True)


def _try_gemini_image_jpg(out_path: Path, index: int, prompt: str) -> tuple[bool, str]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return False, "GEMINI_API_KEY not set"
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        model = os.getenv("AION_IMAGE_MODEL", "imagen-3.0-generate-002")
        resp = client.models.generate_images(
            model=model,
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                output_mime_type="image/jpeg",
                aspect_ratio="16:9",
            ),
        )
        if not resp.generated_images:
            return False, "No image returned by Gemini API"
        raw_bytes = resp.generated_images[0].image.image_bytes
        if not raw_bytes:
            return False, "Empty image_bytes returned"
        with Image.open(io.BytesIO(raw_bytes)) as im:
            im.verify()
        with Image.open(io.BytesIO(raw_bytes)) as im:
            rgb = im.convert("RGB")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            rgb.save(out_path, format="JPEG", quality=90, optimize=True)
        return True, f"gemini:{model}"
    except Exception as exc:
        return False, f"gemini_error:{exc}"


def verify_jpg(path: Path) -> dict:
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"JPG missing or empty: {path}")
    with Image.open(path) as im:
        im.verify()
    with Image.open(path) as im:
        w, h = im.size
        fmt = im.format
    if fmt != "JPEG" or w < 640 or h < 360:
        raise RuntimeError(f"Invalid JPG properties for {path}: format={fmt}, size={w}x{h}")
    return {
        "path": str(path),
        "bytes": path.stat().st_size,
        "width": w,
        "height": h,
        "sha256": _sha256_file(path),
    }


def generate_backgrounds(count: int = 4, out_dir: str = "production/backgrounds") -> dict:
    base_dir = Path(out_dir)
    manifest_path = base_dir / "backgrounds_manifest.json"
    records = []

    for idx in range(1, count + 1):
        jpg_path = base_dir / f"koala_bg_{idx:02d}.jpg"
        prompt = (
            f"Scene {idx} background for a mischievous little koala music video in funny children's "
            f"entertainment style: lush eucalyptus grove, warm sunlight beams, playful musical notes "
            f"floating softly, clean open center space for lyrics, no text or watermarks."
        )
        ok, source = _try_gemini_image_jpg(jpg_path, idx, prompt)
        if not ok:
            _render_koala_fallback_jpg(jpg_path, idx)
            source = f"pillow_fallback ({source})"

        verified = verify_jpg(jpg_path)
        verified["source"] = source
        records.append(verified)

    manifest = {"count": len(records), "backgrounds": records}
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    bg_count = int(os.getenv("KOALA_BG_COUNT", "4"))
    result = generate_backgrounds(count=bg_count)
    print(f"Verified {result['count']} JPG backgrounds -> production/backgrounds/backgrounds_manifest.json")
