#!/usr/bin/env python3
"""Internet Archive MP3 discovery adapter for KoalaTV chart entries.

Searches the Archive metadata API for exact artist/title matches, inspects item
metadata, and exposes only directly downloadable MP3 files. It never downloads
or uses a candidate until a separate rights-evidence file explicitly authorizes
the recording's reproduction and YouTube synchronization.
"""
from __future__ import annotations
import argparse, hashlib, json, re, subprocess, tempfile, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "production/music_lyric_videos"
MANIFEST = BASE / "weekly_manifest.json"
REPORT = BASE / "LATEST_MP3_SOURCE_DISCOVERY.json"
UA = "AION-KoalaTV-MP3-Discovery/1.0"
MAX_BYTES = 80 * 1024 * 1024

def get_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=35) as response:
        if response.status != 200: raise RuntimeError(f"HTTP {response.status}")
        return json.loads(response.read().decode("utf-8"))

def search_archive(artist: str, title: str, rows: int = 8):
    # Search terms are escaped as Lucene quoted phrases; results are candidates,
    # never assumed to be official recordings or legally usable.
    q = f'mediatype:audio AND (title:"{title}" OR subject:"{title}") AND (creator:"{artist}" OR contributor:"{artist}")'
    params = [("q", q), ("fl[]", "identifier"), ("fl[]", "title"),
              ("fl[]", "creator"), ("fl[]", "licenseurl"), ("rows", str(rows)),
              ("output", "json"), ("page", "1")]
    url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(params)
    payload = get_json(url)
    docs = payload.get("response", {}).get("docs", [])
    results = []
    for doc in docs:
        identifier = str(doc.get("identifier", "")).strip()
        if not identifier: continue
        meta = get_json("https://archive.org/metadata/" + urllib.parse.quote(identifier, safe=""))
        metadata = meta.get("metadata", {}) if isinstance(meta, dict) else {}
        files = meta.get("files", []) if isinstance(meta, dict) else []
        mp3s = []
        for f in files:
            name = str(f.get("name", ""))
            if name.lower().endswith(".mp3") and not f.get("private") and not f.get("source") == "derivative":
                size = int(f.get("size", 0) or 0)
                if size >= 100_000 and size <= MAX_BYTES:
                    mp3s.append({
                        "filename": name, "size": size,
                        "download_url": "https://archive.org/download/" +
                            urllib.parse.quote(identifier, safe="") + "/" +
                            urllib.parse.quote(name, safe="/"),
                        "md5": f.get("md5"), "length": f.get("length"),
                        "source": f.get("source")
                    })
        results.append({
            "identifier": identifier,
            "details_url": "https://archive.org/details/" + identifier,
            "title": metadata.get("title") or doc.get("title"),
            "creator": metadata.get("creator") or doc.get("creator"),
            "licenseurl": metadata.get("licenseurl") or doc.get("licenseurl"),
            "description": str(metadata.get("description", ""))[:1200],
            "mp3_files": mp3s,
            "warning": "Archive metadata is uploader-supplied and is not proof that the uploader owns the recording or can grant synchronization/monetization rights."
        })
    return results

