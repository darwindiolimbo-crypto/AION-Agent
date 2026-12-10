#!/usr/bin/env python3
"""Deterministic, read-only KoalaTV release audit. Text responses never count as assets."""
from __future__ import annotations
import argparse, hashlib, json, re
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
QUEUE = BASE / "release_queue.json"
LEDGER = BASE / "upload_ledger.json"
REPORT = BASE / "LATEST_PRODUCTION_AUDIT.json"
EXPECTED_CHANNEL_ID = "UCi0ZyqLOYt1s5nBp7wQSz3Q"
REVIEWERS = ("seo_specialist", "story_editor", "audience_growth_agent", "child_safety_reviewer")
HEX64 = re.compile(r"^[0-9a-f]{64}$")

def read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default

def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def local_file(value, roots=None):
    if not isinstance(value, str) or not value.strip():
        return None
    path = (ROOT / value).resolve()
    roots = roots or (BASE / "assets", BASE / "rendered", BASE / "rendered_offline_top10")
    if not any(root.resolve() == path or root.resolve() in path.parents for root in roots):
        return None
    return path if path.is_file() and path.stat().st_size > 0 else None

def local_audio_file(value):
    if not isinstance(value, str) or not value.strip():
        return None
    path = (ROOT / value).resolve()
    allowed_roots = ((BASE / "assets").resolve(), (BASE / "audio").resolve())
    if not any(root == path or root in path.parents for root in allowed_roots):
        return None
    return path if path.is_file() and path.stat().st_size > 0 else None

