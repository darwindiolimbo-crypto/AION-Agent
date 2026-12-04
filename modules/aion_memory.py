from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


@dataclass
class MemoryItem:
    id: int
    tier: str
    namespace: str
    key: str
    content: str
    importance: int
    metadata: dict[str, Any]
    updated_at: str


class AionMemory:
    """Canonical SQLite + FTS5 memory store shared by AION departments."""

    def __init__(self, db_path: str = "memory/aion_canonical.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tier TEXT NOT NULL CHECK(tier IN ('canonical','episodic','handoff','working')),
                    namespace TEXT NOT NULL DEFAULT 'global',
                    key TEXT NOT NULL,
                    content TEXT NOT NULL,
                    importance INTEGER NOT NULL DEFAULT 5 CHECK(importance BETWEEN 1 AND 10),
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    expires_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(tier, namespace, key)
                );
                CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                    key, content, namespace, content='memories', content_rowid='id'
                );
                CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
                    INSERT INTO memories_fts(rowid,key,content,namespace)
                    VALUES(new.id,new.key,new.content,new.namespace);
                END;
                CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
                    INSERT INTO memories_fts(memories_fts,rowid,key,content,namespace)
                    VALUES('delete',old.id,old.key,old.content,old.namespace);
                END;
                CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
                    INSERT INTO memories_fts(memories_fts,rowid,key,content,namespace)
                    VALUES('delete',old.id,old.key,old.content,old.namespace);
                    INSERT INTO memories_fts(rowid,key,content,namespace)
                    VALUES(new.id,new.key,new.content,new.namespace);
                END;
                CREATE TABLE IF NOT EXISTS published_topics (
                    topic_slug TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    video_url TEXT,
                    published_at TEXT NOT NULL
                );
            """)

    def purge_expired(self) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            return conn.execute(
                "DELETE FROM memories WHERE expires_at IS NOT NULL AND expires_at < ?", (now,)
            ).rowcount

    def remember(
        self, *, tier: str, key: str, content: str, namespace: str = "global",
        importance: int = 5, metadata: dict[str, Any] | None = None,
        ttl_hours: int | None = None,
    ) -> None:
        if tier not in {"canonical", "episodic", "handoff", "working"}:
            raise ValueError(f"Unsupported memory tier: {tier}")
        if not 1 <= importance <= 10:
            raise ValueError("importance must be between 1 and 10")
        now_dt = datetime.now(timezone.utc)
        now = now_dt.isoformat()
        expires = (now_dt + timedelta(hours=ttl_hours)).isoformat() if ttl_hours is not None else None
        with self._connect() as conn:
            conn.execute("""
                INSERT INTO memories
                    (tier,namespace,key,content,importance,metadata_json,expires_at,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?)
                ON CONFLICT(tier,namespace,key) DO UPDATE SET
                    content=excluded.content, importance=excluded.importance,
                    metadata_json=excluded.metadata_json, expires_at=excluded.expires_at,
                    updated_at=excluded.updated_at
            """, (tier,namespace,key,content,importance,
                  json.dumps(metadata or {}, ensure_ascii=False),expires,now,now))

    def recall(
        self, query: str = "", *, tier: str | None = None,
        namespace: str | None = None, limit: int = 12,
    ) -> list[MemoryItem]:
        self.purge_expired()
        clauses: list[str] = []
        params: list[Any] = []
        if tier:
            clauses.append("m.tier = ?")
            params.append(tier)
        if namespace:
            clauses.append("m.namespace = ?")
            params.append(namespace)
        where = "WHERE " + " AND ".join(clauses) if clauses else ""
        with self._connect() as conn:
            if query.strip():
                # Quote terms so punctuation and FTS operators in user prompts are harmless.
                terms = [w.replace('"', '""') for w in query.split() if w]
                match = " AND ".join(f'"{w}"' for w in terms)
                sql = f"""SELECT m.* FROM memories m JOIN memories_fts f ON m.id=f.rowid
                    {where + (' AND ' if where else 'WHERE ')} memories_fts MATCH ?
                    ORDER BY m.importance DESC,m.updated_at DESC LIMIT ?"""
                rows = conn.execute(sql, (*params, match, limit)).fetchall()
            else:
                rows = conn.execute(f"""SELECT m.* FROM memories m {where}
                    ORDER BY m.importance DESC,m.updated_at DESC LIMIT ?""",
                    (*params, limit)).fetchall()
        return [MemoryItem(
            id=r["id"], tier=r["tier"], namespace=r["namespace"], key=r["key"],
            content=r["content"], importance=r["importance"],
            metadata=json.loads(r["metadata_json"]), updated_at=r["updated_at"]
        ) for r in rows]

    def build_prompt_context(self, task_query: str, namespace: str = "global") -> str:
        sections: list[str] = []
        canonical = self.recall(tier="canonical", limit=10)
        handoffs = self.recall(tier="handoff", namespace=namespace, limit=5)
        relevant = self.recall(task_query, limit=8)
        if canonical:
            sections.append("## CANONICAL RULES\n" + "\n".join(
                f"- [{m.key}] {m.content}" for m in canonical))
        if handoffs:
            sections.append("## ACTIVE DEPARTMENT HANDOFFS\n" + "\n".join(
                f"- [{m.key}] {m.content}" for m in handoffs))
        if relevant:
            sections.append("## RELEVANT MEMORY\n" + "\n".join(
                f"- ({m.tier}/{m.namespace}) {m.key}: {m.content}" for m in relevant))
        return "\n\n".join(sections)

    def is_topic_covered(self, topic_slug: str) -> bool:
        with self._connect() as conn:
            return conn.execute(
                "SELECT 1 FROM published_topics WHERE topic_slug=?",
                (topic_slug.lower().strip(),)
            ).fetchone() is not None

    def mark_topic_published(
        self, topic_slug: str, title: str, platform: str, video_url: str = ""
    ) -> None:
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO published_topics
                    (topic_slug,title,platform,video_url,published_at)
                VALUES (?,?,?,?,?)
            """, (topic_slug.lower().strip(),title,platform,video_url,
                  datetime.now(timezone.utc).isoformat()))
