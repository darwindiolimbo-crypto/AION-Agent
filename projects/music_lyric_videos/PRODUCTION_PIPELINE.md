# Weekly music lyric-video production

## Weekly target
Produce up to 20 lyric videos per ISO week: 10 Philippines chart tracks and 10 global chart tracks. Both lists must have ranks 1–10, dated source pages, and 20 unique recordings. Missing ranks are never guessed.

## Automated workflow
- Weekly assignment: Monday 08:30 Asia/Manila.
- Production audit/render: Monday 09:00 Asia/Manila, plus push and manual triggers.
- Free FFmpeg + Pillow renderer creates vertical 1080x1920 videos, timed LRC captions, thumbnails and a Publisher handoff manifest.
- Both written master-recording permission and composition/lyrics synchronization permission are mandatory. Evidence must include YouTube synchronization, monetization, territory and unexpired term.
- Audio, LRC lyrics and artwork must be supplied by the rights holder/user inside production/music_lyric_videos/assets/.
- Rendered files are saved as GitHub Actions artifacts. This workflow does not publish automatically.

## Manifest requirements
Edit weekly_manifest.json. Add exactly 10 philippines and 10 global entries. Each entry requires rank (1–10), artist, title, chart_week (YYYY-MM-DD), source_url (HTTPS), audio_file, lyrics_file (LRC), background_file, and rights.master + rights.composition records. Asset/evidence paths must stay inside production/music_lyric_videos/assets/.

Each permission record requires evidence_file, territory, term_end (YYYY-MM-DD), youtube_sync: true, and monetization: true.

Example schema only — placeholders are not permission evidence:
```json
{
  "territory": "philippines",
  "rank": 1,
  "artist": "Artist name",
  "title": "Track title",
  "chart_week": "2026-11-23",
  "source_url": "https://official-chart-publisher.example/chart",
  "audio_file": "production/music_lyric_videos/assets/track/audio.mp3",
  "lyrics_file": "production/music_lyric_videos/assets/track/lyrics.lrc",
  "background_file": "production/music_lyric_videos/assets/track/background.jpg",
  "rights": {
    "master": {"evidence_file": "production/music_lyric_videos/assets/track/master-permission.pdf", "territory": "Worldwide", "term_end": "2027-12-31", "youtube_sync": true, "monetization": true},
    "composition": {"evidence_file": "production/music_lyric_videos/assets/track/composition-permission.pdf", "territory": "Worldwide", "term_end": "2027-12-31", "youtube_sync": true, "monetization": true}
  }
}
```

## Publisher handoff
The renderer writes rendered/<week>/publisher_handoff.json. This is a handoff package only. The Publisher must independently review rights evidence, metadata and output, then create its own exact-file approval record before upload. Music agents never upload or publish.

No permissions/assets means zero renders, not 20 fabricated videos. The pipeline may render fewer than 20 when rights are not cleared.
