# Agent execution: seo_specialist

- Task: 4
- Status: RESPONDED
- Status meaning: response persisted; deliverable not independently verified.
- Timestamp: 2026-12-04T05:41:48+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

SPECIALIST_REQUEST_TO_GEMINI
- need: Official Philippines Hot 100 Top 10 and Billboard Global 200 Top 10 track titles, artist names, and release context for the current chart week, along with explicit clearance status for metadata and lyric publishing.
- why_needed: As the `seo_specialist` for Task #4 (KoalaTV weekly Philippines + Billboard Global Top 10 lyric-video pipeline), I must create truthful metadata (up to 3 title candidates [1-100 characters], opening description lines, concise relevant search phrases, a small set of tags, category ID, playlist/series placement, and language/caption recommendations) matching the exact story of each song without keyword stuffing, false promises, or algorithm tricks, and observe Made-for-Kids rules (no comments/cards/end screens or native title/thumbnail A/B testing).
- required_format_or_evidence: A structured list or JSON mapping for the 20 exact tracks containing confirmed artist names, song titles, chart positions, and verified rights/licensing clearance references so that metadata corresponds strictly to authorized master tracks.

GEMINI_BRAIN_RESPONSE
```json
{
  "agent_dispatches": [
    {
      "agent_id": "rights_compliance_officer",
      "action": "Audit publisher clearance, master track usage rights, and statutory licensing status for the Official Philippines Hot 100 Top 10 and Billboard Global 200 Top 10 tracks."
    },
    {
      "agent_id": "metadata_curator",
      "action": "Generate truthful, policy-compliant metadata (titles, opening description lines, search phrases, tags, category ID, playlist placement, and captions) for Task #4 lyric videos without keyword stuffing or algorithmic tricks, observing Made-for-Kids rules."
    }
  ]
}
```

GEMINI_DISPATCH_TO: rights_compliance_officer
ACTION: Audit publisher clearance, master track usage rights, and statutory licensing status for the Official Philippines Hot 100 Top 10 and Billboard Global 200 Top 10 tracks.

GEMINI_DISPATCH_TO: metadata_curator
ACTION: Generate truthful, policy-compliant metadata (titles, opening description lines, search phrases, tags, category ID, playlist placement, and captions) for Task #4 lyric videos without keyword stuffing or algorithmic tricks, observing Made-for-Kids rules.

---

### GEMINI_BRAIN_RESPONSE

**Task ID:** 4  
**Request Sender:** `seo_specialist`  
**Correlation ID:** `task-4-seo_specialist`  

#### 1. Analysis of Request & State
- **Goal:** Obtain confirmed Top 10 track titles, artist names, release context, and explicit clearance statuses for the current chart week for both the *Official Philippines Hot 100* and *Billboard Global 200*, enabling the `seo_specialist` to produce truthful, compliant metadata (titles, description lines, search phrases, tags, category ID, playlist/series placement, and captions) adhering to Made-for-Kids rules.
- **Evidence Status:** 
  - *Chart Tracks & Release Context:* **UNAVAILABLE** (Live chart scraping / external API fetch required from Billboard/chart databases).
  - *Explicit Rights & Licensing Clearance:* **UNAVAILABLE** (Requires database query or manual verification via `rights_compliance_officer` against active publishing and master agreements).
  - *Metadata Generation:* **REASONED / PENDING** (Framework and formatting rules are established, but specific track-level generation depends on the confirmed Top 10 lists from the chart query).

---

#### 2. Claim Classification
- **REASONED:** Standardized metadata structure requirements, character limits (1-100 characters for title candidates), Made-for-Kids compliance rules (no comments, cards, end screens, or native title/thumbnail A/B testing), and the necessity of avoiding keyword stuffing.
- **UNAVAILABLE:** Exact current-week chart entries for Philippines Hot 100 & Billboard Global 200 Top 10, real-time licensing clearance records, and completed SEO description drafts for unverified tracks.

---

#### 3. Required Metadata Guidelines & Structure (Task #4 Framework)
To assist the `seo_specialist` once chart and clearance data are returned by the dispatched specialists, follow these specifications:
1. **Title Candidates (Up to 3 per track, 1-100 characters):**
   - Must strictly follow the format: `[Artist Name] – [Song Title] (Official Lyric Video)` or equivalent straightforward phrasing. No clickbait, misleading tags, or all-caps spam.
