import sqlite3
import os
from datetime import datetime
from pathlib import Path

DB_PATH = Path.home() / ".laptop-health" / "data.db"


def get_connection():
    DB_PATH.parent.mkdir(exist_ok=True)
    return sqlite3.connect(str(DB_PATH), check_same_thread=False)


def init_db():
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS file_events (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            path          TEXT NOT NULL,
            filename      TEXT NOT NULL,
            event_type    TEXT NOT NULL,
            timestamp     DATETIME NOT NULL,
            size_bytes    INTEGER,
            extension     TEXT,
            category      TEXT,
            recommendation TEXT,
            watch_dir     TEXT
        );

        CREATE TABLE IF NOT EXISTS storage_snapshots (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp    DATETIME NOT NULL,
            total_bytes  INTEGER,
            used_bytes   INTEGER,
            free_bytes   INTEGER,
            percent_used REAL
        );

        CREATE INDEX IF NOT EXISTS idx_file_events_ts
            ON file_events(timestamp);
        CREATE INDEX IF NOT EXISTS idx_storage_ts
            ON storage_snapshots(timestamp);
    """)
    conn.commit()
    conn.close()


def record_file_event(path, event_type, size_bytes, extension, category, recommendation, watch_dir):
    conn = get_connection()
    conn.execute(
        """INSERT INTO file_events
           (path, filename, event_type, timestamp, size_bytes, extension, category, recommendation, watch_dir)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (path, os.path.basename(path), event_type, datetime.now().isoformat(),
         size_bytes, extension, category, recommendation, watch_dir),
    )
    conn.commit()
    conn.close()


def record_storage_snapshot(total, used, free, percent):
    conn = get_connection()
    conn.execute(
        "INSERT INTO storage_snapshots (timestamp, total_bytes, used_bytes, free_bytes, percent_used) VALUES (?,?,?,?,?)",
        (datetime.now().isoformat(), total, used, free, percent),
    )
    conn.commit()
    conn.close()


def get_todays_files():
    conn = get_connection()
    today = datetime.now().date().isoformat()
    cur = conn.execute(
        """SELECT filename, path, event_type, timestamp, size_bytes, category, recommendation, watch_dir
           FROM file_events
           WHERE date(timestamp) = ? AND event_type = 'created'
           ORDER BY timestamp DESC""",
        (today,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_recent_files(days=7):
    conn = get_connection()
    cur = conn.execute(
        """SELECT date(timestamp) as day, COUNT(*) as count, SUM(size_bytes) as total_size
           FROM file_events
           WHERE event_type = 'created' AND date(timestamp) >= date('now', ? || ' days')
           GROUP BY day ORDER BY day""",
        (f"-{days}",),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_storage_history(days=30):
    conn = get_connection()
    cur = conn.execute(
        """SELECT timestamp, percent_used, free_bytes, used_bytes
           FROM storage_snapshots
           WHERE date(timestamp) >= date('now', ? || ' days')
           ORDER BY timestamp""",
        (f"-{days}",),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_latest_storage():
    conn = get_connection()
    cur = conn.execute(
        """SELECT total_bytes, used_bytes, free_bytes, percent_used, timestamp
           FROM storage_snapshots ORDER BY timestamp DESC LIMIT 1"""
    )
    row = cur.fetchone()
    conn.close()
    return row


def get_category_breakdown(days=7):
    conn = get_connection()
    cur = conn.execute(
        """SELECT category, COUNT(*) as count, SUM(size_bytes) as total_size
           FROM file_events
           WHERE event_type = 'created' AND date(timestamp) >= date('now', ? || ' days')
           GROUP BY category""",
        (f"-{days}",),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_deletable_files():
    conn = get_connection()
    cur = conn.execute(
        """SELECT filename, path, size_bytes, category, timestamp, watch_dir
           FROM file_events
           WHERE recommendation = 'delete' AND event_type = 'created'
             AND path NOT IN (SELECT path FROM file_events WHERE event_type = 'deleted')
           ORDER BY size_bytes DESC"""
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_all_events_today():
    conn = get_connection()
    today = datetime.now().date().isoformat()
    cur = conn.execute(
        """SELECT filename, event_type, timestamp, category
           FROM file_events WHERE date(timestamp) = ?
           ORDER BY timestamp DESC""",
        (today,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows
