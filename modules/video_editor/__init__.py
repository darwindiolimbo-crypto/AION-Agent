import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECTS = ROOT / "projects" / "childrens_animation" / "koala"
FONT = "/system/fonts/ComingSoon.ttf"


def run_ffmpeg(args, cwd=None):
    return subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + args,
        cwd=cwd
    )


def compile_episode(episode_name):
    if not episode_name or "/" in episode_name or "\\" in episode_name:
        print("Usage: /edit episode_001")
        return

    episode = PROJECTS / episode_name
    scenes = episode / "scenes"
    final = episode / "final"

    if not episode.is_dir():
        print("Episode folder not found:", episode)
        return

    if not shutil.which("ffmpeg"):
        print("FFmpeg is not installed.")
        return

    clips = sorted(scenes.glob("scene_*.mp4"))
    if not clips:
        print("No scene_*.mp4 clips found.")
        return

    final.mkdir(parents=True, exist_ok=True)
    concat_file = scenes / ".aion_concat_list.txt"
    output = final / f"{episode_name}_compiled.mp4"
    temporary = final / f"{episode_name}_compiled.tmp.mp4"

    try:
        with concat_file.open("w", encoding="utf-8") as f:
            for clip in clips:
                f.write(f"file '{clip.name}'\n")

        print(f"Compiling {len(clips)} scenes...")

        result = run_ffmpeg([
            "-f", "concat", "-safe", "0",
            "-i", str(concat_file),
            "-c", "copy", "-movflags", "+faststart",
            str(temporary)
        ], cwd=str(scenes))

        if result.returncode != 0 or not temporary.exists():
            temporary.unlink(missing_ok=True)
            print("Compilation failed.")
            return

        temporary.replace(output)
        print("Compilation successful!")
        print("Output:", output)

    except Exception as error:
        temporary.unlink(missing_ok=True)
        print("Video editor error:", error)
    finally:
        concat_file.unlink(missing_ok=True)


def package_episode(episode_name):
    if not episode_name or "/" in episode_name or "\\" in episode_name:
        print("Usage: /package episode_001")
        return

    episode = PROJECTS / episode_name
    scenes = episode / "scenes"
    final = episode / "final"
    cards = episode / "title_cards"

    if not episode.is_dir():
        print("Episode folder not found:", episode)
        return

    if not shutil.which("ffmpeg"):
        print("FFmpeg is not installed.")
        return

    if not Path(FONT).exists():
        print("Required font not found:", FONT)
        return

    clips = sorted(scenes.glob("scene_*.mp4"))
    if not clips:
        print("No scene_*.mp4 clips found.")
        return

    cards.mkdir(parents=True, exist_ok=True)
    final.mkdir(parents=True, exist_ok=True)

    intro = cards / "opening.mp4"
    outro = cards / "closing.mp4"
    concat_file = cards / "package_list.txt"
    output = final / "KoalaTV_Episode_001.mp4"
    temporary = final / "KoalaTV_Episode_001.tmp.mp4"

    try:
        title1 = cards / "title_main.txt"
        title2 = cards / "title_sub.txt"
        end1 = cards / "end_main.txt"
        end2 = cards / "end_sub.txt"

        title1.write_text("KOALATV", encoding="utf-8")
        title2.write_text("PRESENTS\\nKOALA'S BANANA PROBLEM", encoding="utf-8")
        end1.write_text("THANKS FOR WATCHING!", encoding="utf-8")
        end2.write_text("SEE YOU NEXT TIME!", encoding="utf-8")

        print("Creating KoalaTV opening card...")

        intro_result = run_ffmpeg([
            "-f", "lavfi", "-i",
            "color=c=0xFFE6A8:s=1280x720:r=30",
            "-f", "lavfi", "-i",
            "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-t", "4",
            "-vf",
            f"drawtext=fontfile={FONT}:textfile={title1}:fontcolor=0x553322:fontsize=100:x=(w-text_w)/2:y=210,"
            f"drawtext=fontfile={FONT}:textfile={title2}:fontcolor=0x553322:fontsize=42:x=(w-text_w)/2:y=370:line_spacing=24",
            "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-ar", "48000", "-ac", "2",
            "-shortest", str(intro)
        ])

        if intro_result.returncode != 0 or not intro.exists():
            print("Opening card creation failed.")
            return

        print("Creating KoalaTV closing card...")

        outro_result = run_ffmpeg([
            "-f", "lavfi", "-i",
            "color=c=0xBDEBCE:s=1280x720:r=30",
            "-f", "lavfi", "-i",
            "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-t", "3",
            "-vf",
            f"drawtext=fontfile={FONT}:textfile={end1}:fontcolor=0x244B36:fontsize=65:x=(w-text_w)/2:y=270,"
            f"drawtext=fontfile={FONT}:textfile={end2}:fontcolor=0x244B36:fontsize=42:x=(w-text_w)/2:y=390",
            "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-ar", "48000", "-ac", "2",
            "-shortest", str(outro)
        ])

        if outro_result.returncode != 0 or not outro.exists():
            print("Closing card creation failed.")
            return

        with concat_file.open("w", encoding="utf-8") as f:
            for clip in [intro] + clips + [outro]:
                f.write(f"file '{clip.resolve()}'\n")

        print("Assembling complete KoalaTV episode...")

        result = run_ffmpeg([
            "-f", "concat", "-safe", "0",
            "-i", str(concat_file),
            "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "20", "-pix_fmt", "yuv420p",
            "-r", "30",
            "-c:a", "aac", "-b:a", "128k",
            "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart",
            str(temporary)
        ])

        if result.returncode != 0 or not temporary.exists():
            temporary.unlink(missing_ok=True)
            print("Episode packaging failed.")
            return

        temporary.replace(output)

        probe = subprocess.run([
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(output)
        ], capture_output=True, text=True)

        print("KoalaTV episode packaged successfully!")
        print("Output:", output)
        if probe.returncode == 0:
            print("Duration:", probe.stdout.strip(), "seconds")

    except Exception as error:
        temporary.unlink(missing_ok=True)
        print("Packaging error:", error)
    finally:
        concat_file.unlink(missing_ok=True)
