"""Small SQLite repository for documents and their chunks."""

from __future__ import annotations

import hashlib
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.models import Chunk, DocumentRecord, ParsedDocument


class SQLiteStore:
    """Persist documents and chunks without an ORM or external service."""

    def __init__(self, database_path: str | Path = "data/memory_engine.db") -> None:
        self.database_path = Path(database_path).expanduser()
        if str(self.database_path) != ":memory:":
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(str(self.database_path))
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connect() as connection:
            fts_existed = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'chunks_fts'"
            ).fetchone() is not None
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    source_path TEXT NOT NULL UNIQUE,
                    file_type TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    chunk_size INTEGER NOT NULL,
                    chunk_overlap INTEGER NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS chunks (
                    chunk_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    document_version INTEGER NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    start_offset INTEGER NOT NULL,
                    end_offset INTEGER NOT NULL,
                    page_start INTEGER,
                    page_end INTEGER,
                    FOREIGN KEY(document_id) REFERENCES documents(document_id)
                        ON DELETE CASCADE,
                    UNIQUE(document_id, document_version, chunk_index)
                );

                CREATE INDEX IF NOT EXISTS idx_chunks_document
                    ON chunks(document_id, document_version);

                CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts
                    USING fts5(text, content = 'chunks', content_rowid = 'rowid');

                CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
                    INSERT INTO chunks_fts(rowid, text) VALUES (new.rowid, new.text);
                END;

                CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
                    INSERT INTO chunks_fts(chunks_fts, rowid, text)
                    VALUES ('delete', old.rowid, old.text);
                END;

                CREATE TRIGGER IF NOT EXISTS chunks_au AFTER UPDATE ON chunks BEGIN
                    INSERT INTO chunks_fts(chunks_fts, rowid, text)
                    VALUES ('delete', old.rowid, old.text);
                    INSERT INTO chunks_fts(rowid, text) VALUES (new.rowid, new.text);
                END;
                """
            )
            if not fts_existed:
                try:
                    connection.execute("INSERT INTO chunks_fts(chunks_fts) VALUES ('rebuild')")
                except sqlite3.OperationalError as exc:
                    raise RuntimeError(
                        "This Python SQLite build does not support FTS5."
                    ) from exc

    def save_document(
        self,
        parsed: ParsedDocument,
        chunks: list[Chunk],
        *,
        chunk_size: int,
        chunk_overlap: int,
    ) -> tuple[DocumentRecord, bool]:
        """Insert or update a document and atomically replace its chunks.

        The document version increments only when extracted content changes.
        Changing chunk settings rebuilds chunks without changing that version.
        Returns (record, changed).
        """
        document_id = hashlib.sha256(parsed.source_path.encode("utf-8")).hexdigest()[:24]

        with self._connect() as connection:
            existing = connection.execute(
                "SELECT * FROM documents WHERE source_path = ?",
                (parsed.source_path,),
            ).fetchone()

            if existing is None:
                version = 1
                connection.execute(
                    """
                    INSERT INTO documents (
                        document_id, title, source_path, file_type, content_hash,
                        version, chunk_size, chunk_overlap
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        document_id, parsed.title, parsed.source_path, parsed.file_type,
                        parsed.content_hash, version, chunk_size, chunk_overlap,
                    ),
                )
                changed = True
            else:
                content_changed = existing["content_hash"] != parsed.content_hash
                chunk_config_changed = (
                    existing["chunk_size"] != chunk_size
                    or existing["chunk_overlap"] != chunk_overlap
                )
                version = existing["version"] + 1 if content_changed else existing["version"]
                changed = content_changed or chunk_config_changed

                if changed:
                    connection.execute(
                        """
                        UPDATE documents
                        SET title = ?, file_type = ?, content_hash = ?, version = ?,
                            chunk_size = ?, chunk_overlap = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE document_id = ?
                        """,
                        (
                            parsed.title, parsed.file_type, parsed.content_hash, version,
                            chunk_size, chunk_overlap, document_id,
                        ),
                    )

            if changed:
                connection.execute("DELETE FROM chunks WHERE document_id = ?", (document_id,))
                connection.executemany(
                    """
                    INSERT INTO chunks (
                        chunk_id, document_id, document_version, chunk_index, text,
                        start_offset, end_offset, page_start, page_end
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            f"{document_id}:v{version}:c{chunk.chunk_index}",
                            document_id, version, chunk.chunk_index, chunk.text,
                            chunk.start_offset, chunk.end_offset, chunk.page_start, chunk.page_end,
                        )
                        for chunk in chunks
                    ],
                )

            row = connection.execute(
                "SELECT * FROM documents WHERE document_id = ?", (document_id,)
            ).fetchone()

        return self._to_record(row), changed

    def get_document(self, document_id: str) -> DocumentRecord | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM documents WHERE document_id = ?", (document_id,)
            ).fetchone()
        return self._to_record(row) if row else None

    def list_chunks(self, document_id: str | None = None) -> list[dict[str, object]]:
        query = """
            SELECT chunk_id, document_id, document_version, chunk_index, text,
                   start_offset, end_offset, page_start, page_end
            FROM chunks
        """
        parameters: tuple[object, ...] = ()
        if document_id is not None:
            query += " WHERE document_id = ?"
            parameters = (document_id,)
        query += " ORDER BY document_id, chunk_index"

        with self._connect() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [dict(row) for row in rows]

    def search_fts(self, match_query: str, limit: int) -> list[dict[str, object]]:
        """Return FTS5 matches ordered by BM25 relevance (lower is better)."""
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    c.chunk_id, c.document_id, c.document_version, c.chunk_index,
                    c.text, c.start_offset, c.end_offset, c.page_start, c.page_end,
                    d.title, d.source_path, bm25(chunks_fts) AS score
                FROM chunks_fts
                JOIN chunks AS c ON c.rowid = chunks_fts.rowid
                JOIN documents AS d ON d.document_id = c.document_id
                WHERE chunks_fts MATCH ?
                ORDER BY score ASC, c.document_id, c.chunk_index
                LIMIT ?
                """,
                (match_query, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def _to_record(row: sqlite3.Row) -> DocumentRecord:
        return DocumentRecord(
            document_id=row["document_id"],
            title=row["title"],
            source_path=row["source_path"],
            file_type=row["file_type"],
            content_hash=row["content_hash"],
            version=row["version"],
            chunk_size=row["chunk_size"],
            chunk_overlap=row["chunk_overlap"],
        )
