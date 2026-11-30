#!/usr/bin/env python3
"""Fail-closed weekly music renderer. No upload or approval bypass."""
import argparse, hashlib, json, re, subprocess
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
W,H,FPS=1920,1080,30
MARK="© KoalaTV 2026"

def run(args):
    return subprocess.run(args,check=True,text=True,capture_output=True).stdout.strip()

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def font(n,b=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/"+("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf"),n)

def valid_url(s):
    p=urlparse(str(s or "")); return p.scheme=="https" and bool(p.netloc)

def validate(t):
    e=[]
    for k in ("track_id","title","artist","chart_week","chart_name","chart_rank","chart_source_url","audio_file","audio_sha256","lyrics_file","lyrics_sha256","rights_review"):
        if not t.get(k): e.append("missing "+k)
    if t.get("chart_source_url") and not valid_url(t["chart_source_url"]): e.append("chart source must be HTTPS")
    r=t.get("rights_review") or {}
    if r.get("status")!="approved" or r.get("reviewer")!="music_rights_clearance": e.append("missing music_rights_clearance approval")
    for k in ("master_license_url","composition_license_url","lyrics_license_url"):
        if not valid_url(r.get(k)): e.append(k+" must be HTTPS")
    for k in ("youtube_sync","derivative_edits","commercial_monetization"):
        if r.get(k) is not True: e.append(k+" must be explicitly true")
    if not any(str(x).lower() in ("worldwide","global") for x in r.get("territories",[])): e.append("Worldwide territory missing")
    if r.get("perpetual") is not True:
        try:
            if date.fromisoformat(str(r.get("term_end",""))[:10]) < date.today(): e.append("license term expired")
        except ValueError: e.append("valid term_end or perpetual=true required")
    try:
        if int(t.get("chart_rank")) not in range(1,11): e.append("chart rank must be 1–10")
    except (ValueError,TypeError): e.append("chart rank must be integer")
    return e

def cues_from_srt(path):
    text=path.read_text(encoding="utf-8-sig")
    pat=re.compile(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})")
    cues=[]
    for block in re.split(r"\n\s*\n",text.strip()):
        lines=block.splitlines()
        for i,line in enumerate(lines):
            m=pat.search(line)
            if not m: continue
            v=list(map(int,m.groups()))
            a=v[0]*3600+v[1]*60+v[2]+v[3]/1000
            b=v[4]*3600+v[5]*60+v[6]+v[7]/1000
            lyric=re.sub(r"<[^>]+>"," "," ".join(lines[i+1:])).strip()
            if lyric and b>a: cues.append((a,b,lyric))
            break
    if not cues: raise ValueError("Timed SRT lyrics missing or invalid")
    return cues

