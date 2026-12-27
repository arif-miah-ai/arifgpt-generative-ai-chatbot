import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from app.core.errors import not_found, conflict

def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

class Store:
    def __init__(self, path: Path):
        self.path = Path(path)

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(self.path, timeout=5)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS sessions(
                    id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                    revision INTEGER NOT NULL DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS idx_owner_sessions ON sessions(owner, updated_at);
                CREATE TABLE IF NOT EXISTS messages(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                    role TEXT NOT NULL CHECK(role IN ('user','assistant')),
                    content TEXT NOT NULL, created_at TEXT NOT NULL, model TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_session_messages ON messages(session_id, id);
            """)

    def check(self):
        with self.connection() as conn:
            conn.execute("SELECT id FROM sessions LIMIT 1").fetchall()

    @staticmethod
    def _get(conn, owner, session_id):
        row = conn.execute("SELECT * FROM sessions WHERE owner=? AND id=?", (owner, session_id)).fetchone()
        if row is None:
            raise not_found()
        return row

    @staticmethod
    def _public(row):
        return {k: row[k] for k in ("id", "title", "created_at", "updated_at")}

    def create(self, owner, title):
        sid, timestamp = str(uuid4()), now()
        with self.connection() as conn:
            conn.execute("INSERT INTO sessions(id,owner,title,created_at,updated_at) VALUES(?,?,?,?,?)",
                         (sid, owner, title, timestamp, timestamp))
            return self._public(self._get(conn, owner, sid))

    def list(self, owner):
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM sessions WHERE owner=? ORDER BY updated_at DESC, id DESC LIMIT 200", (owner,))
            return [self._public(r) for r in rows]

    def rename(self, owner, sid, title):
        with self.connection() as conn:
            self._get(conn, owner, sid)
            conn.execute("UPDATE sessions SET title=?, updated_at=? WHERE id=? AND owner=?", (title, now(), sid, owner))
            return self._public(self._get(conn, owner, sid))

    def delete(self, owner, sid):
        with self.connection() as conn:
            result = conn.execute("DELETE FROM sessions WHERE id=? AND owner=?", (sid, owner))
            if result.rowcount != 1: raise not_found()

    def clear(self, owner, sid):
        with self.connection() as conn:
            result = conn.execute("UPDATE sessions SET revision=revision+1, updated_at=? WHERE id=? AND owner=?", (now(), sid, owner))
            if result.rowcount != 1: raise not_found()
            conn.execute("DELETE FROM messages WHERE session_id=?", (sid,))

    def history(self, owner, sid, limit=200):
        with self.connection() as conn:
            conn.execute("BEGIN")
            self._get(conn, owner, sid)
            rows = conn.execute("""SELECT role,content,created_at,model FROM
                (SELECT * FROM messages WHERE session_id=? ORDER BY id DESC LIMIT ?)
                ORDER BY id ASC""", (sid, limit)).fetchall()
            return [dict(r) for r in rows]

    def snapshot(self, owner, sid, prior_turns):
        with self.connection() as conn:
            conn.execute("BEGIN")
            revision = self._get(conn, owner, sid)["revision"]
            rows = conn.execute("""SELECT role,content FROM
                (SELECT * FROM messages WHERE session_id=? ORDER BY id DESC LIMIT ?)
                ORDER BY id ASC""", (sid, 2*prior_turns)).fetchall()
            return revision, [dict(r) for r in rows]

    def append_turn(self, owner, sid, revision, user, assistant, model):
        timestamp = now()
        with self.connection() as conn:
            # Compare-and-swap prevents lost updates if another request clears or
            # adds a turn while this request waits for the model.
            changed = conn.execute("""
                UPDATE sessions SET revision=revision+1, updated_at=?,
                title=CASE WHEN revision=0 AND title='New conversation' THEN ? ELSE title END
                WHERE id=? AND owner=? AND revision=?
            """, (timestamp, user[:60], sid, owner, revision))
            if changed.rowcount != 1:
                raise conflict()
            conn.executemany("INSERT INTO messages(session_id,role,content,created_at,model) VALUES(?,?,?,?,?)",
                [(sid,"user",user,timestamp,None),(sid,"assistant",assistant,timestamp,model)])
