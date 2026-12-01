import os
import json
import time
import shlex
import subprocess
from datetime import datetime

from modules.brain.router import ask as brain_ask, PROVIDERS
from modules.departments.manager import show_departments, show_bots, show_assignments, assign_task, build_work_prompt
from modules.brain.memory import save as brain_save
from modules.brain.memory import load as brain_load
from modules.video_editor import compile_episode, package_episode
from modules.departments.youtube_ops import upload_video_file, publish_video, recent_uploads, draft_video_suggestion_comment, list_video_comments, moderate_comment
from promotion import save_promotion_pack

ROOT = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(ROOT, "config.json")
TASK_FILE = os.path.join(ROOT, "data", "tasks.json")
MEMORY_FILE = os.path.join(ROOT, "assets", "memory", "memory.txt")
LOG_FILE = os.path.join(ROOT, "logs", "agent.log")

START_TIME = time.time()
BRAIN_PROVIDER = "auto"


def timestamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def log(message):
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp()}] {message}\n")


def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default


def save_json(path, data):
    temp = path + ".tmp"
    with open(temp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(temp, path)


CONFIG = load_json(CONFIG_FILE, {})
AGENT_NAME = CONFIG.get("agent_name", "AION")


def show_help():
    print("""
========== AION COMMANDS ==========

/help                 Show commands
/status               Agent status
/remember <text>      Save local memory
/memory               Read local memory

/task <description>   Create task
/tasks                List tasks
/done <id>            Complete task
/approve <id> [note]  Approve a task awaiting human review
/reject <id> [note]   Reject a task awaiting human review

/providers            List AI providers
/provider <name>      Select AI provider
/ask <message>        Ask AION AI

/assets               List assets
/edit <episode_folder> Compile episode scenes
/package <episode_folder> Add opening and closing cards
/logs                 Show recent logs
/youtube-upload <file> Upload a video after exact approval (public)
/youtube-uploads        List recent channel uploads
/youtube-promote <video_id> <title> Create a safe audience promotion pack
/youtube-publish <id>   Publish an existing video after approval\n/youtube-comments <id> List comments for a video\n/youtube-moderate <comment_id> <status> Moderate a comment after approval
/youtube-promote <video_id> <title> Create a safe audience promotion pack
/shell <command>      Approved shell execution
/exit                 Stop agent

===================================
""")


def status():
    tasks = load_json(TASK_FILE, [])
    if not isinstance(tasks, list):
        tasks = []
    counts = {}
    for task in tasks:
        key = str(task.get("status", "unknown"))
        counts[key] = counts.get(key, 0) + 1
    pending = counts.get("pending", 0)

    print(f"Agent: {AGENT_NAME}")
    print("Version: 0.2.0")
    print("Mode: Local + AI")
    print("AI provider:", BRAIN_PROVIDER)
    print(f"Uptime: {int(time.time() - START_TIME)} seconds")
    print(f"Pending tasks: {pending}")
    print(f"Awaiting approval: {counts.get('review_required', 0)}")
    print(f"Failed / blocked: {counts.get('failed', 0)} / {counts.get('blocked', 0)}")
    print("Status: ONLINE")


def remember(text):
    if not text:
        print("Usage: /remember <text>")
        return

    with open(MEMORY_FILE, "a") as f:
        f.write(f"[{timestamp()}] {text}\n")

    log("Memory saved")
    print("Memory saved.")


def show_memory():
    try:
        with open(MEMORY_FILE) as f:
            content = f.read()
        print(content or "Memory is empty.")
    except OSError as e:
        print("Memory error:", e)


def add_task(description):
    if not description:
        print("Usage: /task <description>")
        return

    tasks = load_json(TASK_FILE, [])
    if not isinstance(tasks, list):
        raise ValueError("Task store is not a JSON list.")
    numeric_ids = [
        int(task.get("id", 0)) for task in tasks
        if isinstance(task, dict) and str(task.get("id", "")).isdigit()
    ]
    next_id = max(numeric_ids, default=0) + 1

    tasks.append({
        "id": next_id,
        "description": description,
        "status": "pending",
        "created": timestamp()
    })

    save_json(TASK_FILE, tasks)
    log(f"Task created: {next_id}")
    print(f"Task #{next_id} created.")


def show_tasks():
    tasks = load_json(TASK_FILE, [])

    if not tasks:
        print("No tasks found.")
        return

    for task in tasks:
        if not isinstance(task, dict):
            continue
        print(
            f"#{task.get('id', '?')} [{task.get('status', 'unknown')}] "
            f"{task.get('description') or task.get('title') or '(no description)'}"
        )


def complete_task(value):
    try:
        task_id = int(value)
    except ValueError:
        print("Usage: /done <id>")
        return

    tasks = load_json(TASK_FILE, [])

    for task in tasks:
        if task["id"] == task_id:
            task["status"] = "completed"
            task["completed"] = timestamp()
            save_json(TASK_FILE, tasks)
            print(f"Task #{task_id} completed.")
            log(f"Task completed: {task_id}")
            return

    print("Task not found.")

def decide_task(value, decision):
    """Record an auditable human decision; never auto-publish external content."""
    parts = shlex.split(value)
    if not parts:
        print(f"Usage: /{decision} <id> [note]")
        return
    try:
        task_id = int(parts[0])
    except ValueError:
        print(f"Usage: /{decision} <id> [note]")
        return
    note = " ".join(parts[1:]).strip()
    tasks = load_json(TASK_FILE, [])
    if not isinstance(tasks, list):
        print("Task store is not a JSON list.")
        return
    task = next((item for item in tasks if isinstance(item, dict) and str(item.get("id")) == str(task_id)), None)
    if task is None:
        print("Task not found.")
        return
    if task.get("status") != "review_required":
        print(f"Task #{task_id} is {task.get('status', 'unknown')}; only review_required tasks can be decided.")
        return
    record = {
        "task_id": task_id,
        "decision": "approved" if decision == "approve" else "rejected",
        "note": note,
        "reviewed_by": os.getenv("USER", "local_cli_owner"),
        "reviewed_at": timestamp(),
        "execution_status": "queued_for_worker" if decision == "approve" else "rejected",
    }
    approval_file = os.path.join(ROOT, "data", "web_approval_decisions.json")
    decisions = load_json(approval_file, [])
    if not isinstance(decisions, list):
        decisions = []
    decisions.append(record)
    save_json(approval_file, decisions)
    task["status"] = "pending" if decision == "approve" else "rejected"
    task["human_review"] = record
    task["updated"] = timestamp()
    save_json(TASK_FILE, tasks)
    print(f"Task #{task_id} {decision}d. " + (
        "Returned to the worker queue; start the worker to process it."
        if decision == "approve" else "It will not be dispatched."
    ))
    log(f"Task {task_id} {decision}d by local CLI.")


def show_assets():
    for folder, dirs, files in os.walk(
        os.path.join(ROOT, "assets")
    ):
        print(os.path.relpath(folder, ROOT) + "/")
        for filename in files:
            print("  " + filename)


def show_logs():
    try:
        with open(LOG_FILE) as f:
            lines = f.readlines()
        print("".join(lines[-25:]) or "No logs.")
    except OSError:
        print("Log file unavailable.")


def show_providers():
    print("Available AI providers:")
    for name in PROVIDERS:
        print(" -", name)


def select_provider(name):
    global BRAIN_PROVIDER

    name = name.lower()

    if name not in PROVIDERS:
        print("Unknown provider. Use /providers.")
        return

    BRAIN_PROVIDER = name
    print("AI provider selected:", name)
    log(f"AI provider selected: {name}")


def ask(message):
    if not message:
        print("Usage: /ask <message>")
        return

    history = brain_load(12)
    brain_save("user", message, BRAIN_PROVIDER)

    try:
        response = brain_ask(
            message,
            provider=BRAIN_PROVIDER,
            history=history
        )

        if not response:
            print("AION returned an empty response.")
            return

        print("\nAION:", response, "\n")
        brain_save("assistant", response, BRAIN_PROVIDER)
        log(f"AI request completed using {BRAIN_PROVIDER}")

    except Exception as error:
        print("AION AI ERROR:", error)
        log(f"AI error: {error}")


def youtube_upload_command(argument):
    parts = shlex.split(argument)
    if len(parts) != 1:
        print('Usage: /youtube-upload "path/to/video.mp4"')
        return
    file_path = os.path.abspath(os.path.join(ROOT, parts[0]))
    if not os.path.isfile(file_path):
        print("Video file not found:", file_path)
        return
    title = input("Video title (1-100 characters): ").strip()
    description = input("Video description (optional): ").strip()
    tags_text = input("Tags separated by commas (optional): ").strip()
    tags = [tag.strip() for tag in tags_text.split(",") if tag.strip()]
    category_id = input("YouTube category ID [22]: ").strip() or "22"
    print("\n=== UPLOAD REVIEW ===")
    print("File:", file_path)
    print("Title:", title)
    print("Category ID:", category_id)
    print("Tags:", ", ".join(tags) if tags else "(none)")
    print("Visibility: PUBLIC")
    print("Description:", description or "(none)")
    if input('Type UPLOAD to approve uploading this exact video PUBLIC: ').strip() != "UPLOAD":
        print("Upload cancelled. No video was sent.")
        return
    try:
        result = upload_video_file(
            file_path=file_path, title=title, description=description,
            category_id=category_id, tags=tags, privacy_status="public",
            department="youtube_publisher", approved=True,
        )
        video_id = result.get("id", "unknown")
        print("\nUPLOAD COMPLETE")
        print("Video ID:", video_id)
        print("Visibility: PUBLIC")
        print("The video is publicly visible.")
        suggestion = draft_video_suggestion_comment(title)
        print("\n=== ACCOUNT MANAGER FOLLOW-UP DRAFT ===")
        print(suggestion)
        print("Draft only — posting a comment still requires your separate approval.")
        promo_path, _ = save_promotion_pack(video_id, title, description)
        print("Audience Growth Agent promotion pack saved:", promo_path)
        print("All distribution remains draft-only until you approve each post or message.")
        log("YouTube public video upload completed: " + video_id)
    except Exception as error:
        print("YouTube upload failed:", error)
        log("YouTube upload failed: " + str(error))


def youtube_promote_command(argument):
    parts = shlex.split(argument)
    if len(parts) < 2:
        print('Usage: /youtube-promote VIDEO_ID "Video title"')
        return
    video_id = parts[0]
    title = " ".join(parts[1:])
    try:
        path, content = save_promotion_pack(video_id, title)
        print("\n=== AUDIENCE GROWTH PROMOTION PACK ===")
        print(content)
        print("\nSaved to:", path)
        print("Drafts only. No posts, comments, DMs, or messages were sent.")
        log("Promotion pack created for YouTube video: " + video_id)
    except Exception as error:
        print("Promotion pack failed:", error)
        log("Promotion pack failed: " + str(error))


def youtube_uploads_command():
    try:
        videos = recent_uploads("youtube_account_manager", 10)
        print("\n=== RECENT YOUTUBE UPLOADS ===")
        for video in videos:
            snippet = video.get("snippet", {})
            details = video.get("contentDetails", {})
            video_id = details.get("videoId", "unknown")
            print("- " + snippet.get("title", "Untitled") + " [" + video_id + "]")
        if not videos:
            print("No uploads found.")
    except Exception as error:
        print("Could not read YouTube uploads:", error)


def youtube_publish_command(argument):
    video_id = argument.strip()
    if not video_id or any(char.isspace() for char in video_id):
        print("Usage: /youtube-publish VIDEO_ID")
        return
    print("You are about to make this video PUBLIC.")
    print("Video ID:", video_id)
    if input("Type PUBLISH to approve making this exact video public: ").strip() != "PUBLISH":
        print("Publishing cancelled. No visibility change was made.")
        return
    try:
        publish_video(video_id, department="youtube_publisher", approved=True)
        print("Video is now public:", video_id)
        log("YouTube video published after confirmation: " + video_id)
    except Exception as error:
        print("YouTube publishing failed:", error)
        log("YouTube publishing failed: " + str(error))



def youtube_comments_command(argument):
    video_id = argument.strip()
    if not video_id or any(char.isspace() for char in video_id):
        print("Usage: /youtube-comments VIDEO_ID")
        return
    try:
        comments = list_video_comments(video_id, department="youtube_account_manager")
        print("\n=== VIDEO COMMENTS ===")
        for thread in comments:
            snippet = thread.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
            comment = thread.get("snippet", {}).get("topLevelComment", {})
            print("- Comment ID:", comment.get("id", "unknown"))
            print("  Author:", snippet.get("authorDisplayName", "unknown"))
            print("  Likes:", snippet.get("likeCount", 0))
            print("  Text:", snippet.get("textDisplay", ""))
        if not comments:
            print("No comments returned.")
    except Exception as error:
        print("Could not read comments:", error)


def youtube_moderate_command(argument):
    parts = shlex.split(argument)
    if len(parts) != 2:
        print("Usage: /youtube-moderate COMMENT_ID heldForReview|published|rejected")
        return
    comment_id, moderation_status = parts
    print("=== COMMENT MODERATION REVIEW ===")
    print("Comment ID:", comment_id)
    print("Action:", moderation_status)
    if input("Type MODERATE to approve this exact action: ").strip() != "MODERATE":
        print("Moderation cancelled.")
        return
    try:
        moderate_comment(
            comment_id, moderation_status,
            department="youtube_account_manager", approved=True
        )
        print("Comment moderation updated.")
    except Exception as error:
        print("Comment moderation failed:", error)


def run_shell(command):
    if not command:
        print("Usage: /shell <command>")
        return

    print("WARNING: Shell commands can modify your device.")
    if input("Approve this command? (y/N): ").lower() != "y":
        print("Cancelled.")
        return

    try:
        result = subprocess.run(
            shlex.split(command),
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30
        )

        print(result.stdout)
        if result.stderr:
            print(result.stderr)

        print("Exit code:", result.returncode)
        log(f"Shell command executed: {command}")

    except Exception as error:
        print("Execution error:", error)
        log(f"Shell error: {error}")


def main():
    print("=" * 38)
    print(f"       {AGENT_NAME} AGENT v0.2.0")
    print("       LOCAL CORE + AI BRAIN")
    print("=" * 38)

    log("Agent started")
    show_help()
    print("Departments: /departments | /bots [department] | /assignments")
    print("Work: /assign TASK_ID BOT_ID | /work TASK_ID")

    while True:
        try:
            command = input("AION> ").strip()

            if not command:
                continue

            parts = command.split(maxsplit=1)
            cmd = parts[0].lower()
            arg = parts[1] if len(parts) > 1 else ""

            if cmd == "/help":
                show_help()
            elif cmd == "/status":
                status()
            elif cmd == "/remember":
                remember(arg)
            elif cmd == "/memory":
                show_memory()
            elif cmd == "/task":
                add_task(arg)
            elif cmd == "/tasks":
                show_tasks()
            elif cmd == "/done":
                complete_task(arg)
            elif cmd == "/approve":
                decide_task(arg, "approve")
            elif cmd == "/reject":
                decide_task(arg, "reject")
            elif cmd == "/package":
                package_episode(arg)
            elif cmd == "/edit":
                compile_episode(arg)
            elif cmd == "/assets":
                show_assets()
            elif cmd == "/logs":
                show_logs()
            elif cmd == "/providers":
                show_providers()
            elif cmd == "/provider":
                select_provider(arg)
            elif cmd == "/ask":
                ask(arg)
            elif cmd == "/youtube-upload":
                youtube_upload_command(arg)
            elif cmd == "/youtube-uploads":
                youtube_uploads_command()
            elif cmd == "/youtube-promote":
                youtube_promote_command(arg)
            elif cmd == "/youtube-publish":
                youtube_publish_command(arg)
            elif cmd == "/youtube-comments":
                youtube_comments_command(arg)
            elif cmd == "/youtube-moderate":
                youtube_moderate_command(arg)
            elif cmd == "/shell":
                run_shell(arg)
            elif cmd == "/departments":
                show_departments()
            elif cmd == "/bots":
                show_bots(arg)
            elif cmd == "/assignments":
                show_assignments()
            elif cmd == "/assign":
                assign_task(arg)
            elif cmd == "/work":
                prompt = build_work_prompt(arg)
                if prompt.startswith("Task #") or prompt.startswith("Usage:"):
                    print(prompt)
                else:
                    ask(prompt)
            elif cmd in ("/exit", "/quit"):
                log("Agent stopped")
                print("AION offline.")
                break
            else:
                print("Unknown command. Type /help.")

        except KeyboardInterrupt:
            print("\nUse /exit to stop AION.")
        except EOFError:
            print("\nAION offline.")
            break
        except Exception as error:
            print("Error:", error)
            log(f"Unexpected error: {error}")


if __name__ == "__main__":
    main()
