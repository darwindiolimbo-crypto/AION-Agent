# KoalaTV Growth Team — Objective, Function and Output Audit

**Audit date:** 2026-11-30  
**Repository:** \`darwindiolimbo-crypto/AION-Agent\`  
**Primary objective:** 15,000 genuine YouTube views in 30 days  
**Execution policy:** free-only AI; organic discovery; report/draft mode; exact human approval for external actions.

## Executive result

The growth team has been upgraded around the correct KPI: **views**, not subscribers. Task #34 now runs each of its nine roles in a separate AI request and gives the outputs to the Account Manager. Task #5 is ordered after Task #34 and receives the same-cycle specialist report before it prepares the final campaign recommendation.

This is an orchestration and reporting upgrade, not proof of channel growth. No current view baseline, new views, live creator response, email send, public post, upload, or publication is claimed by this audit.

## Latest available channel evidence before the upgraded run

The newest supervisor snapshot currently committed is dated **2026-11-29 13:34:40 Asia/Manila**. It recorded **5,756 lifetime channel views**, **37 subscribers**, and **21 public videos**. Its last-seven-complete-days row showed **15 views**, **15 estimated watch minutes**, and **442 seconds average view duration**. Those three values do not reconcile arithmetically: 15 views × 442 seconds is approximately **110.5 watch minutes**, not 15. The new consistency check will flag this mismatch; the old report must not be used as a trusted watch-time baseline until re-queried and reconciled. The same snapshot reported zero scheduled due episodes as publicly verified. Treat release readiness and current-video availability as blockers to be checked before promotion.

No Task #34 specialist report exists yet. The existing Task #5 report from 2026-11-29 was written against the old 10,000–15,000 net-subscriber objective and contains engagement tactics that need the new Made-for-Kids eligibility checks; it is historical, not a valid output for the revised campaign.

## Initial gaps found

1. The shared worker prompt used a 10,000–15,000 subscriber objective even though the campaign task required 15,000 views.
2. Task #34 was a single combined AI request, so the "specialists" were role labels in one prompt rather than independently auditable runs.
3. The Account Manager ran before the Growth Team task in numeric task order, so it could not use that day's specialist report.
4. The hourly worker could consume daily campaign tasks before the dedicated growth workflow.
5. YouTube Analytics output lacked separate daily unique-viewer, subscribed/unsubscribed and traffic-source sections; it did not have a per-video retention query or a read path for Reporting API Reach reports.
6. The supervisor report did not establish a distinct 30-day campaign counter baseline.
7. Generic engagement suggestions included comments, Community posts, cards, end screens and native title/thumbnail tests that may be disabled for Made-for-Kids content.
8. The Publisher inventory used a different identifier from the actual \`youtube_publisher\` role.
9. Creator outreach did not have a specialist, a verifiable-contact requirement, or a reusable draft generator.

## Role-by-role acceptance contract

All specialist outputs must be labeled with **READY / PARTIAL / BLOCKED**, the evidence and date range reviewed, one principal audience-growth finding, ranked actions, exact deliverable, owner, deadline, KPI, measurement source, review date, approval requirement, risks, and what was actually completed versus merely drafted.

| Role | Required output that meets the objective |
|---|---|
| SEO Specialist | Three truthful title options, description opening, relevant search phrases/tags, playlist/series placement, language/caption notes, and one test hypothesis for the actual target video. |
| Thumbnail Designer | Two distinct mobile-first, accurate creative briefs; clear focal subject/emotion, contrast, optional minimal text, and a reasoned selection. No promise of CTR lift. |
| Content Strategist | Evidence-led next topic or labeled hypothesis; first 0–5 second hook; scene/pacing/payoff beats; retention opportunity; and a path to the related full story. |
| Marketing Analyst | Largest measured traffic or performance gap; likely cause labeled as a hypothesis; no more than two changes with baseline, expected signal, KPI, data source and seven-day review. |
| Audience Growth Agent | Three ranked organic experiments with adult audience, discovery placement, exact action, required asset, owner, deadline, KPI, duration, success/stop criteria. Include creator/parent-educator partnerships. |
| Community Manager | First verify channel/video audience settings. For Made-for-Kids content, prepare adult-facing parent/educator/newsletter/owned-social drafts and guardian feedback prompts instead of unavailable video comments or channel posts. |
| YouTube Analyst | Period views/watch time/average duration, daily unique estimates clearly not summed, subscribed/unsubscribed split, traffic sources, per-video retention, and reach/CTR when an eligible Reporting API report exists. Mark missing metrics unavailable. |
| Publisher | Rights/review/readiness checklist, verified release window if audience data exists, playlist placement, eligible Shorts Related Video path, and exact blockers. Task #34 is report-only; no upload/publish/invitation. |
| Creator Partnerships Agent | Small, relevant adult-facing prospect shortlist; fit and safety rationale; official public business-contact URL; personalized no-pressure subject/body for a Publisher-verified public video; exact approval gate. If email cannot be verified, report CONTACT NOT VERIFIED and use the official contact-page route. |

### Account Manager Brain synthesis

After specialist reports are collected, the Account Manager must:
- Score each specialist output for discovery, click-through, watch time/retention, returning viewers or conversion.
- Reconcile conflicting advice and discard generic or unsupported recommendations.
- Select **one** highest-value experiment for the next 24 hours and up to three supporting actions.
- Maintain an action ledger with audience, action, owner, exact asset, deadline, measurement source, KPI, success/stop threshold, review date and approval.
- Report the primary view target, verified campaign baseline, actual progress, arithmetic gap/pace, blockers, actions truly completed and the next decision.
- Keep views, unique viewers, subscribers, watch time and retention separate.

## New measurement rules

### 30-day campaign baseline

The first authorized supervisor snapshot stores the channel's lifetime view counter and timestamp as the Day-0 reference. Subsequent counter deltas are labeled as **campaign views estimated from the lifetime-counter change**, not as an official Studio campaign metric. Daily required pace is calculated only from a valid baseline and remaining campaign days.

The campaign clock has not been established in this audit. It starts when the supervisor can read and persist the first verified snapshot. Do not backdate the campaign or use lifetime totals as campaign views.

### Unique viewers

The API output includes daily \`uniques\` estimates. Daily unique counts must **not** be added together to estimate distinct people across the full period: a person may appear on multiple days. Use a YouTube Studio period-level unique-viewer figure when available; otherwise state the limitation.

### Reach / impressions CTR

CTR is read only from an existing YouTube Reporting API \`channel_reach_basic_a1\` job. The implementation is read-only and does not create or delete jobs. If no job/report is available, or OAuth lacks permission, the report says \`job_not_configured\`, \`waiting_for_data\` or \`blocked\`; it does not invent CTR.

### Retention

The per-video report requests audience retention by elapsed video-time ratio. Average view duration is not a retention curve. A consistency check flags large discrepancies between views, average duration and reported watch time before the team relies on the aggregate.

## Growth strategies added to the operating instructions

1. **Creator Collaborations:** For a good adult-facing family-animation, parent-education or educator creator fit, consider YouTube's native collaboration invitation on eligible long-form videos or Shorts. YouTube currently documents up to 10 collaborators; accepted collaborators are shown on the video and the feature is intended to improve discovery across audiences, but reach is not guaranteed. Do not invite anyone automatically.
2. **Shorts → full episode:** For an eligible Short, use the Studio Related Video link to connect the teaser to the public/unlisted full episode. Verify advanced-feature eligibility, public link and the actual Studio control before recommending it.
3. **Adult-to-adult promotion:** Draft a personalized, no-pressure request for a voluntary one-time feature/share to a relevant creator, parent/educator newsletter, library or learning organization. Use only official public business contact information and preserve the exact source URL. No guessed contacts, scraped addresses, bulk mail or cold DMs.
4. **Owned audience routes:** Prepare adult-facing social/newsletter copy, a series/playlist path where eligible, and a clear reason for a parent or educator to share the story. Measure resulting traffic sources instead of assuming distribution happened.
5. **Qualitative packaging review:** Where platform A/B tests are unavailable, ask a small adult parent/educator review group which truthful thumbnail/title best communicates the story. Record the sample and method; treat this as qualitative feedback, not a controlled YouTube experiment.
6. **Retention-led creative iteration:** Turn observed early drop-offs into a specific first-five-second/hook or pacing adjustment for the next episode. Do not optimize clicks at the expense of delivering the story promised by the thumbnail/title.

## Made-for-Kids guardrails

Before recommending a YouTube feature, check both the channel-level and video-level audience designation. YouTube restricts comments, cards, end screens and other features on Made-for-Kids videos; a channel-level Made-for-Kids setting also removes Posts and comments at channel level. Native YouTube title/thumbnail A/B tests are unavailable for Made-for-Kids videos and Shorts. The team must not repeatedly suggest disabled controls.

Never direct promotional messages or engagement CTAs at children. Creator/partner outreach is adult-to-adult and must be relevant, transparent and optional.

## Email draft boundary

\`promotion.build_creator_outreach_email(...)\` generates an individual email draft and returns status \`DRAFT_ONLY_NOT_SENT\`. It requires a publicly listed business email, the URL where that address is listed, an actual public/unlisted YouTube video URL and an audience-fit reason.

The function checks that the supplied fields look valid; it does **not** independently crawl or verify the contact page. The Creator Partnerships Agent must cite its official source URL and the owner must review the exact recipient and exact message. There is no mail transport or Gmail OAuth configured in this repository, so no email can be sent by the current worker.

## Daily processing order

- Daily Account Manager workflow: 08:45 Asia/Manila; queues Task #5 and Task #34.
- Dedicated cloud worker filters to Tasks #5 and #34 only.
- Task #34 runs first: one independent free-router AI request per assigned specialist, followed by one Growth Brain synthesis request.
- Task #5 runs second and receives the Task #34 report generated in the same cycle.
- General hourly text worker explicitly excludes Tasks #5 and #34, so it cannot steal the daily campaign queue.
- Every report remains \`review_required\`; the worker cannot send, publish, upload, moderate or change accounts.

## Remaining prerequisites and verification blockers

- The repository's GitHub Actions CI jobs are currently failing before a runner is assigned: the latest job reports a runner ID of 0 and an empty step list. A retry also failed before any steps appeared. This is **not evidence that the Python tests passed or failed**; code verification is still blocked by runner allocation.
- A real first supervisor run is required to create the 30-day campaign baseline.
- YouTube OAuth must authorize the channel and YouTube Analytics/Reporting APIs before channel metrics, retention and CTR can be verified.
- The YouTube Reporting API Reach job must exist and have generated reports before CTR can be populated.
- Channel/video Made-for-Kids settings and advanced-feature eligibility must be checked in Studio.
- Creator prospects and official public business contacts still need to be researched by the live Creator Partnerships run. No contacts or outreach are claimed here.
- Email, public social promotion, Creator Collaboration invitations and uploads remain approval-gated and are not executed by Task #34.

## Files upgraded

- \`cloud_worker.py\` — isolated specialists, evidence-aware prompts, same-cycle synthesis, task filtering and queue order.
- \`modules/departments/manager.py\` — corrected role registry and stronger growth/Publisher/creator instructions.
- \`modules/departments/youtube_ops.py\` — segmented Analytics, retention, Reporting API Reach and consistency checks.
- \`scripts/koalatv_supervisor.py\` — 30-day baseline/pace, Reach and retention reporting, Made-for-Kids-safe actions.
- \`promotion.py\` — approval-gated creator email draft helper and Shorts pathway guidance.
- \`data/tasks.json\`, \`data/agent_inventory_schedule.json\`, \`modules/registry.json\` — objective, role assignments, inventory and schedule.
- \`.github/workflows/koalatv-account-manager-daily.yml\`, \`.github/workflows/aion-cloud-worker.yml\`, \`.github/workflows/aion-ci.yml\` — isolated daily queue, general-worker exclusion, validation/tests.
- \`tests/test_growth_team_worker.py\`, \`tests/test_growth_analytics.py\`, \`tests/test_promotion.py\` — new/expanded tests configured in CI.

**Final status:** code and task configuration committed; daily process scheduled; CI and live channel-data validation are still blocked. No audience growth, email sending or publication is claimed.
