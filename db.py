import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(os.path.abspath(__file__)), "skips.db"))


@contextmanager
def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS skips (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT    NOT NULL,
                artist     TEXT    NOT NULL,
                song       TEXT    NOT NULL,
                tweet      TEXT    NOT NULL,
                tweet_id   TEXT,
                handle     TEXT,
                tone       TEXT    DEFAULT 'formal',
                streak     INTEGER DEFAULT 1,
                public     INTEGER DEFAULT 0,
                ts         TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        try:
            db.execute("ALTER TABLE skips ADD COLUMN tweet_id TEXT")
        except Exception:
            pass


def insert_skip(session_id, artist, song, tweet, tweet_id, handle, tone, streak, public):
    with _connect() as db:
        return db.execute(
            "INSERT INTO skips (session_id,artist,song,tweet,tweet_id,handle,tone,streak,public) VALUES (?,?,?,?,?,?,?,?,?)",
            (session_id, artist, song, tweet, tweet_id, handle, tone, streak, int(public)),
        ).lastrowid


def skip_on_cooldown(session_id, artist, song, minutes=60):
    with _connect() as db:
        return db.execute(
            "SELECT 1 FROM skips WHERE session_id=? AND artist=? AND song=? AND ts > datetime('now',?) LIMIT 1",
            (session_id, artist, song, f"-{minutes} minutes"),
        ).fetchone() is not None


def get_skip(skip_id, session_id):
    with _connect() as db:
        row = db.execute("SELECT * FROM skips WHERE id=? AND session_id=?", (skip_id, session_id)).fetchone()
        return dict(row) if row else None


def delete_skip(skip_id, session_id):
    with _connect() as db:
        db.execute("DELETE FROM skips WHERE id=? AND session_id=?", (skip_id, session_id))


def get_history(session_id):
    with _connect() as db:
        return [dict(r) for r in db.execute(
            "SELECT * FROM skips WHERE session_id=? ORDER BY ts DESC", (session_id,)
        ).fetchall()]


def get_stats(session_id):
    with _connect() as db:
        total = db.execute("SELECT COUNT(*) FROM skips WHERE session_id=?", (session_id,)).fetchone()[0]
        top = db.execute(
            "SELECT artist, COUNT(*) as n FROM skips WHERE session_id=? GROUP BY artist ORDER BY n DESC LIMIT 1",
            (session_id,),
        ).fetchone()
        return {"total": total, "top_artist": dict(top) if top else None}


def get_public_feed(limit=50):
    with _connect() as db:
        return [dict(r) for r in db.execute(
            "SELECT artist,song,tweet,handle,tone,streak,ts FROM skips WHERE public=1 ORDER BY ts DESC LIMIT ?",
            (limit,),
        ).fetchall()]