def render(t,out,audio,srt):
    cues=cues_from_srt(srt)
    bg=Image.new("RGB",(W,H)); px=bg.load()
    for y in range(H):
        q=y/(H-1)
        c=(int(12+45*q),int(20+15*q),int(45+30*q))
        for x in range(W):
            glow=max(0,1-(((x-W*.7)/850)**2+((y-H*.35)/700)**2))
            px[x,y]=tuple(min(255,int(c[i]+glow*(28,20,35)[i])) for i in range(3))
    d=ImageDraw.Draw(bg,"RGBA")
    d.ellipse((W*.55,-H*.45,W*1.18,H*.82),outline=(230,195,145,90),width=4)
    d.text((100,100),"KOALATV MUSIC",font=font(36,True),fill=(230,195,145))
    d.text((100,420),str(t["title"])[:42],font=font(74,True),fill=(255,248,232))
    d.text((105,535),str(t["artist"])[:65],font=font(42),fill=(225,215,220))
    d.text((100,H-100),MARK,font=font(34,True),fill=(255,230,190))
    bgfile=out/"background.png"; bg.save(bgfile,optimize=True)
    thumb=Image.new("RGB",(1280,720),(16,22,48)); td=ImageDraw.Draw(thumb)
    td.text((70,80),"KOALATV MUSIC",font=font(30,True),fill=(230,195,145))
    td.text((70,260),str(t["title"])[:38],font=font(58,True),fill="white")
    td.text((70,365),str(t["artist"])[:60],font=font(34),fill="white")
    td.text((70,650),MARK,font=font(24,True),fill=(255,230,190))
    thumbfile=out/"thumbnail.jpg"; thumb.save(thumbfile,quality=94)
    filters=["scale=1920:1080:force_original_aspect_ratio=increase","crop=1920:1080",
             "zoompan=z='min(zoom+0.00035,1.06)':d=1:s=1920x1080:fps=30"]
    fp="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    for i,(a,b,lyric) in enumerate(cues,1):
        f=out/("lyric_%03d.txt"%i); f.write_text(lyric,encoding="utf-8")
        filters.append("drawtext=fontfile="+fp+":textfile="+str(f)+":fontcolor=white:fontsize=54:borderw=4:bordercolor=black:x=(w-text_w)/2:y=h*0.72:enable='between(t\\,%0.3f\\,%0.3f)' " % (a,b))
    filters.append("drawtext=fontfile="+fp+":text='"+MARK+"':fontcolor=white@0.9:fontsize=28:borderw=2:bordercolor=black:x=w-tw-42:y=h-th-34")
    video=out/(re.sub(r"[^A-Za-z0-9_-]+","_",str(t["track_id"]))+".mp4")
    duration=float(run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(audio)]))
    run(["ffmpeg","-y","-hide_banner","-loglevel","error","-loop","1","-framerate",str(FPS),"-i",str(bgfile),"-i",str(audio),
         "-vf",",".join(filters),"-t",str(duration),"-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",
         "-r",str(FPS),"-c:a","aac","-b:a","256k","-af","loudnorm=I=-16:TP=-1.5:LRA=11","-shortest","-movflags","+faststart",str(video)])
    probe=json.loads(run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(video)]))
    v=next((x for x in probe["streams"] if x["codec_type"]=="video"),None)
    a=next((x for x in probe["streams"] if x["codec_type"]=="audio"),None)
    if not v or not a or (int(v["width"]),int(v["height"]))!=(W,H): raise RuntimeError("Missing stream or incorrect landscape dimensions")
    delta=abs(float(v["duration"])-float(a["duration"]))
    if delta>0.20 or video.stat().st_size<100000: raise RuntimeError("A/V duration or file-size QA failed")
    run(["ffmpeg","-v","error","-i",str(video),"-f","null","-"])
    return {"status":"RENDERED_QA_PASSED_PENDING_INDEPENDENT_REVIEW","video":video.name,"thumbnail":thumbfile.name,
            "video_sha256":sha(video),"thumbnail_sha256":sha(thumbfile),"audio_sha256":sha(audio),"lyrics_sha256":sha(srt),
            "width":W,"height":H,"fps":FPS,"duration_seconds":round(float(probe["format"]["duration"]),3),
            "av_delta_seconds":round(delta,3),"lyric_cues":len(cues),"background_method":"Pillow artwork + FFmpeg zoom animation"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--manifest",default="data/music_weekly_manifest.json")
    p.add_argument("--output-dir",default="artifacts/weekly_music")
    a=p.parse_args(); out=ROOT/a.output_dir; out.mkdir(parents=True,exist_ok=True)
    report={"status":"BLOCKED_NO_TRACKS","tracks":[]}
    try:
        tracks=json.loads((ROOT/a.manifest).read_text(encoding="utf-8")).get("tracks",[])
        if not isinstance(tracks,list): raise ValueError("tracks must be a list")
    except Exception as ex:
        tracks=[]; report={"status":"BLOCKED_INVALID_MANIFEST","error":str(ex),"tracks":[]}
    for n,t in enumerate(tracks,1):
        item={"track_id":t.get("track_id","track-%d"%n)}
        errors=validate(t)
        if errors: item.update(status="BLOCKED_RIGHTS_OR_METADATA",errors=errors); report["tracks"].append(item); continue
        audio=(ROOT/t["audio_file"]).resolve(); srt=(ROOT/t["lyrics_file"]).resolve()
        if not audio.is_file() or not srt.is_file(): item["status"]="BLOCKED_MISSING_SOURCE"; report["tracks"].append(item); continue
        if sha(audio)!=str(t["audio_sha256"]).lower(): item["status"]="BLOCKED_AUDIO_HASH_MISMATCH"; report["tracks"].append(item); continue
        if sha(srt)!=str(t["lyrics_sha256"]).lower(): item["status"]="BLOCKED_LYRICS_HASH_MISMATCH"; report["tracks"].append(item); continue
        dest=out/re.sub(r"[^A-Za-z0-9_-]+","_",str(t["track_id"])); dest.mkdir(parents=True,exist_ok=True)
        try: item.update(title=t["title"],artist=t["artist"],chart_rank=t["chart_rank"],chart_week=t["chart_week"],render=render(t,dest,audio,srt))
        except Exception as ex: item.update(status="BLOCKED_RENDER_QA",error=str(ex))
        report["tracks"].append(item)
    good=sum(1 for x in report["tracks"] if (x.get("render") or {}).get("status","").startswith("RENDERED_"))
    bad=len(report["tracks"])-good
    report["status"]="RENDERED_PENDING_INDEPENDENT_REVIEW" if good and not bad else ("PARTIALLY_RENDERED_WITH_BLOCKERS" if good else ("BLOCKED_ALL_TRACKS" if tracks else report["status"]))
    report["summary"]={"received":len(tracks),"rendered":good,"blocked":bad}
    (out/"weekly_music_report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (out/"WEEKLY_MUSIC_REPORT.md").write_text("# Weekly Music Render Report\n\n"+f"- Status: **{report['status']}**\n- Rendered: {good}\n- Blocked: {bad}\n",encoding="utf-8")
    print(json.dumps(report,indent=2,ensure_ascii=False))

if __name__=="__main__": main()
