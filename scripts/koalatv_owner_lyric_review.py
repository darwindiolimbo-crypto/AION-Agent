#!/usr/bin/env python3
"""Human full-track listening review for Gemini-transcribed LRC/SRT packages."""
from __future__ import annotations
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/"production"/"music_lyric_videos"
MANIFEST=BASE/"weekly_manifest.json"


def sha(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def file_for(value: str, suffix: str) -> Path:
    if not isinstance(value,str) or not value.strip():
        raise ValueError("required file path is missing")
    path=(ROOT/value).resolve()
    if ROOT not in path.parents or not path.is_file() or path.stat().st_size==0 or path.suffix.lower()!=suffix:
        raise ValueError(f"invalid or missing {suffix} file: {value}")
    return path


def main() -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--territory",required=True,choices=("global","philippines"))
    p.add_argument("--interactive",action="store_true")
    p.add_argument("--rank",type=int)
    args=p.parse_args()
    if not args.interactive:
        p.error("--interactive is required; Gemini cannot approve its own transcript.")
    if args.rank is not None and not 1<=args.rank<=10:
        p.error("--rank must be 1-10")
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries=sorted((e for e in manifest.get("entries",[]) if e.get("territory")==args.territory and
                    (args.rank is None or int(e.get("rank",0))==args.rank)),key=lambda e:int(e.get("rank",999)))
    if not entries:
        raise SystemExit("No selected manifest entries.")
    reviewer=input("Reviewer name/role: ").strip()
    if not reviewer:
        raise SystemExit("Reviewer identity is required.")
    passed=0
    for entry in entries:
        rank=int(entry.get("rank",0))
        alignment=entry.get("lyric_alignment") or {}
        try:
            audio=file_for(entry.get("audio_file"),".mp3")
            lyrics=file_for(entry.get("aligned_lyrics_text_file"),".txt")
            lrc=file_for(entry.get("lyrics_file"),".lrc")
            srt=file_for(entry.get("srt_file"),".srt")
            evidence_path=file_for(alignment.get("evidence_file"),".json")
            evidence=json.loads(evidence_path.read_text(encoding="utf-8"))
            expected={"audio_sha256":sha(audio),"aligned_lyrics_sha256":sha(lyrics),
                      "lyrics_sha256":sha(lrc),"srt_sha256":sha(srt)}
            for key,value in expected.items():
                if evidence.get(key)!=value:
                    raise ValueError(f"evidence hash mismatch: {key}")
            if alignment.get("audio_sha256")!=expected["audio_sha256"] or alignment.get("lyrics_sha256")!=expected["lyrics_sha256"] or alignment.get("srt_sha256")!=expected["srt_sha256"]:
                raise ValueError("manifest hashes do not match actual assets")
            cues=evidence.get("cues")
            lines=[x.strip() for x in lyrics.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
            if not isinstance(cues,list) or not cues or len(cues)!=len(lines):
                raise ValueError("transcript cue count does not match aligned text")
            if [str(x.get("text","")).strip() for x in cues]!=lines:
                raise ValueError("cue text does not match aligned transcript")
            if evidence.get("status") not in {"UNVERIFIED","VERIFIED"}:
                raise ValueError("unexpected evidence status")
        except (OSError,ValueError,json.JSONDecodeError) as exc:
            print(f"SKIP {args.territory} #{rank}: {exc}")
            continue
        if alignment.get("status")=="VERIFIED" and evidence.get("status")=="VERIFIED":
            passed+=1
            print(f"ALREADY VERIFIED {args.territory} #{rank}")
            continue
        print(f"\n{args.territory.upper()} #{rank}: {entry.get('artist')} — {entry.get('title')}")
        print(f"PLAY FULL MP3: {audio}")
        print(f"CHECK LRC:    {lrc}")
        print(f"CHECK SRT:    {srt}")
        print("Listen to the complete recording and check every cue against the actual vocals.")
        answer=input("Type LISTENED_AND_CHECKED_FULL_TRACK to approve: ").strip()
        if answer!="LISTENED_AND_CHECKED_FULL_TRACK":
            print("NOT APPROVED")
            continue
        notes=input("Review notes (required): ").strip()
        if not notes:
            print("NOT APPROVED: review notes are required")
            continue
        review={"status":"APPROVED","reviewer":reviewer,"reviewed_at":datetime.now(timezone.utc).isoformat(),
                "review_notes":notes,"full_track_listened":True,**expected}
        evidence["status"]="VERIFIED"
        evidence["verification_state"]="HUMAN_FULL_TRACK_LISTENING_REVIEW_APPROVED"
        evidence["human_listening_review"]=review
        alignment["status"]="VERIFIED"
        alignment["human_listening_review"]=review
        evidence_path.write_text(json.dumps(evidence,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        passed+=1
        print(f"VERIFIED {args.territory} #{rank}")
    temp=MANIFEST.with_suffix(".json.tmp")
    temp.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    temp.replace(MANIFEST)
    print(f"Owner listening review: {passed}/{len(entries)} verified.")
    return 0 if passed==len(entries) else 2


if __name__=="__main__":
    raise SystemExit(main())
