"""Weekly rights-gated manifest validator and native FFmpeg lyric-video renderer."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
import sys

# Running `python scripts/...` puts scripts/ (not the repository root) on
# sys.path. Add the repository root before importing the shared modules.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw, ImageFont
from modules.av_sync import inspect_av, inspect_audio_quality
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
ASSETS = BASE / "assets"
OUTPUT = BASE / "rendered"
EXPECTED = {"philippines": 10, "global": 10}
AUDIO_EXTS = {".mp3"}
BACKGROUND_EXTS = {".jpg"}
MIN_TRACK_DURATION_SECONDS = 150.0
MAX_TRACK_DURATION_SECONDS = 600.0


def safe_asset(value: str, extensions: set[str]) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing asset path.")
    path = (ROOT / value).resolve()
    if ASSETS.resolve() not in path.parents:
        raise ValueError("Asset paths must remain inside production/music_lyric_videos/assets.")
    if path.suffix.lower() not in extensions or not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Missing, empty or unsupported asset: {value}")
    return path


def _permission_ok(permission, label, today):
    """Require track-specific, hash-bound grants for every operation we perform."""
    if not isinstance(permission, dict):
        return False, f"{label}: written permission record missing"
    status = str(permission.get("status", "")).upper()
    if status not in {"CLEARED", "PUBLIC_DOMAIN_VERIFIED"}:
        return False, f"{label}: status must be CLEARED or PUBLIC_DOMAIN_VERIFIED (found {status or 'missing'})"
    for field in ("rights_holder", "license_reference", "territory", "term_start", "term_end", "evidence_file"):
        if not str(permission.get(field, "")).strip():
            return False, f"{label}: {field} missing"
    if permission.get("derivative_edits") is not True:
        return False, f"{label}: derivative-edit permission not confirmed"
    for field in ("download_authorized", "reproduction_authorized", "youtube_sync", "monetization"):
        if permission.get(field) is not True:
            return False, f"{label}: explicit {field} permission is required"
    try:
        if date.fromisoformat(permission["term_start"]) > today:
            return False, f"{label}: permission term has not started"
        if date.fromisoformat(permission["term_end"]) < today:
            return False, f"{label}: permission term expired"
    except ValueError:
        return False, f"{label}: term_start and term_end must be YYYY-MM-DD"
    territory = str(permission.get("territory", "")).strip().casefold()
    if territory not in {"global", "worldwide", "world-wide", "philippines"}:
        return False, f"{label}: permission territory does not cover the release"
    try:
        evidence_path = safe_asset(permission.get("evidence_file"), {".pdf", ".txt", ".md", ".eml"})
    except ValueError as exc:
        return False, f"{label}: {exc}"
    evidence_hash = str(permission.get("evidence_sha256", "")).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", evidence_hash):
        return False, f"{label}: evidence_sha256 missing or invalid"
    if evidence_hash != _sha256(evidence_path):
        return False, f"{label}: permission evidence SHA-256 mismatch"
    if not evidence_path.read_bytes().strip():
        return False, f"{label}: permission evidence file is empty"
    return True, ""


def validate_entry(entry, today=None, include_rights=True):
    today = today or date.today()
    errors = []
    if not isinstance(entry, dict):
        return ["entry must be an object"]
    for field in ("artist", "title", "chart", "chart_week", "source_url"):
        if not str(entry.get(field, "")).strip():
            errors.append(f"{field} missing")
    if entry.get("territory") not in EXPECTED:
        errors.append("territory must be philippines or global")
    if not isinstance(entry.get("rank"), int) or not 1 <= entry["rank"] <= 10:
        errors.append("rank must be an integer from 1 to 10; ranks outside the official Top 10 are prohibited")
    try:
        if date.fromisoformat(str(entry.get("chart_week", ""))) > today:
            errors.append("chart_week cannot be in the future")
    except ValueError:
        errors.append("chart_week must be YYYY-MM-DD")
    url = urlparse(str(entry.get("source_url", "")))
    if url.scheme != "https" or not url.netloc:
        errors.append("source_url must be a verifiable HTTPS URL")

    creative_for_rights = entry.get("creative_work")
    is_original = isinstance(creative_for_rights, dict) and creative_for_rights.get("is_original") is True
    # Preserve detailed ownership diagnostics for legacy original packages, but
    # Task #4 must still reject all generated/original audio regardless of attestation.
    if is_original:
        attestation = entry.get("original_work_rights")
        if not isinstance(attestation, dict) or attestation.get("status") != "OWNER_ATTESTED":
            errors.append("original work ownership: OWNER_ATTESTED channel-owner confirmation is required")
        else:
            if attestation.get("rights_holder") != "KoalaTV":
                errors.append("original work ownership: rights_holder must be KoalaTV")
            if attestation.get("attestation_source") != "explicit_channel_owner_directive_2026-12-03":
                errors.append("original work ownership: explicit channel-owner directive reference missing")
            if attestation.get("youtube_upload_authorized") is not True:
                errors.append("original work ownership: YouTube upload authorization missing")
            scope = str(attestation.get("scope", "")).casefold()
            if "aion-generated original" not in scope or "third-party" not in scope:
                errors.append("original work ownership: scope must be limited to AION originals and exclude third-party materials")
            try:
                evidence_path = safe_asset(attestation.get("evidence_file"), {".json"})
                evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
                owner = evidence.get("owner_attestation", {})
                if owner.get("rights_holder") != "KoalaTV" or owner.get("youtube_upload_authorized") is not True:
                    errors.append("original work ownership: evidence rights_holder/authorization mismatch")
                if evidence.get("generation", {}).get("status") != "GENERATED_AND_VERIFIED":
                    errors.append("original work ownership: generation evidence is not verified")
            except (ValueError, OSError, json.JSONDecodeError) as exc:
                errors.append(f"original work ownership: evidence invalid ({exc})")
        errors.append("owner directive: generated/original audio is prohibited for this chart-recording task")
    elif entry.get("original_work_rights") is not None:
        errors.append("owner directive: original-work attestation without an original-work declaration is invalid")
    elif include_rights:
        rights = entry.get("rights", {})
        source_use = entry.get("source_use")
        if not isinstance(source_use, dict) and isinstance(rights, dict):
            source_use = rights.get("source_use")
        required_scopes = {"master", "composition", "lyrics"}
        cover_values = source_use.get("covers", []) if isinstance(source_use, dict) else []
        covers = set(cover_values) if isinstance(cover_values, list) else set()
        if isinstance(source_use, dict) and required_scopes.issubset(covers):
            ok, reason = _permission_ok(source_use, "online-library source-use licence", today)
            if not ok:
                errors.append(reason)
        else:
            # Backward compatibility for older manifests, while exposing only
            # one generic source-use diagnostic (never separate rights labels).
            legacy_ok = all(
                _permission_ok(rights.get(scope) if isinstance(rights, dict) else None,
                               "source-use permission", today)[0]
                for scope in required_scopes
            )
            if not legacy_ok:
                errors.append("source-use permission: required usage permission evidence is not verified")
    try:
        safe_asset(entry.get("audio_file"), AUDIO_EXTS)
    except ValueError as exc:
        errors.append(f"audio: {exc}")
    try:
        safe_asset(entry.get("lyrics_file"), {".lrc"})
    except ValueError as exc:
        errors.append(f"timed lyrics LRC: {exc}")
    try:
        safe_asset(entry.get("srt_file"), {".srt"})
    except ValueError as exc:
        errors.append(f"timed lyrics SRT: {exc}")

    creative = entry.get("creative_work")
    # Reject truncated tracks and synthetic/placeholder provenance before rendering.
    try:
        audio_path = safe_asset(entry.get("audio_file"), AUDIO_EXTS)
        probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(audio_path)], check=True, text=True, capture_output=True).stdout)
        audio_duration = float(probe["format"]["duration"])
        if not MIN_TRACK_DURATION_SECONDS <= audio_duration <= MAX_TRACK_DURATION_SECONDS:
            errors.append(f"audio duration: {audio_duration:.3f}s is outside full-song range {MIN_TRACK_DURATION_SECONDS:.0f}-{MAX_TRACK_DURATION_SECONDS:.0f}s; 60-second/test tracks are prohibited")
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        errors.append(f"audio duration: FFprobe verification failed ({exc})")

    # Objective audio integrity plus a hash-bound human listening sign-off.
    try:
        audio_path = safe_asset(entry.get("audio_file"), AUDIO_EXTS)
        audio_quality = inspect_audio_quality(audio_path)
    except (ValueError, OSError, RuntimeError) as exc:
        errors.append(f"audio quality: {exc}")
    review = entry.get("audio_quality_review")
    if not isinstance(review, dict) or review.get("status") != "APPROVED":
        errors.append("audio quality: independent human listening approval is required to rule out audible distortion")
    else:
        try:
            audio_path = safe_asset(entry.get("audio_file"), AUDIO_EXTS)
            if review.get("audio_sha256") != _sha256(audio_path):
                errors.append("audio quality: listening approval is not bound to the current audio file")
            if review.get("distortion_free") is not True or review.get("clipping_free") is not True:
                errors.append("audio quality: reviewer did not affirm distortion-free and clipping-free audio")
            if not str(review.get("reviewer", "")).strip() or not str(review.get("reviewed_at", "")).strip() or not str(review.get("review_notes", "")).strip():
                errors.append("audio quality: reviewer, review timestamp and listening notes are required")
        except (ValueError, OSError) as exc:
            errors.append(f"audio quality: review verification failed ({exc})")

    alignment = entry.get("lyric_alignment")
    if not isinstance(alignment, dict) or alignment.get("status") != "VERIFIED":
        errors.append("lyric alignment: verified vocal-to-lyric alignment evidence is required")
    else:
        if alignment.get("method") not in {"forced_alignment", "human_reviewed"}:
            errors.append("lyric alignment: method must be forced_alignment or human_reviewed")
        try:
            audio_path = safe_asset(entry.get("audio_file"), AUDIO_EXTS)
            lyric_path = safe_asset(entry.get("lyrics_file"), {".lrc"})
            audio_hash = _sha256(audio_path)
            lyric_hash = _sha256(lyric_path)
            if alignment.get("audio_sha256") != audio_hash:
                errors.append("lyric alignment: evidence audio hash does not match source audio")
            if alignment.get("lyrics_sha256") != lyric_hash:
                errors.append("lyric alignment: evidence lyric hash does not match LRC")
            evidence_path = safe_asset(alignment.get("evidence_file"), {".json"})
            alignment_evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
            if alignment_evidence.get("audio_sha256") != audio_hash or alignment_evidence.get("lyrics_sha256") != lyric_hash:
                errors.append("lyric alignment: evidence file does not bind the actual audio and LRC hashes")
            if alignment_evidence.get("status") != "VERIFIED":
                errors.append("lyric alignment: evidence file status must be VERIFIED")
            lrc_rows = parse_lrc(lyric_path)
            aligned = alignment_evidence.get("cues")
            if not isinstance(aligned, list) or len(aligned) != len(lrc_rows):
                errors.append("lyric alignment: evidence must contain one verified vocal-aligned record for every LRC cue")
            else:
                for cue_index, ((lrc_start, lrc_text), cue) in enumerate(zip(lrc_rows, aligned), 1):
                    if not isinstance(cue, dict):
                        errors.append(f"lyric alignment: cue {cue_index} evidence is invalid")
                        continue
                    matched = re.sub(r"\\s+", " ", str(cue.get("matched_text", "")).casefold()).strip()
                    expected = re.sub(r"\\s+", " ", lrc_text.casefold()).strip()
                    if cue.get("index") != cue_index or matched != expected:
                        errors.append(f"lyric alignment: cue {cue_index} does not match the exact LRC lyric text")
                    try:
                        cue_start = float(cue["start_seconds"])
                        cue_end = float(cue["end_seconds"])
                        if cue_end <= cue_start or abs(cue_start - lrc_start) > 0.35:
                            errors.append(f"lyric alignment: cue {cue_index} timing differs from the vocal/LRC by more than 0.35 seconds")
                    except (KeyError, TypeError, ValueError):
                        errors.append(f"lyric alignment: cue {cue_index} has invalid start/end timing")
                    if alignment.get("method") == "forced_alignment":
                        try:
                            if float(cue.get("confidence", 0)) < 0.80:
                                errors.append(f"lyric alignment: cue {cue_index} forced-alignment confidence is below 0.80")
                        except (TypeError, ValueError):
                            errors.append(f"lyric alignment: cue {cue_index} confidence is invalid")
            if alignment.get("method") == "forced_alignment" and not str(alignment_evidence.get("alignment_model", "")).strip():
                errors.append("lyric alignment: exact forced-alignment model identifier is required")
            if alignment.get("method") == "human_reviewed":
                if not str(alignment_evidence.get("reviewer", "")).strip() or not str(alignment_evidence.get("reviewed_at", "")).strip() or not str(alignment_evidence.get("review_notes", "")).strip():
                    errors.append("lyric alignment: human review evidence requires reviewer, timestamp and notes")
        except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
            errors.append(f"lyric alignment: evidence verification failed ({exc})")

    if creative is not None:
        if not isinstance(creative, dict) or creative.get("is_original") is not True:
            errors.append("creative work: original-work declaration is invalid")
        else:
            if not str(creative.get("title", "")).strip():
                errors.append("creative work: original title missing")
            if not str(creative.get("artist", "")).strip():
                errors.append("creative work: original artist missing")
            if creative.get("artist") != "KoalaTV Original":
                errors.append("creative work: generated track must be attributed to KoalaTV Original")
        generation = entry.get("original_media_generation")
        if not isinstance(generation, dict) or generation.get("status") != "GENERATED_AND_VERIFIED":
            errors.append("original media: generation provenance is missing or unverified")
        else:
            if generation.get("provider") in {"local_python", "oscillator", "procedural"} or "oscillator" in str(generation.get("method", "")).lower() or "synthetic" in str(generation.get("method", "")).lower():
                errors.append("original media: synthetic/oscillator placeholder audio is prohibited for release")
            if float(generation.get("duration_seconds", 0) or 0) < MIN_TRACK_DURATION_SECONDS:
                errors.append("original media: provenance duration is shorter than the 150-second full-song minimum")
            checks = (
                ("audio_file", "audio_sha256", AUDIO_EXTS),
                ("lyrics_file", "lrc_sha256", {".lrc"}),
                ("srt_file", "srt_sha256", {".srt"}),
                ("artwork_file", "artwork_sha256", {".png"}),
            )
            for asset_field, hash_field, extensions in checks:
                try:
                    asset_path = safe_asset(entry.get(asset_field), extensions)
                    declared = str(generation.get(hash_field, "")).lower()
                    if not re.fullmatch(r"[0-9a-f]{64}", declared) or declared != _sha256(asset_path):
                        errors.append(f"original media: {asset_field} hash missing or does not match")
                except ValueError as exc:
                    errors.append(f"original media: {asset_field}: {exc}")
            try:
                evidence_path = safe_asset(generation.get("evidence_file"), {".json"})
                evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
                if evidence.get("generation", {}).get("audio_sha256") != generation.get("audio_sha256"):
                    errors.append("original media: evidence does not match generated audio hash")
                if evidence.get("creative_work") != creative:
                    errors.append("original media: evidence does not match original creative metadata")
                artwork_path = safe_asset(entry.get("artwork_file"), {".png"})
                with Image.open(artwork_path) as artwork:
                    if artwork.format != "PNG" or artwork.size != (1280, 720):
                        errors.append("original media: cover artwork must be 1280x720 PNG")
                    artwork.verify()
            except (ValueError, OSError, json.JSONDecodeError) as exc:
                errors.append(f"original media: provenance/artwork verification failed ({exc})")
    try:
        background_path = safe_asset(entry.get("background_file"), BACKGROUND_EXTS)
        generation = entry.get("background_generation")
        if not isinstance(generation, dict):
            errors.append("background: Gemini image provenance missing")
        else:
            if str(generation.get("provider", "")).lower() != "gemini_image":
                errors.append("background: image must originate from Gemini Apps; no stock, Pillow, procedural or alternate image backend")
            for field in ("generated_at", "prompt", "visual_relevance", "response_evidence"):
                if not str(generation.get(field, "")).strip():
                    errors.append(f"background: {field} missing")
            if generation.get("status") != "GENERATED_AND_VERIFIED":
                errors.append("background: status must be GENERATED_AND_VERIFIED")
            try:
                with Image.open(background_path) as still:
                    still.verify()
                with Image.open(background_path) as still:
                    if still.format not in {"JPEG", "JPG"}:
                        errors.append("background: file must be an actual JPEG/JPG image")
                    width, height = still.size
                    if width < 1280 or height < 720 or not 1.6 <= (width / height) <= 1.9:
                        errors.append("background: JPG must be at least 1280x720 and landscape 16:9-safe")
            except Exception as exc:
                errors.append(f"background: JPG decode failed ({type(exc).__name__}: {exc})")
            declared_hash = str(generation.get("sha256", "")).lower()
            if not re.fullmatch(r"[0-9a-f]{64}", declared_hash):
                errors.append("background: valid SHA-256 missing from Gemini image provenance")
            elif declared_hash != _sha256(background_path):
                errors.append("background: SHA-256 does not match actual JPG bytes")
            try:
                evidence_path = safe_asset(generation.get("response_evidence"), {".json"})
                evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
                if evidence.get("provider") != "gemini_apps":
                    errors.append("background: evidence must identify Gemini Apps as the image source")
                if evidence.get("sha256") != declared_hash or evidence.get("image_path") != str(entry.get("background_file")):
                    errors.append("background: evidence hash/path does not match this manifest entry")
                track = evidence.get("track", {})
                for key in ("territory", "rank", "artist", "title", "chart_week"):
                    if track.get(key) != entry.get(key):
                        errors.append(f"background: evidence is not bound to this song ({key} mismatch)")
            except (ValueError, OSError, json.JSONDecodeError) as exc:
                errors.append(f"background: Gemini JPG evidence verification failed ({exc})")
    except ValueError as exc:
        errors.append(f"background: {exc}")
    return errors


def _recording_identity(artist, title):
    """Normalize punctuation, case and accents for within-territory duplicate checks."""
    def normalize(value):
        value = unicodedata.normalize("NFKD", str(value or ""))
        value = "".join(char for char in value if not unicodedata.combining(char))
        return re.sub(r"[^a-z0-9]+", "", value.casefold())
    return normalize(artist), normalize(title)


def validate_manifest(data, today=None, include_rights=True):
    if not isinstance(data, dict):
        raise ValueError("Weekly manifest must be a JSON object.")
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise ValueError("Manifest entries must be a list.")
    counts = {territory: 0 for territory in EXPECTED}
    ranks = {territory: set() for territory in EXPECTED}
    recordings = set()
    backgrounds = {}
    results = []
    for index, entry in enumerate(entries, 1):
        errors = validate_entry(entry, today=today, include_rights=include_rights)
        territory = entry.get("territory") if isinstance(entry, dict) else None
        if territory in EXPECTED:
            counts[territory] += 1
            rank = entry.get("rank")
            if isinstance(rank, int):
                if rank in ranks[territory]:
                    errors.append(f"duplicate {territory} chart rank {rank}")
                ranks[territory].add(rank)
        identity = _recording_identity(entry.get("artist", ""), entry.get("title", "")) if isinstance(entry, dict) else None
        if identity and all(identity) and territory in EXPECTED:
            chart_identity = (territory, *identity)
            if chart_identity in recordings:
                errors.append(f"duplicate recording within {territory} chart")
            recordings.add(chart_identity)
        result_item = {"index": index, "entry": entry, "errors": errors}
        if isinstance(entry, dict) and entry.get("background_file"):
            try:
                background_path = safe_asset(entry.get("background_file"), BACKGROUND_EXTS)
                digest = _sha256(background_path)
                identities = (("path", str(background_path.resolve())), ("sha256", digest))
                duplicate_index = next(
                    (backgrounds[key] for key in identities if key in backgrounds), None
                )
                if duplicate_index is not None:
                    message = (
                        "background: duplicate JPG path or identical JPG bytes reused by multiple "
                        "songs; every lyric video must have its own distinct song-specific Gemini JPG"
                    )
                    result_item["errors"].append(message)
                    results[duplicate_index]["errors"].append(message)
                else:
                    for key in identities:
                        backgrounds[key] = len(results)
            except ValueError:
                pass  # validate_entry already reports missing/invalid background paths.
        results.append(result_item)
    for territory, count in EXPECTED.items():
        missing = sorted(set(range(1, count + 1)) - ranks[territory])
        outside = sorted(rank for rank in ranks[territory] if not isinstance(rank, int) or rank not in range(1, count + 1))
        if counts[territory] != count or missing or outside:
            results.append({
                "index": 0, "entry": {"territory": territory},
                "errors": [
                    f"{territory} chart must contain exactly ranks 1–{count}; found {counts[territory]} entries, missing={missing}, outside_top_10={outside}"
                ],
            })
    return results


def parse_lrc(path):
    rows = []
    pattern = re.compile(r"\[(\d{1,2}):(\d{2})(?:\.(\d{1,2}))?\](.*)")
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = pattern.match(line.strip())
        if not match:
            continue
        minutes, seconds, fraction, lyric = match.groups()
        hundredths = int((fraction or "0").ljust(2, "0")[:2])
        timestamp = int(minutes) * 60 + int(seconds) + hundredths / 100
        lyric = lyric.strip()
        if lyric:
            rows.append((timestamp, lyric))
    rows.sort(key=lambda item: item[0])
    if not rows:
        raise ValueError(f"No timestamped lyric lines found in {path.name}.")
    return rows


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run(command):
    return subprocess.run(command, check=True, text=True, capture_output=True).stdout.strip()


def _font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + name, size)


def render_entry(entry, out_dir):
    """Render one fully validated chart entry as a 16:9 landscape lyric video."""
    production_errors = validate_entry(entry, include_rights=True)
    if production_errors:
        raise ValueError("Entry failed production validation: " + "; ".join(production_errors))
    audio = safe_asset(entry["audio_file"], AUDIO_EXTS)
    lyrics = safe_asset(entry["lyrics_file"], {".lrc"})
    source_background = safe_asset(entry["background_file"], BACKGROUND_EXTS)
    rows = parse_lrc(lyrics)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    creative = entry.get("creative_work") if isinstance(entry.get("creative_work"), dict) else {}
    display_artist = str(creative.get("artist") or entry["artist"])
    display_title = str(creative.get("title") or entry["title"])
    identity = f"{entry['territory']}|{entry['rank']}|{display_artist}|{display_title}"
    suffix = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:10]
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", identity.replace("|", "_")).strip("_")
    slug = f"{(slug[:88] or 'track')}_{suffix}"
    # Every track gets its own directory: the previous shared background/thumbnail
    # names caused later tracks to overwrite earlier tracks in a multi-video run.
    out_dir = out_dir / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    with Image.open(source_background) as still:
        image = still.convert("RGB")
    scale = max(1920 / image.width, 1080 / image.height)
    image = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
    left, top = (image.width - 1920) // 2, (image.height - 1080) // 2
    image = image.crop((left, top, left + 1920, top + 1080))
    draw = ImageDraw.Draw(image, "RGBA")
    draw.rectangle((0, 0, 1920, 92), fill=(0, 0, 0, 125))
    chart_reference = (
        f"Chart recording: {entry['chart']} #{entry['rank']} ({entry['chart_week']})"
    )
    display_metadata = f"{display_title} — {display_artist}  |  KOALATV LYRIC VIDEO"
    draw.text((70, 28), display_metadata[:105], font=_font(27, True),
              fill=(255, 245, 225, 255))
    # The original Gemini JPG is the still background for the full-length MP4.
    thumb = image.resize((1280, 720), Image.Resampling.LANCZOS)
    td = ImageDraw.Draw(thumb, "RGBA")
    td.rectangle((0, 440, 1280, 720), fill=(0, 0, 0, 145))
    td.text((55, 470), display_title[:44], font=_font(48, True), fill=(255, 255, 255, 255))
    td.text((58, 535), display_artist[:60], font=_font(28), fill=(235, 230, 230, 255))
    td.text((58, 665), "KOALATV LYRIC VIDEO", font=_font(22, True),
            fill=(255, 230, 190, 255))
    thumbnail = out_dir / "thumbnail.jpg"
    thumb.save(thumbnail, quality=94, optimize=True)

    duration = float(_run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(audio)
    ]))
    if not MIN_TRACK_DURATION_SECONDS <= duration <= MAX_TRACK_DURATION_SECONDS:
        raise ValueError(f"Refusing incomplete/test audio duration {duration:.3f}s; expected {MIN_TRACK_DURATION_SECONDS:.0f}-{MAX_TRACK_DURATION_SECONDS:.0f}s.")
    filters = [
        "fps=30",
        "scale=1920:1080:force_original_aspect_ratio=increase",
        "crop=1920:1080",
    ]
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    metadata_file = out_dir / "video_metadata.txt"
    metadata_file.write_text(display_metadata, encoding="utf-8")
    filters.append(
        f"drawtext=fontfile={font_path}:textfile={metadata_file.as_posix()}:"
        "fontcolor=white:fontsize=30:borderw=3:bordercolor=black:"
        "x=70:y=28"
    )
    for index, (start, lyric) in enumerate(rows, 1):
        if start >= duration:
            raise ValueError(f"Lyric cue {index} starts after the audio ends.")
        end = rows[index][0] if index < len(rows) else min(duration, start + 5.0)
        end = min(float(end), duration)
        if end <= start:
            continue
        text_file = out_dir / f"lyric_{index:03}.txt"
        text_file.write_text(lyric, encoding="utf-8")
        filters.append(
            f"drawtext=fontfile={font_path}:textfile={text_file.as_posix()}:"
            "fontcolor=white:fontsize=54:borderw=4:bordercolor=black:"
            "shadowcolor=black:shadowx=2:shadowy=2:x=(w-text_w)/2:y=h*0.72:"
            f"enable='between(t\\,{start:.3f}\\,{end:.3f})'"
        )
    filters.append(
        "drawtext=fontfile=" + font_path + ":text='© KoalaTV 2026':"
        "fontcolor=white@0.9:fontsize=28:borderw=2:bordercolor=black:"
        "x=w-tw-42:y=h-th-34"
    )
    video = out_dir / (slug + ".mp4")
    _run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-framerate", "30", "-i", str(source_background), "-i", str(audio),
        "-vf", ",".join(filters), "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "256k",
         "-shortest",
        "-movflags", "+faststart", str(video)
    ])
    av_report = inspect_av(video, tolerance=0.20)
    # Validate both the source master and the actual AAC audio decoded from the
    # finished MP4. Source-only checks cannot detect encoder/normalizer artifacts.
    source_audio_quality_report = inspect_audio_quality(audio)
    rendered_audio_quality_report = inspect_audio_quality(video)
    probe = json.loads(_run([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)
    ]))
    video_stream = next(s for s in probe["streams"] if s.get("codec_type") == "video")
    audio_stream = next(s for s in probe["streams"] if s.get("codec_type") == "audio")
    if (int(video_stream.get("width", 0)), int(video_stream.get("height", 0))) != (1920, 1080):
        raise RuntimeError("Rendered MP4 is not 1920x1080 landscape.")
    if video_stream.get("codec_name") != "h264" or audio_stream.get("codec_name") != "aac":
        raise RuntimeError("Rendered MP4 must contain H.264 video and AAC audio.")
    from fractions import Fraction
    frame_rate = Fraction(str(video_stream.get("avg_frame_rate", "0/1")))
    if frame_rate != 30:
        raise RuntimeError(f"Rendered MP4 frame rate is {frame_rate}, expected exactly 30 fps.")
    rendered_duration = float(probe["format"]["duration"])
    if abs(rendered_duration - duration) > 0.20:
        raise RuntimeError(
            f"Rendered MP4 duration {rendered_duration:.3f}s does not match full source audio "
            f"{duration:.3f}s within 0.20s; refusing truncated or padded output."
        )
    _run(["ffmpeg", "-v", "error", "-i", str(video), "-f", "null", "-"])
    return {
        "status": "RENDERED_QA_PASSED_PENDING_INDEPENDENT_REVIEW",
        "artist": display_artist, "title": display_title,
        "creative_work": creative or None,
        "territory": entry["territory"], "rank": entry["rank"],
        "chart": entry["chart"], "chart_week": entry["chart_week"],
        "chart_recording_reference": chart_reference,
        "display_metadata": display_metadata,
        "video": str(video.relative_to(ROOT)), "thumbnail": str(thumbnail.relative_to(ROOT)),
        "background": str(source_background.relative_to(ROOT)),
        "background_sha256": _sha256(source_background),
        "background_provider": entry["background_generation"]["provider"],
        "background_model": entry["background_generation"]["model"],
        "background_prompt_provider": entry["background_generation"].get("prompt_provider", "local_template"),
        "background_visual_relevance": entry["background_generation"]["visual_relevance"],
        "background_is_still_jpg": True,
        "video_sha256": _sha256(video), "thumbnail_sha256": _sha256(thumbnail),
        "audio_sha256": _sha256(audio), "lyrics_sha256": _sha256(lyrics),
        "srt_path": entry.get("srt_file"), "srt_sha256": _sha256(safe_asset(entry.get("srt_file"), {".srt"})),
        "artwork_path": entry.get("artwork_file"), "artwork_sha256": _sha256(safe_asset(entry.get("artwork_file"), {".png"})) if entry.get("artwork_file") else None,
        "width": 1920, "height": 1080, "fps": 30,
        "duration_seconds": round(float(probe["format"]["duration"]), 3),
        "av_sync": av_report, "source_audio_quality": source_audio_quality_report, "rendered_audio_quality": rendered_audio_quality_report, "lyric_cues": len(rows),
        "visual_method": f"song-specific Gemini-generated JPG still with timed lyric overlays",
        "watermark": "© KoalaTV 2026",
        "publisher_approval": "NOT_CREATED: independent hash-bound reviews are still required",
    }


def run(render=False):
    BASE.mkdir(parents=True, exist_ok=True)
    if not MANIFEST.exists():
        template = {"week_key": date.today().strftime("%G-W%V"), "entries": []}
        MANIFEST.write_text(json.dumps(template, indent=2) + "\n", encoding="utf-8")
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    # Production preparation/rendering is evaluated independently of release rights.
    # Pending evidence must never stop research, asset acquisition, or QA of available
    # files; it remains a separate hard gate for release authorization and publishing.
    results = validate_manifest(data, include_rights=True)
    entry_results = [item for item in results if item["index"] != 0]
    manifest_errors = [error for item in results if item["index"] == 0 for error in item["errors"]]
    rights_pending = []
    for item in entry_results:
        rights_errors = [
            error for error in validate_entry(item["entry"], include_rights=True)
            if error.startswith(("online-library source-use licence:", "master recording:", "composition/lyrics:", "licensed lyric-text source:"))
        ]
        if rights_errors:
            rights_pending.append({
                "track": f'{item["entry"].get("artist", "Unknown")} — {item["entry"].get("title", "Unknown")}',
                "status": "PENDING_RIGHTS_VERIFICATION",
                "release_authorized": False,
                "reasons": rights_errors,
            })
    output_dir = OUTPUT / str(data.get("week_key", date.today().strftime("%G-W%V")))
    rendered, blocked = [], []

    for item in entry_results:
        entry = item["entry"]
        label = f"{entry.get('artist', 'Unknown')} — {entry.get('title', 'Unknown')}"
        if item["errors"]:
            blocked.append({"track": label, "errors": item["errors"]})
            continue
        if not render:
            continue
        try:
            rendered.append(render_entry(entry, output_dir))
        except Exception as exc:
            blocked.append({"track": label, "errors": [f"render/QA: {type(exc).__name__}: {exc}"]})

    if manifest_errors:
        blocked.append({"track": "manifest target", "errors": manifest_errors})
    summary = [
        "# Weekly lyric-video production run", "",
        f"**Week:** {data.get('week_key', 'missing')}",
        "**Target:** 20 distinct videos (10 Philippines + 10 global)",
        f"**Manifest entries:** {len(data.get('entries', []))}",
        f"**Chart coverage:** {sum(1 for entry in data.get('entries', []) if entry.get('territory') == 'philippines')}/10 Philippines; {sum(1 for entry in data.get('entries', []) if entry.get('territory') == 'global')}/10 Global (partial catch-up manifests are allowed).",
        f"**Rendered and QA-passed:** {len(rendered)}",
        f"**Entries needing production prerequisites:** {len(blocked)}",
        "**Format:** 1920x1080 landscape, 16:9",
        f"**Entries pending rights verification (release gate only):** {len(rights_pending)}",
        "**Publishing:** Not performed by renderer; rights verification and Publisher approvals remain mandatory.", "",
    ]
    for item in blocked:
        summary.append(f"## {item['track']}")
        for reason in item["errors"]:
            summary.append(f"- MISSING PRODUCTION PREREQUISITE: {reason}")
    for item in rights_pending:
        summary.append(f"## Release gate — {item['track']}")
        for reason in item["reasons"]:
            summary.append(f"- PENDING RIGHTS VERIFICATION (not a copyright rejection; production may continue): {reason}")
    if not render:
        summary.append("Render was not requested; run with --render from the authorized local Termux phone environment to create full-length MP4s using FFmpeg. GitHub text workers do not render media.")
    if rendered:
        output_dir.mkdir(parents=True, exist_ok=True)
        handoff = {
            "week_key": data.get("week_key"),
            "target": {"philippines": 10, "global": 10, "total": 20},
            "rendered_count": len(rendered),
            "rights_pending": rights_pending,
            "release_gate": "NOT_AUTHORIZED_UNTIL_RIGHTS_VERIFIED_AND_FOUR_INDEPENDENT_HASH_BOUND_APPROVALS_PASS",
            "publisher_approval": "PENDING: four independent hash-bound approvals required",
            "videos": rendered,
        }
        (output_dir / "publisher_handoff.json").write_text(
            json.dumps(handoff, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    report = {
        "week_key": data.get("week_key"),
        "status": "RENDERED_PENDING_INDEPENDENT_REVIEW" if rendered and not blocked else (
            "PARTIALLY_RENDERED_WITH_BLOCKERS" if rendered else "BLOCKED_NO_VALID_RENDERS"
        ),
        "rendered_count": len(rendered),
        "blocked": blocked,
        "rights_pending": rights_pending,
        "release_gate": "NOT_AUTHORIZED_UNTIL_RIGHTS_VERIFIED_AND_FOUR_INDEPENDENT_HASH_BOUND_APPROVALS_PASS",
        "videos": rendered,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "render_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    status_path = BASE / "LATEST_RUN.md"
    status_path.write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n".join(summary))
    # A requested render with zero QA-passed outputs is a failed production run,
    # not a successful no-op. Partial slates remain usable when at least one
    # independently cleared video rendered successfully.
    if render and not rendered:
        return 2
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true", help="Render validated entries as 1920x1080 landscape MP4s using FFmpeg.")
    args = parser.parse_args()
    raise SystemExit(run(render=args.render))
