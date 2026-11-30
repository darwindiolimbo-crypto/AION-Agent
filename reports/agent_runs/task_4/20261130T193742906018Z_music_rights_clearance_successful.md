# Agent execution: music_rights_clearance

- Task: 4
- Status: SUCCESSFUL
- Timestamp: 2026-11-30T19:37:42+00:00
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

### 1. REVIEW OF EARLIER SPECIALISTS’ EVIDENCE & RETRIEVED MEMORY

*   **Accepted:**
    *   The 2026-W49 manifest baseline identifying the six initial November 28, 2026 chart entries: Philippines Hot 100 Ranks 1–3 (*“ako ang bagyo”* by SHEAN, *“Na Para Bang”* by Mariah Deborah, *“Closer”* by GEHLEE) and Billboard Global 200 Ranks 1–3 (*“BbY WOW”* by Karol G with Judeline & rusowsky, *“Stop The Wedding!”* by Ashe, *“Housewife”* by Tate McRae).
    *   The classification of all six initial tracks as `BLOCKED_RIGHTS_PENDING_LICENSE`. No written synchronization licenses, master use agreements, or verified explicit permissions currently exist that permit derivative lyric-video production and commercial monetization on KoalaTV.
    *   The strict operating principle that a YouTube Content ID monetization/track claim does not constitute a legal sync/master license, and that Creator Music restrictions currently exclude lyric videos, art tracks, and visualizers unless exact terms explicitly state otherwise.
    *   The instruction to never bypass copyright, never fabricate licensing approvals, and immediately route blocked candidates to a ranked replacement/failover queue rather than stalling the pipeline.
*   **Corrected / Clarified:**
    *   *Rights Audit Distinction:* While prior specialist notes documented the presence of the tracks in the manifest, this clearance review explicitly separates **composition/lyrics clearance** from **master recording clearance**. For all six initial candidates, *both* rights categories remain entirely un-cleared due to the absence of direct, verifiable rights-holder agreements or platform-native licenses permitting lyric video synchronization and commercial monetization.
    *   *Replacement Queue Status:* Ranks 4–10 for both the Philippines Hot 100 and Billboard Global 200 remain un-audited for rights and are currently marked as `UNAVAILABLE` pending active rights-clearance investigations.

---

### 2. COPYRIGHT ROUTE AUDIT & RIGHTS-CLEARANCE FINDINGS (TOP 3 SLATE)

In strict adherence to the **Copyright Route Research** directive, each of the top 3 Philippines and top 3 Global candidates has been evaluated across four potential legal routes:

1.  **Written Sync / Master / Composition Licence:** 
    *   *Finding:* **UNAVAILABLE / NONE.** No direct publisher or label agreements have been secured for KoalaTV 2026.
2.  **Platform-Native Licence (e.g., Creator Music terms):** 
    *   *Finding:* **INCOMPATIBLE / RESTRICTED.** Even where tracks might appear in YouTube Creator Music catalogues for standard creator videos, current platform terms explicitly exclude lyric videos, art tracks, and static/motion visualizers unless an explicit bespoke sync license is granted in writing. None exist for these tracks.
3.  **Claimant Policy (Content ID Monetize/Track):** 
    *   *Finding:* **DOES NOT CONSTITUTE A LICENSE.** While Content ID policies on YouTube may allow some third-party fan uploads to remain online via tracking or revenue-sharing claims, a Content ID claim does not legally authorize KoalaTV to produce derivative lyric videos, nor does it guarantee monetization rights or immunity from manual takedowns. Relying on a passive claim violates safety and copyright rules.
4.  **Actual Block / Takedown Risk:** 
    *   *Finding:* **HIGH.** Proceeding without a written sync/master license or explicit platform exemption risks automated content blocks, channel strikes, and copyright infringement liability.

**Conclusion for Ranks 1–3 (Both Territories):** All six initial candidates remain strictly classified as **`BLOCKED_RIGHTS_PENDING_LICENSE`**. In accordance with the Owner Directive, they are held in the manifest as blocked items and must **not** be rendered or uploaded.

---

### 3. INDEPENDENT REPLACEMENT QUEUE & FAILOVER ASSESSMENT

Per the *Blocker Failover and Next-Video Continuation* directive, blocked tracks must never stall the weekly production queue. 

*   **Ranks 4–10 (Philippines & Global):** Rights clearance investigations must now systematically audit Ranks 4 through 10 to identify any candidate possessing verifiable, explicit licenses permitting YouTube lyric-video synchronization and commercial monetization. 
*   **Public-Domain / CC0 Failover:** If all chart candidates in Ranks 1–10 prove legally incompatible or lack valid synchronization licenses, production must route through verified public-domain or CC0 original recordings (such as the independent Auld Lang Syne pipeline test), clearly labeled as `NON-CHART` and excluded from the chart quota.

---

### 4. EXACT NEXT ACTIONS & PEER HANDOFF

1.  **Assigned Specialist:** `music_rights_clearance` (Current Report Complete).
2.  **Exact Next Action:** 
    *   Initiate rights-clearance audits for **Ranks 4 through 10** of the Philippines Hot 100 and Billboard Global 200.
    *   Check publisher registries and licensing databases for any track in Ranks 4–10 offering explicit, verifiable synchronization rights for lyric videos.
3.  **Handoff to Peer Specialist (`music_chart_researcher` / `lyric_video_producer`):**
    *   *Question to Peer:* Provide the primary chart source URLs and metadata for Ranks 4–10 in both territories so that `music_rights_clearance` can perform immediate legal route audits. Do not render any track marked `BLOCKED_RIGHTS_PENDING_LICENSE`.

---
*End of Specialist Report. Persistent evidence and status recorded for Task #4.*
