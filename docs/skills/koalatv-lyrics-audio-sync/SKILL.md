# KoalaTV Lyrics-to-Audio Synchronization Agent

## Goal
Create line-level (and word-level where available) LRC/SRT timestamps that follow sung words in the exact audio, bound to its SHA-256.

## Prerequisites
- lyrics_text_file exists and has a provenance record from lyrics-source-and-provenance.
- Exact audio exists; compute SHA-256 and FFprobe duration.
- Any audio hash change invalidates previous alignment.

## Method
1. Check installed tools using which/import; never assume a tool exists.
2. Prepare mono 16kHz WAV with FFmpeg. Use vocal separation only if a separator is installed; retain original audio for QA.
3. Prefer forced alignment of known lyrics. Otherwise transcribe with word timestamps and fuzzy-match transcript words to lyric lines.
4. On Termux prefer the smallest model that completes. If no viable local tool exists, write a clearly marked NEEDS_MANUAL_TIMING stub and stop.
5. Build one cue per lyric line: start at first sung word; end at next cue start, capped at start+6s and audio duration. Preserve instrumental gaps.
6. Write <slug>.lrc, <slug>.srt and <slug>.align.json with audio_sha256, lyrics_sha256, tool, model, version, created_at, cue_count, avg_confidence and low_confidence_lines.
7. Compare first cue with first audible vocal using FFmpeg silencedetect; flag offsets >0.5s.
8. Validate monotonic timestamps, all cue starts before audio end, and cue bounds.
9. Update manifest lyrics_file, srt_file and lyric_alignment={status:"UNVERIFIED",audio_sha256,evidence_file}. Never set VERIFIED.

## Path contract
The renderer's safe_asset requires paths under production/music_lyric_videos/assets/. koala_github_preflight.py can inspect any repository path. Report a path mismatch; do not silently move files.

## Rules
- Never invent or smooth timestamps to make QA pass.
- Do not edit source audio.
- Missing tools means NEEDS_MANUAL_TIMING, not fabricated timing.
- The scrutiny agent alone may verify after automated checks and owner listening review.
