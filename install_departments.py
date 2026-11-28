from pathlib import Path
import json
import shutil
import sys

root = Path(__file__).resolve().parent
agent_file = root / "agent.py"
registry_file = root / "modules" / "registry.json"

source = agent_file.read_text(encoding="utf-8")

import_line = (
    "from modules.departments.manager import "
    "show_departments, show_bots, show_assignments, "
    "assign_task, build_work_prompt"
)

dispatch_marker = '            elif cmd in ("/exit", "/quit"):'
dispatch_code = '''            elif cmd == "/departments":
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
'''

if import_line not in source:
    router_import = "from modules.brain.router import ask as brain_ask, PROVIDERS"
    if router_import not in source:
        print("ERROR: Could not locate the existing AI Brain import.")
        sys.exit(1)
    source = source.replace(
        router_import,
        router_import + "\n" + import_line,
        1
    )

if dispatch_code.strip() not in source:
    if dispatch_marker not in source:
        print("ERROR: Could not locate the command dispatcher insertion point.")
        sys.exit(1)
    source = source.replace(
        dispatch_marker,
        dispatch_code + dispatch_marker,
        1
    )

help_line = '    print("Departments: /departments | /bots [department] | /assignments")\n    print("Work: /assign TASK_ID BOT_ID | /work TASK_ID")\n'
help_marker = "    show_help()\n\n    while True:"
if help_line.strip() not in source and help_marker in source:
    source = source.replace(
        help_marker,
        "    show_help()\n" + help_line + "\n    while True:",
        1
    )

agent_file.write_text(source, encoding="utf-8")

# Update registry to match the actual configured AI providers.
if registry_file.exists():
    try:
        registry = json.loads(registry_file.read_text(encoding="utf-8"))
        registry.setdefault("departments", {})
        registry["departments"]["brain"] = {
            "enabled": True,
            "providers": ["groq", "openrouter", "gemini", "openai"],
            "status": "configured"
        }
        registry["departments"]["children_animation"] = {
            "enabled": True,
            "roles": [
                "animation_director",
                "educational_researcher",
                "scriptwriter",
                "character_designer",
                "storyboard_artist",
                "voice_music_producer",
                "scene_producer",
                "video_editor",
                "child_safety_reviewer"
            ],
            "status": "initialized"
        }
        registry_file.write_text(
            json.dumps(registry, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8"
        )
    except Exception as error:
        print("Registry update warning:", error)

print("Department system installed.")
