from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(slots=True)
class SourceArticle:
    source_name: str
    title: str
    url: str
    published_at: str | None = None
    snippet: str | None = None
    text: str | None = None
    relevance_score: float = 0.0
    semantic_relation: str = "unknown"
    semantic_reason: str = ""


@dataclass(slots=True)
class VerifiedFact:
    original_claim: str
    verdict: str
    verified_story: str
    confidence: float
    agreed_points: list[str] = field(default_factory=list)
    disputed_points: list[str] = field(default_factory=list)
    missing_context: list[str] = field(default_factory=list)
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
