"""Create a safe, reusable promotion pack for a KoalaTV video.

This module prepares drafts and a distribution checklist. It never posts,
messages viewers, scrapes other channels, or accesses viewer identities.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "promotion" / "drafts"



def build_creator_outreach_email(
    creator_name,
    creator_channel,
    fit_reason,
    video_title,
    video_url,
    contact_email,
    contact_source_url,
    collaboration_type="one-time feature or share",
):
    """Build one adult-to-adult partnership email; never sends it.

    The caller must supply a publicly listed business email and its source URL.
    This function validates the evidence fields syntactically, not externally.
    """
    values = {
        "creator_name": str(creator_name or "").strip(),
        "creator_channel": str(creator_channel or "").strip(),
        "fit_reason": str(fit_reason or "").strip(),
        "video_title": str(video_title or "").strip(),
        "video_url": str(video_url or "").strip(),
        "contact_email": str(contact_email or "").strip(),
        "contact_source_url": str(contact_source_url or "").strip(),
        "collaboration_type": str(collaboration_type or "").strip(),
    }
    if not values["creator_name"] or not values["creator_channel"] or not values["fit_reason"]:
        raise ValueError("Creator name, channel and specific audience-fit reason are required.")
    if not values["video_title"] or len(values["video_title"]) > 100:
        raise ValueError("Provide the actual video title.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", values["contact_email"]):
        raise ValueError("Provide a publicly listed business email; never guess an address.")
    if not values["contact_source_url"].startswith("https://"):
        raise ValueError("Provide the HTTPS source URL where the business email is publicly listed.")
    if not re.fullmatch(r"https://(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/)[A-Za-z0-9_-]{6,20}(?:[&?][^\s]*)?", values["video_url"]):
        raise ValueError("Provide a verified public YouTube video URL.")
    subject = f"KoalaTV x {values['creator_channel']} — family animation collaboration idea"
    body = f"""Hello {values['creator_name']},

I’m reaching out from KoalaTV because {values['fit_reason']}

We have a new original, family-friendly animation called “{values['video_title']}”:
{values['video_url']}

Would you be open to considering a voluntary {values['collaboration_type']} for your adult parent, educator or family audience? We can also explore YouTube’s Creator Collaboration invitation if that feature is available and you feel the video is a good fit. There is no obligation, and it is completely fine to decline.

We will not ask you to promote anything that does not meet your audience standards. I’m happy to send a short synopsis and the content-safety/rights details for review.

Thank you for considering it,
KoalaTV Team
"""
    return {
        "to": values["contact_email"],
        "subject": subject,
        "body": body,
        "contact_source_url": values["contact_source_url"],
        "status": "DRAFT_ONLY_NOT_SENT",
    }


def build_promotion_pack(video_id, title, description=""):
    video_id = str(video_id or "").strip()
    title = str(title or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id):
        raise ValueError("Provide a valid YouTube video ID.")
    if not title or len(title) > 100:
        raise ValueError("Provide a video title between 1 and 100 characters.")

    url = f"https://www.youtube.com/watch?v={video_id}"
    safe_title = title.replace("\n", " ").strip()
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

### Community post for adult audience (ONLY if the channel-level audience setting allows posts)
🐨🍌 A new KoalaTV adventure is here! Watch **{safe_title}**: {url}

Parents and educators: what family-friendly story theme would you like to see next? Comments may be unavailable for Made-for-Kids videos.

### Short social share
New KoalaTV cartoon! 🐨🍌 **{safe_title}** — watch here: {url}

{summary}

### Creator collaboration invitation (draft only; adult business contact required)
Subject: KoalaTV x [Creator/Organization] — family animation collaboration idea

Hello [Name], we make original, family-friendly Koala cartoons. We noticed [specific, verified audience-fit reason] and wondered whether you would consider a voluntary one-time feature/share for your adult parent, educator or family audience, or a YouTube Creator Collaboration invitation where available. There is no obligation to participate. We can provide the exact video, synopsis, rights and child-safety details for review.

Before using this draft, verify the business email on the recipient's official website/channel and record that source URL. Never guess an address or send in bulk.

## Shorts-to-full-episode pathway
- For a public eligible Short, add its most relevant full episode as the Related Video so viewers have a direct route to the long-form story. Verify advanced-feature eligibility and the final public link.
- Do not rely on comments, cards or end screens for Made-for-Kids videos.

## Approval and measurement checklist
- [ ] Account Manager reviews aggregate analytics and audience response.
- [ ] Human approves each public post, comment, collaboration recipient and message.
- [ ] Publisher/Account Manager verifies the video is public and the link works.
- [ ] Record clicks/views, traffic sources, watch time, returning-viewer trends and subscriber changes after 7 days.
- [ ] Compare results with the previous comparable upload; report evidence, not guesses.

**Safety:** This pack contains drafts only. No content was posted or email sent. Verify business-contact source URLs and obtain approval for each exact recipient/message before any send. No individual viewer identities were accessed.
"""


def save_promotion_pack(video_id, title, description=""):
    content = build_promotion_pack(video_id, title, description)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / f"promotion_{video_id}.md"
    path.write_text(content, encoding="utf-8")
    return path, content
