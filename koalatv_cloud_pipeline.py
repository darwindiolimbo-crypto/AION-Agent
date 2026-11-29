"""Free-only cloud production for KoalaTV: original art + eSpeak NG + FFmpeg."""
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess, sys, time, wave
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont
from modules.departments.metadata_workflow import REQUIRED_APPROVERS, file_digest, metadata_digest
from modules.departments.youtube_ops import upload_video_file, upload_thumbnail_file, recent_uploads, verify_public_video

ROOT = Path(__file__).resolve().parent
TZ = ZoneInfo("Asia/Manila")
OUT = ROOT / "production" / "koalatv"
LEDGER = OUT / "upload_ledger.json"
W, H, FPS = 1280, 720, 24
STORIES = [
 ("Koala's Banana Boomerang","banana",[
  ("Sunny garden","Koala spots a bright banana on a picnic blanket and gives it a sneaky grin.","I found the perfect banana. It is going to be my super secret snack!"),
  ("Picnic blanket","Koala tiptoes over and accidentally nudges the banana with one fluffy paw.","Easy does it... wait. Why is it wiggling?"),
  ("Soft green lawn","The banana rolls in a silly circle. Koala chases it, turning the chase into a goofy dance.","Come back, banana! I am the snack captain!"),
  ("Shady tree","The banana rolls gently into a fruit bowl. Koala bows proudly and giggles.","Ta-da! I planned that. Mostly. Hee-hee!")]),
 ("Koala and the Wobbly Hat","hat",[
  ("Colorful park","Koala finds an oversized sun hat and wears it sideways with a mischievous smile.","Behold! The fanciest koala in the whole park!"),
  ("Flower patch","The hat slips over Koala's eyes. Koala takes tiny careful steps toward a soft flower cushion.","I can see everything! Well... almost everything."),
  ("Grassy hill","A gentle breeze lifts the hat. Koala follows it with a silly zigzag hop.","My hat is flying without me! Wait for your owner!"),
  ("Park bench","The hat lands neatly on a teddy bear. Koala and the bear share a proud bow.","A perfect fit! My new hat buddy!")]),
 ("Koala's Bubble Trouble","bubbles",[
  ("Bright backyard","Koala discovers a bubble wand and gives it a secret-agent inspection.","Aha! A machine for making tiny floating planets!"),
  ("Bubble table","Koala blows one enormous bubble that wobbles like jelly in the sunlight.","One bubble... two bubbles... WHOA, BIG BUBBLE!"),
  ("Garden path","Bubbles float around Koala. Koala tiptoes between them and makes funny cross-eyed faces.","I am the bubble dodging champion! Boop!"),
  ("Sunny clearing","The bubbles pop into tiny sparkles. Koala makes one last bubble moustache and giggles.","Best bubble beard ever. Very fashionable!")]),
 ("Koala's Strawberry Mix-Up","strawberry",[
  ("Little fruit stand","Koala sees a giant strawberry and imagines it is a tiny red hat.","That strawberry looks exactly my size. For my head!"),
  ("Fruit stand","Koala gently balances the strawberry on one ear. It slides down like a silly helmet.","Fashion level: strawberry superstar!"),
  ("Garden path","The strawberry rolls slowly. Koala waddles after it with exaggerated tiptoe steps.","No rolling away, you delicious little wheel!"),
  ("Picnic table","The strawberry stops beside a bowl of berries. Koala shares them with friends and grins.","A berry good surprise. Sharing makes it sweeter!")])
]

@dataclass
class Episode:
    episode_id: str
    title: str
    description: str
    tags: list[str]
    category_id: str
    thumbnail_brief: str
    scenes: list[dict[str,str]]
    script_text: str

def cmd(args):
    subprocess.run(args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

def font(size, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p,size) if Path(p).exists() else ImageFont.load_default()

def build_episode(day, slot):
    eid=f"{day.isoformat()}-E{slot}"
    story=STORIES[int.from_bytes(hashlib.sha256(eid.encode()).digest()[:4],"big") % len(STORIES)]
    title,prop,raw=story
    scenes=[{"setting":a,"action":b,"narration":c,"prop":prop} for a,b,c in raw]
    marker=f"[AION_EPISODE_ID:{eid}]"
    desc=f"Join Koala for an original, silly adventure full of harmless surprises! A cheerful animated story for children and families.\n\n{marker}\n#KoalaTV #Koala #KidsAnimation #FunnyAnimals"
    tags=["KoalaTV","koala cartoon","kids animation","funny animals","children stories",prop]
    script="\n".join(f"{i+1}. {s['setting']}: {s['action']} Narration: {s['narration']}" for i,s in enumerate(scenes))
    brief=f"Original bright cartoon thumbnail: mischievous Koala with a huge cheeky grin beside an oversized {prop}; sunny playful colors; readable title '{title}'; no franchise characters."
    return Episode(eid,title,desc,tags,"1",brief,scenes,script)

def koala(d,cx,cy):
    # Fixed character design: round grey ears, pale pink centers, large eyes and cheeky grin.
    d.ellipse((cx-110,cy+70,cx+110,cy+300),fill="#9AA6B2",outline="#53616D",width=5)
    for ex in (cx-105,cx+105):
        d.ellipse((ex-80,cy-125,ex+80,cy+35),fill="#788895",outline="#53616D",width=5)
        d.ellipse((ex-50,cy-95,ex+50,cy+5),fill="#F3B8B8")
    d.ellipse((cx-140,cy-150,cx+140,cy+145),fill="#AAB5BE",outline="#53616D",width=5)
    d.ellipse((cx-78,cy+8,cx+78,cy+105),fill="#F4F0E8")
    for ex in (cx-52,cx+52):
        d.ellipse((ex-27,cy-53,ex+27,cy+8),fill="white")
        d.ellipse((ex-9,cy-40,ex+10,cy-4),fill="#26323A")
    d.ellipse((cx-27,cy+25,cx+27,cy+65),fill="#303A42")
    d.arc((cx-48,cy+38,cx+48,cy+105),10,170,fill="#7A4545",width=6)
    d.ellipse((cx-110,cy+35,cx-65,cy+70),fill="#EFA7A7")
    d.ellipse((cx+65,cy+35,cx+110,cy+70),fill="#EFA7A7")

def prop(d,kind,x,y):
    if kind=="banana":
        d.arc((x-80,y-55,x+80,y+75),195,345,fill="#F5C842",width=38)
    elif kind=="hat":
        d.ellipse((x-100,y+10,x+100,y+50),fill="#E66D6D")
        d.pieslice((x-72,y-90,x+72,y+50),180,360,fill="#F3B84A")
    elif kind=="bubbles":
        for dx,dy,r in [(-65,0,38),(20,-70,52),(90,35,28),(-5,65,22)]:
            d.ellipse((x+dx-r,y+dy-r,x+dx+r,y+dy+r),fill="#C8F2FF",outline="white",width=6)
    else:
        d.ellipse((x-72,y-48,x+72,y+92),fill="#E94F63",outline="#A52E42",width=5)
        d.polygon([(x-42,y-42),(x-15,y-90),(x+2,y-45),(x+40,y-88),(x+38,y-35)],fill="#55A85B")
        for dx,dy in [(-35,0),(0,12),(35,0),(-20,45),(20,48)]:
            d.ellipse((x+dx-4,y+dy-4,x+dx+4,y+dy+4),fill="#FFE59A")

def make_image(path,ep,index):
    im=Image.new("RGB",(W,H),"#9ADCF4")
    d=ImageDraw.Draw(im)
    d.rectangle((0,470,W,H),fill="#74AF64")
    d.ellipse((980,45,1125,190),fill="#FFE88A")
    for x,y,r in [(150,145,45),(250,115,34),(1040,265,28),(880,105,25)]:
        d.ellipse((x-r,y-r,x+r,y+r),fill="#F6FCFF")
    koala(d,410+(index%2)*40,260+(index%2)*10)
    prop(d,ep.scenes[index]["prop"],850,440)
    d.rounded_rectangle((35,610,W-35,690),radius=24,fill="white")
    f=font(26,True); text=ep.scenes[index]["narration"]
    words=text.split(); lines=[]; line=""
    for word in words:
        trial=(line+" "+word).strip()
        if d.textbbox((0,0),trial,font=f)[2]>W-110:
            lines.append(line); line=word
        else: line=trial
    if line: lines.append(line)
    for j,line in enumerate(lines[:2]):
        width=d.textbbox((0,0),line,font=f)[2]
        d.text(((W-width)//2,622+j*30),line,font=f,fill="#26323A")
    d.text((48,35),f"SCENE {index+1} / 4",font=font(22,True),fill="#23485A")
    im.save(path,quality=93)

def render(ep,folder):
    folder.mkdir(parents=True,exist_ok=True); clips=[]
    for i,scene in enumerate(ep.scenes):
        img=folder/f"scene_{i+1}.jpg"; wav=folder/f"voice_{i+1}.wav"; clip=folder/f"clip_{i+1}.mp4"
        make_image(img,ep,i)
        cmd(["espeak-ng","-v","en","-s","145","-w",str(wav),scene["narration"]])
        with wave.open(str(wav),"rb") as f: duration=max(7.0,f.getnframes()/f.getframerate()+0.7)
        vf="scale=1440:810:force_original_aspect_ratio=increase,crop=1440:810,zoompan=z='min(zoom+0.0007,1.06)':d=1:s=1280x720:fps=24,format=yuv420p"
        cmd(["ffmpeg","-y","-loglevel","error","-loop","1","-framerate",str(FPS),"-i",str(img),"-i",str(wav),"-vf",vf,"-af","apad","-t",f"{duration:.2f}","-c:v","libx264","-preset","veryfast","-crf","24","-c:a","aac","-b:a","128k","-shortest",str(clip)])
        clips.append(clip)
    concat=folder/"concat.txt"
    concat.write_text("".join(f"file '{p.name}'\n" for p in clips),encoding="utf-8")
    video=folder/"episode.mp4"
    cmd(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(concat),"-c","copy","-movflags","+faststart",str(video)])
    thumb=folder/"thumbnail.jpg"; make_image(thumb,ep,0)
    im=Image.open(thumb).convert("RGB"); d=ImageDraw.Draw(im)
    d.rounded_rectangle((620,70,1210,205),radius=28,fill="#FFF6D9",outline="#E8A63A",width=7)
    f=font(42,True)
    while d.textbbox((0,0),ep.title,font=f)[2]>540 and f.size>24: f=font(f.size-2,True)
    d.text((650,105),ep.title,font=f,fill="#30485A"); im.save(thumb,quality=92)
    return video,thumb

def review(ep,video,thumb,require_ai=False):
    findings={r:[] for r in REQUIRED_APPROVERS}
    if not 1<=len(ep.title)<=100: findings["seo_specialist"].append("invalid title length")
    if not ep.description.strip() or not ep.tags or len(ep.tags)>15 or not ep.category_id.isdigit():
        findings["seo_specialist"].append("incomplete SEO metadata")
    if not ep.thumbnail_brief or not thumb.is_file() or thumb.stat().st_size<1000:
        findings["seo_specialist"].append("thumbnail evidence missing")
    if len(ep.scenes)!=4 or len({s["setting"] for s in ep.scenes})<2 or not all(s["action"] and s["narration"] for s in ep.scenes):
        findings["story_editor"].append("four-scene continuity/structure check failed")
    if len(set(t.lower() for t in ep.tags))!=len(ep.tags) or any(len(t)>60 for t in ep.tags):
        findings["audience_growth_agent"].append("duplicate or excessive tags")
    if re.search(r"\b(guaranteed|free money|shocking real|subscribe now or else)\b",ep.title+" "+ep.description,re.I):
        findings["audience_growth_agent"].append("misleading promotional wording")
    unsafe=re.compile(r"\b(weapon|gun|knife|fire|flame|cliff|traffic|choke|strangle|blood|injury|dangerous challenge)\b",re.I)
    if unsafe.search(ep.script_text+" "+ep.title+" "+ep.description):
        findings["child_safety_reviewer"].append("unsafe phrase detected")
    if any(len(s["narration"])>240 for s in ep.scenes):
        findings["child_safety_reviewer"].append("narration too long")
    ai_reviews={}
    if require_ai:
        from modules.departments.local_ai_review import run_four_reviews
        ai_reviews=run_four_reviews(ep)
        for role, result in ai_reviews.items():
            if result["status"] != "approved":
                findings[role].extend(result["reasons"] or ["Local AI reviewer rejected this episode."])
    thumb_hash=file_digest(thumb)
    approvals={role:("approved" if not errors else "rejected") for role,errors in findings.items()}
    record={"status":"approved" if all(v=="approved" for v in approvals.values()) else "rejected",
      "approvals":approvals,"review_findings":findings,"file_sha256":file_digest(video),
      "thumbnail_sha256":thumb_hash,"thumbnail_brief":ep.thumbnail_brief,
      "metadata_sha256":metadata_digest(ep.title,ep.description,ep.category_id,ep.tags,thumb_hash,ep.thumbnail_brief),
      "review_method":"four role-isolated local Qwen2.5-0.5B AI review passes plus deterministic hard-safety/metadata checks; zero API credits",
      "ai_reviews":ai_reviews,
      "reviewed_at":datetime.now(timezone.utc).isoformat()}
    from modules.departments.metadata_workflow import validate_agent_approval
    validate_agent_approval(record,video,ep.title,ep.description,ep.category_id,ep.tags,thumbnail_path=thumb)
    return record

def ledger_load():
    if not LEDGER.exists(): return {"episodes":{}}
    data=json.loads(LEDGER.read_text(encoding="utf-8"))
    if not isinstance(data,dict) or not isinstance(data.get("episodes"),dict):
        raise RuntimeError("Upload ledger is corrupt; refusing duplicate uploads.")
    return data

def existing_upload(eid):
    marker=f"[AION_EPISODE_ID:{eid}]"
    for item in recent_uploads(limit=50):
        sn=item.get("snippet",{})
        if marker in (sn.get("description") or ""):
            return item.get("contentDetails",{}).get("videoId") or sn.get("resourceId",{}).get("videoId")
    return None

def due_episodes(now):
    local=now.astimezone(TZ); due=[]
    for back in range(6,-1,-1):
        day=local.date()-timedelta(days=back)
        for slot,hour in ((1,8),(2,18)):
            if datetime.combine(day,datetime.min.time(),TZ)+timedelta(hours=hour)<=local:
                due.append((day,slot))
    return due

def verify_with_retry(video_id):
    for _ in range(6):
        if verify_public_video(video_id,require_made_for_kids=True): return True
        time.sleep(10)
    return False

def process(day,slot,ledger):
    ep=build_episode(day,slot); eid=ep.episode_id
    old=ledger["episodes"].get(eid,{}).get("video_id") or existing_upload(eid)
    folder=OUT/day.isoformat()/f"episode_{slot}"
    if old:
        if not verify_with_retry(old):
            raise RuntimeError(f"Existing upload {old} for {eid} is not verified public; refusing duplicate.")
        # Repair thumbnail after interrupted prior run, using a fresh exact release package.
        video,thumb=render(ep,folder); approval=review(ep,video,thumb,require_ai=True)
        upload_thumbnail_file(old,thumb,approval,video,ep.title,ep.description,ep.category_id,ep.tags)
        ledger["episodes"][eid]={"episode_id":eid,"title":ep.title,"video_id":old,
          "url":f"https://youtube.com/watch?v={old}","status":"verified_public_recovered",
          "file_sha256":approval["file_sha256"],"metadata_sha256":approval["metadata_sha256"],
          "thumbnail_sha256":approval["thumbnail_sha256"],"approvals":approval["approvals"]}
        return {"episode_id":eid,"status":"recovered_existing","url":ledger["episodes"][eid]["url"]}
    video,thumb=render(ep,folder); approval=review(ep,video,thumb,require_ai=True)
    if approval["status"]!="approved":
        raise RuntimeError(f"Release gate rejected {eid}: {json.dumps(approval['review_findings'])}")
    response=upload_video_file(video,ep.title,ep.description,ep.category_id,ep.tags,
      privacy_status="public",department="youtube_publisher",agent_approval=approval,
      thumbnail_path=thumb,made_for_kids=True)
    vid=response.get("id")
    if not vid: raise RuntimeError("YouTube returned no video ID.")
    upload_thumbnail_file(vid,thumb,approval,video,ep.title,ep.description,ep.category_id,ep.tags)
    if not verify_with_retry(vid):
        raise RuntimeError(f"YouTube accepted {vid}, but public/made-for-kids verification failed; marker prevents duplicate retry.")
    ledger["episodes"][eid]={"episode_id":eid,"title":ep.title,"video_id":vid,
      "url":f"https://youtube.com/watch?v={vid}","status":"verified_public",
      "file_sha256":approval["file_sha256"],"metadata_sha256":approval["metadata_sha256"],
      "thumbnail_sha256":approval["thumbnail_sha256"],"approvals":approval["approvals"],
      "uploaded_at":datetime.now(timezone.utc).isoformat()}
    return {"episode_id":eid,"status":"uploaded_verified_public","url":ledger["episodes"][eid]["url"]}

def main():
    missing=[k for k in ("YOUTUBE_TOKEN_JSON","YOUTUBE_OAUTH_CLIENT_JSON") if not os.getenv(k)]
    if missing: raise RuntimeError("Missing required GitHub Actions secrets: "+", ".join(missing))
    if not shutil.which("ffmpeg") or not shutil.which("espeak-ng"):
        raise RuntimeError("Free renderer requires ffmpeg and espeak-ng.")
    cred=ROOT/"credentials"; cred.mkdir(exist_ok=True)
    for name,env in (("youtube_token.json","YOUTUBE_TOKEN_JSON"),("youtube_oauth.json","YOUTUBE_OAUTH_CLIENT_JSON")):
        path=cred/name; path.write_text(os.environ[env],encoding="utf-8"); path.chmod(0o600)
    now=datetime.now(timezone.utc).astimezone(TZ); due=due_episodes(now)
    if not due: print("No scheduled episodes due."); return 0
    OUT.mkdir(parents=True,exist_ok=True); ledger=ledger_load(); results=[]
    for day,slot in due:
        eid=f"{day.isoformat()}-E{slot}"
        existing=ledger["episodes"].get(eid,{}).get("video_id")
        if existing and verify_with_retry(existing):
            results.append({"episode_id":eid,"status":"already_verified","video_id":existing}); continue
        results.append(process(day,slot,ledger))
        LEDGER.write_text(json.dumps(ledger,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"checked_at":now.isoformat(),"results":results},indent=2))
    return 0

if __name__=="__main__":
    try: raise SystemExit(main())
    except Exception as exc:
        print(f"KOALATV_PIPELINE_BLOCKED: {type(exc).__name__}: {exc}",file=sys.stderr)
        raise
