from __future__ import annotations

import re
from collections import Counter


STOP_WORDS = {
    "about",
    "after",
    "and",
    "are",
    "been",
    "but",
    "can",
    "did",
    "does",
    "had",
    "for",
    "from",
    "has",
    "have",
    "how",
    "into",
    "is",
    "it",
    "not",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "was",
    "were",
    "with",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
}


CLAIM_EXPANSIONS = {
    "dead": {"dead", "death", "died", "dies", "killed", "killing", "alive", "rumor", "rumour", "hoax", "false", "denies", "denied"},
    "died": {"dead", "death", "died", "dies", "killed", "killing", "alive", "rumor", "rumour", "hoax", "false", "denies", "denied"},
    "death": {"dead", "death", "died", "dies", "killed", "killing", "alive", "rumor", "rumour", "hoax", "false", "denies", "denied"},
    "killed": {"dead", "death", "died", "dies", "killed", "killing", "alive", "rumor", "rumour", "hoax", "false", "denies", "denied"},
    "killing": {"dead", "death", "died", "dies", "killed", "killing", "alive", "rumor", "rumour", "hoax", "false", "denies", "denied"},
}

RELATED_PERSON_WORDS = (
    "aide",
    "aides",
    "ally",
    "allies",
    "chef",
    "chefs",
    "critic",
    "critics",
    "foe",
    "foes",
    "minister",
    "ministers",
    "opponent",
    "opponents",
    "opposition",
    "rival",
    "rivals",
    "supporter",
    "supporters",
)

ALIVE_ACTIVITY_WORDS = {
    "appears",
    "appeared",
    "attends",
    "attended",
    "chairs",
    "chaired",
    "holds",
    "held",
    "meets",
    "met",
    "speaks",
    "spoke",
    "talks",
    "talked",
    "visits",
    "visited",
}


def tokenize(text: str) -> list[str]:
    return [
        token.lower()
        for token in re.findall(r"\w{3,}", text, flags=re.UNICODE)
        if token.lower() not in STOP_WORDS
    ]


def expanded_tokens(text: str) -> set[str]:
    tokens = set(tokenize(text))
    expanded = set(tokens)
    for token in tokens:
        expanded.update(CLAIM_EXPANSIONS.get(token, set()))
    return expanded


def keyword_score(query: str, candidate: str) -> float:
    query_tokens = Counter(expanded_tokens(query))
    candidate_tokens = Counter(expanded_tokens(candidate))
    if not query_tokens or not candidate_tokens:
        return 0.0

    overlap = sum(min(count, candidate_tokens[token]) for token, count in query_tokens.items())
    return overlap / max(sum(query_tokens.values()), 1)


def is_relevant_match(query: str, candidate: str) -> bool:
    return classify_semantic_relation(query, candidate) != "unrelated"


def is_death_claim_text(query: str) -> bool:
    return _is_death_claim(set(tokenize(query)))


def classify_semantic_relation(query: str, candidate: str) -> str:
    query_tokens = set(tokenize(query))
    candidate_tokens = expanded_tokens(candidate)
    if not query_tokens or not candidate_tokens:
        return "unrelated"

    if _is_death_claim(query_tokens):
        return _classify_death_claim(query, candidate)

    expanded_query_tokens = expanded_tokens(query)
    score = len(expanded_query_tokens & candidate_tokens) / len(expanded_query_tokens)
    direct_score = len(query_tokens & candidate_tokens) / len(query_tokens)

    if _has_subject_and_event_match(query_tokens, candidate_tokens):
        return "context"

    if len(query_tokens) <= 2:
        return "context" if direct_score >= 1.0 else "unrelated"
    if len(query_tokens) <= 4:
        return "context" if direct_score >= 0.75 or score >= 0.55 else "unrelated"
    return "context" if direct_score >= 0.5 or score >= 0.45 else "unrelated"


def build_search_queries(claim: str) -> list[str]:
    tokens = tokenize(claim)
    queries = [claim]
    if not tokens:
        return queries

    main_subject = tokens[0]
    if {"dead", "died", "death", "killed", "killing"} & set(tokens):
        queries.extend(
            [
                f'"{main_subject} is dead"',
                f'"{main_subject} dead"',
                f'"{main_subject} died"',
                f'"{main_subject} death"',
                f'"{main_subject} death rumors"',
                f'"{main_subject} death hoax"',
                f'"is {main_subject} alive"',
                f"{main_subject} latest appearance",
                f"{main_subject} meets",
                f"{main_subject} says",
            ]
        )
    else:
        queries.append(" ".join(tokens[:5]))

    deduped: list[str] = []
    seen = set()
    for query in queries:
        normalized = query.lower()
        if normalized not in seen:
            seen.add(normalized)
            deduped.append(query)
    return deduped[:8]


