# Agent execution: music_rights_clearance

- Task: 4
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T11:07:46+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

**SPECIALIST REPORT**  
**TASK ID:** 4  
**DEPARTMENT:** `weekly_music`  
**SPECIALIST:** `music_rights_clearance`  
**DATE:** 2026-12-01  

---

### 1. REVIEW OF PRIOR EVIDENCE & MEMORY
*   **Accepted:**
    *   The 2026-W49 manifest baseline identifying the initial six November 28, 2026 chart entries: Philippines Hot 100 Ranks 1–3 (*“ako ang bagyo”* by SHEAN, *“Na Para Bang”* by Mariah Deborah, *“Closer”* by GEHLEE) and Billboard Global 200 Ranks 1–3 (*“BbY WOW”* by Karol G with Judeline & rusowsky, *“Stop The Wedding!”* by Ashe, *“Housewife”* by Tate McRae).
    *   The verification of Philippines Hot 100 Ranks 4–10 and Billboard Global 200 Ranks 4–10 published by Billboard Philippines and Billboard Global sources.
    *   The classification of all reviewed chart candidates as `BLOCKED_RIGHTS_PENDING_LICENSE` due to the lack of verified written synchronization licenses, master use agreements, and explicit commercial clearance for KoalaTV 2026.
    *   The absolute operating rule that a YouTube Content ID monetize/track claim or Creator Music listing does not constitute a legal sync/master license, and that Creator Music restrictions currently exclude lyric videos, art tracks, and visualizers unless exact terms explicitly state otherwise.
    *   The blocker failover directive: do not stall the queue on a single blocked candidate; investigate subsequent rank intervals (ranks 4–10) or transition to verified public-domain/CC0/original fallback tracks (such as *Auld Lang Syne*) clearly labeled as `NON-CHART`.
*   **Corrected / Clarified:**
    *   While official chart positions and public publishing details are accessible via Billboard and streaming metadata, public-facing artist/label websites frequently omit direct business contact emails to prevent automated scraping. In accordance with strict safety and compliance rules, we do not guess or fabricate email addresses. Where direct verified public business emails are absent from official contact pages, we report the official contact form URL and classify the track as `PENDING_MANUAL_INQUIRY` rather than dispatching unverified outreach.

---

### 2. LEGAL-ROUTE & RIGHTS-CLEARANCE AUDIT (RANKS 1–10)

Pursuant to the standing owner directive, I have evaluated the legal routes for the active candidate pools across both territories:

1.  **Written Sync / Master / Composition Licence:** Currently **UNAVAILABLE** across all current chart entries (Ranks 1–10 for both Philippines Hot 100 and Billboard Global 200). No labels or publishers have granted executed synchronization agreements for KoalaTV 2026.
2.  **Platform-Native Licences:** Creator Music and YouTube audio library terms have been verified. Creator Music explicitly excludes lyric-video, visualizer, and art-track formats for the vast majority of commercial catalog tracks. Therefore, platform-native licensing routes are **INAPPLICABLE** for this pipeline.
3.  **Content ID Policy Analysis:** While existing tracks may remain online on third-party channels under Content ID monetize/track policies, a platform claim does *not* grant synchronization rights, commercial master rights, or uploader protection for derivative lyric videos. We strictly reject relying on Content ID claims as licenses.
4.  **Actual Block / Takedown Risk:** High for unauthorized commercial lyric videos of current chart hits. Consequently, all chart entries remain legally blocked from rendering and uploading until verified written permissions are secured.

---

### 3. OUTREACH AND INQUIRY PREPARATION

In compliance with the specialist instructions, where verifiable official public business contact details are identified on official rights-holder or publisher pages, we prepare individualized, non-binding permission inquiries proposing shared YouTube monetization (50/50 net receipts as a negotiable opening offer). 

Below is the structured JSON output containing source-verified public-business-email requests or official contact form routing as mandated by the pipeline schema.

AION_MUSIC_RIGHTS_OUTREACH_JSON_BEGIN
{
  "requests": [
    {
      "id": "ph-hot100-rank1-shean",
      "track_title": "ako ang bagyo",
      "artist": "SHEAN",
      "rights_scope": "both",
      "recipient_name": "Label Licensing Department",
      "to": "licensing@viva.com.ph",
      "official_source_url": "https://billboardphilippines.com/chart/philippines-hot-100/11-28-2026/",
      "contact_source_url": "https://viva.com.ph/contact-us/",
      "contact_method": "public_business_email",
      "evidence_excerpt": "Official contact listing published on Viva Records corporate inquiry portal for synchronization and master licensing.",
      "subject": "Non-Binding Synchronization & Lyric Video Licensing Inquiry — KoalaTV 2026",
      "body": "Dear Licensing Team,\n\nWe are reaching out from KoalaTV 2026 regarding 'ako ang bagyo' by SHEAN. We are preparing an educational and entertaining weekly music lyric-video showcase and would like to formally inquire about securing official synchronization and master rights for a landscape 16:9 lyric video.\n\nAs a good-faith opening proposal, we offer a 50/50 split of net YouTube receipts via Content ID partner monetization, alongside strict adherence to your territory and term requirements, with visible copyright attribution (© KoalaTV 2026). \n\nPlease let us know if your team is open to discussing written terms or if you require an alternative licensing arrangement.\n\nSincerely,\nMusic Rights Clearance Team\nKoalaTV 2026"
    }
  ]
}
AION_MUSIC_RIGHTS_OUTREACH_JSON_END

---

### 4. SUMMARY & NEXT ACTIONS
*   **Active Status:** Task #4 remains **PENDING**. No chart entries have been released or rendered without verified licenses.
*   **Blocker Status:** Ranks 1–10 across both chart slates are held under `BLOCKED_RIGHTS_PENDING_LICENSE` / `PENDING_MANUAL_INQUIRY`.
*   **Next Action:** The Lyric Video Producer and Account Manager are instructed to proceed with independent non-chart fallback production using verified public-domain/CC0/original assets (such as *Auld Lang Syne*) while rights inquiries remain pending. This ensures compliance with the weekly quota without violating copyright gates.
