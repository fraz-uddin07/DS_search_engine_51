from __future__ import annotations

import math
import sqlite3
from collections import Counter
from pathlib import Path

from .preprocessing import tokenize


class SQLiteInvertedIndex:
    """A compact positional-free inverted index persisted in SQLite."""

    def __init__(self, database_path: str | Path):
        self.database_path = str(database_path)
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    text TEXT NOT NULL,
                    length INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS postings (
                    term TEXT NOT NULL,
                    doc_id TEXT NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE,
                    term_frequency INTEGER NOT NULL,
                    PRIMARY KEY (term, doc_id)
                );
                CREATE INDEX IF NOT EXISTS postings_by_document ON postings(doc_id);
                """
            )

    def index_documents(self, documents: list[tuple[str, str]]) -> int:
        """Insert or replace documents and their term-frequency postings."""
        with self._connect() as connection:
            for doc_id, text in documents:
                terms = tokenize(text)
                connection.execute(
                    "INSERT OR REPLACE INTO documents(doc_id, text, length) VALUES (?, ?, ?)",
                    (doc_id, text, len(terms)),
                )
                # Replacing a parent row cascades removal of its previous postings.
                frequencies = Counter(terms)
                connection.executemany(
                    "INSERT INTO postings(term, doc_id, term_frequency) VALUES (?, ?, ?)",
                    [(term, doc_id, frequency) for term, frequency in frequencies.items()],
                )
        return len(documents)

    def search(self, query: str, top_k: int = 10) -> list[dict[str, str | float]]:
        """Rank matching documents with BM25 (k1=1.5, b=0.75)."""
        terms = list(dict.fromkeys(tokenize(query)))
        if not terms or top_k <= 0:
            return []

        with self._connect() as connection:
            count = connection.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            if count == 0:
                return []
            average_length = connection.execute(
                "SELECT AVG(length) FROM documents"
            ).fetchone()[0] or 0.0
            candidates: dict[str, dict[str, str | float]] = {}

            for term in terms:
                stats = connection.execute(
                    "SELECT COUNT(*) AS df FROM postings WHERE term = ?", (term,)
                ).fetchone()
                document_frequency = stats["df"]
                if not document_frequency:
                    continue
                inverse_frequency = math.log(
                    1.0 + (count - document_frequency + 0.5) / (document_frequency + 0.5)
                )
                rows = connection.execute(
                    """SELECT d.doc_id, d.text, d.length, p.term_frequency
                       FROM postings p JOIN documents d ON d.doc_id = p.doc_id
                       WHERE p.term = ?""",
                    (term,),
                )
                for row in rows:
                    length_norm = 1.5 * (
                        1.0 - 0.75 + 0.75 * row["length"] / (average_length or 1.0)
                    )
                    tf = row["term_frequency"]
                    score = inverse_frequency * (tf * (1.5 + 1.0)) / (tf + length_norm)
                    result = candidates.setdefault(
                        row["doc_id"],
                        {"document_id": row["doc_id"], "text": row["text"], "score": 0.0},
                    )
                    result["score"] = float(result["score"]) + score

        ranked = sorted(candidates.values(), key=lambda item: (-float(item["score"]), str(item["document_id"])))
        return ranked[:top_k]