def _has_subject_and_event_match(query_tokens: set[str], candidate_tokens: set[str]) -> bool:
    event_tokens = set().union(*(CLAIM_EXPANSIONS.get(token, set()) for token in query_tokens))
    subject_tokens = query_tokens - set(CLAIM_EXPANSIONS) - event_tokens
    if not subject_tokens or not event_tokens:
        return False
    return bool(subject_tokens & candidate_tokens) and bool(event_tokens & candidate_tokens)


def _is_death_claim(query_tokens: set[str]) -> bool:
    return bool({"dead", "died", "death", "killed", "killing"} & query_tokens)


def _matches_death_claim(query: str, candidate: str) -> bool:
    return _classify_death_claim(query, candidate) != "unrelated"


def _classify_death_claim(query: str, candidate: str) -> str:
    subject = _death_claim_subject(query)
    if not subject:
        return "unrelated"

    text = re.sub(r"\s+", " ", candidate.lower())
    subject_pattern = re.escape(subject)
    if _is_related_person_death(text, subject_pattern):
        return "unrelated"

    support_patterns = [
        rf"\b{subject_pattern}\s+(is|was|has been|reportedly|allegedly)?\s*(dead|alive)\b",
        rf"\b{subject_pattern}\s+(has\s+)?(died|dies)\b",
        rf"\b{subject_pattern}'s\s+death\b",
        rf"\bdeath\s+of\s+{subject_pattern}(?!\s+[a-z])\b",
    ]
    rumor_patterns = [
        rf"\b{subject_pattern}\s+death\s+(rumou?rs?|hoax|reports?|claims?|fake|false)\b",
        rf"\b(is|was)\s+{subject_pattern}\s+(dead|alive)\b",
    ]
    denial_patterns = [
        rf"\b{subject_pattern}\s+death\s+(hoax|false|fake)\b",
        rf"\b(denies|denied|dismisses|dismissed|rejects|rejected)\b.*\b{subject_pattern}\b.*\b(death|dead|died)\b",
        rf"\b{subject_pattern}\b.*\b(denies|denied|dismisses|dismissed|rejects|rejected)\b.*\b(death|dead|died)\b",
        rf"\b(is|was)\s+{subject_pattern}\s+alive\b",
    ]

    if any(re.search(pattern, text) for pattern in denial_patterns):
        return "refutes"
    if any(re.search(pattern, text) for pattern in support_patterns):
        if re.search(rf"\b{subject_pattern}\s+(is|was|has been)?\s*alive\b", text):
            return "refutes"
        return "supports"
    if any(re.search(pattern, text) for pattern in rumor_patterns):
        return "context"

    has_other_death_story = bool(
        re.search(
            r"\b(dead|deadly|death|died|dies|fatal|killed|killing|loss of life|victims?)\b",
            text,
        )
    )
    if not has_other_death_story and _has_alive_activity_evidence(
        text,
        subject_pattern,
    ):
        return "refutes"
    return "unrelated"


def _death_claim_subject(query: str) -> str | None:
    tokens = tokenize(query)
    for index, token in enumerate(tokens):
        if token in {"dead", "died", "death", "killed", "killing"}:
            subject_tokens = tokens[:index]
            return " ".join(subject_tokens[-3:]) if subject_tokens else None
    return tokens[0] if tokens else None


def _is_related_person_death(text: str, subject_pattern: str) -> bool:
    role_pattern = "|".join(RELATED_PERSON_WORDS)
    reject_patterns = [
        rf"\b({role_pattern})\s+of\s+{subject_pattern}\b.*\b(died|dies|dead|death|killed|killing)\b",
        rf"\bdeath\s+of\s+{subject_pattern}\s+({role_pattern})\b",
        rf"\b{subject_pattern}\s+({role_pattern})\b.*\b(died|dies|dead|death|killed|killing)\b",
        rf"\b{subject_pattern}'s\s+({role_pattern})\b.*\b(died|dies|dead|death|killed|killing)\b",
    ]
    return any(re.search(pattern, text) for pattern in reject_patterns)


def _has_alive_activity_evidence(text: str, subject_pattern: str) -> bool:
    activity_pattern = "|".join(sorted(ALIVE_ACTIVITY_WORDS))
    role_pattern = "|".join(RELATED_PERSON_WORDS)
    return bool(
        re.search(
            rf"\b{subject_pattern}\b(?!\s+({role_pattern}))"
            rf"\W+({activity_pattern})\b",
            text,
        )
        or re.search(
            rf"\b{subject_pattern}\b(?!\s+({role_pattern}))"
            rf"(?:\W+\w+){{0,4}}\W+(talks|meeting|summit|visit)\b",
            text,
        )
    )


def compact_text(text: str, max_chars: int = 8_000) -> str:
    normalized = re.sub(r"\s+", " ", text).strip()
    return normalized[:max_chars]
