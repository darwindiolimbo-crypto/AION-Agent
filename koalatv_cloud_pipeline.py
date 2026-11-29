"""Free-only cloud production for KoalaTV: original art + eSpeak NG + FFmpeg."""
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess, sys, time, wave
from dataclasses import dataclass, replace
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
COPYRIGHT_NOTICE = "© KoalaTV 2026"
STORY_BANK = OUT / "story_bank.json"
W, H, FPS = 1280, 720, 24
STORIES = [
 ("Koala's Banana Boomerang","banana","A silly chase teaches that patience beats panic.",[
  ("Sunny garden","Mischievous Koala spots a banana on a picnic blanket and gives it a secret-agent grin.","Operation Banana begins. I am extremely sneaky!"),
  ("Picnic blanket","Koala tiptoes closer; one tiny paw tap makes the banana wobble toward the edge.","Nobody move. Especially you, banana."),
  ("Soft green lawn","The banana rolls in a slow circle. Koala chases it with an over-the-top spy shuffle and spins in place.","Aha! The banana has learned karate!"),
  ("Shady tree","The banana stops beside a fruit bowl. Koala bows, then notices everyone saw the whole silly chase.","I meant to do that. Mostly. Next time, slow and steady!")]),
 ("Koala and the Wobbly Hat","hat","Being yourself matters more than looking perfect.",[
  ("Colorful park","Koala finds an oversized hat and wears it sideways like a royal crown.","Behold! King Koala of Cool Hats!"),
  ("Flower patch","The hat slips over Koala's eyes. Koala freezes and makes tiny dramatic detective steps.","I can see everything. Wait... where did everything go?"),
  ("Grassy path","A gentle breeze lifts the hat and it lands on a teddy bear like a fancy tent.","My hat has promoted itself to bear-sized!"),
  ("Park bench","Koala and the bear share the hat, then strike a ridiculous matching pose.","The best style is having fun together!")]),
 ("Koala's Bubble Trouble","bubbles","Small mistakes can become happy discoveries.",[
  ("Bright backyard","Koala inspects a bubble wand like a secret science machine.","Behold: the bubble-o-matic 3000!"),
  ("Bubble table","One enormous bubble wobbles like jelly and reflects Koala's surprised face.","That bubble is bigger than my ideas!"),
  ("Garden path","Bubbles float around Koala, who tiptoes and makes silly cross-eyed faces.","I am a bubble ninja. Boop!"),
  ("Sunny clearing","The bubbles pop softly. Koala makes a bubble moustache and giggles with a friend.","Oops can turn into fun when we stay gentle!")]),
 ("Koala's Strawberry Mix-Up","strawberry","Sharing makes a treat more special.",[
  ("Little fruit stand","Koala sees a giant strawberry and imagines it is a tiny red hat.","A strawberry hat! Fashion is delicious!"),
  ("Fruit stand","Koala balances it beside one ear; it slides down like a silly helmet.","My ears have become fruit shelves!"),
  ("Garden path","The strawberry rolls slowly. Koala waddles after it with exaggerated tiptoe steps.","Stop, you tiny red wheel!"),
  ("Picnic table","The strawberry stops beside a bowl of berries. Koala shares them with friends.","A berry good surprise. Sharing makes it sweeter!")]),
 ("The Squeaky Shoe Orchestra","shoes","Everyone has a talent; teamwork makes it shine.",[
  ("Sunny walkway","Koala finds two oversized squeaky shoes and tiptoes into them with a mischievous grin.","These shoes sound like tiny ducks!"),
  ("Garden gate","Every step squeaks. Koala tries to walk silently, but the shoes play a rhythm.","Shhh... SQUEAK! I said quiet!"),
  ("Open lawn","Friends tap along and the accidental squeaks become a funny marching beat.","Welcome to my one-koala orchestra!"),
  ("Picnic blanket","Koala shares the shoes so everyone can make one cheerful rhythm.","Our different sounds make better music together!")]),
 ("The Paper Plane Parade","paper-plane","Taking turns and sharing ideas makes play better.",[
  ("Craft table","Koala folds a paper plane and draws a tiny smile on its nose.","Prepare for takeoff, Captain Fluff!"),
  ("Garden path","The plane glides, then gently loops around a tree and returns.","It came back! My plane misses me!"),
  ("Sunny lawn","Friends suggest different folds; the planes make a wobbly little parade.","A whole air force of paper noodles!"),
  ("Picnic table","Koala lets each friend launch one plane in turn.","Taking turns gives everyone a chance to fly!")]),
 ("Koala and the Missing Shadow","shadow","Curiosity and asking questions help us learn.",[
  ("Sunny clearing","Koala notices a shadow and tries to sneak away from it.","Who is that quiet koala following me?"),
  ("Big tree","Koala spins; the shadow spins too. Koala gasps and hides behind a leaf.","Aha! A very flat twin!"),
  ("Open grass","A cloud covers the sun and the shadow fades. Koala looks puzzled, then watches the cloud move.","My twin went invisible!"),
  ("Sunny patch","The sun returns and the shadow reappears. Koala waves at it proudly.","Asking why helps us discover how things work!")]),
 ("The Great Painty Pawprint","paint","Cleaning up after ourselves is part of creativity.",[
  ("Art corner","Koala finds washable paint and a big sheet of paper, then dips one paw carefully.","I shall create a masterpiece!"),
  ("Paper table","A pawprint lands sideways and looks like a funny potato.","My art is... a dancing potato?"),
  ("Garden studio","Koala turns the prints into a silly animal parade with friends.","The potato has brought friends!"),
  ("Wash station","Koala helps clean the brushes and paws before admiring the picture.","Making art is fun; cleaning up keeps it fun!")]),
 ("The Tiny Helpful Parade","flags","Small acts of kindness can make someone feel included.",[
  ("Village path","Koala makes a tiny flag and plans a parade for one very quiet friend.","A parade! With extra wiggles!"),
  ("Garden corner","Koala practices a trumpet sound, but it comes out as a squeaky raspberry.","Prrrp! That was my trumpet warming up!"),
  ("Sunny path","Koala invites friends to join and gives everyone a little flag.","More marchers, more wobbly knees!"),
  ("Park bench","The shy friend leads the parade while Koala happily follows.","Kindness means making room for everyone!")]),
 ("The Patient Pancake Flip","pancake","Patience and asking for help are better than rushing.",[
  ("Kitchen play set","Koala watches a grown-up prepare pancakes and offers to count the flips from a safe spot.","I am the official pancake coach!"),
  ("Kitchen table","Koala counts too fast and loses track, then looks hilariously serious.","One, two, banana, seven!"),
  ("Breakfast nook","The grown-up shows a slow careful flip; Koala cheers at the gentle landing.","A perfect pancake moon landing!"),
  ("Table","Koala waits until the food is ready and shares the snack with friends.","Good things take time. Waiting can be worth it!")]),
 ("The Puddle Dance Mystery","umbrella","Trying again after a small setback can be joyful.",[
  ("Rainy garden","After the rain, Koala spots a puddle and makes a secret dance plan.","Welcome to the puddle ballroom!"),
  ("Garden path","Koala's first dance step makes a tiny splash on its own shoes.","My feet clapped without asking!"),
  ("Covered porch","Koala practices a gentle step with a friend and invents a silly umbrella twirl.","One, two, umbrella-boo!"),
  ("Dry porch","The friends perform their dance on the dry porch and bow dramatically.","Practice makes progress, and friends make it fun!")]),
 ("The Whispering Library","book","Respecting shared spaces helps everyone enjoy them.",[
  ("Library corner","Koala finds a colorful picture book and tries a dramatic announcer voice.","WELCOME TO THE BOOK OF..."),
  ("Reading rug","Koala notices others reading quietly and switches to an exaggerated whisper.","Welcome to the tiny whisper show!"),
  ("Book shelf","Koala uses funny silent faces to tell a friend how exciting the pictures are.","My eyebrows are doing all the talking!"),
  ("Reading rug","The friends take turns sharing their favorite page in quiet voices.","Respecting others helps everyone enjoy the story!")]),
 ("The Scarecrow's Silly Hat","scarecrow-hat","Courage grows when we learn what is really happening.",[
  ("Vegetable patch","Koala spots a scarecrow and hides behind a watering can.","That garden person has very long arms!"),
  ("Garden rows","A breeze wiggles the scarecrow's hat. Koala peeks out with one eye.","It blinked! Or... was that the wind?"),
  ("Garden path","A gardener explains the scarecrow and lets Koala place a flower nearby.","Aha! A bird helper with fashion problems!"),
  ("Vegetable patch","Koala gives the scarecrow a friendly wave and a much sillier hat.","Learning the truth can make scary things less scary!")]),
 ("The Kite That Waited","kite","Asking a trusted grown-up for help is smart and brave.",[
  ("Open field","Koala flies a small kite with a grown-up nearby and grins at its dancing tail.","Look! My kite is doing the wiggle!"),
  ("Field edge","The kite rests in a low branch. Koala stops instead of climbing.","I could climb... but I have a better idea!"),
  ("Open field","Koala asks the grown-up for help; together they safely retrieve the kite.","Teamwork to the rescue. No koala tree-climbing!"),
  ("Open field","Koala checks the kite string with the grown-up and flies it again.","Being brave includes knowing when to ask for help!")]),
 ("Koala's Sock Puppet Surprise","sock-puppet","Listening to others can make a game more creative.",[
  ("Playroom","Koala finds a clean sock and turns it into a puppet with a funny face.","Meet Sir Sockington, royal comedian!"),
  ("Cushion stage","Koala makes the puppet tell the same joke twice; friends look puzzled.","Tough crowd. Maybe my sock needs new material!"),
  ("Playroom stage","A friend suggests a silly voice and a new ending; the puppet becomes hilarious.","The sock has upgraded its comedy!"),
  ("Cushion stage","Koala lets friends take turns performing their own puppet ideas.","Listening makes room for better ideas!")])
]

