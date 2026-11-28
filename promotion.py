"""Create a safe, reusable promotion pack for a KoalaTV video.

This module prepares drafts and a distribution checklist. It never posts,
messages viewers, scrapes other channels, or accesses viewer identities.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "promotion" / "drafts"


def build_promotion_pack(video_id, title, description=""):
    video_id = str(video_id or "").strip()
    title = str(title or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id):
        raise ValueError("Provide a valid YouTube video ID.")
    if not title or len(title) > 100:
        raise ValueError("Provide a video title between 1 and 100 characters.")

    url = f"https://www.youtube.com/watch?v={video_id}"
    safe_title = title.replace("\\n", " ").strip()
    summary = description.strip() or "A funny, family-friendly KoalaTV adventure."

    return f"""# KoalaTV Promotion Pack

**Video:** {safe_title}
**Video ID:** {video_id}
**Watch:** {url}

## Audience Growth Agent — distribution plan

### 1. Previous viewers and returning audience
- Ask the Account Manager to review aggregate YouTube Analytics (returning viewers, traffic sources, watch time and audience retention where available).
- Prepare a Community post for existing subscribers and returning viewers. Publish only after human approval.
- Add the video to the most relevant public playlist and use an accurate end screen or card where eligible.
- Never claim to know the identities of viewers; YouTube does not expose a list of individual viewers.

### 2. Channel visitors
- Feature the video or its playlist on the KoalaTV channel home page where appropriate.
- Check the title, thumbnail, description and playlist context for clarity.
- Use a pinned comment or Community post only after human approval.
- Review channel-level aggregate traffic and returning-viewer trends; do not attempt to identify visitors.

### 3. Viewers of similar channels
- Identify relevant public creator communities and potential collaboration partners by topic, not by scraping or profiling individual viewers.
- Prepare a respectful collaboration invitation for creators; send only after the channel owner approves the recipient and message.
- Participate in relevant public discussions only when genuinely useful, following each community's rules. Do not paste repetitive links, mass-comment, spam, or impersonate viewers.
- Never scrape other channels' commenters/subscribers or send unsolicited mass DMs.

## Ready-to-review drafts

### Community post for existing KoalaTV audience
🐨🍌 A new KoalaTV adventure is here! Watch **{safe_title}**: {url}

What should Koala try next? Share your family-friendly ideas below!

### Short social share
New KoalaTV cartoon! 🐨🍌 **{safe_title}** — watch here: {url}

{summary}

### Creator collaboration invitation
Hello! We make original, family-friendly Koala cartoons on KoalaTV. We enjoyed your work in the children's animation space and would love to explore a suitable collaboration or cross-promotion. If you're interested, we'd be happy to share a short concept. No pressure either way.

## Approval and measurement checklist
- [ ] Account Manager reviews aggregate analytics and audience response.
- [ ] Human approves each public post, comment, collaboration recipient and message.
- [ ] Publisher/Account Manager verifies the video is public and the link works.
- [ ] Record clicks/views, traffic sources, watch time, returning-viewer trends and subscriber changes after 7 days.
- [ ] Compare results with the previous comparable upload; report evidence, not guesses.

**Safety:** This pack contains drafts only. No content was posted or sent. No individual viewer identities were accessed.
"""


def save_promotion_pack(video_id, title, description=""):
    content = build_promotion_pack(video_id, title, description)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / f"promotion_{video_id}.md"
    path.write_text(content, encoding="utf-8")
    return path, content
