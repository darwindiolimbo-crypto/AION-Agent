"""Cross-process lease state for the AION Workplace dispatcher."""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "workplace_worker_state.sqlite3"


def _db_path(db_path=None):
    return Path(db_path or os.getenv("AION_WORKPLACE_STATE_DB", str(DEFAULT_DB))).expanduser()


def _connect(db_path=None):
    path = _db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path), timeout=20, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=20000")
    connection.execute(
        """CREATE TABLE IF NOT EXISTS worker_state (
            singleton INTEGER PRIMARY KEY CHECK(singleton=1),
            status TEXT NOT NULL,
            started_at TEXT,
            finished_at TEXT,
            error TEXT,
            pid INTEGER
        )"""
    )
    connection.execute(
        """INSERT OR IGNORE INTO worker_state
           (singleton,status,started_at,finished_at,error,pid)
           VALUES (1,'idle',NULL,NULL,NULL,NULL)"""
    )
    return connection


def _pid_alive(pid):
    """Check whether the process which owns a lease still exists.

    Do not expire a live worker merely because a batch is long-running. A time-only
    expiry can allow a second batch to start while the first is still executing.
    """
    if not pid:
        return False
    try:
        process_id = int(pid)
        if process_id <= 0:
            return False
        os.kill(process_id, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except (TypeError, ValueError, OSError):
        return False

    # Linux can retain a zombie PID briefly; it is no longer executing work.
    proc_stat = Path("/proc") / str(process_id) / "stat"
    try:
        raw = proc_stat.read_text(encoding="utf-8")
        state = raw.rsplit(")", 1)[1].strip().split()[0]
        if state in {"Z", "X"}:
            return False
    except (OSError, IndexError):
        pass
    return True


def _is_stale(row):
    if row["status"] != "running":
        return False
    # Process death is the recovery signal. No six-hour age cutoff: slow but live
    # Gemini/specialist runs must retain their exclusive queue claim.
    return not _pid_alive(row["pid"])


def claim_worker(pid, started_at, db_path=None):
    """Atomically claim the sole local queue slot across Workplace processes."""
    connection = _connect(db_path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT * FROM worker_state WHERE singleton=1"
        ).fetchone()
        if row and row["status"] == "running" and not _is_stale(row):
            connection.commit()
            return False, dict(row)

        connection.execute(
            """UPDATE worker_state
               SET status='running',started_at=?,finished_at=NULL,error=NULL,pid=?
               WHERE singleton=1""",
            (started_at, int(pid)),
        )
        connection.commit()
        return True, {
            "status": "running",
            "started_at": started_at,
            "finished_at": None,
            "error": None,
            "pid": int(pid),
        }
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def finish_worker(pid, status, finished_at, error=None, db_path=None):
    """Finish only a running lease still owned by this process."""
    connection = _connect(db_path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute(
            """UPDATE worker_state
               SET status=?,finished_at=?,error=?,pid=NULL
               WHERE singleton=1 AND status='running' AND pid=?""",
            (status, finished_at, error, int(pid)),
        )
        connection.commit()
        return cursor.rowcount == 1
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_worker_state(db_path=None):
    """Read state without taking a write lock on every dashboard refresh.

    If the owning process died, use a compare-and-update transaction to mark the
    abandoned lease interrupted. Existing SQLite state is retained and migrated
    in place by the table's CREATE/INSERT statements above.
    """
    connection = _connect(db_path)
    try:
        row = connection.execute(
            "SELECT * FROM worker_state WHERE singleton=1"
        ).fetchone()
        if row and _is_stale(row):
            connection.execute("BEGIN IMMEDIATE")
            current = connection.execute(
                "SELECT * FROM worker_state WHERE singleton=1"
            ).fetchone()
            if current and _is_stale(current):
                finished = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
                connection.execute(
                    """UPDATE worker_state
                       SET status='interrupted',finished_at=?,
                           error='Previous Workplace worker process exited before reporting completion.',
                           pid=NULL
                       WHERE singleton=1 AND status='running' AND pid=? AND started_at IS ?""",
                    (finished, current["pid"], current["started_at"]),
                )
            row = connection.execute(
                "SELECT * FROM worker_state WHERE singleton=1"
            ).fetchone()
            connection.commit()
        return dict(row) if row else {
            "status": "idle", "started_at": None, "finished_at": None,
            "error": None, "pid": None,
        }
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
