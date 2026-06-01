from __future__ import annotations

import json
import logging
import sqlite3
from pathlib import Path

from fact_checker.models import SourceArticle, VerifiedFact


logger = logging.getLogger(__name__)


class FactDatabase:
    def __init__(self, path: str | Path = "facts.sqlite3") -> None:
        self.path = Path(path)
        self._ensure_schema()

    def save(self, fact: VerifiedFact, articles: list[SourceArticle]) -> int:
        logger.debug("Saving fact into SQLite database: %s", self.path)
        with sqlite3.connect(self.path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO checked_facts (
                    original_claim,
                    verdict,
                    verified_story,
                    confidence,
                    agreed_points,
                    disputed_points,
                    missing_context,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    fact.original_claim,
                    fact.verdict,
                    fact.verified_story,
                    fact.confidence,
                    json.dumps(fact.agreed_points, ensure_ascii=False),
                    json.dumps(fact.disputed_points, ensure_ascii=False),
                    json.dumps(fact.missing_context, ensure_ascii=False),
                    fact.created_at,
                ),
            )
            fact_id = int(cursor.lastrowid)
            conn.executemany(
                """
                INSERT INTO source_reports (
                    fact_id,
                    source_name,
                    title,
                    url,
                    published_at,
                    snippet,
                    text,
                    relevance_score
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        fact_id,
                        article.source_name,
                        article.title,
                        article.url,
                        article.published_at,
                        article.snippet,
                        article.text,
                        article.relevance_score,
                    )
                    for article in articles
                ],
            )
            return fact_id

    def _ensure_schema(self) -> None:
        with sqlite3.connect(self.path) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS checked_facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    original_claim TEXT NOT NULL,
                    verdict TEXT NOT NULL,
                    verified_story TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    agreed_points TEXT NOT NULL,
                    disputed_points TEXT NOT NULL,
                    missing_context TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS source_reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fact_id INTEGER NOT NULL,
                    source_name TEXT NOT NULL,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL,
                    published_at TEXT,
                    snippet TEXT,
                    text TEXT,
                    relevance_score REAL NOT NULL,
                    FOREIGN KEY (fact_id) REFERENCES checked_facts(id)
                );
                """
            )
