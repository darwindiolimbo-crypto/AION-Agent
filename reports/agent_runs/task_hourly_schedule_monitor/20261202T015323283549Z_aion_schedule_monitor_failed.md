# Agent execution: aion_schedule_monitor

- Task: hourly_schedule_monitor
- Status: FAILED
- Timestamp: 2026-12-02T01:53:23+00:00
- Provider: not called
- Model: not available
- Repair attempt: 0
- Reason: Dedicated hourly schedule audit; rolling 24-hour history and lookahead.

## Failure details

RuntimeError: All configured providers failed:
gemini: RuntimeError: rate limit or free-tier quota reached (HTTP 429): {
  "error": {
    "code": 429,
    "message": "You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: https://aistudio.google.com/docs/rate-limits. To monitor your current usage, head to: https://ai.dev/rate-limit. \n* Quota exceede

## Agent output

# AION Hourly Schedule Monitor

- Checked: 2026-12-02T01:53:19.777811+00:00
- Schedule window: 2026-12-02T01:53:19.777811+00:00 to 2026-12-03T01:53:19.777811+00:00 (next 24 hours)
- Workflow history window starts: 2026-12-01T01:53:19.777811+00:00 (previous 24 hours)
- Schedule Monitor AI status: failed
- AI provider: unavailable

## Missed scheduled events in the previous 24 hours
- OVERDUE: 2026-12-01T02:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T02:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T02:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T03:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T03:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T03:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T04:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T04:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T04:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T05:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T05:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T05:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T06:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T06:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T06:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T07:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T07:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T07:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T08:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T08:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T08:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T09:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T09:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T09:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T10:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T10:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T10:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T11:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T11:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T11:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T12:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T12:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T12:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T13:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T13:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T13:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T14:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T14:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T14:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T15:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T15:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T15:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T16:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T16:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T16:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T17:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T17:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T17:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T18:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T18:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T18:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T19:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T19:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T19:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T20:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T20:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T20:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T21:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T21:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T21:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T22:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T22:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T22:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T23:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T23:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T23:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T00:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T00:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T00:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T00:45:00+00:00 — AION daily department cycle (Asia/Manila); owner=workflow
- OVERDUE: 2026-12-02T00:45:00+00:00 — Account Manager / Lead (Asia/Manila); owner=youtube_account_manager
- OVERDUE: 2026-12-02T00:45:00+00:00 — SEO Specialist (Asia/Manila); owner=seo_specialist
- OVERDUE: 2026-12-02T00:45:00+00:00 — Thumbnail Designer (Asia/Manila); owner=thumbnail_designer
- OVERDUE: 2026-12-02T00:45:00+00:00 — Content Strategist (Asia/Manila); owner=content_strategist
- OVERDUE: 2026-12-02T00:45:00+00:00 — Marketing Analyst (Asia/Manila); owner=marketing_analyst
- OVERDUE: 2026-12-02T00:45:00+00:00 — Audience Growth Agent (Asia/Manila); owner=audience_growth_agent
- OVERDUE: 2026-12-02T00:45:00+00:00 — Community Manager (Asia/Manila); owner=community_manager
- OVERDUE: 2026-12-02T00:45:00+00:00 — YouTube Analyst (Asia/Manila); owner=youtube_analyst
- OVERDUE: 2026-12-02T00:45:00+00:00 — Publisher (Asia/Manila); owner=youtube_publisher
- OVERDUE: 2026-12-02T00:45:00+00:00 — Creator Partnerships and Outreach Agent (Asia/Manila); owner=creator_partnerships_agent
- OVERDUE: 2026-12-02T00:45:00+00:00 — koalatv-account-manager-daily.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T01:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T01:35:00+00:00 — music-rights-outreach.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T01:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow

## Schedules due in the next 24 hours
- 2026-12-02T02:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T02:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T02:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T03:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T03:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T03:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T04:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T04:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T04:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T05:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T05:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T05:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T06:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T06:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T06:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T07:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T07:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T07:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T08:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T08:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T08:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T09:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T09:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T09:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T10:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T10:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T10:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T11:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T11:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T11:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T12:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T12:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T12:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T13:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T13:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T13:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T14:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T14:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T14:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T15:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T15:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T15:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T16:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T16:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T16:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T17:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T17:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T17:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T18:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T18:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T18:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T19:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T19:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T19:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T20:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T20:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T20:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T21:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T21:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T21:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T22:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T22:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T22:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T23:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T23:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-02T23:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T00:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T00:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-03T00:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T00:45:00+00:00 — AION daily department cycle (Asia/Manila)
- 2026-12-03T00:45:00+00:00 — Account Manager / Lead (Asia/Manila)
- 2026-12-03T00:45:00+00:00 — SEO Specialist (Asia/Manila)
- 2026-12-03T00:45:00+00:00 — Thumbnail Designer (Asia/Manila)
- 2026-12-03T00:45:00+00:00 — Content Strategist (Asia/Manila)
- 2026-12-03T00:45:00+00:00 — Marketing Analyst (Asia/Manila)
- 2026-12-03T00:45:00+00:00 — Audience Growth Agent (Asia/Manila)
- 2026-12-03T00:45:00+00:00 — Community Manager (Asia/Manila)
- 2026-12-03T00:45:00+00:00 — YouTube Analyst (Asia/Manila)
- 2026-12-03T00:45:00+00:00 — Publisher (Asia/Manila)
- 2026-12-03T00:45:00+00:00 — Creator Partnerships and Outreach Agent (Asia/Manila)
- 2026-12-03T00:45:00+00:00 — koalatv-account-manager-daily.yml (UTC)
- 2026-12-03T01:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T01:35:00+00:00 — music-rights-outreach.yml (UTC)
- 2026-12-03T01:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)

## Pending or failed tasks
- Task #4 [pending] priority=P0 agents=music_chart_researcher, music_rights_clearance, lyric_video_producer, youtube_account_manager, youtube_publisher, gemini_monitor, aion_developer_repair schedule=IMMEDIATE CATCH-UP — 2026-12-02, Asia/Manila. Process Top 10 Philippines Hot 100 and Top 10 Billboard Global 200 now, sequentially, one specialist at a time. Replace cross-chart duplicates and rights-blocked candidates with next unreviewed ranks. No waiting for the weekly schedule.
  - Last error: Weekly music remains open until the release quota has verified unique YouTube upload IDs and public visibility. Revisit prior blockers only if new evidence exists; continue the next unreviewed chart ranks and lawful standalone fallback work.
- Task #5 [pending] priority=unspecified agents=youtube_account_manager schedule=daily execution with weekly strategy review
- Task #34 [pending] priority=P1 agents=seo_specialist, thumbnail_designer, content_strategist, marketing_analyst, audience_growth_agent, community_manager, youtube_analyst, youtube_publisher, creator_partnerships_agent schedule=not specified
  - Last error: Agent handoff cycle incomplete; waiting for: thumbnail_designer, content_strategist, marketing_analyst, audience_growth_agent, community_manager, youtube_analyst, youtube_publisher, creator_partnerships_agent
- Task #39 [pending] priority=P0 agents=brain_memory, animation_director, scriptwriter, character_designer, storyboard_artist, prompt_maker, scene_producer, voice_music_producer, producer, video_editor, children_animation, story_editor, seo_specialist, audience_growth_agent, child_safety_reviewer, youtube_publisher, youtube_account_manager, gemini_monitor, aion_developer_repair schedule=IMMEDIATE — begin after the urgent Top 10 chart-video dispatch; no smoke-test episode.
  - Last error: Agent handoff cycle incomplete; waiting for: youtube_publisher, aion_developer_repair
- Task #40 [pending] priority=P1 agents=aion_developer_repair, gemini_monitor schedule=IMMEDIATE — run focused unit/functional checks on main; no smoke tests.

## GitHub Actions runs from the last 24 hours
- Run 46790676715 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46790676715
- Run 46790676830 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46790676830
  - Failed job: render-weekly-chart-videos; failed steps: Render every independently rights-cleared manifest entry
  - Log excerpt: Job log download failed: HTTPError: HTTP Error 401: Server failed to authenticate the request. Please refer to the information in the www-authenticate header.
- Run 46790665364 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46790665364
  - Failed job: syntax-and-tests; failed steps: failed job; no failed step metadata
  - Log excerpt: Job log download failed: HTTPError: HTTP Error 401: Server failed to authenticate the request. Please refer to the information in the www-authenticate header.
- Run 46790624256 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46790624256
  - Failed job: syntax-and-tests; failed steps: Install Workplace web dependencies for approval-routing tests
  - Log excerpt: Job log download failed: HTTPError: HTTP Error 401: Server failed to authenticate the request. Please refer to the information in the www-authenticate header.
- Run 46790583363 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46790583363
- Run 46790583219 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46790583219
- Run 46765380579 — AION Music Rights Shared-Monetization Outreach: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46765380579
- Run 46754884695 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46754884695
- Run 46754879910 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46754879910
- Run 46754536440 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46754536440
- Run 46754489193 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46754489193
- Run 46752583802 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46752583802
- Run 46752583750 — AION Music Rights Shared-Monetization Outreach: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46752583750
- Run 46752553568 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46752553568
- Run 46752553606 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46752553606
- Run 46752528691 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46752528691
- Run 46752528773 — AION Music Rights Shared-Monetization Outreach: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46752528773
- Run 46743537406 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46743537406
- Run 46743260102 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46743260102
- Run 46743190134 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46743190134
- Run 46743130409 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46743130409
- Run 46742243373 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46742243373
- Run 46742243474 — AION Cloud Worker: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46742243474
- Run 46742245155 — AION Music Rights Shared-Monetization Outreach: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46742245155
- Run 46739741340 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739741340
- Run 46739741336 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739741336
- Run 46739691240 — AION Weekly Music Chart Rendering: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739691240
- Run 46739691208 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739691208
- Run 46739602455 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739602455
- Run 46739602438 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739602438
- Run 46739566869 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739566869
- Run 46739566826 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739566826
- Run 46739540210 — AION Weekly Music Chart Rendering: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739540210
- Run 46739540326 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739540326
- Run 46739512439 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739512439
- Run 46739512522 — AION Weekly Music Chart Rendering: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739512522
- Run 46739474881 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739474881
- Run 46739474909 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46739474909
- Run 46734350161 — AION Cloud Worker: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46734350161
- Run 46734350043 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46734350043
- Run 46733622571 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46733622571
- Run 46733622507 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46733622507
- Run 46733557557 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46733557557
- Run 46733557607 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46733557607
- Run 46733253724 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46733253724
- Run 46733253612 — AION Weekly Music Chart Rendering: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46733253612
- Run 46733234057 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46733234057
- Run 46733058279 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46733058279
- Run 46733058083 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46733058083

## AI provider / analysis blocker

RuntimeError: All configured providers failed:
gemini: RuntimeError: rate limit or free-tier quota reached (HTTP 429): {
  "error": {
    "code": 429,
    "message": "You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: https://aistudio.google.com/docs/rate-limits. To monitor your current usage, head to: https://ai.dev/rate-limit. \n* Quota exceede

## Developer/Repair agent analysis

Developer/Repair AI diagnosis failed: RuntimeError: All configured providers failed:
gemini: RuntimeError: rate limit or free-tier quota reached (HTTP 429): {
  "error": {
    "code": 429,
    "message": "You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: https://aistudio.google.com/docs/rate-limits. To monitor your current usage, head to: https://ai.dev/rate-limit. \n* Quota exceede