@dataclass
class Episode:
    episode_id: str
    title: str
    description: str
    tags: list[str]
    category_id: str
    thumbnail_brief: str
    lesson: str
    scenes: list[dict[str,str]]
    script_text: str

def cmd(args):
    subprocess.run(args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

def font(size, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p,size) if Path(p).exists() else ImageFont.load_default()

def build_episode(day, slot):
    eid=f"{day.isoformat()}-E{slot}"
    week=day.isocalendar()
    week_key=f"{week.year}-W{week.week:02d}"
    story=None
    if STORY_BANK.is_file():
        try:
            bank=json.loads(STORY_BANK.read_text(encoding="utf-8"))
            if bank.get("week_key")==week_key and len(bank.get("episodes",[]))==14:
                story=bank["episodes"][day.weekday()*2 + slot - 1]
        except (OSError, ValueError, TypeError, IndexError, KeyError, AttributeError):
            story=None
    if story:
        title=str(story["title"]).strip()
        prop=str(story["prop"]).strip()
        lesson=str(story["lesson"]).strip()
        scenes=[]
        for item in story["scenes"]:
            scenes.append({
                "setting":str(item["setting"]).strip(),
                "action":str(item["action"]).strip(),
                "narration":str(item["narration"]).strip(),
                "sound_cue":str(item["sound_cue"]).strip(),
                "prop":prop,
            })
    else:
        title,prop,lesson,raw=STORIES[(day.toordinal()*2 + slot - 1) % len(STORIES)]
        scenes=[{"setting":a,"action":b,"narration":c,"sound_cue":"light playful music and a gentle comedic accent","prop":prop} for a,b,c in raw]
    marker=f"[AION_EPISODE_ID:{eid}]"
    desc=f"Join Koala for an original, silly adventure full of harmless surprises! A cheerful animated story for children and families.\n\n{COPYRIGHT_NOTICE}. All rights reserved.\n\n{marker}\n#KoalaTV #Koala #KidsAnimation #FunnyAnimals"
    tags=["KoalaTV","koala cartoon","kids animation","funny animals","children stories",prop]
    script="\n".join(f"{i+1}. {sc['setting']}: {sc['action']} Narration: {sc['narration']} Sound: {sc.get('sound_cue','')}" for i,sc in enumerate(scenes)) + f"\nLife lesson: {lesson}"
    brief=f"Original bright cartoon thumbnail: mischievous Koala with a huge cheeky grin beside an oversized {prop}; sunny playful colors; readable title '{title}'; no franchise characters."
    return Episode(eid,title,desc,tags,"1",brief,lesson,scenes,script)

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
    elif kind in {"hat","scarecrow-hat"}:
        d.ellipse((x-100,y+10,x+100,y+50),fill="#E66D6D")
        d.pieslice((x-72,y-90,x+72,y+50),180,360,fill="#F3B84A")
        if kind=="scarecrow-hat":
            for dx in (-65,-35,35,65):
                d.line((x+dx,y+25,x+dx*1.35,y+75),fill="#C99A55",width=5)
    elif kind=="bubbles":
        for dx,dy,r in [(-65,0,38),(20,-70,52),(90,35,28),(-5,65,22)]:
            d.ellipse((x+dx-r,y+dy-r,x+dx+r,y+dy+r),fill="#C8F2FF",outline="white",width=6)
    elif kind in {"shoes"}:
        for dx in (-55,55):
            d.ellipse((x+dx-55,y-15,x+dx+55,y+55),fill="#E66D6D",outline="#8D4550",width=5)
            for n in range(3):
                d.line((x+dx-18,y+5+n*12,x+dx+18,y+5+n*12),fill="white",width=4)
    elif kind=="paper-plane":
        d.polygon([(x-100,y+15),(x+100,y-45),(x+25,y+65),(x+5,y+20)],fill="#F4F4F4",outline="#526A8A")
        d.line((x-100,y+15,x+5,y+20),fill="#526A8A",width=4)
    elif kind=="shadow":
        d.ellipse((x-80,y-35,x+80,y+45),fill="#56616C")
        d.ellipse((x-75,y-95,x-5,y-25),fill="#56616C")
        d.ellipse((x+5,y-95,x+75,y-25),fill="#56616C")
    elif kind=="paint":
        d.ellipse((x-85,y-65,x+85,y+65),fill="#F5D9A8",outline="#8A7556",width=5)
        for dx,dy,c in [(-40,-20,"#E85D65"),(5,-35,"#4A9DD6"),(45,0,"#F0C64E"),(-15,25,"#64A86C")]:
            d.ellipse((x+dx-15,y+dy-15,x+dx+15,y+dy+15),fill=c)
    elif kind=="flags":
        for dx,c in [(-65,"#E86A6A"),(0,"#5A9FD6"),(65,"#F0C64E")]:
            d.line((x+dx,y-85,x+dx,y+80),fill="#806C54",width=5)
            d.polygon([(x+dx,y-80),(x+dx+55,y-60),(x+dx,y-35)],fill=c)
    elif kind=="pancake":
        for dy in (20,-5,-30):
            d.ellipse((x-90,y+dy-20,x+90,y+dy+25),fill="#E8B96D",outline="#A9783C",width=4)
        d.arc((x-50,y-50,x+50,y+35),190,330,fill="#A45C37",width=7)
    elif kind=="umbrella":
        d.pieslice((x-100,y-100,x+100,y+100),180,360,fill="#E66D6D",outline="#8D4550")
        d.line((x,y,x,y+110),fill="#806C54",width=7)
        d.arc((x-20,y+85,x+25,y+130),0,180,fill="#806C54",width=6)
    elif kind=="book":
        d.rounded_rectangle((x-105,y-80,x+105,y+80),radius=12,fill="#5A9FD6",outline="#345B7C",width=5)
        d.line((x,y-75,x,y+75),fill="white",width=6)
        d.line((x-75,y-35,x-20,y-35),fill="white",width=4)
        d.line((x+20,y-35,x+75,y-35),fill="white",width=4)
    elif kind=="kite":
        d.polygon([(x,y-100),(x+80,y),(x,y+100),(x-80,y)],fill="#F0C64E",outline="#9B7130")
        d.line((x,y-100,x,y+100),fill="#9B7130",width=4)
        d.line((x-80,y,x+80,y),fill="#9B7130",width=4)
        d.line((x,y+100,x+45,y+150,x+5,y+185),fill="#806C54",width=4)
    elif kind=="sock-puppet":
        d.rounded_rectangle((x-55,y-95,x+55,y+105),radius=45,fill="#D97AA4",outline="#8E4B6A",width=5)
        d.ellipse((x-25,y-25,x-10,y-10),fill="#303A42")
        d.ellipse((x+10,y-25,x+25,y-10),fill="#303A42")
        d.arc((x-25,y-5,x+25,y+35),0,180,fill="#303A42",width=5)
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
    watermark_font=font(17,True)
    watermark_width=d.textbbox((0,0),COPYRIGHT_NOTICE,font=watermark_font)[2]
    d.rounded_rectangle((W-watermark_width-55,H-42,W-20,H-12),radius=9,fill="#17313D")
    d.text((W-watermark_width-38,H-39),COPYRIGHT_NOTICE,font=watermark_font,fill="white")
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
    from modules.av_sync import verify_episode_av
    verify_episode_av(clips,video,folder/"av_sync_report.json")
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
    if len(ep.scenes)!=4 or len({s["setting"] for s in ep.scenes})<2 or not all(s["action"] and s["narration"] and s.get("sound_cue") for s in ep.scenes) or not ep.lesson.strip():
        findings["story_editor"].append("four-scene continuity, sound cues or explicit life-lesson check failed")
    av_report=video.parent/"av_sync_report.json"
    if not av_report.is_file():
        findings["story_editor"].append("audio/video synchronization report missing")
    else:
        try:
            if json.loads(av_report.read_text(encoding="utf-8")).get("status")!="passed":
                findings["story_editor"].append("audio/video synchronization check did not pass")
        except (OSError, ValueError):
            findings["story_editor"].append("audio/video synchronization report is invalid")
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
      "thumbnail_sha256":thumb_hash,"thumbnail_brief":ep.thumbnail_brief,"life_lesson":ep.lesson,
      "av_sync_report_sha256":file_digest(av_report),
      "metadata_sha256":metadata_digest(ep.title,ep.description,ep.category_id,ep.tags,thumb_hash,ep.thumbnail_brief),
      "review_method":"four role-isolated AI review passes using configured primary and fallback providers, plus deterministic hard-safety/metadata checks",
      "ai_reviews":ai_reviews,
      "reviewed_at":datetime.now(timezone.utc).isoformat()}
    from modules.departments.metadata_workflow import validate_agent_approval
    if record["status"] != "approved":
        raise RuntimeError(
            "EPISODE REVIEW REJECTED; upload blocked. Full review evidence:\\n"
            + json.dumps({
                "approvals": record["approvals"],
                "findings": record["review_findings"],
                "ai_reviews": record["ai_reviews"],
                "video": str(video),
                "thumbnail": str(thumb),
            }, indent=2, ensure_ascii=False)
        )
    validate_agent_approval(
        record, video, ep.title, ep.description, ep.category_id,
        ep.tags, thumbnail_path=thumb
    )
    return record

