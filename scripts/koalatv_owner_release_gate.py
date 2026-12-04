#!/usr/bin/env python3
"""Capture hash-bound owner listening review and final release authorization."""
from __future__ import annotations
import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production" / "music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
QUEUE = BASE / "release_queue.json"
REVIEWERS = ("seo_specialist", "story_editor", "audience_growth_agent", "child_safety_reviewer")

def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default

def inside(path_value: str, roots: tuple[Path, ...]) -> Path:
    path = (ROOT / path_value).resolve()
    if not any(root.resolve() == path or root.resolve() in path.parents for root in roots):
        raise ValueError(f"Path is outside allowed production folders: {path_value}")
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Required file is missing or empty: {path_value}")
    return path

def ask_yes(question: str) -> bool:
    return input(question + " [y/N]: ").strip().casefold() in {"y", "yes"}

def find_entry(manifest: dict, territory: str, rank: int) -> dict:
    entry = next((e for e in manifest.get("entries", [])
                  if e.get("territory") == territory and e.get("rank") == rank), None)
    if entry is None:
        raise ValueError(f"Manifest entry not found: {territory} rank {rank}")
    return entry

def match_release(queue: dict, entry: dict) -> dict | None:
    return next((r for r in queue.get("releases", [])
        if r.get("territory") == entry.get("territory")
        and str(r.get("rank")) == str(entry.get("rank"))
        and str(r.get("artist", "")).casefold() == str(entry.get("artist", "")).casefold()
        and str(r.get("track_title", r.get("title", ""))).casefold() == str(entry.get("title", "")).casefold()), None)

def listen(args, manifest: dict, queue: dict) -> None:
    entry = find_entry(manifest, args.territory, args.rank)
    audio = inside(entry.get("audio_file", ""), (BASE / "audio", BASE / "assets", Path("/storage/emulated/0/Music")))
    video = inside(args.video, (BASE / "rendered",))
    video_rel = video.relative_to(ROOT).as_posix()
    video_hash, audio_hash = digest(video), digest(audio)
    if entry.get("audio_sha256") and entry["audio_sha256"] != audio_hash:
        raise ValueError("Source MP3 hash does not match manifest; refusing review")
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
        check=True, capture_output=True, text=True, timeout=60
    ).stdout)
    if not any(s.get("codec_type") == "audio" for s in probe.get("streams", [])):
        raise ValueError("Final MP4 has no audio stream")
    video_duration = float(probe.get("format", {}).get("duration") or 0)
    audio_duration = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
        check=True, capture_output=True, text=True, timeout=30
    ).stdout.strip())
    if abs(video_duration - audio_duration) > 0.20:
        raise ValueError(f"Final MP4 duration mismatch: video={video_duration:.3f}s source={audio_duration:.3f}s")
    thumb = video.parent / "thumbnail.jpg"
    if not thumb.is_file() or thumb.stat().st_size == 0:
        raise ValueError("Rendered thumbnail.jpg is missing beside the MP4")
    metadata = video.parent / "video_metadata.txt"
    if not metadata.is_file():
        raise ValueError("video_metadata.txt is missing beside the MP4")
    print(f"Listening review: {entry['artist']} — {entry['title']}")
    print(f"MP4: {video_rel}")
    print(f"Video SHA-256: {video_hash}")
    print("Play the FINAL encoded MP4 and listen to all three checkpoints before answering.")
    opening = ask_yes("Did you listen to the opening section?")
    middle = ask_yes("Did you listen to a representative middle section?")
    ending = ask_yes("Did you listen to the ending and confirm it is not cut off?")
    distortion_free = ask_yes("Is the final encoded audio free of audible distortion/dropouts?")
    clipping_free = ask_yes("Is the final encoded audio free of clipping/crackling?")
    notes = input("Listening notes (required): ").strip()
    reviewer = args.reviewer.strip()
    approved = all((opening, middle, ending, distortion_free, clipping_free)) and bool(notes)
    review = {
        "status": "APPROVED" if approved else "REJECTED",
        "audio_sha256": audio_hash, "video_sha256": video_hash,
        "reviewer": reviewer, "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "review_notes": notes, "opening_checked": opening, "middle_checked": middle,
        "ending_checked": ending, "distortion_free": distortion_free,
        "clipping_free": clipping_free, "source_duration_seconds": round(audio_duration, 3),
        "rendered_duration_seconds": round(video_duration, 3)
    }
    entry["audio_quality_review"] = review
    manifest["entries"] = [entry if (e.get("territory"), e.get("rank")) == (entry.get("territory"), entry.get("rank")) else e for e in manifest.get("entries", [])]
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    releases = queue.setdefault("releases", [])
    release = match_release(queue, entry)
    if release is None:
        release = {
            "territory": entry["territory"], "rank": entry["rank"],
            "artist": entry["artist"], "track_title": entry["title"],
            "release_authorized": False, "agent_approval": None
        }
        releases.append(release)
    release.update({
        "video_path": video_rel, "video_sha256": video_hash,
        "thumbnail_path": thumb.relative_to(ROOT).as_posix(),
        "thumbnail_sha256": digest(thumb),
        "metadata_path": metadata.relative_to(ROOT).as_posix(),
        "metadata_sha256": digest(metadata),
        "human_listening_review": review
    })
    QUEUE.write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": review["status"], "video_sha256": video_hash,
                      "audio_sha256": audio_hash, "release_queue": str(QUEUE.relative_to(ROOT))}, indent=2))
    if not approved:
        raise SystemExit("Review rejected or incomplete; do not release")

