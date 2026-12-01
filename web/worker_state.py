"""Cross-process shared state for the AION Workplace task dispatcher."""
from __future__ import annotations
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "workplace_worker_state.sqlite3"
STALE_AFTER = timedelta(hours=6)

def _db_path(db_path=None):
    return Path(db_path or os.getenv("AION_WORKPLACE_STATE_DB", str(DEFAULT_DB))).expanduser()

def _connect(db_path=None):
    path = _db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path), timeout=15, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=15000")
    # Serialize first-time schema creation as well as worker claims. Without this,
    # two freshly-started processes can race while creating the singleton row.
    connection.execute("BEGIN IMMEDIATE")
    try:
        connection.execute("""CREATE TABLE IF NOT EXISTS worker_state (singleton INTEGER PRIMARY KEY CHECK(singleton=1), status TEXT NOT NULL, started_at TEXT, finished_at TEXT, error TEXT, pid INTEGER)""")
        connection.execute("""INSERT OR IGNORE INTO worker_state (singleton,status,started_at,finished_at,error,pid) VALUES (1,'idle',NULL,NULL,NULL,NULL)""")
        connection.commit()
    except Exception:
        connection.rollback()
        connection.close()
        raise
    return connection

def _pid_alive(pid):
    if not pid:
        return False
    try:
        os.kill(int(pid), 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except (TypeError, ValueError, OSError):
        return False

def _is_stale(row):
    if row["status"] != "running":
        return False
    try:
        started = datetime.fromisoformat(row["started_at"])
        if started.tzinfo is None:
            started = started.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) - started.astimezone(timezone.utc) > STALE_AFTER:
            return True
    except (TypeError, ValueError):
        return True
    return not _pid_alive(row["pid"])

def claim_worker(pid, started_at, db_path=None):
    """Atomically claim the one local queue slot across Uvicorn processes."""
    connection = _connect(db_path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute("SELECT * FROM worker_state WHERE singleton=1").fetchone()
        if row and row["status"] == "running" and not _is_stale(row):
            connection.commit()
            return False, dict(row)
        connection.execute(
            "UPDATE worker_state SET status='running',started_at=?,finished_at=NULL,error=NULL,pid=? WHERE singleton=1",
            (started_at, int(pid)),
        )
        connection.commit()
        return True, {"status":"running","started_at":started_at,"finished_at":None,"error":None,"pid":int(pid)}
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

def finish_worker(pid, status, finished_at, error=None, db_path=None):
    """Finish only the run owned by this Uvicorn process."""
    connection = _connect(db_path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute(
            "UPDATE worker_state SET status=?,finished_at=?,error=?,pid=NULL WHERE singleton=1 AND status='running' AND pid=?",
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
    """Read shared state and recover a dead or over-age dispatcher lease."""
    connection = _connect(db_path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute("SELECT * FROM worker_state WHERE singleton=1").fetchone()
        if row and _is_stale(row):
            finished = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            connection.execute(
                "UPDATE worker_state SET status='interrupted',finished_at=?,error='Previous Workplace worker stopped before reporting completion.',pid=NULL WHERE singleton=1 AND status='running'",
                (finished,),
            )
            row = connection.execute("SELECT * FROM worker_state WHERE singleton=1").fetchone()
        connection.commit()
        return dict(row) if row else {"status":"idle","started_at":None,"finished_at":None,"error":None,"pid":None}
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
