from __future__ import annotations

import json
import mimetypes
import argparse
import logging
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from fact_checker.db import FactDatabase
from fact_checker.logging_config import setup_logging
from fact_checker.ollama_client import OllamaClient
from fact_checker.pipeline import FactCheckPipeline


ROOT = Path(__file__).parent
STATIC_DIR = ROOT / "web"
logger = logging.getLogger(__name__)


class FactCheckHandler(BaseHTTPRequestHandler):
    server_version = "FactCheckHTTP/0.1"

    def do_GET(self) -> None:
        if self.path == "/":
            self._serve_file(STATIC_DIR / "index.html")
            return

        if self.path.startswith("/web/"):
            requested = STATIC_DIR / unquote(self.path.removeprefix("/web/"))
            self._serve_file(requested)
            return

        self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if self.path != "/api/check":
            self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return

        logger.info("POST %s received from browser", self.path)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
            claim = str(payload.get("claim", "")).strip()
            model = str(payload.get("model", "llama3.1")).strip() or "llama3.1"
            per_source_limit = int(payload.get("per_source_limit", 1))
        except (ValueError, json.JSONDecodeError):
            self._json({"error": "Invalid request body"}, HTTPStatus.BAD_REQUEST)
            return

        if not claim:
            self._json({"error": "Claim is required"}, HTTPStatus.BAD_REQUEST)
            return

        try:
            logger.info(
                "GUI request: claim=%r model=%s per_source_limit=%s",
                claim,
                model,
                per_source_limit,
            )
            pipeline = FactCheckPipeline(
                db=FactDatabase(ROOT / "facts.sqlite3"),
                ollama=OllamaClient(model=model),
                per_source_limit=per_source_limit,
            )
            fact_id, fact, articles = pipeline.run(claim)
        except Exception as exc:
            logger.exception("GUI fact check failed")
            self._json(
                {
                    "error": str(exc),
                    "hint": "Check that Ollama is running on http://localhost:11434 and the selected model is installed.",
                },
                HTTPStatus.INTERNAL_SERVER_ERROR,
            )
            return

        self._json(
            {
                "id": fact_id,
                "original_claim": fact.original_claim,
                "verdict": fact.verdict,
                "verified_story": fact.verified_story,
                "confidence": fact.confidence,
                "agreed_points": fact.agreed_points,
                "disputed_points": fact.disputed_points,
                "missing_context": fact.missing_context,
                "sources_used": [
                    {
                        "source": article.source_name,
                        "title": article.title,
                        "url": article.url,
                        "published_at": article.published_at,
                        "relevance_score": article.relevance_score,
                        "semantic_relation": article.semantic_relation,
                        "semantic_reason": article.semantic_reason,
                        "has_text": bool(article.text),
                    }
                    for article in articles
                ],
            }
        )

    def _serve_file(self, path: Path) -> None:
        try:
            resolved = path.resolve()
            static_root = STATIC_DIR.resolve()
            if not resolved.is_file() or static_root not in resolved.parents:
                self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
                return

            content = resolved.read_bytes()
            content_type = mimetypes.guess_type(resolved.name)[0] or "application/octet-stream"
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except OSError as exc:
            self._json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def _json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        logger.info("HTTP %s - %s", self.address_string(), format % args)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the browser GUI.")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--debug", action="store_true", help="Print detailed progress logs")
    args = parser.parse_args()
    setup_logging(True)

    server = ThreadingHTTPServer((args.host, args.port), FactCheckHandler)
    logger.info("Fact checker GUI: http://%s:%s", args.host, args.port)
    logger.info("Paste a claim in the browser. Every pipeline step will print here.")
    server.serve_forever()


if __name__ == "__main__":
    main()