def authorize(args, manifest: dict, queue: dict) -> None:
    entry = find_entry(manifest, args.territory, args.rank)
    release = match_release(queue, entry)
    if release is None:
        raise ValueError("Release queue entry is missing; render and record the human listening review first")
    video = inside(release.get("video_path", ""), (BASE / "rendered",))
    video_hash = digest(video)
    audio = inside(entry.get("audio_file", ""), (BASE / "audio", BASE / "assets", Path("/storage/emulated/0/Music")))
    lrc = inside(entry.get("lyrics_file", ""), (BASE / "assets",))
    srt = inside(entry.get("srt_file", ""), (BASE / "assets",))
    background = inside(entry.get("background_file", ""), (BASE / "assets",))
    thumbnail = inside(release.get("thumbnail_path", ""), (BASE / "rendered",))
    metadata = inside(release.get("metadata_path", ""), (BASE / "rendered",))
    expected = {
        "video": video_hash, "audio": digest(audio), "lyrics_lrc": digest(lrc),
        "lyrics_srt": digest(srt), "background_jpg": digest(background),
        "thumbnail": digest(thumbnail), "metadata": digest(metadata)
    }
    review = entry.get("audio_quality_review", {})
    if (review.get("status") != "APPROVED" or review.get("video_sha256") != video_hash
        or review.get("audio_sha256") != expected["audio"]
        or not all(review.get(k) is True for k in ("opening_checked", "middle_checked", "ending_checked", "distortion_free", "clipping_free"))):
        raise ValueError("Final MP4 human listening review is missing, rejected or bound to a different file")
    approval = release.get("agent_approval")
    approvals = approval.get("approvals") if isinstance(approval, dict) else None
    if not isinstance(approvals, dict) or approval.get("status") != "approved":
        raise ValueError("Four independent reviewer approvals are not complete")
    if any((approval.get("asset_sha256") or {}).get(k) != v for k, v in expected.items()):
        raise ValueError("Reviewer approval hashes do not match the current release assets")
    reviewer_ids = set()
    for role in REVIEWERS:
        item = approvals.get(role)
        if not isinstance(item, dict) or item.get("status") != "approved" or item.get("approver_role") != role or item.get("independent") is not True:
            raise ValueError(f"Independent approval missing or invalid: {role}")
        if item.get("asset_sha256") != approval.get("asset_sha256") or not item.get("reviewer_id") or not item.get("reviewed_at") or not item.get("notes"):
            raise ValueError(f"Reviewer evidence/hash mismatch: {role}")
        reviewer_ids.add(item["reviewer_id"])
    if len(reviewer_ids) != 4:
        raise ValueError("Reviewer identities are not four distinct people/agents")
    phrase = f"AUTHORIZE KOALATV {args.territory.upper()} RANK {args.rank} {video_hash[:12]}"
    print("Final release authorization applies only to this exact MP4:")
    print(video)
    print("Type this exact phrase to authorize:")
    print(phrase)
    if input("> ").strip() != phrase:
        raise SystemExit("Authorization phrase did not match; no release authorization recorded")
    release["release_authorized"] = True
    release["owner_authorization"] = {
        "status": "AUTHORIZED", "owner": args.owner,
        "authorized_at": datetime.now(timezone.utc).isoformat(),
        "video_sha256": video_hash, "confirmation_phrase": phrase
    }
    QUEUE.write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": "OWNER_RELEASE_AUTHORIZED", "territory": args.territory,
                      "rank": args.rank, "video_sha256": video_hash,
                      "upload_performed": False}, indent=2))

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--action", choices=("listen", "authorize"), required=True)
    parser.add_argument("--territory", choices=("global", "philippines"), required=True)
    parser.add_argument("--rank", type=int, required=True)
    parser.add_argument("--video", help="Required for --action listen; path inside production/music_lyric_videos/rendered")
    parser.add_argument("--reviewer", default="channel_owner")
    parser.add_argument("--owner", default="channel_owner")
    args = parser.parse_args()
    manifest = load(MANIFEST, {})
    queue = load(QUEUE, {"version": 1, "releases": []})
    if args.action == "listen":
        if not args.video:
            raise SystemExit("--video is required for --action listen")
        listen(args, manifest, queue)
    else:
        authorize(args, manifest, queue)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
