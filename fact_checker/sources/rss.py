from __future__ import annotations

import logging
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

from fact_checker.models import SourceArticle
from fact_checker.sources.base import NewsSource
from fact_checker.text import (
    build_search_queries,
    compact_text,
    is_relevant_match,
    keyword_score,
)


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
    )
}


logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class RssConfig:
    name: str
    feed_url: str
    domain: str
    article_selectors: tuple[str, ...] = ("article", "main", "body")


class RssNewsSource(NewsSource):
    def __init__(self, config: RssConfig) -> None:
        self.config = config
        self.name = config.name

    def search(self, claim: str, limit: int = 3) -> list[SourceArticle]:
        logger.debug("%s: loading feed %s", self.name, self.config.feed_url)
        feed_articles = self._load_feed()
        search_articles = self._search_google_news(claim)
        candidates = self._dedupe_articles([*feed_articles, *search_articles])
        logger.debug(
            "%s: loaded %s feed item(s), %s search item(s)",
            self.name,
            len(feed_articles),
            len(search_articles),
        )
        scored = []
        for article in candidates:
            haystack = " ".join(
                part
                for part in [article.title, article.snippet or ""]
                if part
            )
            article.relevance_score = keyword_score(claim, haystack)
            scored.append(article)

        best = [
            article
            for article in sorted(
                scored,
                key=lambda item: item.relevance_score,
                reverse=True,
            )
            if is_relevant_match(claim, f"{article.title} {article.snippet or ''}")
        ][:limit]

        for article in best:
            logger.debug(
                "%s: loading article text score=%.2f url=%s",
                self.name,
                article.relevance_score,
                article.url,
            )
            article.text = self._load_article_text(article.url)
            logger.debug(
                "%s: article text chars=%s title=%s",
                self.name,
                len(article.text or ""),
                article.title,
            )

        return best

    def _search_google_news(self, claim: str) -> list[SourceArticle]:
        articles: list[SourceArticle] = []
        for query in build_search_queries(claim):
            search_url = (
                "https://news.google.com/rss/search?q="
                f"{quote_plus(query + ' site:' + self.config.domain)}&hl=en-US&gl=US&ceid=US:en"
            )
            logger.debug("%s: google news search %s", self.name, query)
            try:
                response = requests.get(search_url, headers=HEADERS, timeout=15)
                response.raise_for_status()
                articles.extend(self._parse_feed_xml(response.content))
            except (requests.RequestException, ET.ParseError) as exc:
                logger.debug("%s: google news search failed: %s", self.name, exc)
        return articles

    def _dedupe_articles(self, articles: list[SourceArticle]) -> list[SourceArticle]:
        deduped: list[SourceArticle] = []
        seen = set()
        for article in articles:
            key = article.url or f"{article.source_name}:{article.title}"
            if key in seen:
                continue
            seen.add(key)
            deduped.append(article)
        return deduped

    def _load_feed(self) -> list[SourceArticle]:
        response = requests.get(
            self.config.feed_url,
            headers=HEADERS,
            timeout=15,
        )
        response.raise_for_status()
        try:
            return self._parse_feed_xml(response.content)
        except ET.ParseError:
            return self._parse_feed_html(response.content)

    def _parse_feed_xml(self, content: bytes) -> list[SourceArticle]:
        root = ET.fromstring(content)
        articles: list[SourceArticle] = []
        for item in root.findall(".//item"):
            title = _xml_text(item, "title")
            url = _xml_text(item, "link")
            snippet = _xml_text(item, "description")
            published_at = _xml_text(item, "pubDate")
            if title and url:
                articles.append(
                    SourceArticle(
                        source_name=self.name,
                        title=title,
                        url=url,
                        published_at=published_at,
                        snippet=_clean_html(snippet),
                    )
                )

        if articles:
            return articles

        ns = {"atom": "http://www.w3.org/2005/Atom"}
        for entry in root.findall(".//atom:entry", ns):
            title = _xml_text(entry, "atom:title", ns)
            link = entry.find("atom:link", ns)
            url = link.attrib.get("href") if link is not None else None
            snippet = _xml_text(entry, "atom:summary", ns)
            published_at = _xml_text(entry, "atom:updated", ns)
            if title and url:
                articles.append(
                    SourceArticle(
                        source_name=self.name,
                        title=title,
                        url=url,
                        published_at=published_at,
                        snippet=_clean_html(snippet),
                    )
                )

        return articles

    def _parse_feed_html(self, content: bytes) -> list[SourceArticle]:
        soup = BeautifulSoup(content, "html.parser")
        articles: list[SourceArticle] = []
        for item in soup.find_all("item"):
            title = _tag_text(item, "title")
            url = _tag_text(item, "link")
            snippet = _tag_text(item, "description")
            published_at = _tag_text(item, "pubdate")
            if title and url:
                articles.append(
                    SourceArticle(
                        source_name=self.name,
                        title=title,
                        url=url,
                        published_at=published_at,
                        snippet=_clean_html(snippet),
                    )
                )

        if articles:
            return articles

        for entry in soup.find_all("entry"):
            title = _tag_text(entry, "title")
            link = entry.find("link")
            url = link.get("href") if link else None
            snippet = _tag_text(entry, "summary")
            published_at = _tag_text(entry, "updated")
            if title and url:
                articles.append(
                    SourceArticle(
                        source_name=self.name,
                        title=title,
                        url=url,
                        published_at=published_at,
                        snippet=_clean_html(snippet),
                    )
                )

        return articles

    def _load_article_text(self, url: str) -> str:
        try:
            response = requests.get(url, headers=HEADERS, timeout=20)
            response.raise_for_status()
        except requests.RequestException:
            logger.debug("%s: article text request failed for %s", self.name, url)
            return ""

        soup = BeautifulSoup(response.text, "html.parser")

        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        chunks: list[str] = []
        for selector in self.config.article_selectors:
            node = soup.select_one(selector)
            if node:
                paragraphs = [p.get_text(" ", strip=True) for p in node.find_all("p")]
                chunks = [paragraph for paragraph in paragraphs if len(paragraph) > 40]
                if chunks:
                    break

        if not chunks:
            chunks = [
                paragraph.get_text(" ", strip=True)
                for paragraph in soup.find_all("p")
                if len(paragraph.get_text(" ", strip=True)) > 40
            ]

        return compact_text(" ".join(chunks))


def _xml_text(
    node: ET.Element,
    tag: str,
    namespace: dict[str, str] | None = None,
) -> str | None:
    child = node.find(tag, namespace or {})
    if child is None or child.text is None:
        return None
    return _strip_cdata(child.text)


def _tag_text(node: BeautifulSoup, tag: str) -> str | None:
    child = node.find(tag)
    if child is None:
        return None
    text = child.get_text(" ", strip=True)
    if text:
        return _strip_cdata(text)

    sibling = child.next_sibling
    if isinstance(sibling, str):
        return _strip_cdata(sibling.strip())
    return None


def _clean_html(value: str | None) -> str | None:
    if not value:
        return None
    return BeautifulSoup(value, "html.parser").get_text(" ", strip=True)


def _strip_cdata(value: str | None) -> str | None:
    if value is None:
        return None
    return re.sub(r"^<!\[CDATA\[(.*)\]\]>$", r"\1", value.strip(), flags=re.DOTALL)
