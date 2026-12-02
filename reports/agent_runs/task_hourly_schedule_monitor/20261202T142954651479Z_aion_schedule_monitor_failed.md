# Agent execution: aion_schedule_monitor

- Task: hourly_schedule_monitor
- Status: FAILED
- Status meaning: agent invocation/report persistence only; not proof of deliverable completion.
- Timestamp: 2026-12-02T14:29:54+00:00
- Provider: not called
- Model: not available
- Repair attempt: 0
- Reason: Dedicated hourly schedule audit; rolling 24-hour history and lookahead.

## Failure details

RuntimeError: All configured providers failed:
gemini: RuntimeError: provider request failed (HTTP 503): {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}


## Agent output

# AION Hourly Schedule Monitor

- Checked: 2026-12-02T14:28:42.182898+00:00
- Schedule window: 2026-12-02T14:28:42.182898+00:00 to 2026-12-03T14:28:42.182898+00:00 (next 24 hours)
- Workflow history window starts: 2026-12-01T14:28:42.182898+00:00 (previous 24 hours)
- Schedule Monitor AI status: failed
- AI provider: unavailable

## Missed scheduled events in the previous 24 hours
- OVERDUE: 2026-12-01T14:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T15:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T15:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T16:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T16:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T17:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T17:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T18:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T18:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T19:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T19:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T20:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T20:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T21:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T21:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T22:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T22:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T23:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-01T23:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T00:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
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
- OVERDUE: 2026-12-02T01:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T02:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T02:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T03:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T03:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T04:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T04:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T05:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T05:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T06:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T06:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T07:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T07:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T08:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T08:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T09:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T09:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T10:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T10:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T11:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T11:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T12:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T12:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T13:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T13:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-02T14:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow

## Schedules due in the next 24 hours
- 2026-12-02T14:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T15:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T15:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T16:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T16:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T17:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T17:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T18:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T18:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T19:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T19:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T20:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T20:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T21:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T21:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T22:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T22:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-02T23:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-02T23:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T00:17:00+00:00 — aion-cloud-worker.yml (UTC)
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
- 2026-12-03T01:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T02:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T02:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T03:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T03:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T04:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T04:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T05:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T05:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T06:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T06:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T07:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T07:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T08:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T08:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T09:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T09:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T10:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T10:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T11:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T11:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T12:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T12:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T13:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-03T13:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-03T14:17:00+00:00 — aion-cloud-worker.yml (UTC)

## Pending or failed tasks
- Task #5 [pending] priority=unspecified agents=youtube_account_manager schedule=daily execution with weekly strategy review
- Task #34 [pending] priority=P1 agents=seo_specialist, thumbnail_designer, content_strategist, marketing_analyst, audience_growth_agent, community_manager, youtube_analyst, youtube_publisher, creator_partnerships_agent schedule=not specified
  - Last error: Agent handoff cycle incomplete; waiting for: thumbnail_designer, content_strategist, marketing_analyst, audience_growth_agent, community_manager, youtube_analyst, youtube_publisher, creator_partnerships_agent

## GitHub Actions runs from the last 24 hours
- Run 46902999211 — AION CI: in_progress / not concluded — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46902999211
- Run 46902998816 — AION Weekly Music Chart Rendering: in_progress / not concluded — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46902998816
- Run 46899135685 — KoalaTV Hourly Gemini Supervisor: pending / not concluded — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46899135685
- Run 46897439972 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46897439972
- Run 46897412716 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46897412716
  - Failed job: syntax-and-tests; failed steps: Install system Python media dependency
  - Log excerpt: Job log download failed: HTTPError: HTTP Error 401: Server failed to authenticate the request. Please refer to the information in the www-authenticate header.
- Run 46897275975 — AION CI: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46897275975
  - Failed job: syntax-and-tests; failed steps: Run unit tests
  - Log excerpt: Job log download failed: HTTPError: HTTP Error 401: Server failed to authenticate the request. Please refer to the information in the www-authenticate header.
- Run 46897265083 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46897265083
  - Failed job: syntax-and-tests; failed steps: Check out AION
  - Log excerpt: Job log download failed: HTTPError: HTTP Error 401: Server failed to authenticate the request. Please refer to the information in the www-authenticate header.
- Run 46897038093 — AION CI: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46897038093
- Run 46897021091 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46897021091
- Run 46896968104 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896968104
- Run 46896958701 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896958701
- Run 46896799934 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896799934
- Run 46896800135 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896800135
- Run 46896776308 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896776308
- Run 46896657904 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896657904
- Run 46896628417 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896628417
- Run 46896600231 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896600231
- Run 46896573207 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896573207
- Run 46896563225 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896563225
- Run 46896538175 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896538175
- Run 46896526680 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896526680
- Run 46896383512 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896383512
- Run 46896317839 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896317839
- Run 46896318038 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896318038
- Run 46896308113 — AION Weekly Music Chart Rendering: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896308113
- Run 46896308103 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896308103
- Run 46896276353 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896276353
- Run 46896262444 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896262444
- Run 46896262190 — AION Weekly Music Chart Rendering: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896262190
- Run 46896111181 — AION CI: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896111181
- Run 46896086799 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896086799
- Run 46896086947 — AION Weekly Music Chart Rendering: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896086947
- Run 46896078660 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896078660
- Run 46896078645 — AION Weekly Music Chart Rendering: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46896078645
- Run 46895951547 — AION CI: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895951547
- Run 46895951310 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895951310
- Run 46895942133 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895942133
- Run 46895859239 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895859239
- Run 46895697026 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895697026
- Run 46895697086 — AION Weekly Music Chart Rendering: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895697086
- Run 46895689623 — AION Weekly Music Chart Rendering: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895689623
- Run 46895689626 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895689626
- Run 46895589797 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895589797
- Run 46895540788 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895540788
- Run 46895540804 — AION Weekly Music Chart Rendering: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895540804
- Run 46895385010 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895385010
- Run 46895311557 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895311557
- Run 46895311485 — AION Weekly Music Chart Rendering: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895311485
- Run 46895230601 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/46895230601

## AI provider / analysis blocker

RuntimeError: All configured providers failed:
gemini: RuntimeError: provider request failed (HTTP 503): {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}


## Developer/Repair agent analysis

Developer/Repair AI diagnosis failed: RuntimeError: All configured providers failed:
gemini: RuntimeError: provider request failed (HTTP 503): {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}