def download_authorized(url: str, target: Path, expected_md5: str | None = None):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in {"archive.org", "www.archive.org"}:
        raise ValueError("Only direct HTTPS Internet Archive download URLs are accepted.")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    digest = hashlib.sha256(); total = 0
    with urllib.request.urlopen(req, timeout=60) as response, target.open("wb") as out:
        if urllib.parse.urlparse(response.geturl()).scheme != "https":
            raise ValueError("Download redirected away from HTTPS.")
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk: break
            total += len(chunk)
            if total > MAX_BYTES: raise ValueError("File exceeds 80 MiB.")
            digest.update(chunk); out.write(chunk)
    if total < 100_000: raise ValueError("File is too small to be a full track.")
    if expected_md5:
        import hashlib as _h
        md5 = _h.md5(target.read_bytes()).hexdigest()
        if md5.lower() != expected_md5.lower(): raise ValueError("Internet Archive MD5 mismatch.")
    probe = subprocess.run(["ffprobe","-v","error","-select_streams","a:0","-show_entries","stream=codec_name,duration","-of","json",str(target)],capture_output=True,text=True,check=True,timeout=30)
    streams = json.loads(probe.stdout).get("streams", [])
    if len(streams) != 1 or streams[0].get("codec_name") != "mp3": raise ValueError("FFprobe did not verify one MP3 stream.")
    duration = float(streams[0].get("duration") or 0)
    if duration < 150: raise ValueError("Candidate is not a full-length track (under 150 seconds).")
    return {"bytes": total, "duration_seconds": round(duration,3), "sha256": digest.hexdigest()}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--download-authorized", action="store_true", help="download exact manifest matches only when rights evidence is present")
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = manifest.get("entries", [])
    report = {"checked_at": datetime.now(timezone.utc).isoformat(), "adapter": "internet_archive", "entries": [], "downloaded": [], "errors": []}
    for entry in entries:
        if entry.get("territory") not in {"global","philippines"}: continue
        artist, title = str(entry.get("artist","")).strip(), str(entry.get("title","")).strip()
        row = {"territory":entry.get("territory"),"rank":entry.get("rank"),"artist":artist,"title":title}
        try:
            candidates = search_archive(artist,title)
            row["candidates"] = candidates
            if args.download_authorized and candidates:
                # Require explicit, per-recording rights evidence; a CC label or
                # free download alone cannot establish master/sync rights.
                evidence_rel = str(entry.get("audio_rights_evidence_file","")).strip()
                if not evidence_rel: raise ValueError("Candidate found, but no per-recording synchronization rights evidence file is recorded.")
                evidence_path = (ROOT / evidence_rel).resolve()
                if ROOT.resolve() not in evidence_path.parents or not evidence_path.is_file(): raise ValueError("Rights evidence file is missing or outside repo.")
                evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
                if evidence.get("territory") != entry.get("territory") or evidence.get("rank") != entry.get("rank") or evidence.get("artist") != artist or evidence.get("title") != title: raise ValueError("Rights evidence does not match this chart entry.")
                if evidence.get("youtube_sync_authorized") is not True or evidence.get("download_authorized") is not True: raise ValueError("Rights evidence must explicitly authorize download and YouTube synchronization.")
                # Do not guess which Archive item is the chart master. Require exact
                # source URL to be pinned in evidence before fetching.
                authorized_url = evidence.get("source_url")
                match = next((f for c in candidates for f in c["mp3_files"] if f["download_url"] == authorized_url), None)
                if not match: raise ValueError("Evidence source_url does not match a discovered direct MP3 candidate.")
                target = BASE / "assets/licensed_audio" / f'{entry["territory"]}_{int(entry["rank"]):02d}.mp3'
                target.parent.mkdir(parents=True,exist_ok=True)
                with tempfile.NamedTemporaryFile(prefix=".ia-",suffix=".part",dir=target.parent,delete=False) as tmp: temp=Path(tmp.name)
                try:
                    metrics=download_authorized(authorized_url,temp,match.get("md5")); temp.replace(target)
                finally: temp.unlink(missing_ok=True)
                entry["audio_file"]=str(target.relative_to(ROOT)); entry["audio_sha256"]=metrics["sha256"]; entry["audio_source_url"]=authorized_url; entry["audio_duration_seconds"]=metrics["duration_seconds"]
                report["downloaded"].append({"track":row,"path":entry["audio_file"],**metrics})
        except Exception as exc:
            row["error"]=f"{type(exc).__name__}: {exc}"; report["errors"].append({"track":row,"error":row["error"]})
        report["entries"].append(row)
    MANIFEST.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    report["status"]="DISCOVERY_COMPLETE_WITH_DOWNLOADS" if report["downloaded"] else "DISCOVERY_COMPLETE_NO_AUTHORIZED_DOWNLOADS"
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"status":report["status"],"entries_checked":len(report["entries"]),"candidate_count":sum(len(x.get("candidates",[])) for x in report["entries"]),"downloaded_count":len(report["downloaded"]),"errors":report["errors"],"report":str(REPORT.relative_to(ROOT))},indent=2))
    return 0

if __name__ == "__main__": raise SystemExit(main())