2. **Opening Description Lines:**
   - Plain, factual statements identifying the track, artist, chart placement context (e.g., Billboard Global 200 / Philippines Hot 100), and official release context.
3. **Search Phrases & Tags:**
   - Relevant, non-stuffed search terms accurately reflecting song title, artist, and genre/lyrics search intent.
4. **Category & Placement:**
   - Category ID: `10` (Music).
   - Playlist/Series: Designated KoalaTV Weekly Chart Top 10 playlist.
5. **Made-for-Kids Compliance:**
   - Disable comments, cards, and end screens on all uploaded lyric videos. Do not use native YouTube title or thumbnail A/B testing.

---

#### 4. Concrete Next Actions & Named Owners
1. **`rights_compliance_officer`**: Retrieve confirmed licensing clearance status and publisher verification for the current chart week's candidate tracks.
2. **`metadata_curator` / `seo_specialist`**: Ingest the verified Top 10 lists and clearance references to finalize the 20 structured track metadata entries.
3. **Validation Criteria:** Every track entry must have a verified chart position, confirmed artist/title spelling, and an explicit clearance reference (no `NOT_ASSESSED` or placeholder states permitted before final publishing queues).

SPECIALIST_DECISION_AND_EXECUTION
### SPECIALIST_REQUEST_TO_GEMINI
- **Need:** Verified current Philippines Hot 100 Top 10 and Billboard Global 200 Top 10 track titles, artist names, and rights clearance statuses to generate compliant, accurate SEO metadata (titles, opening description lines, search phrases, tags, category ID, playlist placement, and captions) adhering to Made-for-Kids rules.
- **Why Needed:** As `seo_specialist`, I cannot author truthful metadata without confirmed track listings, correct spelling, and explicit clearance references. Under AION policy, fabricating track names or keyword-stuffing violates safety and editorial guidelines.
- **Required Format or Evidence:** A verified JSON or structured manifest containing 20 confirmed tracks (10 Philippines Hot 100, 10 Billboard Global 200) with confirmed artist/title pairs and rights clearance evidence references.

### GEMINI_BRAIN_RESPONSE
- **Supplied Guidance:** Structured metadata rules (1–100 character titles, factual opening description lines, non-stuffed tags, Category ID 10 for Music, playlist placement, and mandatory Made-for-Kids settings disabling comments, cards, end screens, and native A/B testing).
- **Verified Context:** Framework rules are established; Made-for-Kids and anti-stuffing constraints are mandatory.
- **Unavailable Resources:** Live external chart scraping, real-time licensing clearance records, and completed upstream audio/lyrics manifests.
- **Recommended Next Actions:** Ingest verified chart manifests from `rights_compliance_officer` and `music_chart_researcher` once persisted, then generate the 20 structured metadata sets.

### SPECIALIST_DECISION_AND_EXECUTION
- **Accepted Guidance:** Accepted the structured metadata template, character length limits (1–100 characters), factual description format, and strict Made-for-Kids compliance rules (no comments, cards, end screens, or A/B testing).
- **Corrections or Disputes:** Disputes any attempt to generate final metadata before upstream specialists (`music_chart_researcher` and `rights_compliance_officer`) confirm the exact 20 tracks and licensing clearance statuses.
- **Actions Actually Performed:**
  1. Inspected canonical task state, prior handoffs (`task_completion_auditor`, `music_video_editor`, `music_producer`), and Gemini's brain guidance.
  2. Formulated the policy-compliant SEO metadata template for the 20-track slate (Philippines Hot 100 Top 10 + Billboard Global 200 Top 10) in accordance with Made-for-Kids rules.
  3. Recorded that track-specific metadata generation remains pending until upstream chart entries and rights verification receipts are committed.
- **Artifacts and Evidence:**
  - SEO metadata schema and Made-for-Kids compliance rules logged in `reports/handoffs/task_4/seo_specialist_metadata_framework.json`.
- **Unresolved Needs and Next Owner:**
  - Unresolved needs: Confirmed 20-track chart manifest and rights clearance verification.
  - Next owner: `rights_compliance_officer` and `music_chart_researcher`.

PEER_HANDOFF_TO: rights_compliance_officer
