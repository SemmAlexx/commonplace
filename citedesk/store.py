from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import secrets
import sqlite3


def now():
    return datetime.now(timezone.utc).isoformat()


def identifier(prefix):
    return prefix + "_" + secrets.token_hex(12)


class Conflict(ValueError):
    pass


class Store:
    def __init__(self, directory):
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.path = directory / "workspace.sqlite3"
        with self.connect() as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS documents(
                    id TEXT PRIMARY KEY, name TEXT NOT NULL, sha256 TEXT UNIQUE NOT NULL,
                    bytes INTEGER NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL,
                    pages INTEGER NOT NULL DEFAULT 0, chunks INTEGER NOT NULL DEFAULT 0,
                    error TEXT, extension TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS chunks(
                    id INTEGER PRIMARY KEY, document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                    page INTEGER NOT NULL, text TEXT NOT NULL, vector BLOB NOT NULL);
                CREATE VIRTUAL TABLE IF NOT EXISTS chunk_search USING fts5(text, chunk_id UNINDEXED, tokenize='unicode61');
                CREATE TABLE IF NOT EXISTS conversations(
                    id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS messages(
                    id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                    question TEXT NOT NULL, scope TEXT NOT NULL, mode TEXT NOT NULL,
                    status TEXT NOT NULL, answer TEXT, sources TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL, error TEXT, metrics TEXT NOT NULL DEFAULT '{}');
            """)
        self.path.chmod(0o600)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def documents(self):
        with self.connect() as db:
            return [dict(row) for row in db.execute("SELECT * FROM documents ORDER BY created_at DESC")]

    def document(self, document_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM documents WHERE id=?", (document_id,)).fetchone()
            return dict(row) if row else None

    def add_document(self, name, data, maximum):
        digest = hashlib.sha256(data).hexdigest()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute("SELECT * FROM documents WHERE sha256=?", (digest,)).fetchone()
            if previous:
                return dict(previous), True
            if db.execute("SELECT count(*) FROM documents").fetchone()[0] >= maximum:
                raise Conflict("This local workspace accepts at most 25 documents.")
            document_id = identifier("doc")
            extension = name.rsplit(".", 1)[-1].lower()
            db.execute("INSERT INTO documents(id,name,sha256,bytes,status,created_at,extension) VALUES(?,?,?,?,'queued',?,?)", (document_id, name, digest, len(data), now(), extension))
            directory = self.directory / "uploads"
            directory.mkdir(exist_ok=True, mode=0o700)
            path = directory / document_id
            try:
                with path.open("xb") as output:
                    output.write(data)
                path.chmod(0o600)
            except Exception:
                path.unlink(missing_ok=True)
                raise
        return self.document(document_id), False

    def set_document_status(self, document_id, status, error=None):
        with self.connect() as db:
            db.execute("UPDATE documents SET status=?,error=? WHERE id=?", (status, error, document_id))

    def indexed(self, document_id, pages, chunks, vectors):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM documents WHERE id=?", (document_id,)).fetchone():
                return
            for chunk, vector in zip(chunks, vectors, strict=True):
                cursor = db.execute("INSERT INTO chunks(document_id,page,text,vector) VALUES(?,?,?,?)", (document_id, chunk["page"], chunk["text"], vector))
                db.execute("INSERT INTO chunk_search(text,chunk_id) VALUES(?,?)", (chunk["text"], cursor.lastrowid))
            db.execute("UPDATE documents SET status='ready',pages=?,chunks=?,error=NULL WHERE id=?", (len(pages), len(chunks), document_id))

    def delete_document(self, document_id):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            affected = set()
            for row in db.execute("SELECT conversation_id,scope FROM messages"):
                if document_id in json.loads(row["scope"]):
                    affected.add(row["conversation_id"])
            for conversation in affected:
                db.execute("DELETE FROM conversations WHERE id=?", (conversation,))
            db.execute("DELETE FROM chunk_search WHERE chunk_id IN (SELECT id FROM chunks WHERE document_id=?)", (document_id,))
            db.execute("DELETE FROM documents WHERE id=?", (document_id,))
        (self.directory / "uploads" / document_id).unlink(missing_ok=True)
        return list(affected)

    def chunks(self, scope):
        placeholders = ",".join("?" for _ in scope)
        with self.connect() as db:
            return [dict(row) for row in db.execute(f"SELECT c.*,d.name FROM chunks c JOIN documents d ON d.id=c.document_id WHERE d.status='ready' AND c.document_id IN ({placeholders}) ORDER BY c.id", scope)]

    def lexical(self, expression, scope):
        placeholders = ",".join("?" for _ in scope)
        with self.connect() as db:
            return [row[0] for row in db.execute(f"SELECT c.id FROM chunk_search s JOIN chunks c ON c.id=s.chunk_id WHERE chunk_search MATCH ? AND c.document_id IN ({placeholders}) ORDER BY bm25(chunk_search) LIMIT 20", [expression, *scope])]

    def conversations(self):
        with self.connect() as db:
            return [dict(row) for row in db.execute("SELECT c.*,count(m.id) AS turns FROM conversations c LEFT JOIN messages m ON m.conversation_id=c.id GROUP BY c.id ORDER BY c.updated_at DESC LIMIT 40")]

    def conversation(self, conversation_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM conversations WHERE id=?", (conversation_id,)).fetchone()
            if not row:
                return None
            return dict(row) | {"messages": [self.message_row(value) for value in db.execute("SELECT * FROM messages WHERE conversation_id=? ORDER BY created_at", (conversation_id,))]}

    @staticmethod
    def message_row(row):
        value = dict(row)
        for key in ["scope", "sources", "metrics"]:
            value[key] = json.loads(value[key])
        return value

    def message(self, message_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM messages WHERE id=?", (message_id,)).fetchone()
            return self.message_row(row) if row else None

    def enqueue_question(self, question, scope, mode, conversation_id=None):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT count(*) FROM messages WHERE status IN ('queued','answering')").fetchone()[0] >= 3:
                raise Conflict("The local answer queue is full. Wait for an answer to finish.")
            known = {r[0] for r in db.execute("SELECT id FROM documents WHERE status='ready'")}
            if not scope or not set(scope).issubset(known):
                raise Conflict("Select at least one indexed document. Refresh the library if a source changed.")
            if conversation_id and not db.execute("SELECT 1 FROM conversations WHERE id=?", (conversation_id,)).fetchone():
                raise Conflict("This conversation no longer exists.")
            stamp = now()
            if not conversation_id:
                conversation_id = identifier("chat")
                db.execute("INSERT INTO conversations VALUES(?,?,?,?)", (conversation_id, question[:65], stamp, stamp))
            message_id = identifier("msg")
            db.execute("INSERT INTO messages(id,conversation_id,question,scope,mode,status,created_at) VALUES(?,?,?,?,?,'queued',?)", (message_id, conversation_id, question, json.dumps(scope), mode, stamp))
            db.execute("UPDATE conversations SET updated_at=? WHERE id=?", (stamp, conversation_id))
        return self.message(message_id)

    def finish(self, message_id, status, answer=None, sources=None, error=None, metrics=None):
        with self.connect() as db:
            db.execute("UPDATE messages SET status=?,answer=?,sources=?,error=?,metrics=? WHERE id=? AND status IN ('queued','answering')", (status, answer, json.dumps(sources or []), error, json.dumps(metrics or {}), message_id))

    def start_message(self, message_id):
        with self.connect() as db:
            return db.execute("UPDATE messages SET status='answering' WHERE id=? AND status='queued'", (message_id,)).rowcount == 1

    def cancel(self, message_id):
        with self.connect() as db:
            db.execute("UPDATE messages SET status='cancelled',error='Cancelled. No generated answer was saved.' WHERE id=? AND status IN ('queued','answering')", (message_id,))

    def delete_conversation(self, conversation_id):
        with self.connect() as db:
            db.execute("DELETE FROM conversations WHERE id=?", (conversation_id,))

    def recover(self):
        with self.connect() as db:
            db.execute("UPDATE documents SET status='error',error='Indexing was interrupted. Remove and re-upload this document.' WHERE status IN ('queued','indexing')")
            db.execute("UPDATE messages SET status='interrupted',error='The server stopped before this answer finished. It was not replayed.' WHERE status IN ('queued','answering')")
