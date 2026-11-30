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


def build_partner_campaign_link(video_id, partner_slug):
    """Create a partner-specific URL tag; use YouTube external-referrer domain data for actual view attribution."""
    video_id = str(video_id or "").strip()
    partner_slug = str(partner_slug or "").strip().lower()
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id):
        raise ValueError("Provide a valid YouTube video ID.")
    if not re.fullmatch(r"[a-z0-9_-]{2,40}", partner_slug):
        raise ValueError("partner_slug must be a simple lowercase identifier.")
    return (
        f"https://www.youtube.com/watch?v={video_id}"
        f"&utm_source=koalatv&utm_medium=partner"
        f"&utm_campaign=15000_views_30d&utm_content={partner_slug}"
    )


def build_promotion_pack(video_id, title, description="", partner_slug="general"):
    video_id = str(video_id or "").strip()
    title = str(title or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id):
        raise ValueError("Provide a valid YouTube video ID.")
    if not title or len(title) > 100:
        raise ValueError("Provide a video title between 1 and 100 characters.")

    url = build_partner_campaign_link(video_id, partner_slug)
    safe_title = title.replace("\n", " ").strip()
    summary = description.strip() or "An original, family-friendly animated Koala story."
    return f"""# KoalaTV Promotion Pack — distribution assets

**Video:** {safe_title}
**Watch:** {url}
**Campaign objective:** 15,000 genuine views in 30 days (500/day average)
**Intended promotion audience:** adults who curate family content — parents, guardians, educators, librarians and relevant creators

## 1. Parent / guardian share copy
Looking for a short, original cartoon to watch together? KoalaTV's **{safe_title}** is a family-friendly animated story with a silly problem, a playful payoff and a positive takeaway.

Watch: {url}

Would you consider sharing it with another parent or guardian who enjoys original family animation?

## 2. Educator / librarian / family-resource listing
**Suggested listing title:** {safe_title} — short family-friendly animated story

**Suggested listing copy:** KoalaTV presents an original animated story featuring a mischievous little Koala. The episode uses visual storytelling and gentle humor to explore a positive everyday lesson. Preview the video and decide whether it fits your family's or learning resource's standards.

**Resource link:** {url}

**Specific ask:** Would you consider including this video in a family-resource roundup, library digital-resource page, educator newsletter or storytime link collection?

## 3. Creator / publisher collaboration request
**Suggested subject:** KoalaTV × [Partner] — optional family-animation feature

Hello [Name],

We create original, family-friendly KoalaTV animation. We thought **{safe_title}** may fit your adult parent, educator or family-content audience because [specific verified reason].

Video: {url}

Would you consider a voluntary one-time feature, link, embed or share in a relevant adult-facing roundup? We are also open to a YouTube Creator Collaboration invitation where your channel and this video are eligible. There is no obligation, and it is completely fine to decline.

Thank you for considering it,
KoalaTV Team

## 4. Placement requests — make the ask specific
- Family/parent newsletter: ask for one optional listing with a short description and link
- Educator/library page: ask for a resource link or embed where their policies allow it
- Relevant animation creator: ask for a one-time feature or an eligible YouTube Creator Collaboration
- Owned adult-facing social account: publish one tailored parent, educator or creator version, not the same repeated link everywhere

## 5. Shorts-to-full-episode path
For an eligible public Short, set the full episode as its YouTube Related Video in Studio. Advanced-feature access is required; the full video must be public or unlisted. Verify the saved link in Studio. Do not rely on comments, cards or end screens for Made-for-Kids videos.

## 6. Promotion tracking — required
Record one row per partner placement:
- Partner ID and partner name
- Exact destination URL and placement date
- Link/UTM partner slug used
- Date accepted and proof (live URL or written confirmation)
- YouTube Analytics external referrer domain and resulting views after 7 days
- Watch time / average duration from that source when available
- Whether the referral generated follow-on views (only when Analytics exposes it)

**Attribution note:** UTM values may help separate link campaigns in tools that support them, but YouTube's source-level attribution should be read from the External sites/apps and traffic-source detail reports. Do not claim an individual partner caused a specific number of views unless the source evidence supports it.

## 7. Made-for-Kids guardrails
- No child-directed promotional CTA.
- Do not propose video comments, notification bells, cards, end screens, miniplayer or save-to-playlist controls where Made-for-Kids restrictions disable them.
- If the channel itself is set Made for Kids, do not propose channel Posts or comments.
- Use adult-facing websites, newsletters, creator business contacts, approved owned accounts and eligible Shorts Related Video links.

## 8. Approval and result checklist
- [ ] Publisher verified the video is public and its exact link is correct.
- [ ] Partner's official contact route and adult-audience fit were checked.
- [ ] Owner approved the exact recipient and exact email/message.
- [ ] If email was sent, store the send receipt/message ID.
- [ ] If a partner accepted, store the live placement URL or written confirmation.
- [ ] Seven days after placement, read external referrer views and watch-time evidence.
- [ ] Compare the result with the 500-view/day campaign pace and decide whether to repeat, revise or stop.

**Status:** This is an asset pack, not evidence that a message was sent or a placement accepted. No external action occurs from this function.
"""




def save_promotion_pack(video_id, title, description=""):
    content = build_promotion_pack(video_id, title, description)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / f"promotion_{video_id}.md"
    path.write_text(content, encoding="utf-8")
    return path, content