def assess(entry, releases, uploads):
    blockers = []
    territory = str(entry.get("territory", ""))
    rights_state = {
        "pre_upload_permission_gate": "DISABLED_BY_OWNER_DIRECTIVE",
        "platform_evaluation": "AWAITING_YOUTUBE_AFTER_UPLOAD",
    }
    audio = local_audio_file(entry.get("audio_file"))
    audio_hash = digest(audio) if audio else None
    if not audio or not HEX64.fullmatch(str(entry.get("audio_sha256", "")).lower()) or entry.get("audio_sha256") != audio_hash:
        blockers.append("CHART_MP3_FILE_MISSING_OR_HASH_MISMATCH")
    lrc = local_file(entry.get("lyrics_file"))
    srt = local_file(entry.get("srt_file"))
    alignment = entry.get("lyric_alignment") if isinstance(entry.get("lyric_alignment"), dict) else {}
    lyric_hash = digest(lrc) if lrc else None
    if (not lrc or not srt or alignment.get("status") != "VERIFIED"
        or alignment.get("audio_sha256") != audio_hash
        or alignment.get("lyrics_sha256") != lyric_hash):
        blockers.append("TIMED_LYRICS_OR_VOCAL_ALIGNMENT_MISSING")
    alignment_evidence = local_file(alignment.get("evidence_file"))
    if not alignment_evidence:
        blockers.append("LYRIC_ALIGNMENT_EVIDENCE_FILE_MISSING")
    else:
        evidence_doc = read_json(alignment_evidence, {})
        if evidence_doc.get("status") != "VERIFIED" or evidence_doc.get("audio_sha256") != audio_hash or evidence_doc.get("lyrics_sha256") != lyric_hash:
            blockers.append("LYRIC_ALIGNMENT_EVIDENCE_HASH_MISMATCH")
    listening = entry.get("audio_quality_review") if isinstance(entry.get("audio_quality_review"), dict) else {}
    if (listening.get("status") != "APPROVED" or listening.get("audio_sha256") != audio_hash
        or listening.get("distortion_free") is not True or listening.get("clipping_free") is not True
        or not listening.get("reviewer") or not listening.get("reviewed_at") or not listening.get("review_notes")):
        blockers.append("HASH_BOUND_HUMAN_AUDIO_LISTENING_REVIEW_MISSING")
    background = local_file(entry.get("background_file"))
    bg_meta = entry.get("background_generation") if isinstance(entry.get("background_generation"), dict) else {}
    bg_hash = digest(background) if background else None
    if (not background or bg_meta.get("status") != "GENERATED_AND_VERIFIED"
        or bg_meta.get("provider") != "gemini_image" or bg_meta.get("sha256") != bg_hash):
        blockers.append("UNIQUE_GEMINI_JPG_MISSING_OR_UNVERIFIED")
    else:
        image_evidence = local_file(bg_meta.get("response_evidence"))
        if not image_evidence:
            blockers.append("GEMINI_JPG_EVIDENCE_FILE_MISSING")
        else:
            image_doc = read_json(image_evidence, {})
            evidence_provider = str(image_doc.get("provider") or "").casefold()
            track = image_doc.get("track")
            evidence_ok = (
                evidence_provider in {"gemini_apps", "gemini_api"}
                and image_doc.get("sha256") == bg_hash
                and image_doc.get("image_path") == entry.get("background_file")
                and isinstance(track, dict)
                and all(track.get(k) == entry.get(k) for k in ("territory", "rank", "artist", "title", "chart_week"))
            )
            if evidence_provider == "gemini_apps":
                evidence_ok = evidence_ok and (
                    image_doc.get("source_method") == "owner_generated_in_free_gemini_apps_and_saved_to_android_downloads"
                    and bool(image_doc.get("source_download"))
                    and bool(image_doc.get("prompt"))
                    and bool(image_doc.get("generated_at"))
                    and image_doc.get("prompt") == bg_meta.get("prompt")
                    and image_doc.get("generated_at") == bg_meta.get("generated_at")
                )
            elif evidence_provider == "gemini_api":
                receipt = image_doc.get("request_receipt")
                evidence_ok = evidence_ok and (
                    isinstance(receipt, dict)
                    and receipt.get("provider") == "google_genai"
                    and receipt.get("http_status") == 200
                    and bool(receipt.get("model"))
                    and bool(receipt.get("generated_at"))
                    and (not bg_meta.get("model") or bg_meta.get("model") == receipt.get("model"))
                    and image_doc.get("prompt") == bg_meta.get("prompt")
                    and image_doc.get("generated_at") == bg_meta.get("generated_at")
                )
            if not evidence_ok:
                blockers.append("GEMINI_JPG_EVIDENCE_IDENTITY_PROVENANCE_OR_HASH_MISMATCH")
    release = next((r for r in releases if isinstance(r, dict)
                    and str(r.get("territory")) == territory
                    and str(r.get("rank")) == str(entry.get("rank"))
                    and str(r.get("artist", "")).casefold() == str(entry.get("artist", "")).casefold()
                    and str(r.get("track_title", r.get("title", ""))).casefold() == str(entry.get("title", "")).casefold()), None)
    video = local_file(release.get("video_path")) if release else None
    thumbnail = local_file(release.get("thumbnail_path")) if release else None
    video_hash = digest(video) if video else None
    thumbnail_hash = digest(thumbnail) if thumbnail else None
    if not video or not HEX64.fullmatch(str((release or {}).get("video_sha256", "")).lower()) or (release or {}).get("video_sha256") != video_hash:
        blockers.append("FULL_RENDERED_MP4_MISSING_OR_HASH_MISMATCH")
    if (listening.get("status") != "APPROVED" or listening.get("video_sha256") != video_hash
        or listening.get("audio_sha256") != audio_hash):
        blockers.append("HASH_BOUND_FINAL_MP4_LISTENING_REVIEW_MISSING")
    approval = (release or {}).get("agent_approval") if release else None
    approvals = approval.get("approvals") if isinstance(approval, dict) else None
    if not isinstance(approvals, dict) or approval.get("status") != "approved":
        blockers.append("FOUR_INDEPENDENT_REVIEWS_MISSING")
    else:
        reviewer_ids = set()
        asset_hashes = (approval.get("asset_sha256") or {})
        expected = {
            "video": video_hash,
            "audio": audio_hash,
            "lyrics_lrc": digest(lrc) if lrc else None,
            "lyrics_srt": digest(srt) if srt else None,
            "background_jpg": bg_hash,
        }
        expected["thumbnail"] = thumbnail_hash
        metadata = local_file((release or {}).get("metadata_path"))
        expected["metadata"] = digest(metadata) if metadata else None
        if any(asset_hashes.get(k) != v or not v for k, v in expected.items()):
            blockers.append("REVIEW_ASSET_HASHES_STALE_OR_INCOMPLETE")
        for role in REVIEWERS:
            item = approvals.get(role)
            if not isinstance(item, dict) or item.get("status") != "approved" or item.get("approver_role") != role or item.get("independent") is not True or not item.get("notes") or not item.get("reviewed_at") or not item.get("reviewer_id"):
                blockers.append("REVIEW_MISSING:" + role)
                continue
            try:
                stamp = datetime.fromisoformat(str(item["reviewed_at"]).replace("Z", "+00:00"))
                if stamp.tzinfo is None or stamp > datetime.now(timezone.utc):
                    raise ValueError("review timestamp must be offset-aware and not in the future")
            except (TypeError, ValueError):
                blockers.append("REVIEW_TIMESTAMP_INVALID:" + role)
            reviewer_ids.add(str(item["reviewer_id"]).strip())
            if item.get("asset_sha256") != asset_hashes:
                blockers.append("REVIEW_HASH_MISMATCH:" + role)
        if len(reviewer_ids) != 4:
            blockers.append("REVIEWERS_NOT_DISTINCT")
    upload = next((u for u in reversed(uploads) if isinstance(u, dict)
                   and str(u.get("territory")) == territory
                   and str(u.get("rank")) == str(entry.get("rank"))
                   and str(u.get("artist", "")).casefold() == str(entry.get("artist", "")).casefold()
                   and str(u.get("track_title", "")).casefold() == str(entry.get("title", "")).casefold()), None)
    upload_receipt = upload.get("upload_receipt") if isinstance(upload, dict) else None
    if (
        not upload or upload.get("status") not in {"published", "uploaded_unlisted", "uploaded_private"}
        or str(upload.get("release_validity", "")).upper() == "INVALID"
        or str(upload.get("status", "")).casefold().startswith("invalidated")
        or not upload.get("video_id")
        or not isinstance(upload_receipt, dict)
        or str(upload_receipt.get("id") or "") != str(upload.get("video_id") or "")
        or upload.get("visibility_verified") is not True
        or upload.get("target_channel") != EXPECTED_CHANNEL_ID
    ):
        blockers.append("YOUTUBE_UPLOAD_RECEIPT_OR_CHANNEL_READBACK_MISSING")
    owner_auth = (release or {}).get("owner_authorization") if release else None
    if (not release or release.get("release_authorized") is not True
        or not isinstance(owner_auth, dict) or owner_auth.get("status") != "AUTHORIZED"
        or owner_auth.get("video_sha256") != video_hash):
        blockers.append("OWNER_RELEASE_AUTHORIZATION_MISSING")
    return {
        "territory": territory, "rank": entry.get("rank"), "artist": entry.get("artist"), "title": entry.get("title"),
        "rights": rights_state, "audio_sha256": audio_hash, "lrc_sha256": digest(lrc) if lrc else None,
        "srt_sha256": digest(srt) if srt else None, "background_sha256": bg_hash,
        "video_sha256": video_hash, "blockers": sorted(set(blockers)),
        "status": "READY" if not blockers else "BLOCKED",
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(REPORT))
    args = parser.parse_args()
    manifest = read_json(MANIFEST, {})
    entries = manifest.get("entries", []) if isinstance(manifest, dict) else []
    queue = read_json(QUEUE, {"releases": []})
    ledger = read_json(LEDGER, {"events": []})
    releases = queue.get("releases", []) if isinstance(queue, dict) else []
    uploads = ledger.get("events", []) if isinstance(ledger, dict) else []
    results = [assess(e, releases, uploads) for e in entries if isinstance(e, dict)]
    seen_backgrounds = {}
    for item in results:
        bg = item.get("background_sha256")
        if bg:
            if bg in seen_backgrounds:
                item["blockers"].append("DUPLICATE_GEMINI_JPG_REUSED")
                prior = results[seen_backgrounds[bg]]
                prior["blockers"].append("DUPLICATE_GEMINI_JPG_REUSED")
                prior["status"] = "BLOCKED"
                item["status"] = "BLOCKED"
            else:
                seen_backgrounds[bg] = results.index(item)
    counts = {
        "chart_entries": len(results),
        "gemini_jpgs": sum(not any(b.startswith(("UNIQUE_GEMINI_JPG_", "GEMINI_JPG_")) or b == "DUPLICATE_GEMINI_JPG_REUSED" for b in x["blockers"]) for x in results),
        "rendered_mp4s": sum("FULL_RENDERED_MP4_MISSING_OR_HASH_MISMATCH" not in x["blockers"] for x in results),
        "independently_approved": sum("FOUR_INDEPENDENT_REVIEWS_MISSING" not in x["blockers"] and not any(b.startswith("REVIEW_") for b in x["blockers"]) and "REVIEWERS_NOT_DISTINCT" not in x["blockers"] for x in results),
        "youtube_uploads_verified": sum("YOUTUBE_UPLOAD_RECEIPT_OR_CHANNEL_READBACK_MISSING" not in x["blockers"] for x in results),
    }
    ranks = {t: sorted(x["rank"] for x in results if x["territory"] == t and isinstance(x["rank"], int)) for t in ("philippines", "global")}
    chart_gaps = {
        t: {
            "actual_ranks": r,
            "missing_1_to_10": sorted(set(range(1, 11)) - set(r)),
            "outside_top_10": [n for n in r if n not in range(1, 11)],
            "duplicate_ranks": sorted({n for n in r if r.count(n) > 1}),
        }
        for t, r in ranks.items()
    }
    chart_ok = all(
        not v["missing_1_to_10"] and not v["outside_top_10"]
        and not v["duplicate_ranks"] and len(v["actual_ranks"]) == 10
        for v in chart_gaps.values()
    )
    ready = len(results) == 20 and chart_ok and all(x["status"] == "READY" for x in results)
    report = {
        "schema_version": 1, "audited_at": datetime.now(timezone.utc).isoformat(),
        "status": "READY_FOR_RELEASE" if ready else "PRODUCTION_BLOCKED",
        "completion_is_based_on": "actual files, hashes, technical QA, review records and YouTube receipts; no pre-upload rights classification; YouTube copyright checks are post-upload and do not equal an absence-of-claims guarantee",
        "counts": counts, "chart_integrity": {"passed": chart_ok, "scope": "rank structure only; chart source contents and freshness are not independently verified by this artifact audit", "gaps": chart_gaps},
        "blocked_tracks": [x for x in results if x["status"] != "READY"],
        "tracks": results,
    }
    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_suffix(output.suffix + ".tmp")
    tmp.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(output)
    print(json.dumps({"status": report["status"], "counts": counts, "chart_integrity": report["chart_integrity"], "report": str(output.relative_to(ROOT) if ROOT in output.parents else output)}, indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
