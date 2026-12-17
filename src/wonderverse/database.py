"""Small persistent SQLite job and topic store."""
from __future__ import annotations
import sqlite3
from pathlib import Path
from datetime import datetime, timezone


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def initialize(self):
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS jobs (
              id INTEGER PRIMARY KEY AUTOINCREMENT, topic_id TEXT NOT NULL,
              format TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued',
              output_path TEXT, error TEXT, created_at TEXT NOT NULL,
              UNIQUE(topic_id, format)
            );
            CREATE TABLE IF NOT EXISTS published (
              id INTEGER PRIMARY KEY AUTOINCREMENT, video_id TEXT UNIQUE NOT NULL,
              topic_id TEXT NOT NULL, published_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS topic_feedback (
              topic_id TEXT PRIMARY KEY, score REAL NOT NULL, updated_at TEXT NOT NULL
            );
            """)

    def enqueue(self, topic_id, video_format):
        with self.connect() as db:
            db.execute("INSERT OR IGNORE INTO jobs(topic_id,format,status,created_at) VALUES(?,?,?,?)",
                       (topic_id, video_format, "queued", datetime.now(timezone.utc).isoformat()))
            row = db.execute("SELECT id,status FROM jobs WHERE topic_id=? AND format=?",
                             (topic_id, video_format)).fetchone()
            if row["status"] == "failed":
                db.execute("UPDATE jobs SET status='queued',error=NULL WHERE id=?", (row["id"],))
                return row["id"], True
            return row["id"], db.execute("SELECT changes()").fetchone()[0] == 1

    def get_job(self, job_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            return dict(row) if row else None

    def set_job(self, job_id, status, output_path=None, error=None):
        with self.connect() as db:
            db.execute("UPDATE jobs SET status=?,output_path=COALESCE(?,output_path),error=? WHERE id=?",
                       (status, output_path, error, job_id))

    def pending(self):
        with self.connect() as db:
            return [dict(row) for row in db.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY id")]

    def record_published(self, video_id, topic_id):
        with self.connect() as db:
            db.execute("INSERT OR IGNORE INTO published(video_id,topic_id,published_at) VALUES(?,?,?)",
                       (video_id, topic_id, datetime.now(timezone.utc).isoformat()))

    def recent_topic_ids(self, limit=30):
        with self.connect() as db:
            rows = db.execute(
                "SELECT topic_id FROM jobs WHERE status IN ('rendered','uploaded') ORDER BY id DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
            return {row["topic_id"].split(":")[0] for row in rows}