def ledger_load():
    if not LEDGER.exists(): return {"episodes":{}}
    data=json.loads(LEDGER.read_text(encoding="utf-8"))
    if not isinstance(data,dict) or not isinstance(data.get("episodes"),dict):
        raise RuntimeError("Upload ledger is corrupt; refusing duplicate uploads.")
    return data

def existing_upload(eid, rendition):
    marker=f"[AION_EPISODE_ID:{eid}]"
    rendition_marker=f"[AION_RENDITION:{rendition}]"
    for item in recent_uploads(limit=50):
        sn=item.get("snippet",{})
        description=sn.get("description") or ""
        if marker not in description:
            continue
        # Legacy marker-only uploads are treated as long-form, never Shorts.
        if rendition_marker in description or (rendition=="long" and "[AION_RENDITION:" not in description):
            return item.get("contentDetails",{}).get("videoId") or sn.get("resourceId",{}).get("videoId")
    return None


def render_shorts(master_video, folder):
    """Create a 9:16 Shorts rendition while keeping the full landscape scene visible."""
    folder.mkdir(parents=True,exist_ok=True)
    output=folder/"episode_shorts.mp4"
    vf=("[0:v]split=2[bg][fg];"
        "[bg]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,boxblur=32:16[bg];"
        "[fg]scale=1080:608:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p")
    cmd(["ffmpeg","-y","-loglevel","error","-i",str(master_video),"-filter_complex",vf,
         "-c:v","libx264","-preset","veryfast","-crf","23","-c:a","copy",
         "-movflags","+faststart",str(output)])
    from modules.av_sync import verify_episode_av
    # Re-probe the actual vertical rendition, not just the source master.
    verify_episode_av([master_video],output,folder/"av_sync_report.json")
    return output

