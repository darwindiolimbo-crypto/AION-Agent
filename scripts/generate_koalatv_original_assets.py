#!/usr/bin/env python3
"""Generate original, locally synthesized KoalaTV chart-inspired music packages.

No commercial recording, sampled audio, copied lyrics, paid API, or remote media
service is used. Chart artist/title data remains provenance only; creative metadata
is explicitly KoalaTV Original and must never be represented as the chart recording.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import re
import sys
import wave
from array import array
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.koalatv_offline_top10 import select_top10

BASE = ROOT / "production" / "music_lyric_videos"
ASSETS = BASE / "assets"
AUDIO_DIR = ASSETS / "original_audio"
LYRIC_DIR = ASSETS / "original_lyrics"
ART_DIR = ASSETS / "original_artwork"
EVIDENCE_DIR = ASSETS / "original_evidence"
SAMPLE_RATE = 22050
DURATION_SECONDS = 180  # target only; no synthetic audio is generated
WORDS_A = ("Afterglow", "Open Roads", "Paper Skies", "Golden Hour", "Quiet Fire",
           "New Signals", "Blue Horizon", "Little Sparks", "Wildflower", "Soft Thunder",
           "Brighter Days", "Midnight Maps", "Distant Summer", "Silver Lining",
           "City Lights", "Evergreen", "Ocean Eyes", "Falling Forward",
           "Higher Ground", "Homeward")
WORDS_B = ("Rising", "Again", "Within", "Tonight", "Unfolding", "Calling",
           "Awake", "Together", "In Motion", "Over Water", "On the Way",
           "After Rain", "Into Color", "Beyond Fear", "Finding Home",
           "All Around", "In Bloom", "Still Here", "New Light", "Forever")

LYRIC_COUPLETS = (
    ("The streetlights paint the rain in gold", "We find a story yet untold"),
    ("A paper moon above the town", "We lift our hopes and set them down"),
    ("The river keeps a silver tune", "We chase the edge of afternoon"),
    ("A window opens to the breeze", "The world is wider than it seems"),
    ("We leave our footprints near the sea", "And let the tide set our hearts free"),
    ("The rooftops catch the morning blue", "A thousand paths are breaking through"),
    ("The quiet carries us along", "A little courage becomes a song"),
    ("The old roads bend beneath the trees", "We learn to move with changing seas"),
    ("A spark can wake a sleeping sky", "A small beginning learns to fly"),
    ("The city hums in amber light", "We keep our promises tonight"),
    ("The mountain air is clear and wide", "We find the strength we keep inside"),
    ("A lantern sways beside the gate", "We choose the road and not the wait"),
    ("The clouds move on beyond the hill", "Our open hands are reaching still"),
    ("A distant train begins to glow", "It takes the dreams we used to know"),
    ("The garden wakes in shades of green", "The best of us is yet unseen"),
    ("We count the stars above the bay", "And leave a little fear behind today"),
    ("A thousand colors cross the dawn", "We keep the light and travel on"),
    ("The wind can turn the turning page", "We meet the world with open faith"),
    ("The midnight trains are rolling slow", "We hold the warmth we came to know"),
    ("A clear horizon calls our name", "We rise again without the same"),
    ("The harbor bells begin to ring", "A simple hope can change a thing"),
    ("The forest keeps its steady sound", "A softer kind of strength is found"),
    ("The open road is not a race", "We find our rhythm, find our place"),
    ("A quiet heart can still be brave", "A new tomorrow is ours to make"),
    ("The evening folds the day away", "We keep the good that chose to stay"),
    ("The early light touches the stone", "No one has to walk alone"),
    ("The waves return, the lights remain", "We learn the shape of joy and change"),
    ("A little warmth can cross the miles", "And turn the hardest road to smiles"),
    ("The seasons write in moving leaves", "We hold the things our hearts believe"),
    ("The first note rises from the room", "And makes a little space to bloom"),
    ("The sky is wide above the wires", "We carry more than old desires"),
    ("A steady pulse beneath our feet", "Turns separate steps to one heartbeat"),
    ("The colors settle after rain", "We find the courage to begin again"),
    ("A new horizon takes its time", "We meet it with a clearer mind"),
    ("The night may ask us to be strong", "We answer with a hopeful song"),
    ("The road is long but not unknown", "We build a place to call our own"),
    ("The sunlight spills across the floor", "We open up another door"),
    ("A gentle rhythm fills the air", "A little wonder everywhere"),
    ("We keep a promise to the sea", "To live as wide as we can be"),
    ("The stars are quiet overhead", "We follow where our dreams are led"),
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def slug_for(entry: dict) -> str:
    raw = f"{entry.get('chart_week')}|{entry.get('territory')}|{entry.get('rank')}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def timestamp_lrc(seconds: float) -> str:
    minutes = int(seconds // 60)
    secs = seconds - minutes * 60
    return f"[{minutes:02d}:{secs:05.2f}]"


def timestamp_srt(seconds: float) -> str:
    millis = round(seconds * 1000)
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def original_lyrics(seed: int, title: str) -> list[str]:
    # Each track receives its own deterministic selection and order of original couplets.
    rng = random.Random(seed)
    couplets = rng.sample(LYRIC_COUPLETS, 12)
    lines = [line for couplet in couplets for line in couplet]
    # The title is introduced as a KoalaTV original work, not as the chart recording.
    lines[10] = f"{title}, we are finding our way"
    lines[11] = "A brand new page begins today"
    return lines


def write_lyrics(seed: int, title: str, lrc_path: Path, srt_path: Path) -> int:
    lines = original_lyrics(seed, title)
    step = DURATION_SECONDS / len(lines)
    lrc = []
    srt = []
    for index, line in enumerate(lines):
        start = index * step
        end = min(DURATION_SECONDS, (index + 1) * step - 0.08)
        lrc.append(timestamp_lrc(start) + line)
        srt.extend((str(index + 1), f"{timestamp_srt(start)} --> {timestamp_srt(end)}", line, ""))
    lrc_path.write_text("\n".join(lrc) + "\n", encoding="utf-8")
    srt_path.write_text("\n".join(srt), encoding="utf-8")
    return len(lines)


def midi_frequency(note: int) -> float:
    return 440.0 * (2.0 ** ((note - 69) / 12.0))


def synthesize_original_instrumental(path: Path, seed: int) -> None:
    """Disabled: oscillator audio is a placeholder and is never release-eligible."""
    raise RuntimeError("NO_GENUINE_AUDIO_PROVIDER: oscillator-generated placeholder audio is prohibited; supply a real full-length original recording with provenance and vocal-alignment evidence.")
    if path.exists() and path.stat().st_size > 44:
        return
    bpm = 96 + (seed % 25)
    beat_seconds = 60.0 / bpm
    root = 48 + (seed % 7)
    scale = (0, 2, 4, 5, 7, 9, 11, 12)
    rng = random.Random(seed)
    chord_degrees = tuple(rng.choice((0, 3, 4, 5)) for _ in range(4))
    melody_steps = tuple(rng.choice((0, 2, 3, 4, 5, 7, 9, 11)) for _ in range(16))
    chord_notes = []
    bass_notes = []
    for bar in range(16):
        degree = chord_degrees[bar % len(chord_degrees)]
        chord_root = root + scale[degree]
        chord_notes.append(tuple(midi_frequency(chord_root + interval) for interval in (0, 4, 7)))
        bass_notes.append(midi_frequency(chord_root - 12))
    melody_freqs = [midi_frequency(root + 12 + scale[n % len(scale)]) for n in melody_steps]
    total = SAMPLE_RATE * DURATION_SECONDS
    samples = array("h")
    two_pi = 2.0 * math.pi
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        for index in range(total):
            t = index / SAMPLE_RATE
            beat_position = t / beat_seconds
            beat_index = int(beat_position)
            beat_phase = beat_position - beat_index
            bar_index = (beat_index // 4) % 16
            eighth_index = int(t / (beat_seconds / 2.0)) % len(melody_freqs)
            eighth_phase = (t / (beat_seconds / 2.0)) % 1.0

            # Warm triad pad, plucked lead and rounded bass.
            chord = chord_notes[bar_index]
            pad = (math.sin(two_pi * chord[0] * t)
                   + 0.72 * math.sin(two_pi * chord[1] * t)
                   + 0.58 * math.sin(two_pi * chord[2] * t)) * 0.075
            lead_env = min(1.0, eighth_phase * 12.0) * max(0.0, 1.0 - eighth_phase * 1.1)
            lead_freq = melody_freqs[eighth_index]
            lead = (math.sin(two_pi * lead_freq * t)
                    + 0.18 * math.sin(two_pi * lead_freq * 2.0 * t)) * 0.16 * lead_env
            bass_env = max(0.0, 1.0 - beat_phase * 0.82)
            bass = math.sin(two_pi * bass_notes[bar_index] * t) * 0.16 * bass_env

            # Original synthesized kick/snare/hat accents; no samples are embedded.
            kick_env = math.exp(-beat_phase * 18.0)
            kick = math.sin(two_pi * (48.0 + 22.0 * kick_env) * t) * 0.15 * kick_env
            snare_phase = (beat_phase if beat_index % 2 == 1 else 1.0)
            snare_env = math.exp(-snare_phase * 22.0) if beat_index % 2 == 1 else 0.0
            snare = (math.sin(two_pi * 185.0 * t) + math.sin(two_pi * 311.0 * t)) * 0.035 * snare_env
            hat_phase = (t / (beat_seconds / 2.0)) % 1.0
            hat_env = math.exp(-hat_phase * 35.0)
            hat = math.sin(two_pi * (3600.0 + (seed % 700)) * t) * 0.018 * hat_env
            fade_in = min(1.0, t / 1.5)
            fade_out = min(1.0, (DURATION_SECONDS - t) / 2.0)
            value = max(-0.92, min(0.92, (pad + lead + bass + kick + snare + hat) * fade_in * fade_out))
            samples.append(int(value * 32767))
        output.writeframes(samples.tobytes())


def make_artwork(path: Path, title: str, seed: int) -> None:
    if path.exists() and path.stat().st_size > 0:
        return
    width, height = 1280, 720
    image = Image.new("RGB", (width, height))
    pixels = image.load()
    a = (24 + seed % 52, 28 + (seed // 5) % 45, 72 + (seed // 11) % 70)
    b = (12 + (seed // 13) % 35, 92 + (seed // 17) % 65, 118 + (seed // 23) % 85)
    for y in range(height):
        mix = y / (height - 1)
        color = tuple(int(a[i] * (1 - mix) + b[i] * mix) for i in range(3))
        for x in range(width):
            pixels[x, y] = color
    draw = ImageDraw.Draw(image, "RGBA")
    for n in range(9):
        x = (seed * (n + 5) * 37) % width
        y = (seed * (n + 11) * 19) % height
        radius = 34 + (n * 17) % 105
        draw.ellipse((x-radius, y-radius, x+radius, y+radius),
                     fill=(165 + n * 8, 195 + n * 5, 255, 28))
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    title_font = ImageFont.truetype(font_path, 58)
    small_font = ImageFont.truetype(font_path, 26)
    draw.rounded_rectangle((64, 500, 1216, 660), radius=28, fill=(0, 0, 0, 150))
    draw.text((96, 526), title[:38], font=title_font, fill=(255, 255, 255, 255))
    draw.text((100, 615), "KOALATV ORIGINAL • ORIGINAL INSTRUMENTAL", font=small_font,
              fill=(220, 235, 255, 255))
    image.save(path, format="PNG", optimize=True)


def main() -> int:
    BASE.mkdir(parents=True, exist_ok=True)
    report = {
        "status": "BLOCKED_NO_GENUINE_AUDIO_PROVIDER",
        "target_count": 20,
        "generated_count": 0,
        "failures": [{
            "error": "No configured free provider can create complete original music and vocals. Placeholder audio, template lyrics and test assets are prohibited."
        }],
        "paid_api_used": False,
        "release_status": "NOT_AUTHORIZED",
    }
    (BASE / "LATEST_ORIGINAL_ASSET_GENERATION_RUN.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + chr(10), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 2

    manifest_path = BASE / "weekly_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    selected = select_top10(manifest.get("entries", []), "both")
    for directory in (AUDIO_DIR, LYRIC_DIR, ART_DIR, EVIDENCE_DIR):
        directory.mkdir(parents=True, exist_ok=True)

    generated = []
    failures = []
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    for entry in selected:
        label = slug_for(entry)
        seed = int(label[:8], 16)
        region_code = "PH" if entry.get("territory") == "philippines" else "GL"
        title = f"{WORDS_A[(seed >> 4) % len(WORDS_A)]} {WORDS_B[(seed >> 10) % len(WORDS_B)]} {region_code}{int(entry.get('rank', 0)):02d}"
        audio = AUDIO_DIR / f"{label}.wav"
        lrc = LYRIC_DIR / f"{label}.lrc"
        srt = LYRIC_DIR / f"{label}.srt"
        artwork = ART_DIR / f"{label}.png"
        evidence = EVIDENCE_DIR / f"{label}.json"
        try:
            existing_assets = (audio, lrc, srt, artwork)
            if not evidence.exists() and any(path.exists() for path in existing_assets):
                raise RuntimeError("Unverified pre-existing media found without provenance; preserving it for manual reconciliation.")
            synthesize_original_instrumental(audio, seed)
            if not lrc.exists() and not srt.exists():
                write_lyrics(seed, title, lrc, srt)
            elif not lrc.exists() or not srt.exists():
                raise RuntimeError("Partial pre-existing lyric package found; preserving it instead of overwriting.")
            make_artwork(artwork, title, seed)
            # Decode and validate media outputs before recording the manifest links.
            with wave.open(str(audio), "rb") as stream:
                if stream.getnchannels() != 1 or stream.getframerate() != SAMPLE_RATE:
                    raise RuntimeError("Original WAV audio format verification failed")
                if stream.getnframes() < SAMPLE_RATE * 55:
                    raise RuntimeError("Original WAV audio is unexpectedly short")
            expected_lines = original_lyrics(seed, title)
            actual_lrc = [line[10:] for line in lrc.read_text(encoding="utf-8").splitlines()
                          if line.startswith("[") and len(line) >= 10]
            if actual_lrc != expected_lines:
                raise RuntimeError("Existing LRC text does not match this original generation; preserving it.")
            if len([line for line in lrc.read_text(encoding="utf-8").splitlines() if line.startswith("[")]) < 20:
                raise RuntimeError("Original LRC has too few timed lyric cues")
            with Image.open(artwork) as image:
                if image.format != "PNG" or image.size != (1280, 720):
                    raise RuntimeError("Original artwork failed PNG/dimension verification")
                image.verify()

            original_artist = "KoalaTV Original"
            creative_work = {
                "is_original": True,
                "artist": original_artist,
                "title": title,
                "content_type": "original instrumental with original timed lyrics",
                "chart_relationship": "trend reference only; not the chart recording, artist, or lyrics",
            }
            if entry.get("creative_work") not in (None, creative_work):
                raise RuntimeError("Existing original creative metadata differs; preserving it for manual reconciliation.")
            entry.setdefault("creative_work", creative_work)
            entry["original_work_rights"] = {
                "status": "OWNER_ATTESTED",
                "rights_holder": "KoalaTV",
                "attestation_source": "explicit_channel_owner_directive_2026-12-03",
                "license_reference": f"KOALATV-AION-ORIGINAL-{label}",
                "evidence_file": str(evidence.relative_to(ROOT)),
                "scope": "AION-generated original instrumental, lyrics, artwork and rendered video only; excludes chart masters, chart compositions, chart lyrics and all third-party materials.",
                "youtube_upload_authorized": True,
                "note": "Rights-holder attribution is based on the channel owner's explicit instruction for AION-created original assets, not on Gemini inference. Gemini may validate the generation evidence but must not invent or attest ownership of third-party works.",
            }
            entry["audio_file"] = str(audio.relative_to(ROOT))
            entry["lyrics_file"] = str(lrc.relative_to(ROOT))
            entry["srt_file"] = str(srt.relative_to(ROOT))
            entry["artwork_file"] = str(artwork.relative_to(ROOT))
            record = {
                "status": "GENERATED_AND_VERIFIED",
                "method": "deterministic procedural instrumental synthesis and original lyric composition",
                "provider": "local_python",
                "model": None,
                "paid_api_used": False,
                "source_recording_used": False,
                "source_lyrics_used": False,
                "duration_seconds": DURATION_SECONDS,
                "sample_rate": SAMPLE_RATE,
                "lyric_cues": 24,
                "generated_at": now,
                "audio_sha256": sha256(audio),
                "lrc_sha256": sha256(lrc),
                "srt_sha256": sha256(srt),
                "artwork_sha256": sha256(artwork),
                "evidence_file": str(evidence.relative_to(ROOT)),
            }
            evidence_payload = {
                "creative_work": entry["creative_work"],
                "chart_reference": {
                    "territory": entry.get("territory"), "rank": entry.get("rank"),
                    "chart": entry.get("chart"), "chart_week": entry.get("chart_week"),
                    "source_url": entry.get("source_url"),
                    "artist": entry.get("artist"), "title": entry.get("title"),
                },
                "generation": record,
            }
            if evidence.exists():
                existing = json.loads(evidence.read_text(encoding="utf-8"))
                old_generation = existing.get("generation", {})
                for key in ("audio_sha256", "lrc_sha256", "srt_sha256", "artwork_sha256"):
                    if old_generation.get(key) != record.get(key):
                        raise RuntimeError("Existing original-media evidence differs; preserving it for manual reconciliation.")
                if existing.get("creative_work") != evidence_payload["creative_work"]:
                    raise RuntimeError("Existing original creative metadata differs; preserving it for manual reconciliation.")
                record = old_generation
                evidence_payload["generation"] = record
            evidence_payload["owner_attestation"] = entry["original_work_rights"]
            evidence.write_text(json.dumps(evidence_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            entry["original_media_generation"] = record
            generated.append({"territory": entry["territory"], "rank": entry["rank"],
                              "creative_title": title, "audio": str(audio.relative_to(ROOT)),
                              "lyrics": str(lrc.relative_to(ROOT)), "srt": str(srt.relative_to(ROOT)),
                              "artwork": str(artwork.relative_to(ROOT))})
            print("ORIGINAL_ASSETS_READY", entry["territory"], entry["rank"], title)
        except Exception as exc:
            failures.append({"territory": entry.get("territory"), "rank": entry.get("rank"),
                             "error": f"{type(exc).__name__}: {exc}"})
            print("ORIGINAL_ASSETS_BLOCKED", entry.get("territory"), entry.get("rank"), str(exc))

    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = {
        "status": "GENERATED_AND_VERIFIED" if len(generated) == 20 and not failures else "PARTIAL_OR_BLOCKED",
        "target_count": 20, "generated_count": len(generated), "failures": failures,
        "instrumental_audio_count": len(generated), "timed_lrc_count": len(generated),
        "timed_srt_count": len(generated), "artwork_count": len(generated),
        "paid_api_used": False, "items": generated,
        "release_status": "OWNER_DIRECTED_AUTOMATIC_UPLOAD_WITH_POST_UPLOAD_ACCOUNT_REVIEW",
    }
    (BASE / "LATEST_ORIGINAL_ASSET_GENERATION_RUN.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if len(generated) == 20 and not failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
