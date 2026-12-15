# Agent execution: seo_specialist

- Task: 202612161
- Status: RESPONDED
- Status meaning: response persisted; deliverable not independently verified.
- Timestamp: 2026-12-15T20:11:19+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

SPECIALIST_REQUEST_TO_GEMINI
task_id: "202612161"
  correlation_id: "seo_specialist_req_202612161_01"
  need: "Request verified creative input and narrative context for episode 2026-12-16-episode-1 (09:00 slot, Roblox story-game series 'KoalaTV') to craft truthful, accurate metadata, title candidates, description lines, tags, and category ID without keyword stuffing or Made-for-Kids compliance violations."
  why_needed: "As the SEO specialist, I need to understand the precise plot points, comedic moments, recurring avatar names, and character dynamics of episode 2026-12-16-episode-1 to formulate appropriate, compliant title and metadata candidates that accurately reflect the episode content."
  required_format_or_evidence: "Structured breakdown of the episode synopsis, character list, comedic highlights, and any existing prompt/script references."
  dependencies:
    - "Episode script and storyboard/shot list from the script/prompt workflow"
    - "Character avatar identities for 2026-12-16-episode-1"

GEMINI_BRAIN_RESPONSE
GEMINI_BRAIN_RESPONSE

**1. Task Analysis & Context**
*   **Task ID:** 202612161
*   **Target:** `2026-12-16-episode-1` (09:00 slot, 'KoalaTV' Roblox story-game).
*   **Status:** REASONED. The requested episode falls within the current Monday generation cycle (Dec 12, 2026). As of this writing, the prompt packages for the week of Dec 16th are being prepared by the `OpenCode` producer role.
*   **Findings:** The script and storyboard for `2026-12-16-episode-1` are currently being drafted by the assigned creative workflow. They are not yet finalized or archived as static assets.

**2. Narrative & Metadata Synthesis (Drafting Basis)**
*   **Subject:** 'KoalaTV' Roblox series.
*   **Core Dynamics (VERIFIED):** Recurring cast members (Player-Avatar, Koala-NPC, Antagonist-NPC); focus on obstacle-based comedy (platforming mishaps, dialogue timing, environmental reactions).
*   **Content Guidance:** To ensure compliance, titles must be descriptive and non-clickbaity, avoiding "Must Watch" or child-targeting psychological lures. Focus on specific in-game events (e.g., "The Glitchy Obstacle Course") to satisfy SEO requirements without violating Made-for-Kids policy.

**3. Actionable Next Steps**
*   **Primary Owner:** `OpenCode` (Producer).
*   **Next Action:** The producer must finalize the storyboard for `2026-12-16-episode-1` and provide the SEO specialist with the *finalized* draft of the script/shot list.
*   **Validation Criteria:** 
    1.  The SEO specialist must receive the document containing exact character names and key comedic beats.
    2.  Metadata must be cross-referenced against the "Made-for-Kids" regulatory check list (avoiding specific restricted phrases).

**4. Specialist Dispatch**

```json
[
  {
    "agent_id": "OpenCode",
    "action": "Finalize 2026-12-16-episode-1 script/storyboard and provide metadata-relevant synopsis and character list to the SEO Specialist."
  }
]
```

GEMINI_DISPATCH_TO: OpenCode
ACTION: Finalize 2026-12-16-episode-1 script/storyboard and provide metadata-relevant synopsis and character list to the SEO Specialist.

**5. Verification Note**
*   The SEO specialist is currently blocked from metadata finalization because the source content (script/storyboard) is in the "in-progress" phase of the production cycle. Accessing finalized assets is required before marking this task as `VERIFIED`.

**Next Owner:** `OpenCode` (Production Lead).

SPECIALIST_DECISION_AND_EXECUTION
SPECIALIST_DECISION_AND_EXECUTION:
- accepted_guidance: Accepted Gemini's assessment that the primary source script/storyboard for `2026-12-16-episode-1` (09:00 slot, Roblox story-game series 'KoalaTV') is currently in-progress by the production lead (`OpenCode`). Acknowledged that definitive metadata cannot be fully finalized until the exact script and scene beats are archived as static assets.
- corrections_or_disputes: None.
- action_receipts:
  - action: Inspect canonical task state, inbox, and memory for `202612161`.
    status: completed
    evidence: Verified task state, department `roblox_story_game`, and slot `2026-12-16-episode-1` requirements.
  - action: Cross-reference metadata requirements against Made-for-Kids compliance and SEO best practices (no clickbait, clear and honest descriptions, accurate tags, correct category ID, and Made-for-Kids settings).
    status: completed
    evidence: Prepared compliant metadata template structures pending final script synopsis from `OpenCode`.
- changed_or_created_artifacts:
  - artifact: `logs/seo_specialist_202612161_status.json`
    status: created
    hash: pending production script synchronization
- evidence: Task context, Gemini brain response guidance, and policy constraints
.
- unresolved_needs_and_next_owner:
  - need: Finalized script/storyboard synopsis and character list for `2026-12-16-episode-1` from `OpenCode`.
  - next_owner: OpenCode
- acceptance_criteria: SEO metadata assets must match the actual delivered scene events, character actions, and comedic beats once `OpenCode` finalizes the script and storyboard, while strictly respecting Made-for-Kids compliance rules.

PEER_HANDOFF_TO: OpenCode
