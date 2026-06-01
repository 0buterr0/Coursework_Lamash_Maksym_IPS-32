from __future__ import annotations

import argparse
import json

from fact_checker.db import FactDatabase
from fact_checker.logging_config import setup_logging
from fact_checker.ollama_client import OllamaClient
from fact_checker.pipeline import FactCheckPipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Check a news claim against 15 sources.")
    parser.add_argument("claim", help="News claim or fact to verify")
    parser.add_argument("--db", default="facts.sqlite3", help="SQLite database path")
    parser.add_argument("--ollama-url", default="http://localhost:11434")
    parser.add_argument("--model", default="llama3.1")
    parser.add_argument("--per-source-limit", type=int, default=2)
    parser.add_argument("--debug", action="store_true", help="Print detailed progress logs")
    args = parser.parse_args()
    setup_logging(args.debug)

    pipeline = FactCheckPipeline(
        db=FactDatabase(args.db),
        ollama=OllamaClient(args.ollama_url, args.model),
        per_source_limit=args.per_source_limit,
    )
    fact_id, fact, articles = pipeline.run(args.claim)

    print(
        json.dumps(
            {
                "id": fact_id,
                "verdict": fact.verdict,
                "confidence": fact.confidence,
                "verified_story": fact.verified_story,
                "sources_used": [
                    {
                        "source": article.source_name,
                        "title": article.title,
                        "url": article.url,
                        "relevance_score": article.relevance_score,
                    }
                    for article in articles
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
