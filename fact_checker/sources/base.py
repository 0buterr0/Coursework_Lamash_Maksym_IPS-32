from __future__ import annotations

from abc import ABC, abstractmethod

from fact_checker.models import SourceArticle


class NewsSource(ABC):
    name: str

    @abstractmethod
    def search(self, claim: str, limit: int = 3) -> list[SourceArticle]:
        """Return articles that may mention the claim."""