def due_episodes(now):
    # Produce only today's scheduled slots. Do not mass-upload a week of
    # stale episodes when a single workflow run recovers from an outage.
    local=now.astimezone(TZ); day=local.date(); due=[]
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
    folder=OUT/day.isoformat()/f"episode_{slot}"
    master,thumb=render(ep,folder)
    formats=("shorts",) if slot==1 else ("long","shorts")
    episode_record=ledger["episodes"].setdefault(eid,{"episode_id":eid,"title":ep.title,"renditions":{}})
    episode_record.setdefault("renditions",{})
    results=[]
    for rendition in formats:
        rendition_record=episode_record["renditions"].get(rendition,{})
        old=rendition_record.get("video_id") or existing_upload(eid,rendition)
        if old:
            if not verify_with_retry(old):
                raise RuntimeError(f"Existing {rendition} upload {old} for {eid} is not verified public; refusing duplicate.")
            rendition_record.update({"video_id":old,"url":f"https://youtube.com/watch?v={old}","status":"already_verified"})
            episode_record["renditions"][rendition]=rendition_record
            results.append({"episode_id":eid,"rendition":rendition,"status":"already_verified","url":rendition_record["url"]})
            continue

        if rendition=="shorts":
            video=render_shorts(master,folder/"shorts")
        else:
            video=master
        description=ep.description+f"\n[AION_RENDITION:{rendition}]"
        tags=list(ep.tags)
        if rendition=="shorts" and "Shorts" not in tags:
            tags.append("Shorts")
            description += "\n#Shorts"
        variant_ep=replace(ep,description=description,tags=tags)
        approval=review(variant_ep,video,thumb,require_ai=True)
        if approval["status"]!="approved":
            raise RuntimeError(f"Release gate rejected {eid} {rendition}: {json.dumps(approval['review_findings'])}")
        response=upload_video_file(video,variant_ep.title,variant_ep.description,variant_ep.category_id,variant_ep.tags,
            privacy_status="public",department="youtube_publisher",agent_approval=approval,
            thumbnail_path=thumb,made_for_kids=True)
        vid=response.get("id")
        if not vid:
            raise RuntimeError(f"YouTube returned no video ID for {eid} {rendition}.")
        if rendition=="long":
            upload_thumbnail_file(vid,thumb,approval,video,variant_ep.title,variant_ep.description,variant_ep.category_id,variant_ep.tags)
        if not verify_with_retry(vid):
            raise RuntimeError(f"YouTube accepted {vid} ({rendition}), but public/made-for-kids verification failed; marker prevents duplicate retry.")
        rendition_record={
            "rendition":rendition,"video_id":vid,"url":f"https://youtube.com/watch?v={vid}",
            "status":"verified_public","file_sha256":approval["file_sha256"],
            "metadata_sha256":approval["metadata_sha256"],"thumbnail_sha256":approval["thumbnail_sha256"],
            "approvals":approval["approvals"],"uploaded_at":datetime.now(timezone.utc).isoformat()
        }
        episode_record["renditions"][rendition]=rendition_record
        results.append({"episode_id":eid,"rendition":rendition,"status":"uploaded_verified_public","url":rendition_record["url"]})

    # Keep the legacy top-level video_id for the hourly supervisor: Episode 1
    # points to its Shorts upload; Episode 2 points to its long-form upload.
    primary="shorts" if slot==1 else "long"
    if primary in episode_record["renditions"]:
        episode_record.update(episode_record["renditions"][primary])
        episode_record["primary_rendition"]=primary
    return {"episode_id":eid,"title":ep.title,"renditions":results}

