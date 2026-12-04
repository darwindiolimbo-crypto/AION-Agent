from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from modules.aion_memory import AionMemory


def list_published_topics(db_path: str = "memory/aion_canonical.db", limit: int = 20) -> list[dict]:
    p = Path(db_path)
    if not p.exists():
        return []
    conn = sqlite3.connect(p)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT topic_slug, title, platform, video_url, published_at
            FROM published_topics
            ORDER BY published_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def inspect_memory(
    *,
    query: str = "",
    tier: str | None = None,
    namespace: str | None = None,
    limit: int = 15,
    db_path: str = "memory/aion_canonical.db",
) -> dict:
    mem = AionMemory(db_path=db_path)
    purged = mem.purge_expired()
    items = mem.recall(query=query, tier=tier, namespace=namespace, limit=limit)
    fallbacks = mem.recall(query="fallback_render", tier="handoff", limit=limit)
    published = list_published_topics(db_path=db_path, limit=limit)

    return {
        "purged_expired_count": purged,
        "matched_memories": [
            {
                "tier": m.tier,
                "namespace": m.namespace,
                "key": m.key,
                "importance": m.importance,
                "content": m.content,
                "metadata": m.metadata,
                "updated_at": m.updated_at,
            }
            for m in items
        ],
        "recent_fallbacks": [
            {
                "key": f.key,
                "content": f.content,
                "metadata": f.metadata,
                "updated_at": f.updated_at,
            }
            for f in fallbacks
        ],
        "published_topics": published,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect AION canonical memory, fallbacks, and published topics.")
    parser.add_argument("--query", "-q", default="", help="FTS5 search query across memory")
    parser.add_argument("--tier", "-t", default=None, choices=["canonical", "episodic", "handoff", "working"])
    parser.add_argument("--namespace", "-n", default=None, help="Filter by namespace (e.g. production, promotion)")
    parser.add_argument("--limit", "-l", type=int, default=15)
    parser.add_argument("--db", default="memory/aion_canonical.db")
    parser.add_argument("--json", action="store_true", help="Output raw JSON")
    args = parser.parse_args()

    report = inspect_memory(
        query=args.query,
        tier=args.tier,
        namespace=args.namespace,
        limit=args.limit,
        db_path=args.db,
    )

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return

    print(f"[AION MEMORY] Purged expired entries: {report['purged_expired_count']}")
    print(f"\n--- Matched Memories ({len(report['matched_memories'])}) ---")
    for m in report["matched_memories"]:
        print(f"• [{m['tier']}/{m['namespace']}] ({m['key']}, imp={m['importance']}): {m['content']}")

    print(f"\n--- Recent Option 2 Fallbacks ({len(report['recent_fallbacks'])}) ---")
    for f in report["recent_fallbacks"]:
        print(f"• ({f['key']}) {f['content']} [{f['updated_at']}]")

    print(f"\n--- Published Topics ({len(report['published_topics'])}) ---")
    for t in report["published_topics"]:
        url_part = f" -> {t['video_url']}" if t.get("video_url") else ""
        print(f"• [{t['platform']}] {t['topic_slug']}: {t['title']}{url_part} ({t['published_at']})")


if __name__ == "__main__":
    main()
