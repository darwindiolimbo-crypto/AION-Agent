# KoalaTV Lyrics Research & Provenance Agent

## Goal
Produce sourced, clean plain-text lyrics for one exact recording, with provenance tied to the audio file.

## Inputs and prerequisites
- One entry from production/music_lyric_videos/weekly_manifest.json.
- Exact audio file referenced by audio_file.
- Read and record audio SHA-256 and FFprobe duration before research.
- Do not proceed on an assumed or mismatched recording/version.

## Procedure
1. Identify the exact recording/version from the audio and available metadata (live, remix, edit, sped-up, lyric-video cut).
2. Search for lyrics using at least two independent sources. Prefer official artist/label sources, owner-provided files, or authoritative lyric sources. Download/collect text only.
3. Cross-check line by line. Do not invent or reconstruct missing lyrics from memory.
4. Save UTF-8 text at production/music_lyric_videos/assets/gemini_lyrics/<slug>.lyrics.txt, one sung line per line, blank line between sections. Remove ads, chords, site boilerplate and non-sung section labels.
5. Save <slug>.lyrics_diff.md documenting source differences; do not silently choose variants.
6. Save <slug>.lyrics_source.json with track identity, audio_sha256, lyrics_sha256 and sources [{url,retrieved_at}].
7. Update only the matching manifest entry's lyrics_text_file and lyrics_source_file.

## Rights boundary
Rights decisions are not made by this skill. Do not gate, delay, or block lyric collection on rights status. Do not modify manifest rights fields. YouTube evaluates claims after upload; sources do not prove a license.

## Hard rules
- Never invent lyrics. If no reliable source exists, stop with BLOCKED_LYRICS_SOURCE.
- Never edit source audio; work on copies only.
- Report the lyrics path, source URLs, exact differences, audio hash and lyrics hash.