def main():
    missing=[k for k in ("YOUTUBE_TOKEN_JSON","YOUTUBE_OAUTH_CLIENT_JSON") if not os.getenv(k)]
    if missing: raise RuntimeError("Missing required GitHub Actions secrets: "+", ".join(missing))
    if not shutil.which("ffmpeg") or not shutil.which("espeak-ng"):
        raise RuntimeError("Free renderer requires ffmpeg and espeak-ng.")
    cred=ROOT/"credentials"; cred.mkdir(exist_ok=True)
    for name,env in (("youtube_token.json","YOUTUBE_TOKEN_JSON"),("youtube_oauth.json","YOUTUBE_OAUTH_CLIENT_JSON")):
        path=cred/name; path.write_text(os.environ[env],encoding="utf-8"); path.chmod(0o600)
    now=datetime.now(timezone.utc).astimezone(TZ)
    due=[(now.date(),2)] if os.getenv("AION_FORCE_EPISODE_2")=="1" else due_episodes(now)
    if not due: print("No scheduled episodes due."); return 0
    OUT.mkdir(parents=True,exist_ok=True); ledger=ledger_load(); results=[]
    for day,slot in due:
        eid=f"{day.isoformat()}-E{slot}"
        # process() checks each required rendition independently. Do not skip
        # Episode 2 merely because its first rendition uploaded before a retry.
        results.append(process(day,slot,ledger))
        LEDGER.write_text(json.dumps(ledger,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"checked_at":now.isoformat(),"results":results},indent=2))
    return 0

if __name__=="__main__":
    try: raise SystemExit(main())
    except Exception as exc:
        print(f"KOALATV_PIPELINE_BLOCKED: {type(exc).__name__}: {exc}",file=sys.stderr)
        raise

# P0 production dispatch marker: owner-authorized Episode 2 long-form + Shorts run (issue #14).
