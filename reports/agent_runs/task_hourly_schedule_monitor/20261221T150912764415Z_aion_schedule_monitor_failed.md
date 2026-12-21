# Agent execution: aion_schedule_monitor

- Task: hourly_schedule_monitor
- Status: FAILED
- Status meaning: execution receipt only; not proof of task completion.
- Timestamp: 2026-12-21T15:09:12+00:00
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

- Checked: 2026-12-21T15:08:50.643014+00:00
- Schedule window: 2026-12-21T15:08:50.643014+00:00 to 2026-12-22T15:08:50.643014+00:00 (next 24 hours)
- Workflow history window starts: 2026-12-20T15:08:50.643014+00:00 (previous 24 hours)
- Schedule Monitor AI status: failed
- AI provider: unavailable

## Missed scheduled events in the previous 24 hours
- OVERDUE: 2026-12-20T15:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T15:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T16:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T16:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T17:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T17:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T18:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T19:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T20:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T20:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T21:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T21:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T22:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-20T23:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T00:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T00:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T01:00:00+00:00 — roblox-story-game-daily.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T01:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T01:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T02:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T03:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T03:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T04:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T04:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T05:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T06:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T06:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T07:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T07:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T08:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T08:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T09:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T10:00:00+00:00 — Roblox episode slot episode_2 (Asia/Manila); owner=workflow
- OVERDUE: 2026-12-21T10:00:00+00:00 — roblox-story-game-daily.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T10:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T10:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T11:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T11:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T12:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T12:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T13:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T13:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T14:17:00+00:00 — aion-cloud-worker.yml (UTC); owner=workflow
- OVERDUE: 2026-12-21T14:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC); owner=workflow

## Schedules due in the next 24 hours
- 2026-12-21T15:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-21T15:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-21T16:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-21T16:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-21T17:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-21T17:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-21T18:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-21T18:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-21T19:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-21T19:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-21T20:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-21T20:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-21T21:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-21T21:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-21T22:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-21T22:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-21T23:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-21T23:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T00:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T00:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T01:00:00+00:00 — Roblox episode slot episode_1 (Asia/Manila)
- 2026-12-22T01:00:00+00:00 — roblox-story-game-daily.yml (UTC)
- 2026-12-22T01:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T01:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T02:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T02:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T03:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T03:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T04:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T04:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T05:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T05:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T06:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T06:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T07:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T07:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T08:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T08:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T09:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T09:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T10:00:00+00:00 — Roblox episode slot episode_2 (Asia/Manila)
- 2026-12-22T10:00:00+00:00 — roblox-story-game-daily.yml (UTC)
- 2026-12-22T10:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T10:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T11:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T11:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T12:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T12:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T13:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T13:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)
- 2026-12-22T14:17:00+00:00 — aion-cloud-worker.yml (UTC)
- 2026-12-22T14:37:00+00:00 — koalatv-hourly-supervisor.yml (UTC)

## Pending or failed tasks
- Task #202612121 [blocked] priority=P0 agents=brain_memory, animation_director, scriptwriter, character_designer, storyboard_artist, prompt_maker, scene_producer, voice_music_producer, producer, video_editor, children_animation, educational_researcher, story_editor, child_safety_reviewer, seo_specialist, thumbnail_designer, youtube_account_manager, youtube_publisher, youtube_copyright_guardian, gemini_monitor, aion_developer_repair, task_supervisor, task_completion_auditor, pixel_art_director, pixel_character_artist, pixel_background_artist, sprite_animator, pixel_scene_compositor schedule=episode_1 at 09:00 Asia/Manila

## GitHub Actions runs from the last 24 hours
- Run 50771778639 — KoalaTV Hourly Gemini Supervisor: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50771778639
- Run 50747240190 — Roblox Story Game — Two Daily Episodes + Full Release: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50747240190
  - Failed job: produce-episode; failed steps: Produce full episode, review it, and publish to YouTube
  - Log excerpt: Job log download failed: HTTPError: HTTP Error 401: Server failed to authenticate the request. Please refer to the information in the www-authenticate header.
- Run 50736063080 — AION Cloud Worker: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50736063080
- Run 50715315907 — KoalaTV Hourly Gemini Supervisor: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50715315907
- Run 50713236546 — AION CI: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50713236546
- Run 50713230698 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50713230698
- Run 50713198214 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50713198214
  - Failed job: syntax-and-tests; failed steps: Install media dependency
  - Log excerpt: Job log download failed: HTTPError: HTTP Error 401: Server failed to authenticate the request. Please refer to the information in the www-authenticate header.
- Run 50713194046 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50713194046
- Run 50713156377 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50713156377
- Run 50713150811 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50713150811
- Run 50713147081 — AION CI: completed / cancelled — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50713147081
- Run 50695049722 — AION Cloud Worker: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50695049722
- Run 50690350916 — KoalaTV Hourly Gemini Supervisor: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50690350916
- Run 50668627831 — AION Cloud Worker: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50668627831
- Run 50665269303 — AION Cloud Worker: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50665269303
- Run 50665242933 — KoalaTV Hourly Gemini Supervisor: completed / success — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50665242933
- Run 50643962620 — Roblox Story Game — Two Daily Episodes + Full Release: completed / failure — https://github.com/darwindiolimbo-crypto/AION-Agent/actions/runs/50643962620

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


