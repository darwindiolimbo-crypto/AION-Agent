import os
import json
import subprocess
from vosk_termux import Model, KaldiRecognizer, SetLogLevel

BASE = "projects/childrens_animation/koala/episode_001"
SCENES = os.path.join(BASE, "scenes")
OUTPUT = os.path.join(BASE, "audio")
MODEL_PATH = "models/vosk/vosk-model-small-en-us-0.15"

os.makedirs(OUTPUT, exist_ok=True)
SetLogLevel(-1)

def duration(path):
    result = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        path
    ], capture_output=True, text=True, check=True)
    return float(result.stdout.strip())

def timestamp(seconds):
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def make_subtitles(words, offset=0):
    groups = []
    current = []

    for word in words:
        if not word.get("word"):
            continue

        if current:
            gap = word["start"] - current[-1]["end"]
            length = word["end"] - current[0]["start"]

            if gap > 0.65 or len(current) >= 7 or length > 3.2:
                groups.append(current)
                current = []

        current.append(word)

    if current:
        groups.append(current)

    entries = []
    for group in groups:
        start = max(0, group[0]["start"] + offset)
        end = group[-1]["end"] + offset
        text = " ".join(w["word"] for w in group)
        entries.append((start, end, text))

    return entries

def write_srt(entries, path):
    with open(path, "w", encoding="utf-8") as f:
        for i, (start, end, text) in enumerate(entries, 1):
            f.write(f"{i}\n")
            f.write(f"{timestamp(start)} --> {timestamp(end)}\n")
            f.write(text + "\n\n")

print("Loading offline English model...")
model = Model(MODEL_PATH)

all_words = []
scene_offset = 0
combined_entries = []

for number in range(1, 4):
    name = f"scene_{number:02}.mp4"
    path = os.path.join(SCENES, name)

    if not os.path.isfile(path):
        print("Missing scene:", path)
        continue

    print(f"\nTranscribing {name}...")

    cmd = [
        "ffmpeg", "-v", "error", "-i", path,
        "-ar", "16000", "-ac", "1",
        "-f", "s16le", "-"
    ]

    process = subprocess.Popen(
        cmd, stdout=subprocess.PIPE
    )

    recognizer = KaldiRecognizer(model, 16000)
    recognizer.SetWords(True)

    words = []

    while True:
        data = process.stdout.read(8000)
        if not data:
            break

        if recognizer.AcceptWaveform(data):
            result = json.loads(recognizer.Result())
            words.extend(result.get("result", []))

    result = json.loads(recognizer.FinalResult())
    words.extend(result.get("result", []))

    process.stdout.close()
    code = process.wait()

    if code != 0:
        print("FFmpeg error on", name)
        continue

    scene_srt = make_subtitles(words)
    scene_path = os.path.join(
        OUTPUT, f"scene_{number:02}.srt"
    )
    write_srt(scene_srt, scene_path)

    json_path = os.path.join(
        OUTPUT, f"scene_{number:02}_transcript.json"
    )
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            "scene": name,
            "words": words
        }, f, indent=2)

    print("Recognized:", " ".join(
        w["word"] for w in words
    ) or "[No speech recognized]")

    print("Saved:", scene_path)

    combined_entries.extend(
        make_subtitles(words, offset=4.0 + scene_offset)
    )

    scene_offset += duration(path)

combined_entries.sort(key=lambda x: x[0])

combined_path = os.path.join(
    OUTPUT, "KoalaTV_Episode_001.srt"
)
write_srt(combined_entries, combined_path)

print("\nTRANSCRIPTION COMPLETE")
print("Combined subtitles:", combined_path)
print("Original videos and audio were not modified.")
