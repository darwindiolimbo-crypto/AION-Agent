from __future__ import annotations

import os
import subprocess
import sys

from daily_production import run_daily_pipeline
from modules.lyric_agent_resolver import resolve_manifest_with_brain


def main() -> None:
    topic = os.getenv(
        "AION_TOPIC_PROMPT",
        "Koala animated adventure and Top 10 creative production insights",
    )
    os.environ["AION_TOPIC_PROMPT"] = topic

    print("[AION WORKFLOW] Resolving lyric manifest & assets via production brain...")
    res = resolve_manifest_with_brain()
    print(f"[AION WORKFLOW] Lyric manifest resolver result: {res}")

    print(f"[AION WORKFLOW] Starting actual production run -> {topic}")
    run_daily_pipeline()

    print("\n[AION WORKFLOW] Inspecting canonical memory, fallbacks, and published topics...")
    subprocess.run([sys.executable, "-m", "modules.aion_inspect"], check=True)


if __name__ == "__main__":
    main()
